from __future__ import annotations

import uuid

from app.core.email import email_service, EmailData
from app.core.security import (
    create_email_verification_token,
    hash_password,
    verify_password,
)
from app.domains.identity.models import User, UserPreferences, UserProfile
from app.core.security import (
    create_email_verification_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.domains.identity.models import User, UserPreferences, UserProfile
from app.services.base.errors import ConflictError, NotFoundError, ValidationError
from app.services.base.events import DomainEvent
from app.services.base.service import AbstractService, ServiceResult


class UserService(AbstractService):
    """Manages the user account lifecycle."""

    async def create_user(
        self,
        email: str,
        password: str,
        full_name: str | None = None,
    ) -> ServiceResult[User]:
        existing = await self._uow.users.get_by_email(email)
        if existing:
            return ServiceResult.fail("Email already registered")

        hashed = hash_password(password)

        user = User(email=email, hashed_password=hashed, full_name=full_name)
        await self._uow.users.create(user)
        await self._uow.flush()  # Flush to get the user ID

        # Create profile and preferences
        profile = UserProfile(user_id=user.id)
        await self._uow.profiles.create(profile)
        prefs = UserPreferences(user_id=user.id)
        await self._uow.preferences.create(prefs)

        # Send verification email
        await self.send_verification_email(user)

        event = DomainEvent(
            aggregate_id=str(user.id),
            event_type="UserCreated",
            payload={"email": email},
        )
        return ServiceResult.ok(user, events=[event])

    async def send_verification_email(self, user: User):
        token = create_email_verification_token(str(user.id))
        # In a real app, the frontend URL should come from settings
        verification_url = f"http://localhost:3000/verify-email?token={token}"
        email = EmailData(
            to=user.email,
            subject="Welcome! Please verify your email",
            body=(
                f"Hi {user.full_name or 'there'},<br><br>"
                "Thanks for signing up. Please click the link below to verify your email address:<br>"
                f"<a href='{verification_url}'>Verify Email</a><br><br>"
                "This link will expire in 1 hour."
            ),
        )
        await email_service.send_email(email)

    async def verify_email_from_token(self, token: str) -> ServiceResult[User]:
        payload = decode_token(token)
        if not payload or payload.get("type") != "email_verification":
            return ServiceResult.fail("Invalid or expired token")

        try:
            user_id = uuid.UUID(payload["sub"])
        except (ValueError, KeyError):
            return ServiceResult.fail("Invalid token payload")

        return await self.mark_user_as_verified(user_id)

    async def mark_user_as_verified(self, user_id: uuid.UUID) -> ServiceResult[User]:
        user = await self._uow.users.get(user_id)
        if not user:
            return ServiceResult.fail("User not found")
        if user.is_verified:
            return ServiceResult.fail("Email already verified")
        user.is_verified = True
        event = DomainEvent(
            aggregate_id=str(user_id),
            event_type="UserVerified",
            payload={},
        )
        return ServiceResult.ok(user, events=[event])
		
    async def authenticate(self, email: str, password: str) -> ServiceResult[User]:
        user = await self._uow.users.get_by_email(email)
        if not user:
            return ServiceResult.fail("Invalid email or password")
        if not user.is_active:
            return ServiceResult.fail("Account is deactivated")
        if not verify_password(password, user.hashed_password):
            return ServiceResult.fail("Invalid email or password")
        return ServiceResult.ok(user)

    async def get_user(self, user_id: uuid.UUID) -> ServiceResult[User]:
        user = await self._uow.users.get(user_id)
        if not user:
            return ServiceResult.fail("User not found")
        return ServiceResult.ok(user)

    async def get_user_by_email(self, email: str) -> ServiceResult[User]:
        user = await self._uow.users.get_by_email(email)
        if not user:
            return ServiceResult.fail("User not found")
        return ServiceResult.ok(user)

    async def deactivate(self, user_id: uuid.UUID) -> ServiceResult[User]:
        deleted = await self._uow.users.soft_delete(user_id)
        if not deleted:
            return ServiceResult.fail("User not found")
        user = await self._uow.users.get(user_id, include_deleted=True)
        event = DomainEvent(
            aggregate_id=str(user_id),
            event_type="UserDeactivated",
            payload={},
        )
        return ServiceResult.ok(user, events=[event])

    async def update_last_login(self, user_id: uuid.UUID) -> ServiceResult[User]:
        from datetime import datetime, timezone

        user = await self._uow.users.get(user_id)
        if not user:
            return ServiceResult.fail("User not found")
        user.last_login_at = datetime.now(timezone.utc)
        event = DomainEvent(
            aggregate_id=str(user_id),
            event_type="UserLoginRecorded",
            payload={},
        )
        return ServiceResult.ok(user, events=[event])
