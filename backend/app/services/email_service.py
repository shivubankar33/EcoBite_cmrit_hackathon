"""Email delivery service (Gmail SMTP) for EcoBite password reset verification codes."""

from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage

from app.core.config import settings

logger = logging.getLogger("ecobite.email")


def is_smtp_configured() -> bool:
    """Return True when Gmail/SMTP credentials are configured."""
    return bool(settings.SMTP_HOST and settings.SMTP_USERNAME and settings.SMTP_PASSWORD)


def send_password_reset_email(
    *,
    recipient_email: str,
    recipient_name: str,
    verification_code: str,
    expires_minutes: int,
) -> str:
    """Send a 6-digit password reset verification code via Gmail SMTP.

    Returns 'smtp' when sent via SMTP, or 'dev_preview' when SMTP is not configured
    in a non-production environment.
    """
    subject = "EcoBite Password Reset Verification Code"
    body = (
        f"Hi {recipient_name},\n\n"
        f"Your EcoBite password reset verification code is:\n\n"
        f"    {verification_code}\n\n"
        f"This code expires in {expires_minutes} minutes.\n"
        "If you did not request a password reset, you can safely ignore this email.\n\n"
        "— EcoBite Team"
    )

    if not is_smtp_configured():
        logger.warning(
            "SMTP credentials are not configured. Password reset code for %s: %s",
            recipient_email,
            verification_code,
        )
        return "dev_preview"

    from_addr = (settings.SMTP_FROM_EMAIL or settings.SMTP_USERNAME).strip()
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = f"EcoBite <{from_addr}>"
    msg["To"] = recipient_email
    msg.set_content(body)

    with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as server:
        if settings.SMTP_USE_TLS:
            server.starttls()
        server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
        server.send_message(msg)

    logger.info("Sent password reset verification code email to %s", recipient_email)
    return "smtp"
