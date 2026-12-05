import httpx
import pytest
from starlette.types import Message

from app.core.config import settings
from app.security_headers import SecurityHeaders


@pytest.mark.parametrize(
    "path,status", [("/api/v1/health", 200), ("/api/v1/auth/me", 401), ("/absent", 404)]
)
async def test_security_headers_success_and_handled_errors(
    client: httpx.AsyncClient, path: str, status: int
) -> None:
    response = await client.get(path)
    assert response.status_code == status
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "no-referrer"
    assert "frame-ancestors 'none'" in response.headers["content-security-policy"]
    assert response.headers["cache-control"] == "no-store"
    assert "strict-transport-security" not in response.headers


async def test_hsts_only_production_https_not_arbitrary_forwarded_proto(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "env", "production")
    response = await client.get("/api/v1/health", headers={"X-Forwarded-Proto": "https"})
    assert "strict-transport-security" not in response.headers
    response = await client.get("https://test/api/v1/health")
    assert response.headers["strict-transport-security"] == "max-age=15552000"
    assert "includesubdomains" not in response.headers["strict-transport-security"].lower()


async def test_cors_denied_for_external_origin(client: httpx.AsyncClient) -> None:
    response = await client.options(
        "/api/v1/auth/login",
        headers={
            "Origin": "https://evil.invalid",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization",
        },
    )
    assert "access-control-allow-origin" not in response.headers
    assert "access-control-allow-credentials" not in response.headers


async def test_asgi_stream_not_buffered_and_specific_csp_preserved() -> None:
    events: list[Message] = []

    async def send(message: Message) -> None:
        events.append(message)

    async def receive() -> Message:
        return {"type": "http.disconnect"}

    async def application(scope, receive, send):  # type: ignore[no-untyped-def]
        await send(
            {
                "type": "http.response.start",
                "status": 200,
                "headers": [(b"content-security-policy", b"default-src 'none'; sandbox")],
            }
        )
        for block in [b"first", b"second"]:
            await send({"type": "http.response.body", "body": block, "more_body": True})
            assert events[-1]["body"] == block  # Transmis avant production du suivant.
        await send({"type": "http.response.body", "body": b"", "more_body": False})

    await SecurityHeaders(application)(
        {"type": "http", "scheme": "http", "path": "/stream"}, receive, send
    )
    assert len(events) == 4
    assert dict(events[0]["headers"])[b"content-security-policy"] == b"default-src 'none'; sandbox"
