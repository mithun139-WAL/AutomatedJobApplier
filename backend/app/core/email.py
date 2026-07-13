from __future__ import annotations

import asyncio
import resend
from pydantic import BaseModel, EmailStr
from app.config import settings

class EmailData(BaseModel):
    to: EmailStr
    subject: str
    body: str

class EmailService:
    """An email service that uses Resend if API key is available, falling back to console logging."""

    async def send_email(self, message: EmailData):
        if settings.RESEND_API_KEY:
            try:
                resend.api_key = settings.RESEND_API_KEY
                params = {
                    "from": settings.EMAIL_FROM,
                    "to": [message.to],
                    "subject": message.subject,
                    "html": message.body,
                }
                # Run the synchronous resend send request in a thread pool to avoid blocking async event loop
                await asyncio.to_thread(resend.Emails.send, params)
                print(f"Email successfully sent via Resend to: {message.to}")
                return True
            except Exception as e:
                print(f"Error sending email via Resend: {e}")
                print("Falling back to console printing...")

        print("--- Sending Email (Console Fallback) ---")
        print(f"To: {message.to}")
        print(f"Subject: {message.subject}")
        print("Body:")
        print(message.body)
        print("---------------------")
        return True

# Singleton instance
email_service = EmailService()
