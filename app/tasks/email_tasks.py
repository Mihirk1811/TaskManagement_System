import smtplib
import ssl

from email.message import EmailMessage

from app.config import settings
from app.celery_app import celery_app


@celery_app.task(
    autoretry_for=(smtplib.SMTPException, OSError),
    retry_backoff=True,
    max_retries=3
)
def send_welcome_email(user_email: str, username: str):

    message = EmailMessage()

    message["Subject"] = "Welcome to Task Management App"

    message["From"] = (
        f"{settings.SMTP_FROM_NAME} <{settings.SMTP_FROM_EMAIL}>"
    )

    message["To"] = user_email

    message.set_content(
        f"""
        Hello {username},

        Welcome to Task Management App!

        Your account has been created successfully.

        You can now start managing your tasks.

        Thank you,
        Task Management Team
        """
    )

    context = ssl.create_default_context()

    with smtplib.SMTP(
        settings.SMTP_SERVER,
        settings.SMTP_PORT,
        timeout=20
    ) as server:

        server.starttls(context=context)

        server.login(
            settings.SMTP_USERNAME,
            # Gmail app passwords are commonly copied in four-character
            # groups with spaces; those spaces are display formatting only.
            "".join(settings.SMTP_PASSWORD.split()),
        )

        server.send_message(message)

    return {
        "status": "success",
        "message": f"Welcome email sent to {user_email}"
    }
