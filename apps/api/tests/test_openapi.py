"""Testes de contrato OpenAPI do piloto: paths, segurança, erros e schemas."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml
from drf_spectacular.generators import SchemaGenerator

CONTRACT_PATH = next(
    parent / "contracts" / "openapi" / "openapi.yaml"
    for parent in Path(__file__).resolve().parents
    if (parent / "contracts" / "openapi").is_dir()
)

EXPECTED_OPERATIONS: dict[str, dict[str, str]] = {
    "/api/v1/verify": {"post": "verify_grant"},
    "/api/v1/me/community": {"get": "community_home", "post": "community_command"},
    "/api/v1/me/organizations": {"get": "organizations_home", "post": "organizations_command"},
    "/api/v1/me/career": {"get": "career_home", "post": "career_command"},
    "/api/v1/me/labs": {"get": "labs_home", "post": "labs_command"},
    "/api/v1/me/tutor": {"get": "tutor_home", "post": "tutor_command"},
    "/api/v1/me/exams": {"get": "exams_home", "post": "exams_execute"},
    "/api/v1/me/intelligence": {"get": "intelligence"},
    "/api/v1/me/practice": {"get": "practice_summary", "post": "practice_play"},
    "/api/v1/me/memory": {"get": "memory_overview", "post": "memory_update"},
    "/api/v1/studio": {"get": "studio_list", "post": "studio_command"},
    "/api/v1/demo/reset": {"post": "demo_reset"},
    "/api/v1/notes": {"get": "notes_list", "post": "notes_create"},
    "/api/v1/session": {"get": "session_info"},
    "/api/v1/demo/enter": {"post": "demo_enter"},
    "/api/v1/illustrations/{id}": {"get": "lesson_illustration"},
    "/api/v1/progress/{id}": {"put": "reading_save"},
    "/api/v1/lessons/{id}": {"get": "lessons_retrieve"},
    "/api/v1/chapters/{id}/study": {"get": "chapter_study"},
    "/api/v1/me/xp": {"get": "me_xp"},
    "/api/v1/me/recommendations": {"get": "me_recommendations"},
    "/api/v1/me/skills": {"get": "me_skills"},
    "/api/v1/me/reviews": {"get": "me_reviews"},
    "/api/v1/me/dashboard": {"get": "me_dashboard"},
    "/api/v1/attempts/{id}/retry": {"post": "attempts_retry"},
    "/api/v1/attempts/{id}/result": {"get": "attempts_result"},
    "/api/v1/attempts/{id}/submit": {"post": "attempts_submit"},
    "/api/v1/attempts/{id}/answers/{slot}": {"put": "attempts_save_answer"},
    "/api/v1/attempts/{id}": {"get": "attempts_retrieve"},
    "/api/v1/chapters/{id}/attempts": {"post": "attempts_start"},
    "/api/v1/auth/csrf": {"get": "auth_csrf"},
    "/api/v1/auth/login": {"post": "auth_login"},
    "/api/v1/auth/logout": {"post": "auth_logout"},
    "/api/v1/me": {"get": "me_retrieve"},
    "/api/v1/courses": {"get": "courses_list"},
    "/api/v1/enrollments": {"post": "enrollments_create"},
    "/api/v1/editions/{id}/chapters": {"get": "edition_chapters_list"},
    "/api/v1/chapters/{id}": {"get": "chapters_retrieve"},
    "/api/v1/health/live": {"get": "health_live_retrieve"},
    "/api/v1/health/ready": {"get": "health_ready_retrieve"},
}

PRIVATE_OPERATIONS: list[tuple[str, str]] = [
    ("/api/v1/me/community", "get"),
    ("/api/v1/me/community", "post"),
    ("/api/v1/me/organizations", "get"),
    ("/api/v1/me/organizations", "post"),
    ("/api/v1/me/career", "get"),
    ("/api/v1/me/career", "post"),
    ("/api/v1/me/labs", "get"),
    ("/api/v1/me/labs", "post"),
    ("/api/v1/me/tutor", "get"),
    ("/api/v1/me/tutor", "post"),
    ("/api/v1/me/exams", "get"),
    ("/api/v1/me/exams", "post"),
    ("/api/v1/me/intelligence", "get"),
    ("/api/v1/me/practice", "get"),
    ("/api/v1/me/practice", "post"),
    ("/api/v1/me/memory", "get"),
    ("/api/v1/me/memory", "post"),
    ("/api/v1/studio", "get"),
    ("/api/v1/studio", "post"),
    ("/api/v1/demo/reset", "post"),
    ("/api/v1/notes", "get"),
    ("/api/v1/notes", "post"),
    ("/api/v1/illustrations/{id}", "get"),
    ("/api/v1/progress/{id}", "put"),
    ("/api/v1/lessons/{id}", "get"),
    ("/api/v1/chapters/{id}/study", "get"),
    ("/api/v1/me/xp", "get"),
    ("/api/v1/me/recommendations", "get"),
    ("/api/v1/me/skills", "get"),
    ("/api/v1/me/reviews", "get"),
    ("/api/v1/me/dashboard", "get"),
    ("/api/v1/attempts/{id}/retry", "post"),
    ("/api/v1/attempts/{id}/result", "get"),
    ("/api/v1/attempts/{id}/submit", "post"),
    ("/api/v1/attempts/{id}/answers/{slot}", "put"),
    ("/api/v1/attempts/{id}", "get"),
    ("/api/v1/chapters/{id}/attempts", "post"),
    ("/api/v1/me", "get"),
    ("/api/v1/courses", "get"),
    ("/api/v1/enrollments", "post"),
    ("/api/v1/editions/{id}/chapters", "get"),
    ("/api/v1/chapters/{id}", "get"),
    ("/api/v1/auth/logout", "post"),
]

OPTIONAL_SESSION_OPERATIONS = [
    ("/api/v1/session", "get"),
    ("/api/v1/demo/enter", "post"),
]

PUBLIC_OPERATIONS: list[tuple[str, str]] = [
    ("/api/v1/health/live", "get"),
    ("/api/v1/health/ready", "get"),
    ("/api/v1/verify", "post"),
    ("/api/v1/auth/csrf", "get"),
    ("/api/v1/auth/login", "post"),
]


@pytest.fixture(scope="module")
def schema() -> dict[str, Any]:
    generated: dict[str, Any] = SchemaGenerator().get_schema(request=None, public=True)
    return generated


def _load_contract() -> dict[str, Any]:
    loaded: dict[str, Any] = yaml.safe_load(CONTRACT_PATH.read_text(encoding="utf-8"))
    return loaded


def _resolve_ref(schema: dict[str, Any], ref: str) -> dict[str, Any]:
    prefix = "#/components/schemas/"
    assert ref.startswith(prefix)
    resolved: dict[str, Any] = schema["components"]["schemas"][ref.removeprefix(prefix)]
    return resolved


def test_contract_is_openapi_3_and_matches_generator(schema: dict[str, Any]) -> None:
    contract = _load_contract()

    assert contract["openapi"].startswith("3.")
    assert contract["info"]["title"] == "GDS Academy API"
    assert contract["info"]["version"] == "1.0.0-pilot"
    assert schema == contract
    assert CONTRACT_PATH.is_file()


def test_contract_paths_follow_prefix_and_have_no_trailing_slash(
    schema: dict[str, Any],
) -> None:
    paths = schema["paths"]

    assert set(paths) == set(EXPECTED_OPERATIONS)
    for path, operations in paths.items():
        assert path.startswith("/api/v1/")
        assert not path.endswith("/"), path
        assert set(operations) == set(EXPECTED_OPERATIONS[path])
        for method, operation in operations.items():
            assert operation["operationId"] == EXPECTED_OPERATIONS[path][method]


def test_private_and_public_security_contract(schema: dict[str, Any]) -> None:
    schemes = schema["components"]["securitySchemes"]
    assert set(schemes) == {"cookieAuth"}
    cookie_auth = schemes["cookieAuth"]
    assert cookie_auth["type"] == "apiKey"
    assert cookie_auth["in"] == "cookie"
    assert cookie_auth["name"] == "gds_session"

    classified = PRIVATE_OPERATIONS + OPTIONAL_SESSION_OPERATIONS + PUBLIC_OPERATIONS
    assert len(set(classified)) == len(classified)
    assert set(classified) == {
        (path, method) for path, methods in EXPECTED_OPERATIONS.items() for method in methods
    }
    for path, method in OPTIONAL_SESSION_OPERATIONS:
        assert schema["paths"][path][method]["security"] == [{"cookieAuth": []}, {}]

    for path, method in PUBLIC_OPERATIONS:
        operation = schema["paths"][path][method]
        assert operation.get("security") == [{}]
        assert "cookieAuth" not in str(operation.get("security"))

    for path, method in PRIVATE_OPERATIONS:
        operation = schema["paths"][path][method]
        assert operation.get("security") == [{"cookieAuth": []}]

    login = schema["paths"]["/api/v1/auth/login"]["post"]
    login_ref = login["requestBody"]["content"]["application/json"]["schema"]["$ref"]
    login_request = _resolve_ref(schema, login_ref)
    assert set(login_request["properties"]) == {"username", "password"}
    assert set(login_request["required"]) == {"username", "password"}

    enroll = schema["paths"]["/api/v1/enrollments"]["post"]
    enroll_ref = enroll["requestBody"]["content"]["application/json"]["schema"]["$ref"]
    enroll_request = _resolve_ref(schema, enroll_ref)
    assert set(enroll_request["properties"]) == {"edition"}
    assert enroll_request["properties"]["edition"]["format"] == "uuid"


def test_error_envelope_component_is_stable(schema: dict[str, Any]) -> None:
    error = schema["components"]["schemas"]["Error"]

    assert error["type"] == "object"
    assert set(error["properties"]) == {"code", "message", "fields", "request_id"}
    assert set(error["required"]) == {"code", "message", "fields", "request_id"}
    assert error["properties"]["code"]["type"] == "string"
    assert error["properties"]["message"]["type"] == "string"
    assert error["properties"]["request_id"]["type"] == "string"
    fields = error["properties"]["fields"]
    assert fields["type"] == "object"
    assert fields["additionalProperties"] == {"type": "array", "items": {"type": "string"}}

    expected_error_statuses = {"400", "401", "403", "404", "405", "429", "500"}
    for path, operations in EXPECTED_OPERATIONS.items():
        if path.startswith("/api/v1/health/"):
            continue
        for method in operations:
            responses = schema["paths"][path][method]["responses"]
            assert expected_error_statuses <= set(responses), (path, method)
            for status_code in expected_error_statuses:
                content = responses[status_code].get("content", {})
                response_schema = content["application/json"]["schema"]
                assert response_schema == {"$ref": "#/components/schemas/Error"}, (
                    path,
                    method,
                    status_code,
                )


def test_path_parameters_are_uuid_and_collections_paginate(
    schema: dict[str, Any],
) -> None:
    for path, method in [
        ("/api/v1/editions/{id}/chapters", "get"),
        ("/api/v1/chapters/{id}", "get"),
    ]:
        parameters = schema["paths"][path][method].get("parameters", [])
        path_params = [param for param in parameters if param["in"] == "path"]
        assert path_params == [
            {
                "name": "id",
                "in": "path",
                "required": True,
                "schema": {"type": "string", "format": "uuid"},
            }
        ]

    for path in ["/api/v1/courses", "/api/v1/editions/{id}/chapters"]:
        parameters = schema["paths"][path]["get"].get("parameters", [])
        query_params = {param["name"]: param for param in parameters if param["in"] == "query"}
        assert set(query_params) == {"page", "page_size"}
        assert query_params["page"]["schema"] == {"type": "integer"}
        assert query_params["page_size"]["schema"] == {"type": "integer"}

    for path in ["/api/v1/auth/csrf", "/api/v1/me"]:
        assert "parameters" not in schema["paths"][path]["get"]


def test_success_responses_reference_domain_schemas(schema: dict[str, Any]) -> None:
    expectations = [
        ("/api/v1/auth/csrf", "get", "200", "CsrfResponse"),
        ("/api/v1/auth/login", "post", "200", "Me"),
        ("/api/v1/me", "get", "200", "Me"),
        ("/api/v1/courses", "get", "200", "PaginatedCourses"),
        ("/api/v1/enrollments", "post", "201", "Enrollment"),
        ("/api/v1/enrollments", "post", "200", "Enrollment"),
        ("/api/v1/editions/{id}/chapters", "get", "200", "PaginatedChapters"),
        ("/api/v1/chapters/{id}", "get", "200", "ChapterDetail"),
    ]
    for path, method, status_code, component in expectations:
        content = schema["paths"][path][method]["responses"][status_code]["content"]
        assert content["application/json"]["schema"] == {
            "$ref": f"#/components/schemas/{component}"
        }

    courses_page = schema["components"]["schemas"]["PaginatedCourses"]
    assert set(courses_page["properties"]) == {"count", "next", "previous", "results"}
    assert courses_page["properties"]["results"]["items"] == {"$ref": "#/components/schemas/Course"}
    chapters_page = schema["components"]["schemas"]["PaginatedChapters"]
    assert chapters_page["properties"]["results"]["items"] == {
        "$ref": "#/components/schemas/ChapterSummary"
    }
    detail = schema["components"]["schemas"]["ChapterDetail"]
    assert {"edition_id", "book", "origin", "locked", "accessible", "objectives"} <= set(
        detail["properties"]
    )
    objective = schema["components"]["schemas"]["Objective"]
    assert set(objective["properties"]) == {"id", "code", "title", "description"}

    logout = schema["paths"]["/api/v1/auth/logout"]["post"]["responses"]
    assert "204" in logout
    assert "content" not in logout["204"]
