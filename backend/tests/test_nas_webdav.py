from xml.etree.ElementTree import fromstring

import pytest

from app.core.config import settings
from tests.conftest import legacy_user_fixture


async def test_dav_private_listing_range_and_readonly(
    nas_space, monkeypatch: pytest.MonkeyPatch
) -> None:  # type: ignore[no-untyped-def]
    client, headers, root = nas_space
    monkeypatch.setattr(settings, "nas_webdav_enabled", True)
    await client.get("/api/v1/nas/entries", headers=headers, params={"root": "private"})
    (root / "user-1" / "folder").mkdir()
    (root / "user-1" / "a & b.txt").write_bytes(b"abcdef")
    base = "/api/v1/dav/"
    assert (await client.request("PROPFIND", base, headers={"Depth": "1"})).status_code == 401
    response = await client.request(
        "PROPFIND", base + "private/", headers={**headers, "Depth": "1"}
    )
    assert response.status_code == 207
    tree = fromstring(response.content)  # noqa: S314
    hrefs = [item.text for item in tree.findall(".//{DAV:}href")]
    assert base + "private/a%20%26%20b.txt" in hrefs
    assert base + "private/folder/" in hrefs
    response = await client.get(
        base + "private/a%20%26%20b.txt", headers={**headers, "Range": "bytes=1-3"}
    )
    assert response.status_code == 206 and response.content == b"bcd"
    assert (await client.head(base + "private/a%20%26%20b.txt", headers=headers)).content == b""
    assert (await client.options(base, headers=headers)).status_code == 204
    for method in ["PUT", "DELETE", "MKCOL", "MOVE", "COPY", "LOCK", "UNLOCK", "PROPPATCH"]:
        assert (
            await client.request(method, base + "private/a.txt", headers=headers)
        ).status_code == 405
    assert sorted(p.name for p in (root / "user-1").iterdir()) == ["a & b.txt", "folder"]


@pytest.mark.parametrize(
    "path,depth,body,status",
    [
        ("private/", "infinity", b"", 403),
        ("private/", "1", b'<!DOCTYPE xml [<!ENTITY a SYSTEM "file:///etc/passwd">]>', 422),
        ("private/", "1", b"x" * 4097, 413),
        ("private/", "1", b"<propfind><prop><getetag/></prop></propfind>", 422),
        ("private/%252e%252e/etc", "1", b"", 409),
        ("missing/", "1", b"", 404),
    ],
)
async def test_dav_rejects_unbounded_or_unsafe(
    nas_space, monkeypatch: pytest.MonkeyPatch, path: str, depth: str, body: bytes, status: int
) -> None:  # type: ignore[no-untyped-def]
    client, headers, _root = nas_space
    monkeypatch.setattr(settings, "nas_webdav_enabled", True)
    response = await client.request(
        "PROPFIND", "/api/v1/dav/" + path, headers={**headers, "Depth": depth}, content=body
    )
    assert response.status_code == status


async def test_dav_off_symlink_and_user_boundary(
    nas_space, monkeypatch: pytest.MonkeyPatch
) -> None:  # type: ignore[no-untyped-def]
    client, headers, root = nas_space
    monkeypatch.setattr(settings, "nas_webdav_enabled", False)
    assert (await client.options("/api/v1/dav/", headers=headers)).status_code == 403
    monkeypatch.setattr(settings, "nas_webdav_enabled", True)
    await client.get("/api/v1/nas/entries", headers=headers, params={"root": "private"})
    (root / "user-1" / "link").symlink_to("/etc")
    assert (
        await client.request(
            "PROPFIND", "/api/v1/dav/private/link/", headers={**headers, "Depth": "1"}
        )
    ).status_code == 409
    await legacy_user_fixture(
        headers=headers,
        json={"username": "davreader", "password": "dav-reader-password", "role": "reader"},
    )
    response = await client.post(
        "/api/v1/auth/login", json={"username": "davreader", "password": "dav-reader-password"}
    )
    other = {"Authorization": "Bearer " + response.json()["access_token"], "Depth": "1"}
    response = await client.request("PROPFIND", "/api/v1/dav/private/", headers=other)
    assert response.status_code == 207 and "link" not in response.text


async def test_dav_explicit_client_properties_and_safe_xml(
    nas_space, monkeypatch: pytest.MonkeyPatch
) -> None:  # type: ignore[no-untyped-def]
    client, headers, _root = nas_space
    monkeypatch.setattr(settings, "nas_webdav_enabled", True)
    body = b'<?xml version="1.0"?><D:propfind xmlns:D="DAV:"><D:prop><D:resourcetype/><D:getcontentlength/><D:getetag/></D:prop></D:propfind>'  # noqa: E501
    response = await client.request(
        "PROPFIND", "/api/v1/dav/private/", headers={**headers, "Depth": "0"}, content=body
    )
    assert response.status_code == 207
    tree = fromstring(response.content)  # noqa: S314
    statuses = [node.text for node in tree.findall(".//{DAV:}status")]
    assert statuses == ["HTTP/1.1 200 OK", "HTTP/1.1 404 Not Found"]
    for bad in [b"<broken", body.replace(b"DAV:", b"evil:"), body.decode().encode("utf-16")]:
        assert (
            await client.request(
                "PROPFIND", "/api/v1/dav/private/", headers={**headers, "Depth": "0"}, content=bad
            )
        ).status_code == 422
