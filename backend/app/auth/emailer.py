"""Sends the password-reset email.

Falls back to logging the link when SMTP is not configured, so the app
works locally without a mail server.
"""
import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from app.config.settings import get_settings

_settings = get_settings()
log = logging.getLogger(__name__)


def send_reset_email(to_email: str, raw_token: str) -> None:
    reset_url = f"{_settings.app_base_url}/reset-password?token={raw_token}"

    subject = "Reset your password"
    body_text = (
        f"You requested a password reset.\n\n"
        f"Click the link below to choose a new password (valid for "
        f"{_settings.reset_token_ttl_minutes} minutes):\n\n"
        f"{reset_url}\n\n"
        "If you did not request this, please ignore this email."
    )
    body_html = f"""\
<html><body>
<p>You requested a password reset.</p>
<p>
  <a href="{reset_url}">Reset your password</a>
  (valid for {_settings.reset_token_ttl_minutes} minutes)
</p>
<p>If you did not request this, please ignore this email.</p>
</body></html>"""

    # When SMTP host is localhost or empty, just log the link (dev mode)
    if not _settings.smtp_host or _settings.smtp_host == "localhost":
        log.warning(
            "SMTP not configured — password reset link (dev only): %s", reset_url
        )
        return

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = _settings.smtp_from
    msg["To"] = to_email
    msg.attach(MIMEText(body_text, "plain"))
    msg.attach(MIMEText(body_html, "html"))

    try:
        if _settings.smtp_tls:
            with smtplib.SMTP(_settings.smtp_host, _settings.smtp_port) as server:
                server.starttls()
                if _settings.smtp_username:
                    server.login(_settings.smtp_username, _settings.smtp_password)
                server.sendmail(_settings.smtp_from, [to_email], msg.as_string())
        else:
            with smtplib.SMTP(_settings.smtp_host, _settings.smtp_port) as server:
                if _settings.smtp_username:
                    server.login(_settings.smtp_username, _settings.smtp_password)
                server.sendmail(_settings.smtp_from, [to_email], msg.as_string())
    except Exception as exc:  # noqa: BLE001
        log.error("Failed to send reset email to %s: %s", to_email, exc)
