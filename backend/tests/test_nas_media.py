import jwt
import pytest

from app.core import auth
from app.core.config import settings
from app.nas_media import COOKIE


@pytest.mark.parametrize(
    "header,media",
    [
        (b"OggS" + b"x" * 20, "audio/ogg"),
        (b"RIFF0000WAVE" + b"x" * 20, "audio/wav"),
        (b"0000ftyp" + b"x" * 20, "video/mp4"),
    ],
)
async def test_media_cookie_scope_range_head_and_no_bearer_url(
    nas_space, header: bytes, media: str
) -> None:  # type: ignore[no-untyped-def]
    client, headers, root = nas_space
    await client.get("/api/v1/nas/entries", headers=headers, params={"root": "private"})
    (root / "user-1" / "private-name").write_bytes(header)
    response = await client.post(
        "/api/v1/nas/media/grant", headers=headers, json={"root": "private", "path": "private-name"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["type"] == media and 0 < data["expires_in"] <= 60
    assert "private-name" not in data["url"] and "?" not in data["url"]
    cookie = response.headers["set-cookie"].lower()
    assert (
        "httponly" in cookie
        and "samesite=strict" in cookie
        and "path=/api/v1/nas/media/stream" in cookie
    )
    response = await client.get(data["url"], headers={"Range": "bytes=1-3"})
    assert response.status_code == 206 and response.content == header[1:4]
    assert response.headers["content-type"] == media
    assert response.headers["cache-control"] == "no-store"
    assert (await client.head(data["url"])).content == b""
    # Le grant média n'est pas un bearer API utilisable, même avec signature du même serveur.
    token = client.cookies.get(COOKIE)
    assert (
        await client.get("/api/v1/auth/me", headers={"Authorization": "Bearer " + token})
    ).status_code == 401


@pytest.mark.parametrize(
    "change", ["expired", "revoked", "replaced", "resource", "scope", "off", "no-cookie"]
)
async def test_media_rejects_stale_or_cross_scope_grants(
    nas_space, monkeypatch: pytest.MonkeyPatch, change: str
) -> None:  # type: ignore[no-untyped-def]
    from app.core.database import LoginSession

    client, headers, root = nas_space
    await client.get("/api/v1/nas/entries", headers=headers, params={"root": "private"})
    item = root / "user-1" / "sound.ogg"
    item.write_bytes(b"OggS" + b"x" * 20)
    response = await client.post(
        "/api/v1/nas/media/grant", headers=headers, json={"root": "private", "path": "sound.ogg"}
    )
    url = response.json()["url"]
    token = client.cookies.get(COOKIE)
    claims = jwt.decode(
        token, auth.signing_key, algorithms=["HS256"], audience="phonenas-media", issuer="phonenas"
    )
    if change in {"expired", "scope"}:
        if change == "expired":
            claims["exp"] = claims["iat"] - 1
        else:
            claims["aud"] = "phonenas"
        client.cookies.clear()
        client.cookies.set(COOKIE, jwt.encode(claims, auth.signing_key, algorithm="HS256"))
    elif change == "revoked":
        async with auth.Session() as db:
            (await db.get(LoginSession, claims["sid"])).revoked = True
            await db.commit()
    elif change == "replaced":
        item.rename(item.with_name("old.ogg"))
        item.write_bytes(b"OggS" + b"y" * 20)
    elif change == "resource":
        url += "x"
    elif change == "off":
        monkeypatch.setattr(settings, "nas_enabled", False)
    else:
        client.cookies.clear()
    response = await client.get(url)
    assert response.status_code == (
        409 if change == "replaced" else 403 if change == "off" else 401
    )
    assert response.content != item.read_bytes()


async def test_media_rejects_html_and_anonymous_grant(nas_space) -> None:  # type: ignore[no-untyped-def]
    client, headers, root = nas_space
    body = {"root": "private", "path": "fake.mp4"}
    assert (await client.post("/api/v1/nas/media/grant", json=body)).status_code == 401
    await client.get("/api/v1/nas/entries", headers=headers, params={"root": "private"})
    (root / "user-1" / "fake.mp4").write_bytes(b"<script>alert(1)</script>")
    response = await client.post("/api/v1/nas/media/grant", headers=headers, json=body)
    assert response.status_code == 415 and "set-cookie" not in response.headers
