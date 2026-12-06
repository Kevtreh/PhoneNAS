import httpx
import pytest


@pytest.mark.parametrize("remember", [False, True])
async def test_cookie_persistence_survives_rotation(
    client: httpx.AsyncClient, remember: bool
) -> None:
    response = await client.post(
        "/api/v1/auth/login",
        json={
            "username": "admin",
            "password": "a-long-test-password",
            "remember_me": remember,
        },
    )
    assert response.status_code == 200
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie
    assert ("max-age=" in cookie) is remember
    refreshed = await client.post("/api/v1/auth/refresh")
    assert refreshed.status_code == 200
    assert ("max-age=" in refreshed.headers["set-cookie"].lower()) is remember


async def test_only_admin_can_be_created(client: httpx.AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/login", json={"username": "admin", "password": "a-long-test-password"}
    )
    headers = {"Authorization": "Bearer " + response.json()["access_token"]}
    assert (
        await client.post(
            "/api/v1/users",
            headers=headers,
            json={"username": "other", "password": "another-long-password", "role": "reader"},
        )
    ).status_code == 422
    created = await client.post(
        "/api/v1/users",
        headers=headers,
        json={"username": "other", "password": "another-long-password"},
    )
    assert created.status_code == 201
    assert created.json()["role"] == "admin"
    assert (
        await client.patch("/api/v1/users/1", headers=headers, json={"is_active": False})
    ).status_code == 409
