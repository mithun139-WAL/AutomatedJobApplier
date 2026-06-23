from app.repositories.identity.user import UserRepository
from app.repositories.identity.tenant import TenantRepository
from app.repositories.identity.profile import UserProfileRepository
from app.repositories.identity.preferences import UserPreferencesRepository
from app.repositories.identity.skill import UserSkillRepository
from app.repositories.identity.blacklist import UserBlacklistedCompanyRepository

__all__ = [
    "UserRepository",
    "TenantRepository",
    "UserProfileRepository",
    "UserPreferencesRepository",
    "UserSkillRepository",
    "UserBlacklistedCompanyRepository",
]
