from __future__ import annotations

import hashlib
import io
import json
import os
import pickle
import zipfile
from pathlib import Path
from types import SimpleNamespace

import pytest
from itsdangerous import Signer

TestClient = pytest.importorskip("fastapi.testclient").TestClient

import wepppy.microservices.rq_engine as rq_engine
from wepppy.microservices.rq_engine import ag_fields_routes
from wepppy.microservices.rq_engine import auth as rq_auth
from wepppy.microservices.rq_engine import session_routes
from wepppy.microservices.rq_engine.auth import AuthError
from wepppy.weppcloud.utils import auth_tokens


pytestmark = pytest.mark.microservice


class DummyAgFields:
    def __init__(self, root: Path) -> None:
        self.ag_fields_dir = str(root / "ag_fields")
        self.ag_field_wepp_runs_dir = str(root / "wepp" / "ag_fields" / "runs")
        self.ag_field_wepp_output_dir = str(root / "wepp" / "ag_fields" / "output")
        self.sub_fields_wgs_geojson = str(root / "ag_fields" / "sub_fields" / "sub_fields.WGS.geojson")
        for directory in (
            self.ag_fields_dir,
            self.ag_field_wepp_runs_dir,
            self.ag_field_wepp_output_dir,
            str(Path(self.sub_fields_wgs_geojson).parent),
        ):
            Path(directory).mkdir(parents=True, exist_ok=True)
        self.geojson_is_valid = True
        self.field_boundaries_geojson = "fields.WGS.geojson"
        self.field_boundaries_source_filename = "uploaded-fields.geojson"
        self.geojson_hash = "hash"
        self.geojson_timestamp = 123
        self.field_columns = ["field_id", "Crop2001"]
        self.field_n = 1
        self.field_id_key = "field_id"
        self.rotation_accessor = "Crop{}"
        self.sub_field_n = 2
        self.sub_field_fp_n = 0
        self.wepp_bin = "wepp_dcc52a6"
        self.interchange_current = True
        self.cleared = False
        self.watershed_cleared = False
        self.watershed_cleared_schemes = []
        self.watershed_job_ids = {}
        self.saved_rows = None

    def validate_field_boundary_geojson(
        self,
        path: Path,
        *,
        source_filename: str | None = None,
        publication_commit=None,
    ):
        assert path.name == "candidate.geojson"
        payload = json.loads(path.read_text())
        assert isinstance(payload["features"][0]["properties"]["field_id"], int)
        assert source_filename in {"fields.geojson", "fields.zip", "fields.parquet", "fields.geoparquet"}
        (Path(self.ag_fields_dir) / "fields.WGS.geojson").write_bytes(path.read_bytes())
        self.field_boundaries_source_filename = source_filename
        if publication_commit is not None:
            publication_commit()
        return {"field_id_duplicates": [7]}

    def confirm_schema(self, field_id_key: str, rotation_accessor: str) -> None:
        if rotation_accessor == "Bad{}":
            raise ValueError("Column key Bad2001 not found")
        self.field_id_key = field_id_key
        self.rotation_accessor = rotation_accessor

    def get_staleness(self):
        return {"subfields": False, "wepp_runs": False}

    def has_current_wepp_ag_fields_interchange(self) -> bool:
        return self.interchange_current

    def get_readiness(self):
        return {
            "observed_climate": True,
            "observed_start_year": 2001,
            "observed_end_year": 2001,
            "watershed_abstraction": True,
            "parent_wepp": True,
            "missing_parent_wepp_ids": [],
        }

    def get_plant_file_inventory(self):
        return {
            "files": [{"filename": "corn.man", "valid": True}],
            "valid_files": ["corn.man"],
            "invalid_files": [],
        }

    def delete_plant_file(self, filename: str):
        assert filename == "corn.man"
        return {"files": [], "valid_files": [], "invalid_files": []}

    def validate_rotation_lookup(self):
        return [
            {
                "crop_name": "Corn",
                "database": "plant_file_db",
                "rotation_id": "corn.man",
                "status": "ok",
                "valid": True,
                "message": None,
                "used": True,
            }
        ]

    def write_rotation_lookup(self, rows):
        self.saved_rows = rows
        return self.validate_rotation_lookup()

    def get_weppcloud_management_options(self):
        return [{"id": "1", "description": "Corn"}]

    def clear_ag_field_wepp_artifacts(self) -> None:
        self.cleared = True

    def clear_watershed_integration(self, scheme=None) -> None:
        self.watershed_cleared = True
        self.watershed_cleared_schemes.append(scheme.value if hasattr(scheme, "value") else scheme or "concept_2")

    def set_watershed_integration_job_id(self, scheme, job_id) -> None:
        self.watershed_job_ids[scheme.value if hasattr(scheme, "value") else scheme] = job_id

    def set_watershed_integration_job_ids(self, job_ids) -> None:
        self.watershed_job_ids.update(
            {
                scheme.value if hasattr(scheme, "value") else scheme: job_id
                for scheme, job_id in job_ids.items()
            }
        )

    def get_watershed_integration_state(self):
        return {
            "status": "not_run",
            "stale": False,
            "source_signature": None,
            "summary": None,
            "error": None,
            "root_relpath": "wepp/ag_fields/watershed",
            "browse_relpath": "wepp/ag_fields/watershed/",
            "limitation": "Field water and sediment are injected at the parent outlet.",
        }

    def get_watershed_integration_states(self):
        return {
            scheme: {
                **self.get_watershed_integration_state(),
                "scheme": scheme,
                "status": "not_run",
            }
            for scheme in ("concept_1", "concept_2", "hybrid")
        }


