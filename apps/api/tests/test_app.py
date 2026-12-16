# SPDX-License-Identifier: AGPL-3.0-or-later
import logging
from unittest.mock import AsyncMock

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from pydantic import BaseModel, ValidationError
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncSession

from src.config.settings import Settings
from src.exceptions import NotFoundError, register_exception_handlers
from src.features.auth.config import AuthSettings


class _Body(BaseModel):
    password: int


def _broken_app() -> FastAPI:
    app = FastAPI()
    register_exception_handlers(app)

    @app.post("/validate")
    async def validate(body: _Body) -> None: ...

    @app.get("/missing")
    async def missing() -> None:
        raise NotFoundError("No such employee")

    @app.get("/crash")
    async def crash() -> None:
        raise RuntimeError("internal detail")

    return app


@pytest.fixture
async def broken_client():  # type: ignore[no-untyped-def]
    transport = ASGITransport(app=_broken_app(), raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


async def test_health(client: AsyncClient) -> None:
    response = await client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "network": "testnet"}


async def test_health_reports_database_failure(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    error = OperationalError("SELECT 1", {}, Exception("down"))
    monkeypatch.setattr(AsyncSession, "execute", AsyncMock(side_effect=error))
    response = await client.get("/api/health")
    assert response.status_code == 503
    assert response.json()["code"] == "service_unavailable"


async def test_openapi_is_available(client: AsyncClient) -> None:
    schema = (await client.get("/api/openapi.json")).json()
    assert "503" in schema["paths"]["/api/health"]["get"]["responses"]


async def test_unknown_path_uses_common_format(client: AsyncClient) -> None:
    response = await client.get("/api/nope")
    assert response.status_code == 404
    assert response.json()["code"] == "not_found"


async def test_validation_error_does_not_echo_input(broken_client: AsyncClient) -> None:
    response = await broken_client.post("/validate", json={"password": "hunter2"})
    assert response.status_code == 422
    assert "hunter2" not in response.text
    assert response.json()["fields"][0]["field"] == "body.password"


async def test_domain_error(broken_client: AsyncClient) -> None:
    response = await broken_client.get("/missing")
    assert response.status_code == 404
    assert response.json() == {"code": "not_found", "message": "No such employee"}


async def test_unexpected_error_is_hidden_from_client(
    broken_client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.CRITICAL):
        response = await broken_client.get("/crash")
    assert response.status_code == 500
    assert "internal detail" not in response.text
    assert caplog.records


def test_mainnet_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ZCASH_NETWORK", "mainnet")
    with pytest.raises(ValidationError):
        Settings()


@pytest.mark.parametrize("scheme", ["postgres", "postgresql", "postgresql+asyncpg"])
def test_database_url_uses_async_driver(monkeypatch: pytest.MonkeyPatch, scheme: str) -> None:
    monkeypatch.setenv("DATABASE_URL", f"{scheme}://user:pass@host:5432/db")
    url = Settings().database_url.get_secret_value()
    assert url == "postgresql+asyncpg://user:pass@host:5432/db"


def test_other_databases_are_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "sqlite:///file.db")
    with pytest.raises(ValidationError):
        Settings()


def test_feature_settings_come_from_env_or_default(monkeypatch: pytest.MonkeyPatch) -> None:
    assert AuthSettings().login_max_attempts == 5
    monkeypatch.setenv("LOGIN_MAX_ATTEMPTS", "3")
    assert AuthSettings().login_max_attempts == 3


@pytest.mark.parametrize(
    ("origin", "allowed"),
    [("http://localhost:5173", True), ("http://web.test", True), ("http://evil.test", False)],
)
async def test_cors(client: AsyncClient, origin: str, allowed: bool) -> None:
    preflight = {
        "Origin": origin,
        "Access-Control-Request-Method": "PATCH",
        "Access-Control-Request-Headers": "authorization,content-type",
    }
    response = await client.options("/api/settings", headers=preflight)
    assert response.is_success is allowed
    assert response.headers.get("access-control-allow-origin") == (origin if allowed else None)

    # Errors need the header too, otherwise the web app cannot read them
    response = await client.get("/api/auth/me", headers={"Origin": origin})
    assert response.status_code == 401
    assert response.headers.get("access-control-allow-origin") == (origin if allowed else None)


def test_cors_does_not_allow_everyone(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CORS_ORIGINS", "*")
    with pytest.raises(ValidationError, match="exact addresses"):
        Settings()
