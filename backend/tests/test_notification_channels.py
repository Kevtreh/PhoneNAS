import asyncio
import smtplib
import ssl
from email.message import EmailMessage

import httpx
import pytest

from app import notification_channels as channels
from app import notifications
from app.core.config import settings


def configure(monkeypatch: pytest.MonkeyPatch) -> None:
    for name, value in {
        "smtp_host": "smtp.example.test",
        "smtp_from": "nas@example.test",
        "smtp_to": "admin@example.test",
        "smtp_username": "test-user",
        "smtp_password": "private-pass",
        "sms_to": "+261321234567",
    }.items():
        monkeypatch.setattr(settings, name, value)


async def test_smtp_tls_mock(monkeypatch: pytest.MonkeyPatch) -> None:
    configure(monkeypatch)
    events = []

    class FakeSMTP:
        def __init__(self, host: str, port: int, *, timeout: int, context: ssl.SSLContext) -> None:
            assert host == "smtp.example.test" and port == 465 and timeout == 3
            assert context.check_hostname and context.verify_mode == ssl.CERT_REQUIRED

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def login(self, user: str, password: str) -> None:
            assert user == "test-user" and password == "private-pass"
            events.append("auth")

        def send_message(self, message: EmailMessage):
            assert message["To"] == "admin@example.test"
            assert "private-pass" not in str(message)
            events.append("send")
            return {}

    monkeypatch.setattr(smtplib, "SMTP_SSL", FakeSMTP)
    async with httpx.AsyncClient() as client:
        assert await notifications.send("email", 7, client) == ("sent", "ok")
    assert events == ["auth", "send"]


def test_email_failure_and_injection_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    configure(monkeypatch)

    def unavailable(*args, **kwargs):
        raise smtplib.SMTPAuthenticationError(535, b"private-pass")

    monkeypatch.setattr(smtplib, "SMTP_SSL", unavailable)
    assert channels.email_send("test") == ("failed", "smtp_error")
    monkeypatch.setattr(settings, "smtp_to", "user@example.test\r\nBcc: other@example.test")
    assert not channels.email_ready()
    assert channels.email_send("test") == ("failed", "unconfigured")
    assert "private-pass" not in repr(settings)


async def test_sms_fixed_argv(monkeypatch: pytest.MonkeyPatch) -> None:
    configure(monkeypatch)
    calls = []

    class Process:
        returncode = 0

        async def wait(self):
            return 0

    async def spawn(*args, **kwargs):
        calls.append(args)
        assert kwargs == {
            "stdout": asyncio.subprocess.DEVNULL,
            "stderr": asyncio.subprocess.DEVNULL,
        }
        return Process()

    monkeypatch.setattr(asyncio, "create_subprocess_exec", spawn)
    async with httpx.AsyncClient() as client:
        assert await notifications.send("sms", 3, client) == ("sent", "ok")
    assert calls == [
        (
            "termux-sms-send",
            "-n",
            "+261321234567",
            "PhoneNAS : alerte 3 active. Consulter la console.",
        )
    ]
    monkeypatch.setattr(settings, "sms_to", "--evil")
    assert await channels.sms_send("test") == ("failed", "unconfigured")
    assert len(calls) == 1


async def test_sms_missing_or_cancelled(monkeypatch: pytest.MonkeyPatch) -> None:
    configure(monkeypatch)

    async def missing(*args, **kwargs):
        raise FileNotFoundError()

    monkeypatch.setattr(asyncio, "create_subprocess_exec", missing)
    assert await channels.sms_send("test") == ("failed", "sms_unavailable")
    started = asyncio.Event()
    killed = []

    class Process:
        returncode = None

        async def wait(self):
            started.set()
            if not killed:
                await asyncio.Event().wait()
            return -9

        def kill(self):
            killed.append(True)

    async def spawn(*args, **kwargs):
        return Process()

    monkeypatch.setattr(asyncio, "create_subprocess_exec", spawn)
    task = asyncio.create_task(channels.sms_send("test"))
    await started.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert killed == [True]