@pytest.fixture
def route_context(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from tests.factories.feature_access import stub_feature_accounts
    stub_feature_accounts(monkeypatch)
    monkeypatch.setenv("VECTOR_UPLOAD_BINARY_ENABLED", "true")
    monkeypatch.setenv("VECTOR_UPLOAD_RUN_FILESYSTEM_ID", "ag-fields-route-test")
    monkeypatch.setenv("VECTOR_UPLOAD_RUN_FILESYSTEM_ROOT", str(tmp_path))
    controller = DummyAgFields(tmp_path)
    auth_calls: list[tuple[object, str]] = []
    monkeypatch.setattr(ag_fields_routes, "require_jwt", lambda request, required_scopes=None: {"sub": "2", "scopes": required_scopes})
    monkeypatch.setattr(
        ag_fields_routes,
        "authorize_run_access",
        lambda claims, runid, **kwargs: auth_calls.append((claims, runid)),
    )
    monkeypatch.setattr(ag_fields_routes, "get_wd", lambda runid: str(tmp_path))
    monkeypatch.setattr(ag_fields_routes.AgFields, "getInstance", lambda wd: controller)
    monkeypatch.setattr(ag_fields_routes.AgFields, "tryGetInstance", lambda wd: controller)
    monkeypatch.setattr(ag_fields_routes.RedisPrep, "tryGetInstance", lambda wd: None)

    class Reservation:
        reservation_id = "ag-fields-test-reservation"

        def commit(self, _exact_bytes: int) -> None:
            return None

        def release_prewrite(self) -> None:
            return None

    class Ledger:
        def reserve(self, **_kwargs):
            return Reservation()

    class Lease:
        def __init__(self) -> None:
            self.owned = True

        def assert_owned(self) -> None:
            assert self.owned

        def release(self) -> None:
            self.owned = False

    real_prepare = ag_fields_routes.prepare_vector_upload
    monkeypatch.setattr(
        ag_fields_routes,
        "prepare_vector_upload",
        lambda **kwargs: real_prepare(
            **kwargs,
            ledger=Ledger(),
            scope_lease_factory=lambda _key: Lease(),
        ),
    )
    return controller, auth_calls


def _field_boundaries_bytes() -> bytes:
    return json.dumps(
        {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "properties": {"field_id": 7, "Crop2001": "Corn"},
                    "geometry": {
                        "type": "Polygon",
                        "coordinates": [[[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 0.0]]],
                    },
                }
            ],
        },
        separators=(",", ":"),
    ).encode()


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("post", "/api/runs/demo/cfg/agfields/boundaries"),
        ("post", "/api/runs/demo/cfg/agfields/schema"),
        ("post", "/api/runs/demo/cfg/agfields/build-subfields"),
        ("post", "/api/runs/demo/cfg/agfields/plant-database"),
        ("get", "/api/runs/demo/cfg/agfields/plant-files"),
        ("delete", "/api/runs/demo/cfg/agfields/plant-files/corn.man"),
        ("get", "/api/runs/demo/cfg/agfields/crop-pmet"),
        ("post", "/api/runs/demo/cfg/agfields/crop-pmet"),
        ("get", "/api/runs/demo/cfg/agfields/rotation-mapping"),
        ("post", "/api/runs/demo/cfg/agfields/rotation-mapping"),
        ("get", "/api/runs/demo/cfg/agfields/management-options"),
        ("post", "/api/runs/demo/cfg/agfields/run-wepp"),
        ("post", "/api/runs/demo/cfg/agfields/run-watershed"),
        ("post", "/api/runs/demo/cfg/agfields/clear"),
        ("post", "/api/runs/demo/cfg/agfields/clear-watershed"),
        ("get", "/api/runs/demo/cfg/agfields/sub-fields.geojson"),
        ("get", "/api/runs/demo/cfg/agfields/state"),
    ],
)
def test_every_agfields_route_authorizes_run_access(
    monkeypatch: pytest.MonkeyPatch,
    method: str,
    path: str,
) -> None:
    calls: list[str] = []
    monkeypatch.setattr(ag_fields_routes, "require_jwt", lambda request, required_scopes=None: {})

    def _deny(_claims, runid: str, **kwargs) -> None:
        calls.append(runid)
        raise AuthError("denied", status_code=403, code="forbidden")

    monkeypatch.setattr(ag_fields_routes, "authorize_run_access", _deny)

    with TestClient(rq_engine.app) as client:
        response = client.request(method, path)

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "forbidden"
    assert calls == ["demo"]


def test_boundary_upload_returns_controller_summary(route_context) -> None:
    controller, auth_calls = route_context

    with TestClient(rq_engine.app) as client:
        response = client.post(
            "/api/runs/demo/cfg/agfields/boundaries",
            files={"field_boundaries": ("fields.geojson", _field_boundaries_bytes())},
        )

    assert response.status_code == 200
    assert response.json()["result"] == {
        "field_n": 1,
        "field_columns": ["field_id", "Crop2001"],
        "geojson_timestamp": 123,
        "field_id_duplicates": [7],
    }
    assert controller.field_boundaries_source_filename == "fields.geojson"
    assert auth_calls[-1][1] == "demo"


