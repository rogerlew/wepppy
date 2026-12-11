from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

TestClient = pytest.importorskip("fastapi.testclient").TestClient

import wepppy.microservices.rq_engine as rq_engine
from tools.rq_engine_contract_rules import required_response_codes

pytestmark = pytest.mark.microservice


INVENTORY_FILE = Path(
    "docs/schemas/rq-engine-endpoint-inventory.md"
)

# Includes the three contract-required project config update operations added by WP08.
# WP12D's exact capability-refresh preview/apply/availability models add the
# first exhaustive schemas for nested provenance, acknowledgment, and terminal
# reconciliation. WP12D also documents registry-unavailability parity across
# all run-discovery reads. These structures are asserted below, so this budget
# is not a substitute for schema completeness.
# Five bounded Staley M1 state/upload/retry/run/download operations add explicit errors.
# Two crop-loop PMET operations expose read/write scopes, conflicts and validation errors.
MAX_OPENAPI_CANONICAL_BYTES = 167_500
MAX_FROZEN_SUMMARY_CHARS = 72
MAX_FROZEN_DESCRIPTION_CHARS = 280
MAX_FROZEN_METADATA_TOTAL_CHARS = 21_900
_CORRELATION_HEADER = "X-Correlation-ID"
_CORRELATION_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")


def _strip_markdown_code(text: str) -> str:
    stripped = text.strip()
    if stripped.startswith("`") and stripped.endswith("`"):
        return stripped[1:-1]
    return stripped


def _load_frozen_agent_routes(repo_root: Path) -> list[tuple[str, str]]:
    lines = (repo_root / INVENTORY_FILE).read_text(encoding="utf-8").splitlines()

    in_table = False
    routes: list[tuple[str, str]] = []
    for line in lines:
        if line.strip().startswith("| Method | Path | Module | Function | Classification | Owner |"):
            in_table = True
            continue
        if not in_table:
            continue

        stripped = line.strip()
        if not stripped.startswith("|"):
            if routes:
                break
            continue
        if stripped.startswith("|---"):
            continue

        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if len(cells) < 6:
            continue

        method, path, _module, _function, classification, owner = cells[:6]
        method = _strip_markdown_code(method).upper()
        path = _strip_markdown_code(path)
        classification = _strip_markdown_code(classification)
        owner = _strip_markdown_code(owner)
        if classification == "agent-facing" and owner == "rq-engine":
            routes.append((method, path))

    return routes


@pytest.fixture(scope="module")
def _openapi_doc() -> dict:
    with TestClient(rq_engine.app) as client:
        response = client.get("/openapi.json")
    assert response.status_code == 200
    return response.json()


@pytest.fixture(scope="module")
def _frozen_agent_routes() -> list[tuple[str, str]]:
    repo_root = Path(__file__).resolve().parents[2]
    return _load_frozen_agent_routes(repo_root)


def _response_codes(operation: dict) -> set[int]:
    codes: set[int] = set()
    for key in operation.get("responses", {}):
        try:
            codes.add(int(key))
        except (TypeError, ValueError):
            continue
    return codes


def _canonical_size_bytes(payload: dict) -> int:
    serialized = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    return len(serialized)


