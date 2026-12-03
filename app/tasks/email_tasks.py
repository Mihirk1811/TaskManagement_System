import logging
import smtplib
import ssl

from email.message import EmailMessage

from kombu.exceptions import OperationalError
from redis.exceptions import RedisError

from app.config import settings
from app.celery_app import celery_app


logger = logging.getLogger(__name__)


def queue_task_assignment_email(
    recipient_email: str | None,
    recipient_name: str,
    task_title: str,
    assigned_by: str,
    deadline: str | None = None,
) -> None:
    if recipient_email is None:
        logger.warning("Task assignment email skipped: assignee has no email")
        return

    try:
        send_task_assignment_email.delay(
            recipient_email=recipient_email,
            recipient_name=recipient_name,
            task_title=task_title,
            assigned_by=assigned_by,
            deadline=deadline,
        )
    except (OperationalError, RedisError) as error:
        logger.warning(
            "Task assignment email could not be queued | error=%s",
            error,
        )


def _send_email(recipient: str, subject: str, body: str) -> None:
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = (
        f"{settings.SMTP_FROM_NAME} <{settings.SMTP_FROM_EMAIL}>"
    )
    message["To"] = recipient
    message.set_content(body)

    context = ssl.create_default_context()
    with smtplib.SMTP(
        settings.SMTP_SERVER,
        settings.SMTP_PORT,
        timeout=20,
    ) as server:
        server.starttls(context=context)
        server.login(
            settings.SMTP_USERNAME,
            "".join(settings.SMTP_PASSWORD.split()),
        )
        server.send_message(message)


def _send_welcome_email(user_email: str, username: str) -> None:
    _send_email(
        user_email,
        "Welcome to Task Management App",
        f"""
        Hello {username},

        Welcome to Task Management App!

        Your account has been created successfully.

        You can now start managing your tasks.

        Thank you,
        Task Management Team
        """
    )


@celery_app.task(
    autoretry_for=(smtplib.SMTPException, OSError),
    retry_backoff=True,
    max_retries=3
)
def send_welcome_email(user_email: str, username: str):
    _send_welcome_email(user_email, username)

    return {
        "status": "success",
        "message": f"Welcome email sent to {user_email}"
    }


def queue_welcome_email(user_email: str, username: str) -> None:
    try:
        send_welcome_email.delay(
            user_email=user_email,
            username=username,
        )
    except (OperationalError, RedisError) as error:
        logger.warning(
            "Welcome email could not be queued | error=%s",
            error,
        )


@celery_app.task(
    autoretry_for=(smtplib.SMTPException, OSError),
    retry_backoff=True,
    max_retries=3,
)
def send_password_reset_email(
    recipient_email: str,
    username: str,
    reset_url: str,
) -> dict[str, str]:
    _send_email(
        recipient_email,
        "Reset your Taskflow password",
        f"""
        Hello {username},

        Use the following link to reset your Taskflow password:
        {reset_url}

        This link expires in 30 minutes and can only be used once.
        If you did not request a password reset, you can ignore this email.
        """,
    )
    return {"status": "success"}


def queue_password_reset_email(
    recipient_email: str,
    username: str,
    reset_url: str,
) -> None:
    try:
        send_password_reset_email.delay(
            recipient_email=recipient_email,
            username=username,
            reset_url=reset_url,
        )
    except (OperationalError, RedisError) as error:
        logger.warning(
            "Password reset email could not be queued | error=%s",
            error,
        )


@celery_app.task(
    autoretry_for=(smtplib.SMTPException, OSError),
    retry_backoff=True,
    max_retries=3,
)
def send_task_assignment_email(
    recipient_email: str,
    recipient_name: str,
    task_title: str,
    assigned_by: str,
    deadline: str | None = None,
):
    deadline_details = f"\nDeadline: {deadline}\n" if deadline else ""
    _send_email(
        recipient_email,
        f"Task assigned to you by {assigned_by}",
        f"""
        Hello {recipient_name},

        Task assigned to you by {assigned_by}:

        {task_title}
        {deadline_details}

        Please log in to your Taskflow account to view and complete it.
        """,
    )
    return {"status": "success"}
