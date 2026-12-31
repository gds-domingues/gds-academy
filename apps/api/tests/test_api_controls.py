"""Regressões com sessões e registros de demonstração descartáveis."""

from uuid import uuid4

import pytest
from django.test import Client, override_settings

from modules.accounts.throttles import AccountThrottle, GuestThrottle, VerifyThrottle

from .conftest import post_json


@pytest.mark.django_db
def test_account_budget_is_independent(client_a, client_b, monkeypatch):
    monkeypatch.setattr(AccountThrottle, "rate", "1/min", raising=False)
    assert client_a.get("/api/v1/me").status_code == 200
    response = client_a.get("/api/v1/me")
    assert response.status_code == 429
    assert response.json()["code"] == "rate_limited"
    assert 1 <= int(response["Retry-After"]) <= 60
    assert client_b.get("/api/v1/me").status_code == 200
    assert Client().get("/api/v1/health/live").status_code == 200


@pytest.mark.django_db
@override_settings(DEMO_MODE=False, TRUST_GDS_PROXY=False)
def test_guest_budget_independent_of_fields_and_verify(monkeypatch):
    monkeypatch.setattr(GuestThrottle, "rate", "1/min", raising=False)
    monkeypatch.setattr(VerifyThrottle, "rate", "1/min", raising=False)
    client = Client()
    url = "/api/v1/demo/enter"
    assert post_json(client, url).status_code == 404
    assert post_json(client, url, {"username": "demo"}).status_code == 429
    verify = "/api/v1/verify"
    assert post_json(client, verify, {"code": str(uuid4())}).status_code != 429
    assert post_json(client, verify, {"code": str(uuid4())}).status_code == 429


@pytest.mark.django_db
@pytest.mark.parametrize("trusted, expected", [(True, 404), (False, 429)])
def test_proxy_identity_only_in_configured_topology(monkeypatch, trusted, expected):
    monkeypatch.setattr(GuestThrottle, "rate", "1/min", raising=False)
    with override_settings(DEMO_MODE=False, TRUST_GDS_PROXY=trusted):
        url = "/api/v1/demo/enter"
        client = Client()
        assert post_json(client, url, HTTP_X_GDS_CLIENT_IP="192.0.2.1").status_code == 404
        assert post_json(client, url, HTTP_X_GDS_CLIENT_IP="192.0.2.2").status_code == expected
