import httpx

from tests.conftest import legacy_user_fixture


async def login(client: httpx.AsyncClient) -> tuple[dict[str, str], str]:
    response = await client.post(
        "/api/v1/auth/login", json={"username": "admin", "password": "a-long-test-password"}
    )
    assert response.status_code == 200
    return {"Authorization": "Bearer " + response.json()["access_token"]}, client.cookies.get(
        "refresh"
    ) or ""


async def test_owner_lists_and_revokes_individual_access_and_refresh(
    client: httpx.AsyncClient,
) -> None:
    from sqlalchemy import select

    from app.core import auth
    from app.core.database import Audit

    first, _ = await login(client)
    second, refresh = await login(client)
    response = await client.get("/api/v1/auth/sessions", headers=second)
    rows = response.json()["items"]
    assert len(rows) == 2
    assert sum(row["current"] for row in rows) == 1
    assert "token_hash" not in response.text and refresh not in response.text
    selected = next(row["id"] for row in rows if row["current"])
    assert (
        await client.delete("/api/v1/auth/sessions/" + selected, headers=first)
    ).status_code == 204
    assert (await client.get("/api/v1/auth/me", headers=second)).status_code == 401
    assert (await client.post("/api/v1/auth/refresh")).status_code == 401
    assert (await client.get("/api/v1/auth/me", headers=first)).status_code == 200
    async with auth.Session() as db:
        assert await db.scalar(select(Audit.id).where(Audit.action == "session.revoke"))


async def test_cross_owner_even_admin_cannot_list_or_revoke(client: httpx.AsyncClient) -> None:
    admin, _ = await login(client)
    await legacy_user_fixture(
        headers=admin,
        json={"username": "reader", "password": "a-long-reader-password", "role": "reader"},
    )
    response = await client.post(
        "/api/v1/auth/login", json={"username": "reader", "password": "a-long-reader-password"}
    )
    reader = {"Authorization": "Bearer " + response.json()["access_token"]}
    rows = (await client.get("/api/v1/auth/sessions", headers=reader)).json()["items"]
    assert len(rows) == 1
    assert (
        await client.delete("/api/v1/auth/sessions/" + rows[0]["id"], headers=admin)
    ).status_code == 404
    assert (await client.get("/api/v1/auth/me", headers=reader)).status_code == 200
    assert (await client.get("/api/v1/auth/sessions")).status_code == 401
    assert (await client.delete("/api/v1/auth/sessions/absent", headers=reader)).status_code == 404
