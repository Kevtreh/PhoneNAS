import asyncio
import time

import httpx
import pyotp
import pytest
from pydantic import SecretStr, ValidationError

from app.core import auth
from app.core.config import Settings, settings


@pytest.fixture
def seed(monkeypatch: pytest.MonkeyPatch) -> str:
    value = pyotp.random_base32()
    monkeypatch.setattr(settings, "totp_secrets", {1: SecretStr(value)})
    return value


def body(otp: str = "") -> dict[str, str]:
    return {"username": "admin", "password": "a-long-test-password", "otp": otp}


async def test_totp_required_replay_denied_and_no_secret_response(
    client: httpx.AsyncClient, seed: str
) -> None:
    assert (await client.post("/api/v1/auth/login", json=body())).status_code == 401
    otp = pyotp.TOTP(seed).now()
    response = await client.post("/api/v1/auth/login", json=body(otp))
    assert response.status_code == 200 and seed not in response.text and otp not in response.text
    headers = {"Authorization": "Bearer " + response.json()["access_token"]}
    assert (await client.get("/api/v1/auth/me", headers=headers)).status_code == 200
    assert (await client.post("/api/v1/auth/login", json=body(otp))).status_code == 401
    assert (await client.post("/api/v1/auth/refresh")).status_code == 200


async def test_totp_concurrent_code_only_one_session(client: httpx.AsyncClient, seed: str) -> None:
    otp = pyotp.TOTP(seed).now()
    responses = await asyncio.gather(
        *(client.post("/api/v1/auth/login", json=body(otp)) for _ in range(2))
    )
    assert sorted(response.status_code for response in responses) == [200, 401]


@pytest.mark.parametrize("offset", [-2, 2])
async def test_totp_outside_window_rejected(
    client: httpx.AsyncClient, seed: str, offset: int
) -> None:
    code = pyotp.TOTP(seed).at((int(time.time()) // 30 + offset) * 30)
    assert (await client.post("/api/v1/auth/login", json=body(code))).status_code == 401


async def test_policy_enable_rotate_disable_invalidates_old_sessions(
    client: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    result = await client.post("/api/v1/auth/login", json=body())
    old = {"Authorization": "Bearer " + result.json()["access_token"]}
    seed = pyotp.random_base32()
    monkeypatch.setattr(settings, "totp_secrets", {1: SecretStr(seed)})
    assert (await client.get("/api/v1/auth/me", headers=old)).status_code == 401
    assert (await client.post("/api/v1/auth/refresh")).status_code == 401
    result = await client.post("/api/v1/auth/login", json=body(pyotp.TOTP(seed).now()))
    current = {"Authorization": "Bearer " + result.json()["access_token"]}
    monkeypatch.setattr(settings, "totp_secrets", {1: SecretStr(pyotp.random_base32())})
    assert (await client.get("/api/v1/auth/me", headers=current)).status_code == 401
    monkeypatch.setattr(settings, "totp_secrets", {})
    assert (await client.get("/api/v1/auth/me", headers=current)).status_code == 401


async def test_wrong_password_does_not_consume_code_and_lockout_applies(
    client: httpx.AsyncClient, seed: str
) -> None:
    data = body(pyotp.TOTP(seed).now())
    assert (
        await client.post("/api/v1/auth/login", json={**data, "password": "wrong"})
    ).status_code == 401
    result = await client.post("/api/v1/auth/login", json=data)
    assert result.status_code == 200
    # Le succès ne blanchit pas l'échec IP précédent : quatre autres échecs seulement.
    for _ in range(4):
        assert (await client.post("/api/v1/auth/login", json=body())).status_code == 401
    assert (await client.post("/api/v1/auth/login", json=data)).status_code == 429
    assert seed not in str(auth.failures)


def test_seed_configuration_not_in_repr_or_validation_error() -> None:
    seed = pyotp.random_base32()
    config = Settings(totp_secrets={1: SecretStr(seed)}, _env_file=None)
    assert seed not in repr(config)
    with pytest.raises(ValidationError) as result:
        Settings(totp_secrets={0: SecretStr(seed)}, _env_file=None)
    assert seed not in str(result.value)
