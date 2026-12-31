from __future__ import annotations

from rest_framework.exceptions import NotAuthenticated, Throttled, ValidationError
from rest_framework.request import Request
from rest_framework.test import APIRequestFactory

from base.exceptions import (
    APIError,
    api_exception_handler,
    error_payload,
    normalise_fields,
)


def _request() -> Request:
    request = Request(APIRequestFactory().get("/api/v1/exemplo"))
    request.request_id = "req-12345678"  # type: ignore[attr-defined]
    return request


def test_error_payload_has_exact_shape_and_normalises_fields() -> None:
    payload = error_payload(
        code="validation_error",
        message="Dados inválidos.",
        fields={"slot": ["Deve ser inteiro."], "non_field_errors": "Conflito."},
        request_id="req-12345678",
    )

    assert payload == {
        "code": "validation_error",
        "message": "Dados inválidos.",
        "fields": {"slot": ["Deve ser inteiro."], "non_field_errors": ["Conflito."]},
        "request_id": "req-12345678",
    }


def test_normalise_fields_handles_nested_and_scalar_values() -> None:
    fields = normalise_fields(
        {
            "resposta": {"selected": ["Escolha inválida."]},
            "texto": ["Muito longo.", "Use menos caracteres."],
            "non_field_errors": ["Estado incompatível."],
        }
    )

    assert fields == {
        "resposta.selected": ["Escolha inválida."],
        "texto": ["Muito longo.", "Use menos caracteres."],
        "non_field_errors": ["Estado incompatível."],
    }


def test_validation_error_uses_stable_code() -> None:
    response = api_exception_handler(
        ValidationError({"selected": ["Alternativa desconhecida."]}),
        {"request": _request(), "view": None},
    )

    assert response is not None
    assert response.status_code == 400
    assert response.data == {
        "code": "validation_error",
        "message": "Dados inválidos.",
        "fields": {"selected": ["Alternativa desconhecida."]},
        "request_id": "req-12345678",
    }


def test_domain_error_keeps_code_and_fields() -> None:
    response = api_exception_handler(
        APIError(
            code="chapter_locked",
            message="Capítulo bloqueado.",
            fields={"chapter": ["Conclua o capítulo anterior."]},
            status_code=403,
        ),
        {"request": _request(), "view": None},
    )

    assert response is not None
    assert response.status_code == 403
    assert response.data["code"] == "chapter_locked"
    assert response.data["message"] == "Capítulo bloqueado."
    assert response.data["fields"] == {"chapter": ["Conclua o capítulo anterior."]}


def test_authentication_error_is_401() -> None:
    response = api_exception_handler(
        NotAuthenticated(),
        {"request": _request(), "view": None},
    )

    assert response is not None
    assert response.status_code == 401
    assert response.data["code"] == "authentication_required"


def test_throttle_is_429_with_retry_after() -> None:
    response = api_exception_handler(
        Throttled(wait=2.2),
        {"request": _request(), "view": None},
    )

    assert response is not None
    assert response.status_code == 429
    assert response.data["code"] == "rate_limited"
    assert response["Retry-After"] == "3"


def test_unhandled_exception_does_not_leak_message() -> None:
    response = api_exception_handler(
        RuntimeError("segredo-de-teste-nao-pode-vazar"),
        {"request": _request(), "view": None},
    )

    assert response is not None
    assert response.status_code == 500
    assert response.data == {
        "code": "internal_error",
        "message": "Erro interno do servidor.",
        "fields": {},
        "request_id": "req-12345678",
    }
    assert "segredo-de-teste" not in str(response.data)