def test_project_config_update_schemas_are_exhaustive_and_typed(
    _openapi_doc: dict,
) -> None:
    schemas = _openapi_doc["components"]["schemas"]
    exact_required = {
        "_UpdatePreviewModel": {
            "available", "preview_id", "config_filename", "current_digest",
            "resulting_digest", "digest_warning", "update_kind",
            "capability_refresh", "additions",
        },
        "_CapabilityRefreshModel": {
            "locale_profile", "locales", "preserved_project_selections",
            "acknowledgment", "prior", "resulting", "changes",
        },
        "_CapabilityChangeModel": {
            "section", "option", "kind", "before", "after", "added_ids",
            "removed_ids", "added_support",
        },
        "_UpdateAvailabilityModel": {
            "available", "preview_id", "digest_warning", "current_digest",
            "update_kind", "acknowledgment_required", "last_update",
        },
        "_UpdateAcceptedModel": {"job_id"},
        "_UpdateRecoveredModel": {
            "applied", "recovered", "sequence", "prior_digest",
            "resulting_digest",
        },
    }
    for name, required in exact_required.items():
        assert schemas[name]["additionalProperties"] is False
        assert set(schemas[name]["required"]) == required

    change = schemas["_CapabilityChangeModel"]
    assert change["properties"]["before"] == {
        "$ref": "#/components/schemas/CanonicalJsonValue"
    }
    assert change["properties"]["after"] == {
        "$ref": "#/components/schemas/CanonicalJsonValue"
    }
    json_value = schemas["CanonicalJsonValue"]["anyOf"]
    assert {variant.get("type") for variant in json_value} == {
        "string", "integer", "number", "boolean", "array", "object", "null"
    }
    recursive_ref = "#/components/schemas/CanonicalJsonValue"
    assert next(item for item in json_value if item.get("type") == "array")[
        "items"
    ] == {"$ref": recursive_ref}
    assert next(item for item in json_value if item.get("type") == "object")[
        "additionalProperties"
    ] == {"$ref": recursive_ref}

    paths = _openapi_doc["paths"]
    prefix = "/api/runs/{runid}/{config}/project-config"
    availability_schema = paths[f"{prefix}/update-availability"]["get"][
        "responses"
    ]["200"]["content"]["application/json"]["schema"]
    assert availability_schema == {
        "$ref": "#/components/schemas/_UpdateAvailabilityModel"
    }
    preview_schema = paths[f"{prefix}/update-preview"]["get"]["responses"][
        "200"
    ]["content"]["application/json"]["schema"]
    assert preview_schema == {"$ref": "#/components/schemas/_UpdatePreviewModel"}

    apply_operation = paths[f"{prefix}/update-apply"]["post"]
    variants = apply_operation["requestBody"]["content"]["application/json"][
        "schema"
    ]["oneOf"]
    assert [set(item["required"]) for item in variants] == [
        {"preview_id", "trigger"},
        {"preview_id", "capability_acknowledgment"},
        {"preview_id", "trigger", "capability_acknowledgment"},
    ]
    assert all(item["additionalProperties"] is False for item in variants)
    for item in variants:
        for nested in ("trigger", "capability_acknowledgment"):
            if nested in item["properties"]:
                assert item["properties"][nested]["additionalProperties"] is False
    accepted_schema = apply_operation["responses"]["202"]["content"][
        "application/json"
    ]["schema"]
    assert accepted_schema == {
        "$ref": "#/components/schemas/_UpdateAcceptedModel"
    }
    recovered_schema = apply_operation["responses"]["200"]["content"][
        "application/json"
    ]["schema"]
    assert recovered_schema == {
        "$ref": "#/components/schemas/_UpdateRecoveredModel"
    }
    assert 503 in _response_codes(
        paths[f"{prefix}/update-availability"]["get"]
    )
    assert 503 in _response_codes(paths[f"{prefix}/update-preview"]["get"])
    assert 503 in _response_codes(apply_operation)


def test_run_discovery_routes_document_registry_unavailability(
    _openapi_doc: dict,
) -> None:
    prefix = "/api/runs/{runid}/{config}"
    paths = [
        f"{prefix}/geospatial-metadata",
        f"{prefix}/controllers",
        f"{prefix}/controllers/{{controller}}/schema",
        f"{prefix}/controllers/{{controller}}/hints",
        f"{prefix}/controllers/{{controller}}/templates",
        f"{prefix}/endpoints",
        f"{prefix}/endpoints/{{operation_id}}/schema",
        f"{prefix}/endpoints/{{operation_id}}/defaults",
        f"{prefix}/endpoints/{{operation_id}}/errors",
        f"{prefix}/outputs",
        f"{prefix}/pipeline",
        f"{prefix}/readiness",
    ]

    for path in paths:
        assert 503 in _response_codes(_openapi_doc["paths"][path]["get"]), path


def test_frozen_agent_route_count_is_expected(_frozen_agent_routes: list[tuple[str, str]]) -> None:
    assert len(_frozen_agent_routes) == 122
    assert len(set(_frozen_agent_routes)) == 122


def test_frozen_agent_routes_exist_in_openapi(
    _openapi_doc: dict,
    _frozen_agent_routes: list[tuple[str, str]],
) -> None:
    paths = _openapi_doc["paths"]
    missing: list[str] = []
    for method, path in _frozen_agent_routes:
        method_key = method.lower()
        operation = paths.get(path, {}).get(method_key)
        if operation is None:
            missing.append(f"{method} {path}")
    assert missing == []


def test_frozen_agent_route_metadata_fields_are_non_empty(
    _openapi_doc: dict,
    _frozen_agent_routes: list[tuple[str, str]],
) -> None:
    paths = _openapi_doc["paths"]
    for method, path in _frozen_agent_routes:
        operation = paths[path][method.lower()]
        summary = str(operation.get("summary", "")).strip()
        description = str(operation.get("description", "")).strip()
        tags = operation.get("tags", [])
        operation_id = str(operation.get("operationId", "")).strip()

        assert summary
        assert description
        assert isinstance(tags, list) and len(tags) > 0
        assert operation_id
        assert operation_id.startswith("rq_engine_")
        assert len(tags) <= 2

        description_lower = description.lower()
        assert any(
            token in description_lower
            for token in (
                "requires jwt",
                "supports",
                "open by default",
                "bearer",
            )
        )
        assert any(
            token in description_lower
            for token in (
                "enqueue",
                "synchronously",
                "read-only",
                "no queue",
                "redirect",
            )
        )