def test_signed_browser_session_provenance_and_hostile_quarantine_are_minimal(
    route_context,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    from wepppy.microservices.rq_engine import feature_access as feature_access_adapter

    controller, _auth_calls = route_context
    secret = "signed-session-provenance-secret"
    sessions = {
        "owner-session": pickle.dumps({"_user_id": "77", "email": "owner@example.test"}),
        "other-session": pickle.dumps({"_user_id": "88", "email": "other@example.test"}),
    }

    class SessionRedis:
        def get(self, key: str):
            return sessions.get(key.removeprefix("session:"))

        def exists(self, key: str) -> int:
            return int(key.startswith("session:") and key.removeprefix("session:") in sessions)

        def close(self) -> None:
            return None

    monkeypatch.setattr(session_routes.redis, "Redis", lambda **_kwargs: SessionRedis())
    monkeypatch.setattr(session_routes, "_secret_key", lambda: secret)
    monkeypatch.setattr(session_routes, "_resolve_roles_for_user_id", lambda _user_id: ["User"])
    monkeypatch.setattr(
        session_routes,
        "_session_user_authorized_for_run",
        lambda runid, user_id, _roles: runid == "demo" and user_id == 77,
    )
    monkeypatch.setattr(session_routes, "_run_is_public", lambda _runid: False)
    monkeypatch.setattr(session_routes, "_store_session_marker", lambda *_args: None)
    monkeypatch.setattr(rq_auth, "_check_revocation", lambda _jti: None)
    monkeypatch.setattr(rq_auth, "_check_session_revocation", lambda _sid: None)
    monkeypatch.setattr(rq_auth, "_check_session_marker", lambda _sid, _runid: None)
    monkeypatch.setattr(rq_auth, "_reject_fork_preparing_run", lambda _runid: None)
    monkeypatch.setattr(ag_fields_routes, "require_jwt", rq_auth.require_jwt)
    monkeypatch.setattr(ag_fields_routes, "authorize_run_access", rq_auth.authorize_run_access)
    monkeypatch.setattr(ag_fields_routes, "require_feature_access", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(ag_fields_routes, "_invalidate_ag_fields_preflight", lambda _wd: None)
    monkeypatch.setattr(feature_access_adapter, "require_workflow_access", lambda *_args, **_kwargs: None)
    monkeypatch.setenv("WEPP_AUTH_JWT_SECRET", "signed-session-jwt-secret")
    auth_tokens.get_jwt_config.cache_clear()
    signer = Signer(secret, salt="flask-session", key_derivation="hmac")

    with TestClient(rq_engine.app) as client:
        owner_cookie = signer.sign(b"owner-session").decode()
        token_response = client.post(
            "/api/runs/demo/cfg/session-token",
            cookies={"session": owner_cookie},
            headers={"Origin": "http://testserver"},
        )
        assert token_response.status_code == 200
        token = token_response.json()["token"]
        accepted = client.post(
            "/api/runs/demo/cfg/agfields/boundaries",
            headers={"Authorization": f"Bearer {token}"},
            files={"field_boundaries": ("fields.geojson", _field_boundaries_bytes())},
        )
        assert accepted.status_code == 200

        hostile = json.loads(_field_boundaries_bytes())
        hostile["features"][0]["geometry"] = {"type": "Point", "coordinates": [0.0, 0.0]}
        with caplog.at_level("WARNING", logger="wepppy.microservices.vector_upload_normalization"):
            rejected = client.post(
                "/api/runs/demo/cfg/agfields/boundaries",
                headers={"Authorization": f"Bearer {token}"},
                files={"field_boundaries": ("hostile.geojson", json.dumps(hostile).encode())},
            )
        assert rejected.status_code == 400

        other_cookie = signer.sign(b"other-session").decode()
        denied = client.post(
            "/api/runs/demo/cfg/session-token",
            cookies={"session": other_cookie},
            headers={"Origin": "http://testserver"},
        )
        assert denied.status_code == 401

    receipts = [
        json.loads(path.read_text())
        for path in (Path(controller.ag_fields_dir) / "vector_upload_attempts").glob("*/normalization.json")
    ]
    assert {receipt["status"] for receipt in receipts} == {"accepted", "rejected"}
    assert all(receipt["actor"] == {"kind": "human", "user_id": 77} for receipt in receipts)
    event = next(record.getMessage() for record in caplog.records if "vector_upload_security_event_v1" in record.getMessage())
    assert '"actor":{"kind":"human","user_id":77}' in event
    for forbidden in ("session", "email", "roles", "claims", "127.0.0.1"):
        assert forbidden not in event


def test_boundary_geoparquet_retains_source_and_publishes_canonical_candidate(
    route_context,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    controller, _auth_calls = route_context
    source = b"PAR1ag-fields-controlPAR1"
    geojson = json.loads(_field_boundaries_bytes())
    canonical = json.dumps(geojson, separators=(",", ":")).encode()

    class Response:
        status_code = 200
        headers = {}

        def iter_content(self, **_kwargs):
            yield json.dumps({
                "request_id": "ag-fields-converter-request",
                "geojson": geojson,
                "metadata": {
                    "source_size": len(source),
                    "source_sha256": hashlib.sha256(source).hexdigest(),
                    "canonical_size": len(canonical),
                    "canonical_sha256": hashlib.sha256(canonical).hexdigest(),
                    "parser_provenance": {
                        "binary_name": "geoparquet_parser_cli",
                        "binary_version": "geoparquet_parser_cli 0.0.0",
                        "binary_sha256": "1" * 64,
                        "cargo_lock_sha256": "2" * 64,
                        "source_revision": "3" * 40,
                    },
                },
            }).encode()

        def close(self):
            pass

    monkeypatch.setattr(
        "wepppy.microservices.vector_upload_normalization.requests.post",
        lambda *_args, **_kwargs: Response(),
    )
    monkeypatch.setenv("VECTOR_UPLOAD_SHAPE_CONVERTER_URL", "http://shape-converter.test/convert")
    with TestClient(rq_engine.app) as client:
        response = client.post(
            "/api/runs/demo/cfg/agfields/boundaries",
            files={"field_boundaries": ("fields.parquet", source)},
        )

    assert response.status_code == 200
    canonical_path = Path(controller.ag_fields_dir) / "fields.WGS.geojson"
    accepted = json.loads(canonical_path.read_text())
    assert accepted["crs"]["properties"]["name"] == "EPSG:4326"
    attempt = next((Path(controller.ag_fields_dir) / "vector_upload_attempts").iterdir())
    receipt = json.loads((attempt / "normalization.json").read_text())
    assert receipt["status"] == "accepted"
    assert receipt["source_sha256"] == hashlib.sha256(source).hexdigest()
    assert next((attempt / "original").iterdir()).read_bytes() == source
    assert controller.field_boundaries_source_filename == "fields.parquet"


def test_exact_converter_formats_cross_agfields_http_boundary(
    route_context,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    controller, _auth_calls = route_context
    converter_url = os.getenv("VECTOR_UPLOAD_INTEGRATION_URL")
    fixture_root_value = os.getenv("VECTOR_UPLOAD_INTEGRATION_FIXTURES")
    if not converter_url or not fixture_root_value:
        pytest.skip("exact converter integration environment is not configured")
    monkeypatch.setenv("VECTOR_UPLOAD_SHAPE_CONVERTER_URL", converter_url)
    fixture_root = Path(fixture_root_value)
    semantics: list[dict[str, object]] = []
    with TestClient(rq_engine.app) as client:
        for suffix, fixture_suffix in (("geojson", "geojson"), ("zip", "zip"), ("parquet", "parquet"), ("geoparquet", "parquet")):
            response = client.post(
                "/api/runs/demo/cfg/agfields/boundaries",
                files={"field_boundaries": (f"fields.{suffix}", (fixture_root / f"polygon.{fixture_suffix}").read_bytes())},
            )
            assert response.status_code == 200
            payload = json.loads((Path(controller.ag_fields_dir) / "fields.WGS.geojson").read_text())
            semantics.append({"geometry": payload["features"][0]["geometry"], "properties": payload["features"][0]["properties"]})
    from shapely.geometry import shape
    baseline = shape(semantics[0]["geometry"])
    assert all(item["properties"] == semantics[0]["properties"] for item in semantics[1:])
    assert all(baseline.equals(shape(item["geometry"])) for item in semantics[1:])


def test_boundary_geometry_rejection_preserves_accepted_fields(route_context) -> None:
    controller, _auth_calls = route_context
    with TestClient(rq_engine.app) as client:
        accepted_response = client.post(
            "/api/runs/demo/cfg/agfields/boundaries",
            files={"field_boundaries": ("fields.geojson", _field_boundaries_bytes())},
        )
        canonical_path = Path(controller.ag_fields_dir) / "fields.WGS.geojson"
        accepted_bytes = canonical_path.read_bytes()
        accepted_source_filename = controller.field_boundaries_source_filename
        rejected_payload = json.dumps(
            {
                "type": "FeatureCollection",
                "features": [
                    {
                        "type": "Feature",
                        "properties": {"field_id": 9},
                        "geometry": {"type": "Point", "coordinates": [0.0, 0.0]},
                    }
                ],
            }
        ).encode()
        rejected_response = client.post(
            "/api/runs/demo/cfg/agfields/boundaries",
            files={"field_boundaries": ("rejected.json", rejected_payload)},
        )

    assert accepted_response.status_code == 200
    assert rejected_response.status_code == 400
    assert rejected_response.json()["error"]["code"] == "invalid_vector"
    assert canonical_path.read_bytes() == accepted_bytes
    assert controller.field_boundaries_source_filename == accepted_source_filename
    receipts = [
        json.loads(path.read_text())
        for path in (Path(controller.ag_fields_dir) / "vector_upload_attempts").glob("*/normalization.json")
    ]
    assert sorted(receipt["status"] for receipt in receipts) == ["accepted", "rejected"]


def test_successful_sync_mutations_invalidate_ag_fields_preflight(
    route_context,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    removed: list[object] = []
    prep = SimpleNamespace(
        remove_timestamp=lambda task: removed.append(task),
        get_rq_job_id=lambda key: None,
    )
    monkeypatch.setattr(ag_fields_routes.RedisPrep, "getInstance", lambda wd: prep)
    monkeypatch.setattr(ag_fields_routes, "_active_job_conflict_response", lambda wd: None)

    with TestClient(rq_engine.app) as client:
        responses = [
            client.post(
                "/api/runs/demo/cfg/agfields/boundaries",
                files={"field_boundaries": ("fields.geojson", _field_boundaries_bytes())},
            ),
            client.post(
                "/api/runs/demo/cfg/agfields/schema",
                json={"field_id_key": "field_id", "rotation_accessor": "Crop{}"},
            ),
            client.post(
                "/api/runs/demo/cfg/agfields/rotation-mapping",
                json={"rows": [{"crop_name": "Corn"}]},
            ),
            client.delete("/api/runs/demo/cfg/agfields/plant-files/corn.man"),
            client.post("/api/runs/demo/cfg/agfields/clear"),
        ]

    assert all(response.status_code == 200 for response in responses)
    assert removed == [ag_fields_routes.TaskEnum.run_ag_fields] * len(responses)


def test_boundary_upload_rejects_extension_and_oversize(
    route_context,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    with TestClient(rq_engine.app) as client:
        bad_extension = client.post(
            "/api/runs/demo/cfg/agfields/boundaries",
            files={"field_boundaries": ("fields.txt", b"{}")},
        )
        monkeypatch.setattr(ag_fields_routes, "AGFIELDS_BOUNDARY_MAX_BYTES", 4)
        oversize = client.post(
            "/api/runs/demo/cfg/agfields/boundaries",
            files={"field_boundaries": ("fields.geojson", b"12345")},
        )

    assert bad_extension.status_code == 400
    assert "GeoJSON, Shapefile ZIP, or GeoParquet" in bad_extension.json()["error"]["message"]
    assert oversize.status_code == 413
    assert oversize.json()["error"]["code"] == "vector_limit_exceeded"


def test_schema_failure_leaves_field_id_unchanged(route_context) -> None:
    controller, _auth_calls = route_context
    controller.field_id_key = "field_id"

    with TestClient(rq_engine.app) as client:
        response = client.post(
            "/api/runs/demo/cfg/agfields/schema",
            json={"field_id_key": "Crop2001", "rotation_accessor": "Bad{}"},
        )

    assert response.status_code == 400
    assert controller.field_id_key == "field_id"


def test_build_subfields_enqueues_contractual_job_key(
    route_context,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = []

    def _enqueue(wd, job_key, func, args):
        calls.append((wd, job_key, func, args))
        return ag_fields_routes.JSONResponse({"job_id": "build-1"}, status_code=202)

    monkeypatch.setattr(ag_fields_routes, "_enqueue_job", _enqueue)
    with TestClient(rq_engine.app) as client:
        response = client.post(
            "/api/runs/demo/cfg/agfields/build-subfields",
            json={"sub_field_min_area_threshold_m2": 20},
        )

    assert response.status_code == 202, response.text
    assert response.json() == {"job_id": "build-1"}
    assert calls[0][1] == "agfields_build_subfields"
    assert calls[0][3] == ("demo", 20.0)


def test_build_subfields_returns_conflict_when_an_agfields_job_is_active(
    route_context,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        ag_fields_routes,
        "_enqueue_job",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            ag_fields_routes.AgFieldsJobConflict("AgFields job already active")
        ),
    )

    with TestClient(rq_engine.app) as client:
        response = client.post("/api/runs/demo/cfg/agfields/build-subfields", json={})

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "agfields_job_active"


def test_enqueue_job_serializes_submission_and_persists_job_hint(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    events = []

    class DummyPrep:
        def get_rq_job_id(self, _key: str):
            return None

        def remove_timestamp(self, task) -> None:
            events.append(("preflight-remove", task))

        def set_rq_job_id(self, key: str, job_id: str) -> None:
            events.append(("hint", key, job_id))

    class DummyLockRedis:
        owner = None

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def set(self, key, owner, *, nx, ex):
            events.append(("lock", key, nx, ex))
            self.owner = owner
            return True

        def get(self, _key):
            return self.owner

        def delete(self, key):
            events.append(("unlock", key))

        def lock(self, key, **_kwargs):
            outer = self

            class Lock:
                def acquire(self, **_kwargs):
                    events.append(("lock", key, True, 120))
                    return True

                def extend(self, *args, **kwargs):
                    return True

                def release(self):
                    events.append(("unlock", key))

            return Lock()

    class DummyRqRedis:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def lock(self, key, **kwargs):
            return lock_redis.lock(key, **kwargs)

    class DummyQueue:
        def __init__(self, connection):
            assert isinstance(connection, DummyRqRedis)

        def enqueue_call(self, func, args, timeout, job_id):
            events.append(("enqueue", func, args, timeout, job_id))
            return SimpleNamespace(id=job_id)

    lock_redis = DummyLockRedis()
    rq_redis = DummyRqRedis()
    monkeypatch.setattr(ag_fields_routes.RedisPrep, "getInstance", lambda wd: DummyPrep())
    monkeypatch.setattr(
        ag_fields_routes,
        "redis_connection_kwargs",
        lambda db, **kwargs: {"db": db},
    )
    monkeypatch.setattr(
        ag_fields_routes.redis,
        "Redis",
        lambda **kwargs: lock_redis if kwargs["db"] == ag_fields_routes.RedisDB.LOCK else rq_redis,
    )
    monkeypatch.setattr(ag_fields_routes, "Queue", DummyQueue)

    response = ag_fields_routes._enqueue_job(
        "/runs/demo",
        "agfields_build_subfields",
        ag_fields_routes.build_ag_fields_subfields_rq,
        ("demo", 0.0),
    )

    assert response.status_code == 202
    hint_event = next(event for event in events if event[0] == "hint")
    enqueue_event = next(event for event in events if event[0] == "enqueue")
    assert hint_event[:2] == ("hint", "agfields_build_subfields")
    assert hint_event[2] == enqueue_event[4]
    assert ("preflight-remove", ag_fields_routes.TaskEnum.run_ag_fields) in events
    assert events.index(("preflight-remove", ag_fields_routes.TaskEnum.run_ag_fields)) < next(
        index for index, event in enumerate(events) if event[0] == "enqueue"
    )
    assert ("unlock", "rq:submission:demo:agfields") in events
    assert next(event for event in events if event[0] == "lock")[3] == 120


def test_enqueue_watershed_jobs_queues_one_run_all_parent_with_planned_children(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    events = []

    class DummyPrep:
        def get_rq_job_id(self, _key: str):
            return None

        def set_rq_job_id(self, key: str, job_id: str) -> None:
            events.append(("hint", key, job_id))

    class DummyController:
        def get_watershed_integration_states(self):
            return {
                scheme: {"status": "not_run"}
                for scheme in ("concept_1", "concept_2", "hybrid")
            }

    class DummyRedis:
        owner = None

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def set(self, key, owner, *, nx, ex):
            self.owner = owner
            return True

        def get(self, _key):
            return self.owner

        def delete(self, key):
            events.append(("unlock", key))

        def lock(self, key, **_kwargs):
            class Lock:
                def acquire(self, **_kwargs): return True
                def extend(self, *args, **kwargs): return True
                def release(self): events.append(("unlock", key))
            return Lock()

    class DummyQueue:
        def __init__(self, connection):
            pass

        def enqueue_call(self, func, args, timeout, **kwargs):
            events.append(("enqueue", func, args, timeout, kwargs))
            return SimpleNamespace(id=kwargs["job_id"])

    redis_instance = DummyRedis()
    monkeypatch.setattr(ag_fields_routes.RedisPrep, "getInstance", lambda wd: DummyPrep())
    monkeypatch.setattr(ag_fields_routes.AgFields, "getInstance", lambda wd: DummyController())
    monkeypatch.setattr(ag_fields_routes.redis, "Redis", lambda **kwargs: redis_instance)
    monkeypatch.setattr(ag_fields_routes, "Queue", DummyQueue)
    monkeypatch.setattr(ag_fields_routes, "current_auth_actor", lambda: None)

    response = ag_fields_routes._enqueue_watershed_jobs(
        "/runs/demo",
        "demo",
        (
            ag_fields_routes.AgFieldsRoutingScheme.CONCEPT_1,
            ag_fields_routes.AgFieldsRoutingScheme.CONCEPT_2,
            ag_fields_routes.AgFieldsRoutingScheme.HYBRID,
        ),
        4,
    )

    assert response.status_code == 202
    payload = json.loads(response.body)
    assert payload["job_id"] not in set(payload["job_ids"].values())
    assert set(payload["job_ids"]) == {"concept_1", "concept_2", "hybrid"}
    assert len(set(payload["job_ids"].values())) == 3
    enqueue_events = [event for event in events if event[0] == "enqueue"]
    assert len(enqueue_events) == 1
    assert enqueue_events[0][1] is ag_fields_routes.run_ag_fields_watershed_suite_rq
    assert enqueue_events[0][2][:2] == ("demo", 4)
    assert enqueue_events[0][2][2] == payload["job_ids"]
    assert enqueue_events[0][2][3] == payload["finalizer_job_id"]
    assert enqueue_events[0][4]["job_id"] == payload["job_id"]
    assert enqueue_events[0][4]["meta"] == {
        "runid": "demo",
        "child_dispatch_lock_key": f"agfields:suite_dispatch:{payload['job_id']}",
        "jobs:0,scheme:concept_1": payload["job_ids"]["concept_1"],
        "jobs:1,scheme:concept_2": payload["job_ids"]["concept_2"],
        "jobs:2,scheme:hybrid": payload["job_ids"]["hybrid"],
        "jobs:3,func:finalize_ag_fields_watershed_suite_rq": payload["finalizer_job_id"],
    }
    assert (
        "hint",
        "agfields_run_watershed_suite",
        payload["job_id"],
    ) in events
    assert not any(event[0] == "state" for event in events)


def test_enqueue_watershed_jobs_keeps_single_concept_2_as_direct_job(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    events = []

    class DummyPrep:
        def get_rq_job_id(self, _key: str):
            return None

        def set_rq_job_id(self, key: str, job_id: str) -> None:
            events.append(("hint", key, job_id))

    class DummyController:
        def set_watershed_integration_job_ids(self, job_ids) -> None:
            events.append(("state", dict(job_ids)))

        def get_watershed_integration_states(self):
            return {
                scheme: {"status": "not_run"}
                for scheme in ("concept_1", "concept_2", "hybrid")
            }

    class DummyRedis:
        owner = None

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def set(self, key, owner, *, nx, ex):
            self.owner = owner
            return True

        def get(self, _key):
            return self.owner

        def delete(self, key):
            events.append(("unlock", key))

        def lock(self, key, **_kwargs):
            class Lock:
                def acquire(self, **_kwargs): return True
                def extend(self, *args, **kwargs): return True
                def release(self): events.append(("unlock", key))
            return Lock()

    class DummyQueue:
        def __init__(self, connection):
            pass

        def enqueue_call(self, func, args, timeout, job_id):
            events.append(("enqueue", func, args, timeout, job_id))
            return SimpleNamespace(id=job_id)

    redis_instance = DummyRedis()
    monkeypatch.setattr(ag_fields_routes.RedisPrep, "getInstance", lambda wd: DummyPrep())
    monkeypatch.setattr(ag_fields_routes.AgFields, "getInstance", lambda wd: DummyController())
    monkeypatch.setattr(ag_fields_routes.redis, "Redis", lambda **kwargs: redis_instance)
    monkeypatch.setattr(ag_fields_routes, "Queue", DummyQueue)

    response = ag_fields_routes._enqueue_watershed_jobs(
        "/runs/demo",
        "demo",
        (ag_fields_routes.AgFieldsRoutingScheme.CONCEPT_2,),
        None,
    )

    payload = json.loads(response.body)
    assert payload["job_id"] == payload["job_ids"]["concept_2"]
    assert "finalizer_job_id" not in payload
    assert len([event for event in events if event[0] == "enqueue"]) == 1
    assert (
        "hint",
        "agfields_run_watershed",
        payload["job_id"],
    ) in events
    assert not any(
        event[:2] == ("hint", "agfields_run_watershed_suite")
        for event in events
    )


@pytest.mark.parametrize(
    ("rq_status", "expected_status"),
    [("stopped", "failed"), ("started", "running:parent_execution")],
)
def test_reconcile_interrupted_watershed_job_uses_matching_terminal_rq_state(
    monkeypatch: pytest.MonkeyPatch,
    rq_status: str,
    expected_status: str,
) -> None:
    from rq.job import JobStatus

    states = {
        scheme: {
            "status": "not_run",
            "phase": None,
            "summary": None,
            "error": None,
            "job_id": None,
        }
        for scheme in ("concept_1", "concept_2", "hybrid")
    }
    states["concept_1"].update(
        {
            "status": "running:parent_execution",
            "phase": "parent_execution",
            "job_id": "job-c1",
        }
    )
    reconciled: list[tuple[str, str, str]] = []

    class DummyController:
        wd = "/runs/demo"

        def get_watershed_integration_states(self):
            return {scheme: dict(state) for scheme, state in states.items()}

        def mark_watershed_integration_interrupted(self, scheme, job_id, status):
            reconciled.append((scheme, job_id, status))
            states[scheme]["status"] = "failed"
            states[scheme]["error"] = {
                "type": "RQJobInterrupted",
                "rq_status": status,
            }
            return True

    monkeypatch.setattr(
        ag_fields_routes.Job,
        "fetch",
        lambda job_id, connection: SimpleNamespace(
            get_status=lambda refresh=False: getattr(JobStatus, rq_status.upper())
        ),
    )

    result = ag_fields_routes._reconcile_interrupted_watershed_jobs(
        DummyController(),
        object(),
    )

    assert result["concept_1"]["status"] == expected_status
    if rq_status == "stopped":
        assert reconciled == [("concept_1", "job-c1", "stopped")]
        assert result["concept_1"]["error"]["rq_status"] == "stopped"
    else:
        assert reconciled == []


def _plant_zip_bytes() -> bytes:
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as archive:
        archive.writestr("corn.MAN", "management")
    return stream.getvalue()


def test_plant_database_upload_validates_archive_and_enqueues(
    route_context,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = []

    def _enqueue(wd, job_key, func, args):
        calls.append((wd, job_key, func, args))
        return ag_fields_routes.JSONResponse({"job_id": "plant-1"}, status_code=202)

    monkeypatch.setattr(ag_fields_routes, "_enqueue_job", _enqueue)
    with TestClient(rq_engine.app) as client:
        response = client.post(
            "/api/runs/demo/cfg/agfields/plant-database",
            files={"plant_database": ("plants.zip", _plant_zip_bytes())},
        )

    assert response.status_code == 202, response.text
    assert calls[0][1] == "agfields_plantdb"
    assert calls[0][3][0] == "demo"
    assert calls[0][3][1].startswith("plant-db-")


def test_plant_database_upload_rejects_invalid_and_oversize_archives(
    route_context,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    with TestClient(rq_engine.app) as client:
        invalid = client.post(
            "/api/runs/demo/cfg/agfields/plant-database",
            files={"plant_database": ("plants.zip", b"not-a-zip")},
        )
        monkeypatch.setattr(ag_fields_routes, "AGFIELDS_PLANT_DB_MAX_BYTES", 4)
        oversize = client.post(
            "/api/runs/demo/cfg/agfields/plant-database",
            files={"plant_database": ("plants.zip", _plant_zip_bytes())},
        )

    assert invalid.status_code == 400
    assert invalid.json()["error"]["code"] == "invalid_archive"
    assert oversize.status_code == 413
    assert oversize.json()["error"]["code"] == "archive_quota_exceeded"


def test_mapping_inventory_delete_management_options_and_clear_routes(route_context) -> None:
    controller, _auth_calls = route_context
    with TestClient(rq_engine.app) as client:
        inventory = client.get("/api/runs/demo/cfg/agfields/plant-files")
        mapping = client.get("/api/runs/demo/cfg/agfields/rotation-mapping")
        saved = client.post(
            "/api/runs/demo/cfg/agfields/rotation-mapping",
            json={"rows": [{"crop_name": "Corn"}]},
        )
        options = client.get("/api/runs/demo/cfg/agfields/management-options")
        deleted = client.delete("/api/runs/demo/cfg/agfields/plant-files/corn.man")
        cleared = client.post("/api/runs/demo/cfg/agfields/clear")

    assert inventory.status_code == 200
    assert mapping.json()["unique_crops"] == ["Corn"]
    assert saved.status_code == 200, saved.text
    assert controller.saved_rows == [{"crop_name": "Corn"}]
    assert options.json()["management_options"][0]["id"] == "1"
    assert deleted.status_code == 200
    assert cleared.status_code == 200
    assert controller.cleared is True


def test_sync_mutation_returns_conflict_while_job_is_active(
    route_context,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    controller, _auth_calls = route_context
    monkeypatch.setattr(
        ag_fields_routes,
        "_active_job_conflict_response",
        lambda wd: ag_fields_routes.error_response(
            "AgFields job active",
            status_code=409,
            code="agfields_job_active",
        ),
    )

    with TestClient(rq_engine.app) as client:
        response = client.post(
            "/api/runs/demo/cfg/agfields/rotation-mapping",
            json={"rows": [{"crop_name": "Corn"}]},
        )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "agfields_job_active"
    assert controller.saved_rows is None


@pytest.mark.parametrize("persisted_status", ["running:parent_execution", "clearing"])
def test_sync_mutation_returns_conflict_for_persisted_active_scheme_state(
    route_context,
    monkeypatch: pytest.MonkeyPatch,
    persisted_status: str,
) -> None:
    controller, _auth_calls = route_context
    original = controller.get_watershed_integration_states

    def _states():
        states = original()
        states["hybrid"]["status"] = persisted_status
        return states

    monkeypatch.setattr(controller, "get_watershed_integration_states", _states)

    with TestClient(rq_engine.app) as client:
        response = client.post(
            "/api/runs/demo/cfg/agfields/schema",
            json={"field_id_key": "field_id", "rotation_accessor": "Crop{}"},
        )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "agfields_job_active"
    assert "hybrid" in response.json()["error"]["details"]


def test_state_and_overlay_return_hydration_contract(route_context) -> None:
    controller, _auth_calls = route_context
    Path(controller.sub_fields_wgs_geojson).write_text(
        json.dumps({"type": "FeatureCollection", "features": []}),
        encoding="utf-8",
    )
    with TestClient(rq_engine.app) as client:
        state = client.get("/api/runs/demo/cfg/agfields/state")
        overlay = client.get("/api/runs/demo/cfg/agfields/sub-fields.geojson")

    assert state.status_code == 200
    payload = state.json()
    assert payload["boundary"]["filename"] == "uploaded-fields.geojson"
    assert payload["schema"]["complete"] is True
    assert payload["subfields"]["complete"] is True
    assert payload["mapping"]["complete"] is True
    assert payload["readiness"]["parent_wepp"] is True
    assert payload["wepp"]["wepp_bin"] == "wepp_dcc52a6"
    assert set(payload["active_job_ids"]) == {
        "agfields_run_watershed_suite",
        "agfields_build_subfields",
        "agfields_plantdb",
        "agfields_run_wepp",
        "agfields_run_watershed_concept_1",
        "agfields_run_watershed_concept_2",
        "agfields_run_watershed_hybrid",
        "agfields_run_watershed",
    }
    assert payload["watershed_integration"]["status"] == "not_run"
    assert set(payload["watershed_integrations"]) == {"concept_1", "concept_2", "hybrid"}
    assert overlay.status_code == 200
    assert overlay.headers["content-type"].startswith("application/geo+json")

    controller.field_boundaries_source_filename = None
    with TestClient(rq_engine.app) as client:
        historical_state = client.get("/api/runs/demo/cfg/agfields/state")
    assert historical_state.json()["boundary"]["filename"] == "fields.WGS.geojson"


def test_state_job_ids_only_marks_active_rq_statuses(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class DummyPrep:
        def get_rq_job_id(self, key: str):
            return {
                "agfields_run_watershed_suite": None,
                "agfields_build_subfields": "build-active",
                "agfields_plantdb": "plant-complete",
                "agfields_run_wepp": None,
                "agfields_run_watershed_concept_1": None,
                "agfields_run_watershed_concept_2": None,
                "agfields_run_watershed_hybrid": None,
                "agfields_run_watershed": None,
            }[key]

    class DummyRedis:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    statuses = {"build-active": "started", "plant-complete": "finished"}
    monkeypatch.setattr(ag_fields_routes.redis, "Redis", lambda **_kwargs: DummyRedis())
    monkeypatch.setattr(
        ag_fields_routes.Job,
        "fetch",
        lambda job_id, connection: SimpleNamespace(
            get_status=lambda refresh=False: statuses[job_id]
        ),
    )

    job_ids, active = ag_fields_routes._job_ids(DummyPrep())
    active_job = ag_fields_routes._find_active_job(DummyPrep(), DummyRedis())

    assert job_ids["agfields_plantdb"] == "plant-complete"
    assert active_job == {
        "key": "agfields_build_subfields",
        "job_id": "build-active",
        "status": "started",
    }
    assert active == {
        "agfields_run_watershed_suite": None,
        "agfields_build_subfields": "build-active",
        "agfields_plantdb": None,
        "agfields_run_wepp": None,
        "agfields_run_watershed_concept_1": None,
        "agfields_run_watershed_concept_2": None,
        "agfields_run_watershed_hybrid": None,
        "agfields_run_watershed": None,
    }


def test_suite_parent_remains_active_from_recursive_child_status(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from wepppy.rq import job_info

    class DummyPrep:
        def get_rq_job_id(self, key: str):
            return "suite-parent" if key == "agfields_run_watershed_suite" else None

    class DummyRedis:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    monkeypatch.setattr(ag_fields_routes.redis, "Redis", lambda **_kwargs: DummyRedis())
    monkeypatch.setattr(
        job_info,
        "get_wepppy_rq_job_status",
        lambda job_id: {"job_id": job_id, "status": "deferred"},
    )

    job_ids, active = ag_fields_routes._job_ids(DummyPrep())
    active_job = ag_fields_routes._find_active_job(DummyPrep(), DummyRedis())

    assert job_ids["agfields_run_watershed_suite"] == "suite-parent"
    assert active["agfields_run_watershed_suite"] is None
    assert active_job is None


def test_run_and_clear_watershed_routes_use_fixed_additive_surface(
    route_context,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    controller, _auth_calls = route_context
    Path(controller.sub_fields_wgs_geojson).touch()
    (Path(controller.ag_field_wepp_runs_dir) / "p1.run").touch()
    calls = []

    def _enqueue(wd, runid, schemes, max_workers):
        calls.append((wd, runid, schemes, max_workers))
        return ag_fields_routes.JSONResponse(
            {"job_id": "watershed-1", "job_ids": {"concept_2": "watershed-1"}},
            status_code=202,
        )

    monkeypatch.setattr(ag_fields_routes, "_enqueue_watershed_jobs", _enqueue)
    monkeypatch.setattr(ag_fields_routes, "_active_job_conflict_response", lambda wd: None)

    with TestClient(rq_engine.app) as client:
        queued = client.post("/api/runs/demo/cfg/agfields/run-watershed", json={})
        cleared = client.post(
            "/api/runs/demo/cfg/agfields/clear-watershed",
            json={"scheme": "concept_1"},
        )

    assert queued.status_code == 202, queued.text
    assert calls[0][1] == "demo"
    assert [scheme.value for scheme in calls[0][2]] == ["concept_2"]
    assert calls[0][3] is None
    assert cleared.status_code == 200
    assert controller.watershed_cleared is True
    assert controller.watershed_cleared_schemes == ["concept_1"]


def test_run_watershed_rejects_current_raw_run_without_current_interchange(
    route_context,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    controller, _auth_calls = route_context
    Path(controller.sub_fields_wgs_geojson).touch()
    (Path(controller.ag_field_wepp_runs_dir) / "p1.run").touch()
    controller.interchange_current = False
    enqueue_calls = []
    monkeypatch.setattr(
        ag_fields_routes,
        "_enqueue_watershed_jobs",
        lambda *args: enqueue_calls.append(args),
    )

    with TestClient(rq_engine.app) as client:
        state = client.get("/api/runs/demo/cfg/agfields/state")
        response = client.post(
            "/api/runs/demo/cfg/agfields/run-watershed",
            json={"scheme": "concept_2"},
        )

    assert state.status_code == 200
    assert state.json()["wepp"]["complete"] is False
    assert response.status_code == 409
    assert enqueue_calls == []


def test_run_all_expands_in_stable_order_and_clear_all_is_scheme_scoped(
    route_context,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    controller, _auth_calls = route_context
    Path(controller.sub_fields_wgs_geojson).touch()
    (Path(controller.ag_field_wepp_runs_dir) / "p1.run").touch()
    calls = []

    def _enqueue(wd, runid, schemes, max_workers):
        calls.append((wd, runid, schemes, max_workers))
        return ag_fields_routes.JSONResponse(
            {
                "job_id": "concept-1-job",
                "job_ids": {
                    "concept_1": "concept-1-job",
                    "concept_2": "concept-2-job",
                    "hybrid": "hybrid-job",
                },
            },
            status_code=202,
        )

    monkeypatch.setattr(ag_fields_routes, "_enqueue_watershed_jobs", _enqueue)
    monkeypatch.setattr(ag_fields_routes, "_active_job_conflict_response", lambda wd: None)

    with TestClient(rq_engine.app) as client:
        queued = client.post(
            "/api/runs/demo/cfg/agfields/run-watershed",
            json={"scheme": "all", "max_workers": 3},
        )
        cleared = client.post(
            "/api/runs/demo/cfg/agfields/clear-watershed",
            json={"scheme": "all"},
        )

    assert queued.status_code == 202, queued.text
    assert queued.json()["job_id"] == "concept-1-job"
    assert list(queued.json()["job_ids"]) == ["concept_1", "concept_2", "hybrid"]
    assert [scheme.value for scheme in calls[0][2]] == ["concept_1", "concept_2", "hybrid"]
    assert calls[0][3] == 3
    assert cleared.status_code == 200, cleared.text
    assert cleared.json()["cleared_schemes"] == ["concept_1", "concept_2", "hybrid"]
    assert controller.watershed_cleared_schemes == ["concept_1", "concept_2", "hybrid"]


def test_run_watershed_rejects_worker_count_above_operational_bound(
    route_context,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    controller, _auth_calls = route_context
    Path(controller.sub_fields_wgs_geojson).touch()
    (Path(controller.ag_field_wepp_runs_dir) / "p1.run").touch()
    enqueue_calls = []
    monkeypatch.setattr(
        ag_fields_routes,
        "_enqueue_watershed_jobs",
        lambda *args: enqueue_calls.append(args),
    )

    with TestClient(rq_engine.app) as client:
        response = client.post(
            "/api/runs/demo/cfg/agfields/run-watershed",
            json={"scheme": "concept_1", "max_workers": 17},
        )

    assert response.status_code == 400
    assert "between 1 and 16" in response.json()["error"]["message"]
    assert enqueue_calls == []


@pytest.mark.parametrize("max_workers", [True, 1.5, "2"])
def test_run_watershed_rejects_non_integer_worker_count(
    route_context,
    monkeypatch: pytest.MonkeyPatch,
    max_workers,
) -> None:
    controller, _auth_calls = route_context
    Path(controller.sub_fields_wgs_geojson).touch()
    (Path(controller.ag_field_wepp_runs_dir) / "p1.run").touch()
    enqueue_calls = []
    monkeypatch.setattr(
        ag_fields_routes,
        "_enqueue_watershed_jobs",
        lambda *args: enqueue_calls.append(args),
    )

    with TestClient(rq_engine.app) as client:
        response = client.post(
            "/api/runs/demo/cfg/agfields/run-watershed",
            json={"scheme": "concept_1", "max_workers": max_workers},
        )

    assert response.status_code == 400
    assert "must be an integer" in response.json()["error"]["message"]
    assert enqueue_calls == []


def test_run_and_clear_watershed_reject_unknown_scheme_before_mutation(
    route_context,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    controller, _auth_calls = route_context
    Path(controller.sub_fields_wgs_geojson).touch()
    (Path(controller.ag_field_wepp_runs_dir) / "p1.run").touch()
    enqueue_calls = []
    monkeypatch.setattr(
        ag_fields_routes,
        "_enqueue_watershed_jobs",
        lambda *args: enqueue_calls.append(args),
    )
    monkeypatch.setattr(ag_fields_routes, "_active_job_conflict_response", lambda wd: None)

    with TestClient(rq_engine.app) as client:
        queued = client.post(
            "/api/runs/demo/cfg/agfields/run-watershed",
            json={"scheme": "concept-1"},
        )
        cleared = client.post(
            "/api/runs/demo/cfg/agfields/clear-watershed",
            json={"scheme": "concept-1"},
        )

    assert queued.status_code == 400
    assert cleared.status_code == 400
    assert enqueue_calls == []
    assert controller.watershed_cleared_schemes == []


def test_run_wepp_enqueues_contractual_job_key(route_context, monkeypatch: pytest.MonkeyPatch) -> None:
    controller, _auth_calls = route_context
    Path(controller.sub_fields_wgs_geojson).touch()
    calls = []

    def _enqueue(wd, job_key, func, args):
        calls.append((wd, job_key, func, args))
        return ag_fields_routes.JSONResponse({"job_id": "wepp-1"}, status_code=202)

    monkeypatch.setattr(ag_fields_routes, "_enqueue_job", _enqueue)
    with TestClient(rq_engine.app) as client:
        response = client.post(
            "/api/runs/demo/cfg/agfields/run-wepp",
            json={"max_workers": 4, "wepp_bin": "wepp_dcc52a6"},
        )

    assert response.status_code == 202
    assert calls[0][1] == "agfields_run_wepp"
    assert calls[0][3] == ("demo", 4, "wepp_dcc52a6")


def test_run_wepp_rejects_unknown_binary(route_context, monkeypatch: pytest.MonkeyPatch) -> None:
    controller, _auth_calls = route_context
    Path(controller.sub_fields_wgs_geojson).touch()
    monkeypatch.setattr(
        ag_fields_routes,
        "get_linux_wepp_bin_opts",
        lambda: ["wepp_dcc52a6"],
    )

    with TestClient(rq_engine.app) as client:
        response = client.post(
            "/api/runs/demo/cfg/agfields/run-wepp",
            json={"wepp_bin": "../../not-a-wepp-binary"},
        )

    assert response.status_code == 400
    assert response.json()["error"]["message"] == "Unknown WEPP executable: ../../not-a-wepp-binary"


@pytest.mark.parametrize("producer", ("simple", "direct", "suite"))
@pytest.mark.parametrize("failure", ("cleanup", "hint-save", "enqueue"))
def test_agfields_actual_producer_failure_postconditions(
    producer: str, failure: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    events: list[tuple] = []

    class Prep:
        def get_rq_job_id(self, _key): return None
        def remove_timestamp(self, _task): return None
        def set_rq_job_id(self, key, job_id):
            if failure == "hint-save":
                raise OSError("receipt save failed")
            events.append(("hint", key, job_id))

    class Controller:
        def set_watershed_integration_job_ids(self, ids):
            events.append(("state", dict(ids)))

    class Redis:
        def __enter__(self): return self
        def __exit__(self, *_args): return False
        def lock(self, *_args, **_kwargs):
            class Lock:
                def acquire(self, **_kwargs): return True
                def extend(self, *_args, **_kwargs): return True
                def release(self): return None
            return Lock()

    class Queue:
        def __init__(self, *_args, **_kwargs): pass
        def enqueue_call(self, *_args, **kwargs):
            events.append(("enqueue", kwargs["job_id"]))
            if failure == "enqueue":
                raise ag_fields_routes.redis.RedisError("enqueue failed")
            return SimpleNamespace(id=kwargs["job_id"])

    monkeypatch.setattr(ag_fields_routes.RedisPrep, "getInstance", lambda _wd: Prep())
    monkeypatch.setattr(ag_fields_routes.AgFields, "getInstance", lambda _wd: Controller())
    monkeypatch.setattr(ag_fields_routes.redis, "Redis", lambda **_kwargs: Redis())
    monkeypatch.setattr(ag_fields_routes, "Queue", Queue)
    monkeypatch.setattr(ag_fields_routes, "_find_active_job", lambda *_args: None)
    monkeypatch.setattr(
        ag_fields_routes,
        "_reconcile_interrupted_watershed_jobs",
        lambda *_args: {
            scheme.value: {"status": "not_run"}
            for scheme in ag_fields_routes.AgFieldsRoutingScheme
        },
    )

    def reconcile(*_args, **_kwargs):
        if failure == "cleanup":
            raise ag_fields_routes.redis.RedisError("cleanup failed")

    monkeypatch.setattr(ag_fields_routes, "_reconcile_deferred_agfields_jobs", reconcile)

    with pytest.raises((OSError, ag_fields_routes.redis.RedisError)):
        if producer == "simple":
            ag_fields_routes._enqueue_job(
                "/runs/demo",
                ag_fields_routes.AGFIELDS_BUILD_SUBFIELDS_JOB_KEY,
                ag_fields_routes.build_ag_fields_subfields_rq,
                ("demo", 0.0),
            )
        else:
            schemes = (
                (ag_fields_routes.AgFieldsRoutingScheme.CONCEPT_2,)
                if producer == "direct"
                else tuple(ag_fields_routes.AgFieldsRoutingScheme)
            )
            ag_fields_routes._enqueue_watershed_jobs(
                "/runs/demo", "demo", schemes, 4
            )

    if failure in {"cleanup", "hint-save"}:
        assert not any(event[0] == "enqueue" for event in events)
    else:
        assert any(event[0] == "hint" for event in events)
        assert any(event[0] == "enqueue" for event in events)


@pytest.mark.parametrize("status", ["queued", "started", "scheduled", "failed"])
def test_leaf_job_status_uses_enum_value(monkeypatch, status):
    from rq.job import JobStatus

    monkeypatch.setattr(ag_fields_routes.Job, "fetch", lambda *args, **kwargs: SimpleNamespace(
        get_status=lambda refresh=False: getattr(JobStatus, status.upper())
    ))
    assert ag_fields_routes._rq_job_status("agfields_run_wepp", "leaf", object()) == status


def test_session_human_is_used_for_ag_fields_retention(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        ag_fields_routes,
        "current_auth_actor",
        lambda: {"token_class": "session", "user_id": 77, "session_id": "not-persisted"},
    )
    assert ag_fields_routes._retention_actor_from_request().receipt_value() == {
        "kind": "human",
        "user_id": 77,
    }


def test_crop_pmet_save_and_clear_route(route_context, monkeypatch):
    from contextlib import nullcontext

    controller, auth_calls = route_context
    assignments = {}
    values = {"Corn": {"kcb": 0.5, "rawp": 0.8}}

    def state():
        return {"loops": ["Corn"], "assignments": dict(assignments)}

    def save(updated, previous):
        assert previous == assignments
        assignments.clear()
        assignments.update(updated)
        return state()

    monkeypatch.setattr(controller, "field_pmet_state", state, raising=False)
    monkeypatch.setattr(controller, "save_field_pmet", save, raising=False)
    monkeypatch.setattr(ag_fields_routes.redis, "Redis", lambda **kwargs: nullcontext(object()))
    lease = SimpleNamespace(checkpoint=lambda: None)
    monkeypatch.setattr(ag_fields_routes, "rq_submission_lock", lambda *a, **kw: nullcontext(lease))
    monkeypatch.setattr(ag_fields_routes, "_active_job_conflict_response", lambda wd: None)
    monkeypatch.setattr(ag_fields_routes, "_invalidate_ag_fields_preflight", lambda wd: None)
    path = "/api/runs/demo/cfg/agfields/crop-pmet"
    with TestClient(rq_engine.app) as client:
        assert client.get(path).json() == state()
        assert client.post(path, json={"assignments": values}).status_code == 400
        saved = client.post(path, json={"previous": {}, "assignments": values})
        assert saved.json()["assignments"] == values
        cleared = client.post(path, json={"previous": values, "assignments": {}})
        assert cleared.json()["assignments"] == {}
    assert [runid for _, runid in auth_calls] == ["demo"] * 4


@pytest.mark.parametrize("parent", [True, False])
@pytest.mark.parametrize("binary", ["wepp_forest_rs_261221", "wepp_forest_rs_261222"])
def test_agfields_rejects_forest_before_queuing_watershed(route_context, monkeypatch, parent, binary):
    controller, _ = route_context
    Path(controller.sub_fields_wgs_geojson).touch()
    (Path(controller.ag_field_wepp_runs_dir) / "p1.run").touch()
    controller.wepp_instance = SimpleNamespace(wepp_bin=binary if parent else controller.wepp_bin)
    if not parent:
        controller.wepp_bin = binary
    monkeypatch.setattr(ag_fields_routes, "_active_job_conflict_response", lambda wd: None)
    monkeypatch.setattr(ag_fields_routes, "_enqueue_watershed_jobs", lambda *_: pytest.fail("queued"))
    with TestClient(rq_engine.app) as client:
        response = client.post("/api/runs/demo/cfg/agfields/run-watershed", json={})
    assert response.status_code == 400
    assert "weighted Forest HBP" in response.text
