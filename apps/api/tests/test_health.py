from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from django.db import OperationalError
from django.test import override_settings


def test_live_is_public_and_identifies_request(client) -> None:
    response = client.get("/api/v1/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "api"}
    assert response["X-Request-ID"]
    assert response["Cache-Control"] == "no-store"
    assert response["Pragma"] == "no-cache"
    assert "Cookie" in response["Vary"]


def test_live_echoes_safe_request_id(client) -> None:
    response = client.get("/api/v1/health/live", HTTP_X_REQUEST_ID="trace-12345678")

    assert response["X-Request-ID"] == "trace-12345678"


def test_live_replaces_unsafe_request_id(client) -> None:
    response = client.get("/api/v1/health/live", HTTP_X_REQUEST_ID="valor inválido!")

    request_id = response["X-Request-ID"]
    assert request_id != "valor inválido!"
    assert len(request_id) == 32


def test_trailing_slash_is_not_redirected(client) -> None:
    response = client.get("/api/v1/health/live/")

    assert response.status_code == 404
    assert response.json()["code"] == "not_found"


def test_health_rejects_post_with_stable_error(client) -> None:
    response = client.post("/api/v1/health/live")

    assert response.status_code == 405
    body = response.json()
    assert set(body) == {"code", "message", "fields", "request_id"}
    assert body["code"] == "method_not_allowed"
    assert body["request_id"] == response["X-Request-ID"]


@pytest.mark.django_db
def test_ready_checks_database(client) -> None:
    response = client.get("/api/v1/health/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "checks": {"database": "ok"}}


@pytest.mark.django_db
def test_ready_returns_503_without_leaking_database_error(client) -> None:
    broken = MagicMock()
    broken.cursor.side_effect = OperationalError("detalhe-privado-do-banco")

    with patch("base.views.connection", broken):
        response = client.get("/api/v1/health/ready")

    assert response.status_code == 503
    body = response.json()
    assert body == {
        "code": "service_unavailable",
        "message": "Serviço indisponível.",
        "fields": {},
        "request_id": response["X-Request-ID"],
    }
    assert "detalhe-privado" not in response.content.decode()


@override_settings(DEBUG=False)
def test_unknown_api_route_returns_contract_error(client) -> None:
    response = client.get("/api/v1/rota-inexistente")

    assert response.status_code == 404
    body = response.json()
    assert set(body) == {"code", "message", "fields", "request_id"}
    assert body["code"] == "not_found"
    assert body["fields"] == {}
    assert body["request_id"] == response["X-Request-ID"]