def test_frozen_agent_operation_ids_are_unique(
    _openapi_doc: dict,
    _frozen_agent_routes: list[tuple[str, str]],
) -> None:
    paths = _openapi_doc["paths"]
    operation_ids: list[str] = []
    for method, path in _frozen_agent_routes:
        operation = paths[path][method.lower()]
        operation_ids.append(operation["operationId"])

    assert len(operation_ids) == len(set(operation_ids))


def test_frozen_agent_required_response_codes_documented(
    _openapi_doc: dict,
    _frozen_agent_routes: list[tuple[str, str]],
) -> None:
    paths = _openapi_doc["paths"]
    for method, path in _frozen_agent_routes:
        operation = paths[path][method.lower()]
        codes = _response_codes(operation)
        expected_codes = required_response_codes(method, path)
        assert expected_codes.issubset(codes), (
            f"{method} {path} missing response codes. "
            f"required={sorted(expected_codes)} documented={sorted(codes)}"
        )

        for auth_code in (401, 403, 500):
            description = str(operation["responses"][str(auth_code)]["description"]).lower()
            assert "canonical error payload" in description


def test_openapi_document_size_budget(_openapi_doc: dict) -> None:
    size_bytes = _canonical_size_bytes(_openapi_doc)
    assert size_bytes <= MAX_OPENAPI_CANONICAL_BYTES, (
        "OpenAPI document exceeded size budget. "
        f"size_bytes={size_bytes} budget_bytes={MAX_OPENAPI_CANONICAL_BYTES}"
    )


def test_openapi_response_emits_correlation_header() -> None:
    with TestClient(rq_engine.app) as client:
        response = client.get("/openapi.json")

    assert response.status_code == 200
    correlation_id = response.headers.get(_CORRELATION_HEADER)
    assert correlation_id is not None
    assert _CORRELATION_ID_PATTERN.match(correlation_id)


def test_openapi_response_replaces_invalid_correlation_header() -> None:
    with TestClient(rq_engine.app) as client:
        response = client.get(
            "/openapi.json",
            headers={_CORRELATION_HEADER: "invalid id with spaces"},
        )

    assert response.status_code == 200
    correlation_id = response.headers.get(_CORRELATION_HEADER)
    assert correlation_id is not None
    assert correlation_id != "invalid id with spaces"
    assert _CORRELATION_ID_PATTERN.match(correlation_id)


def test_frozen_agent_metadata_size_budgets(
    _openapi_doc: dict,
    _frozen_agent_routes: list[tuple[str, str]],
) -> None:
    paths = _openapi_doc["paths"]
    total_chars = 0

    for method, path in _frozen_agent_routes:
        operation = paths[path][method.lower()]
        summary = str(operation.get("summary", "")).strip()
        description = str(operation.get("description", "")).strip()
        total_chars += len(summary) + len(description)

        assert len(summary) <= MAX_FROZEN_SUMMARY_CHARS, (
            f"{method} {path} summary too long. "
            f"len={len(summary)} budget={MAX_FROZEN_SUMMARY_CHARS}"
        )
        assert len(description) <= MAX_FROZEN_DESCRIPTION_CHARS, (
            f"{method} {path} description too long. "
            f"len={len(description)} budget={MAX_FROZEN_DESCRIPTION_CHARS}"
        )

    assert total_chars <= MAX_FROZEN_METADATA_TOTAL_CHARS, (
        "Frozen agent-route OpenAPI metadata exceeded aggregate budget. "
        f"total_chars={total_chars} budget={MAX_FROZEN_METADATA_TOTAL_CHARS}"
    )


def test_list_run_endpoints_declares_include_operation_docs_query_param(
    _openapi_doc: dict,
) -> None:
    operation = _openapi_doc["paths"]["/api/runs/{runid}/{config}/endpoints"]["get"]
    parameters = operation.get("parameters", [])

    include_param = next(
        (param for param in parameters if param.get("name") == "include_operation_docs"),
        None,
    )
    assert include_param is not None
    assert include_param.get("in") == "query"
    assert include_param.get("schema", {}).get("type") == "boolean"


def test_postfire_operations_are_documented(_openapi_doc):
    prefix='/api/runs/{runid}/{config}/postfire-debris-flow/'
    for action,method in (('state','get'),('upload-dnbr','post'),('retry-dnbr','post'),('run-m1','post'),('run','post'),('selection','post'),('files/{attempt_id}/{name}','get')):
        operation=_openapi_doc['paths'][prefix+action][method]
        assert 'postfire_' in operation['operationId']
        assert {200,401,403,409,413,422,503} <= _response_codes(operation)
