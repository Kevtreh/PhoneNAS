"""Adaptateurs SMTP TLS et SMS Termux ; aucune destination fournie par le navigateur."""

import asyncio
import re
import smtplib
import ssl
from email.message import EmailMessage

from app.core.config import settings


def email_ready() -> bool:
    address = r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"
    return bool(
        settings.smtp_host
        and re.fullmatch(r"[A-Za-z0-9.-]+", settings.smtp_host)
        and re.fullmatch(address, settings.smtp_from)
        and re.fullmatch(address, settings.smtp_to)
    )


def sms_ready() -> bool:
    return bool(re.fullmatch(r"\+[1-9][0-9]{6,14}", settings.sms_to))


def email_send(text: str) -> tuple[str, str]:
    if not email_ready():
        return "failed", "unconfigured"
    message = EmailMessage()
    message["From"] = settings.smtp_from
    message["To"] = settings.smtp_to
    message["Subject"] = "PhoneNAS"
    message.set_content(text)
    try:
        # TLS implicite obligatoire, validation certificat/nom ; aucun fallback en clair.
        with smtplib.SMTP_SSL(
            settings.smtp_host, settings.smtp_port, timeout=3, context=ssl.create_default_context()
        ) as smtp:
            if settings.smtp_username:
                smtp.login(settings.smtp_username, settings.smtp_password)
            refused = smtp.send_message(message)
            return ("failed", "recipient_refused") if refused else ("sent", "ok")
    except (OSError, smtplib.SMTPException, ValueError):
        return "failed", "smtp_error"


async def sms_send(text: str) -> tuple[str, str]:
    if not sms_ready():
        return "failed", "unconfigured"
    try:
        process = await asyncio.create_subprocess_exec(
            "termux-sms-send",
            "-n",
            settings.sms_to,
            text,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
        )
    except OSError:
        return "failed", "sms_unavailable"
    try:
        async with asyncio.timeout(4):
            code = await process.wait()
        return ("sent", "ok") if code == 0 else ("failed", "sms_error")
    except TimeoutError:
        return "unknown", "sms_timeout"
    finally:
        if process.returncode is None:
            process.kill()
        await process.wait()
