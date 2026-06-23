from __future__ import annotations

from pydantic import BaseModel, EmailStr

class EmailData(BaseModel):
    to: EmailStr
    subject: str
    body: str

class EmailService:
    """A simple email service that prints to the console for development."""

    async def send_email(self, message: EmailData):
        print("--- Sending Email ---")
        print(f"To: {message.to}")
        print(f"Subject: {message.subject}")
        print("Body:")
        print(message.body)
        print("---------------------")
        # In a real application, this would use a library like `fastapi-mail`
        # or integrate with an email provider like SendGrid, Mailgun, etc.
        return True

# Singleton instance
email_service = EmailService()
