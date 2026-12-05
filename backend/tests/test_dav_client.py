"""Vrai client webdav4 et filesystem fsspec ; seul le transport évite le socket réseau."""

import asyncio

import httpx
import pytest
from webdav4.client import Client, HTTPClient, HTTPError
from webdav4.fsspec import WebdavFileSystem

from app.core.config import settings


async def test_third_party_virtual_mount_read_seek_and_revocation(
    nas_space, monkeypatch: pytest.MonkeyPatch
) -> None:  # type: ignore[no-untyped-def]
    client, headers, root = nas_space
    monkeypatch.setattr(settings, "nas_webdav_enabled", True)
    await client.get("/api/v1/nas/entries", headers=headers, params={"root": "private"})
    (root / "user-1" / "folder").mkdir()
    (root / "user-1" / "folder" / "été & notes.txt").write_bytes(b"0123456789")
    loop = asyncio.get_running_loop()
    methods: list[str] = []

    class Bridge(httpx.BaseTransport):
        def handle_request(self, request: httpx.Request) -> httpx.Response:
            async def forward() -> httpx.Response:
                methods.append(request.method)
                response = await client.request(
                    request.method,
                    str(request.url),
                    headers=request.headers,
                    content=request.read(),
                )
                return httpx.Response(
                    response.status_code,
                    headers=response.headers,
                    content=await response.aread(),
                    request=request,
                )

            return asyncio.run_coroutine_threadsafe(forward(), loop).result(timeout=10)

    http = HTTPClient(
        base_url="http://test/api/v1/dav/private/",
        headers=headers,
        transport=Bridge(),
        trust_env=False,
    )
    dav = Client("http://test/api/v1/dav/private/", http_client=http, retry=False)

    def read() -> None:
        filesystem = WebdavFileSystem(
            "http://test/api/v1/dav/private/", client=dav, skip_instance_cache=True
        )
        entries = filesystem.ls("folder/", detail=True)
        assert len(entries) == 1
        assert entries[0]["name"] == "folder/été & notes.txt"
        assert entries[0]["size"] == 10
        with filesystem.open("folder/été & notes.txt", "rb", block_size=3) as opened:
            assert opened.read(3) == b"012"
            opened.seek(7)
            assert opened.read() == b"789"
        assert filesystem.isdir("folder/")
        assert filesystem.isfile("folder/été & notes.txt")
        with pytest.raises(HTTPError):
            filesystem.mkdir("forbidden")
        assert not (root / "user-1" / "forbidden").exists()

    try:
        await asyncio.to_thread(read)
        # Révocation du propriétaire/session côté serveur, pas d'auth simulée par le transport.
        from app.core import auth
        from app.core.database import User

        async with auth.Session() as db:
            (await db.get(User, 1)).is_active = False
            await db.commit()
        with pytest.raises(HTTPError):
            await asyncio.to_thread(dav.ls, "folder/")
        assert "PROPFIND" in methods and "GET" in methods
    finally:
        http.close()
