import pytest

TestClient = pytest.importorskip("fastapi.testclient").TestClient

import wepppy.microservices.rq_engine as rq_engine
from wepppy.microservices.rq_engine import soils_routes
from wepppy.runtime_paths.errors import NoDirError


pytestmark = pytest.mark.microservice


class _NonEsdacSoils:
    def uses_esdac(self, _mode: object) -> bool:
        return False



def _stub_auth(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(soils_routes, "require_jwt", lambda request, required_scopes=None: {})
    monkeypatch.setattr(soils_routes, "authorize_run_access", lambda claims, runid: None)
    monkeypatch.setattr(
        soils_routes.Ron,
        "getInstance",
        lambda wd: type("RonStub", (), {"config_stem": "cfg"})(),
    )
    monkeypatch.setattr(
        soils_routes,
        "soil_capability_modes",
        lambda soils: None,
    )


def _stub_queue(monkeypatch: pytest.MonkeyPatch, *, job_id: str = "job-123") -> None:
    from wepppy.rq import submission_recovery
    class DummyLock:
        def acquire(self, **kwargs): return True
        def extend(self, *args, **kwargs): return True
        def release(self): return None
    class DummyJob:
        id = job_id

    class DummyQueue:
        def __init__(self, *args, **kwargs) -> None:
            self.connection = kwargs["connection"]

        def enqueue_call(self, *args, **kwargs):
            return DummyJob()

    class DummyRedis:
        def lock(self, *args, **kwargs): return DummyLock()
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    monkeypatch.setattr(soils_routes, "Queue", DummyQueue)
    monkeypatch.setattr(soils_routes.redis, "Redis", lambda **kwargs: DummyRedis())
    monkeypatch.setattr(submission_recovery, "new_rq_job_id", lambda: job_id)


def _stub_prep(monkeypatch: pytest.MonkeyPatch) -> dict[str, list[object]]:
    state: dict[str, list[object]] = {"removed": [], "jobs": []}

    class DummyPrep:
        def get_rq_job_id(self, key): return None
        def __getitem__(self, task): return None
        def remove_timestamp(self, task, *args, **kwargs) -> None:
            state["removed"].append(task)

        def set_rq_job_id(self, key, job_id, *args, **kwargs) -> None:
            state["jobs"].append((key, job_id))

    monkeypatch.setattr(soils_routes.RedisPrep, "getInstance", lambda wd: DummyPrep())
    return state


def test_build_soils_requires_initial_sat(monkeypatch: pytest.MonkeyPatch) -> None:
    _stub_auth(monkeypatch)
    monkeypatch.setattr(soils_routes, "get_wd", lambda runid: "/tmp/run")

    with TestClient(rq_engine.app) as client:
        response = client.post("/api/runs/run-1/cfg/build-soils", json={})

    assert response.status_code == 400
    payload = response.json()
    assert payload["error"]["message"] == "initial_sat must be numeric"


def test_build_soils_enqueues_job(monkeypatch: pytest.MonkeyPatch) -> None:
    _stub_auth(monkeypatch)
    _stub_queue(monkeypatch, job_id="job-77")
    prep_state = _stub_prep(monkeypatch)
    monkeypatch.setattr(soils_routes, "get_wd", lambda runid: "/tmp/run")

    class DummySoils(_NonEsdacSoils):
        mode = soils_routes.SoilsMode.Gridded
        run_group = "default"
        mods: set[str] = set()
        initial_sat = None
        clear_ssurgo_cache_on_rebuild = None

    soils = DummySoils()
    monkeypatch.setattr(
        soils_routes.Soils,
        "getInstance",
        lambda wd: soils,
    )

    with TestClient(rq_engine.app) as client:
        response = client.post(
            "/api/runs/run-1/cfg/build-soils",
            json={
                "initial_sat": 0.42,
                "clear_ssurgo_cache_on_rebuild": True,
            },
        )

    assert response.status_code == 200
    assert response.json()["job_id"] == "job-77"
    assert soils.initial_sat == 0.42
    assert soils.clear_ssurgo_cache_on_rebuild is True
    assert prep_state["removed"] == [
        soils_routes.TaskEnum.build_soils,
        soils_routes.TaskEnum.run_geneva,
    ]
    assert prep_state["jobs"] == [("build_soils_rq", "job-77")]


def test_build_soils_rejects_invalid_capability_authority_before_mutation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _stub_auth(monkeypatch)
    prep_state = _stub_prep(monkeypatch)
    monkeypatch.setattr(soils_routes, "get_wd", lambda runid: "/tmp/run")
    monkeypatch.setattr(
        soils_routes,
        "soil_capability_modes",
        lambda soils: (_ for _ in ()).throw(ValueError("missing capability relation")),
    )

    class DummySoils(_NonEsdacSoils):
        mode = soils_routes.SoilsMode.Gridded
        initial_sat = "unchanged"
        clear_ssurgo_cache_on_rebuild = "unchanged"

    soils = DummySoils()
    monkeypatch.setattr(soils_routes.Soils, "getInstance", lambda wd: soils)

    with TestClient(rq_engine.app) as client:
        response = client.post(
            "/api/runs/run-1/cfg/build-soils",
            json={"initial_sat": 0.42},
        )

    assert response.status_code == 409
    assert response.json()["error"] == {
        "message": "Project capability authority is invalid.",
        "details": "missing capability relation",
        "code": "capability_authority_invalid",
    }
    assert soils.initial_sat == "unchanged"
    assert prep_state == {"removed": [], "jobs": []}


def test_build_soils_rejects_hostile_native_mode_before_mutation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _stub_auth(monkeypatch)
    prep_state = _stub_prep(monkeypatch)
    monkeypatch.setattr(soils_routes, "get_wd", lambda runid: "/tmp/run")
    monkeypatch.setattr(
        soils_routes, "soil_capability_modes", lambda _soils: frozenset({0})
    )

    class DummySoils(_NonEsdacSoils):
        mode = soils_routes.SoilsMode.Gridded
        run_group = "default"
        mods: set[str] = set()
        mode = soils_routes.SoilsMode.Gridded
        initial_sat = "unchanged"
        clear_ssurgo_cache_on_rebuild = "unchanged"

    soils = DummySoils()
    monkeypatch.setattr(soils_routes.Soils, "getInstance", lambda _wd: soils)

    with TestClient(rq_engine.app) as client:
        response = client.post(
            "/api/runs/run-1/cfg/build-soils",
            json={"initial_sat": 0.42, "soil_mode": int(soils_routes.SoilsMode.Single)},
        )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "unsupported_capability"
    assert soils.initial_sat == "unchanged"
    assert soils.clear_ssurgo_cache_on_rebuild == "unchanged"
    assert prep_state == {"removed": [], "jobs": []}


def test_build_soils_allows_exact_current_mode_outside_live_axis(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _stub_auth(monkeypatch)
    _stub_queue(monkeypatch, job_id="job-current-soil")
    prep_state = _stub_prep(monkeypatch)
    monkeypatch.setattr(soils_routes, "get_wd", lambda runid: "/tmp/run")
    monkeypatch.setattr(
        soils_routes, "soil_capability_modes", lambda _soils: frozenset({0})
    )

    class DummySoils(_NonEsdacSoils):
        mode = soils_routes.SoilsMode.Gridded
        run_group = "default"
        mods: set[str] = set()
        mode = soils_routes.SoilsMode.Single
        initial_sat = None
        clear_ssurgo_cache_on_rebuild = None

    soils = DummySoils()
    monkeypatch.setattr(soils_routes.Soils, "getInstance", lambda _wd: soils)

    with TestClient(rq_engine.app) as client:
        response = client.post(
            "/api/runs/run-1/cfg/build-soils",
            json={"initial_sat": 0.42, "soil_mode": int(soils_routes.SoilsMode.Single)},
        )

    assert response.status_code == 200
    assert response.json()["job_id"] == "job-current-soil"
    assert prep_state["removed"]


def test_build_soils_persists_authorized_different_mode(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _stub_auth(monkeypatch)
    _stub_queue(monkeypatch, job_id="job-changed-soil")
    _stub_prep(monkeypatch)
    monkeypatch.setattr(soils_routes, "get_wd", lambda runid: "/tmp/run")
    monkeypatch.setattr(
        soils_routes, "soil_capability_modes", lambda _soils: frozenset({0, 2})
    )

    class DummySoils(_NonEsdacSoils):
        mode = soils_routes.SoilsMode.Gridded
        run_group = "default"
        mods: set[str] = set()
        mode = soils_routes.SoilsMode.SingleDb
        initial_sat = None
        clear_ssurgo_cache_on_rebuild = None

    soils = DummySoils()
    monkeypatch.setattr(soils_routes.Soils, "getInstance", lambda _wd: soils)

    with TestClient(rq_engine.app) as client:
        response = client.post(
            "/api/runs/run-1/cfg/build-soils",
            json={"initial_sat": 0.42, "soil_mode": int(soils_routes.SoilsMode.Gridded)},
        )

    assert response.status_code == 200
    assert response.json()["job_id"] == "job-changed-soil"
    assert soils.mode == soils_routes.SoilsMode.Gridded


def test_build_soils_rejects_disagreeing_mode_aliases_before_mutation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _stub_auth(monkeypatch)
    prep_state = _stub_prep(monkeypatch)
    monkeypatch.setattr(soils_routes, "get_wd", lambda runid: "/tmp/run")
    monkeypatch.setattr(
        soils_routes, "soil_capability_modes", lambda _soils: frozenset({0, 2})
    )

    class DummySoils(_NonEsdacSoils):
        mode = soils_routes.SoilsMode.Gridded
        run_group = "default"
        mods: set[str] = set()
        mode = soils_routes.SoilsMode.SingleDb
        initial_sat = "unchanged"
        clear_ssurgo_cache_on_rebuild = "unchanged"

    soils = DummySoils()
    monkeypatch.setattr(soils_routes.Soils, "getInstance", lambda _wd: soils)

    with TestClient(rq_engine.app) as client:
        response = client.post(
            "/api/runs/run-1/cfg/build-soils",
            json={
                "initial_sat": 0.42,
                "soil_mode": int(soils_routes.SoilsMode.Gridded),
                "mode": int(soils_routes.SoilsMode.SingleDb),
            },
        )

    assert response.status_code == 400
    assert response.json()["error"]["message"] == (
        "soil_mode and mode must identify the same soil builder"
    )
    assert soils.mode == soils_routes.SoilsMode.SingleDb
    assert soils.initial_sat == "unchanged"
    assert prep_state == {"removed": [], "jobs": []}


def test_build_soils_persists_cache_clear_option_for_batch(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _stub_auth(monkeypatch)
    prep_state = _stub_prep(monkeypatch)
    monkeypatch.setattr(soils_routes, "get_wd", lambda runid: "/tmp/run")

    class DummySoils(_NonEsdacSoils):
        mode = soils_routes.SoilsMode.Gridded
        run_group = "batch"
        mods: set[str] = set()
        initial_sat = None
        clear_ssurgo_cache_on_rebuild = None

    soils = DummySoils()
    monkeypatch.setattr(
        soils_routes.Soils,
        "getInstance",
        lambda wd: soils,
    )

    with TestClient(rq_engine.app) as client:
        response = client.post(
            "/api/runs/run-1/cfg/build-soils",
            json={
                "initial_sat": 0.42,
                "clear_ssurgo_cache_on_rebuild": "on",
            },
        )

    assert response.status_code == 200
    assert response.json() == {"message": "Set soils inputs for batch processing"}
    assert soils.initial_sat == 0.42
    assert soils.clear_ssurgo_cache_on_rebuild is True
    assert prep_state["removed"] == [
        soils_routes.TaskEnum.build_soils,
        soils_routes.TaskEnum.run_geneva,
    ]
    assert prep_state["jobs"] == []


def test_build_soils_propagates_nodir_preflight_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    _stub_auth(monkeypatch)
    monkeypatch.setattr(soils_routes, "get_wd", lambda runid: "/tmp/run")

    def _raise_nodir(_wd: str, _rel: str, *, view: str = "effective"):
        raise NoDirError(http_status=500, code="NODIR_INVALID_ARCHIVE", message="invalid")

    monkeypatch.setattr(soils_routes, "nodir_resolve", _raise_nodir)

    with TestClient(rq_engine.app) as client:
        response = client.post("/api/runs/run-1/cfg/build-soils", json={"initial_sat": 0.5})

    assert response.status_code == 500
    assert response.json()["error"]["code"] == "NODIR_INVALID_ARCHIVE"


def test_build_soils_rejects_mismatched_config_before_mutation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _stub_auth(monkeypatch)
    prep_state = _stub_prep(monkeypatch)
    monkeypatch.setattr(soils_routes, "get_wd", lambda runid: "/tmp/run")
    monkeypatch.setattr(
        soils_routes.Ron,
        "getInstance",
        lambda wd: type("RonStub", (), {"config_stem": "disturbed9002.cfg"})(),
    )

    class DummySoils(_NonEsdacSoils):
        mode = soils_routes.SoilsMode.Gridded
        run_group = "default"
        mods: set[str] = set()
        initial_sat = "unchanged"
        clear_ssurgo_cache_on_rebuild = "unchanged"

    soils = DummySoils()
    monkeypatch.setattr(soils_routes.Soils, "getInstance", lambda wd: soils)

    with TestClient(rq_engine.app) as client:
        response = client.post(
            "/api/runs/run-1/wrong-config/build-soils",
            json={"initial_sat": 0.42},
        )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "run_config_mismatch"
    assert soils.initial_sat == "unchanged"
    assert soils.clear_ssurgo_cache_on_rebuild == "unchanged"
    assert prep_state == {"removed": [], "jobs": []}


def test_build_soils_accepts_normalized_matching_config(monkeypatch: pytest.MonkeyPatch) -> None:
    _stub_auth(monkeypatch)
    _stub_queue(monkeypatch, job_id="job-88")
    _stub_prep(monkeypatch)
    monkeypatch.setattr(soils_routes, "get_wd", lambda runid: "/tmp/run")
    monkeypatch.setattr(
        soils_routes.Ron,
        "getInstance",
        lambda wd: type("RonStub", (), {"config_stem": "disturbed9002.cfg"})(),
    )

    class DummySoils(_NonEsdacSoils):
        mode = soils_routes.SoilsMode.Gridded
        run_group = "default"
        mods: set[str] = set()
        initial_sat = None
        clear_ssurgo_cache_on_rebuild = None

    soils = DummySoils()
    monkeypatch.setattr(soils_routes.Soils, "getInstance", lambda wd: soils)

    with TestClient(rq_engine.app) as client:
        response = client.post(
            "/api/runs/run-1/disturbed9002/build-soils",
            json={"initial_sat": 0.42},
        )

    assert response.status_code == 200
    assert response.json()["job_id"] == "job-88"


def test_esdac_admission_snapshots_profile_and_preserves_settings_on_conflict(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from contextlib import nullcontext
    from types import SimpleNamespace

    from wepppy.eu.soils.esdac.subsoil import DEFAULT_SUBSOIL

    _stub_auth(monkeypatch)
    _stub_queue(monkeypatch)
    prep_state = _stub_prep(monkeypatch)
    monkeypatch.setattr(soils_routes, "get_wd", lambda runid: "/tmp/run")
    monkeypatch.setattr(soils_routes, "maintenance_lock", lambda *args, **kwargs: nullcontext())
    soils = SimpleNamespace(
        mode=soils_routes.SoilsMode.Gridded,
        mods=set(),
        run_group="default",
        initial_sat=0.75,
        esdac_subsoil_defaults=dict(DEFAULT_SUBSOIL),
        uses_esdac=lambda mode: mode == soils_routes.SoilsMode.Gridded,
    )
    monkeypatch.setattr(soils_routes.Soils, "getInstance", lambda wd: soils)
    admitted = []

    def enqueue(*args, **kwargs):
        if admitted:
            raise soils_routes.RqSubmissionConflict("already active")
        kwargs["before_enqueue"]()
        assert kwargs["kwargs"]["admitted_soil_mode"] == int(soils_routes.SoilsMode.Gridded)
        admitted.append(kwargs["kwargs"]["esdac_subsoil_defaults"])
        return SimpleNamespace(id="esdac-job")

    monkeypatch.setattr(soils_routes, "enqueue_tracked_rq_job", enqueue)
    profile = {f"esdac_subsoil_{field}": v for field, v in DEFAULT_SUBSOIL.items()}
    profile["esdac_subsoil_bulk_density"] = 1.45
    endpoint = "/api/runs/run-1/cfg/build-soils"
    with TestClient(rq_engine.app) as client:
        response = client.post(endpoint, json={"initial_sat": 0.42, **profile})
        conflict = client.post(endpoint, json={"initial_sat": 0.5, **dict(profile, esdac_subsoil_bulk_density=1.6)})
        cross_mode = client.post(endpoint, json={"initial_sat": 0.5, "soil_mode": 2})
        invalid = client.post(endpoint, json={"initial_sat": 0.5, **dict(profile, esdac_subsoil_organic_carbon=False)})
        duplicate = client.post(
            endpoint,
            content='{"initial_sat":0.5,"esdac_subsoil_bulk_density":1.4,"esdac_subsoil_bulk_density":1.5}',
            headers={"content-type": "application/json"},
        )
    assert response.status_code == 200
    assert conflict.status_code == cross_mode.status_code == 409
    assert soils.mode == soils_routes.SoilsMode.Gridded
    assert invalid.status_code == duplicate.status_code == 400
    assert admitted == [dict(DEFAULT_SUBSOIL, bulk_density=1.45)]
    assert soils.esdac_subsoil_defaults == admitted[0]
    assert soils.initial_sat == 0.42
    assert prep_state["removed"] == [
        soils_routes.TaskEnum.build_soils, soils_routes.TaskEnum.run_geneva,
    ]


def test_armored_bare_admission_and_recovery(monkeypatch):
    from contextlib import nullcontext
    from types import SimpleNamespace
    from wepppy.nodb import armored_bare

    _stub_auth(monkeypatch)
    _stub_queue(monkeypatch)
    _stub_prep(monkeypatch)
    monkeypatch.setattr(soils_routes, "get_wd", lambda runid: "/tmp/run")
    monkeypatch.setattr(soils_routes, "maintenance_lock", lambda *args, **kwargs: nullcontext())
    soils = SimpleNamespace(
        mode=soils_routes.SoilsMode.Gridded, mods={"disturbed"}, run_group="default",
        initial_sat=0.75, uses_esdac=lambda mode: False, readonly=False,
        landuse_instance=None, armored_bare_enabled=False, clear_ssurgo_cache_on_rebuild=False,
    )
    disturbed = SimpleNamespace(show_armored_bare=True, sol_ver=9002)
    monkeypatch.setattr(soils_routes.Soils, "getInstance", lambda wd: soils)
    monkeypatch.setattr(soils_routes.Disturbed, "getInstance", lambda wd: disturbed)
    monkeypatch.setattr(armored_bare, "unavailable", lambda s, l, mode: "wrong mode" if mode else None)
    monkeypatch.setattr(armored_bare, "admission", lambda s, l, enabled: {"enabled": enabled})
    admitted = []

    def enqueue(*args, **kwargs):
        kwargs["before_enqueue"]()
        value = kwargs["kwargs"]["armored_bare_admission"]["enabled"]
        assert soils.armored_bare_enabled is value
        if len(admitted) == 3:
            raise soils_routes.RqSubmissionConflict("active")
        admitted.append(value)
        return SimpleNamespace(id="job")

    monkeypatch.setattr(soils_routes, "enqueue_tracked_rq_job", enqueue)
    url = "/api/runs/run-1/cfg/build-soils"
    base = {"initial_sat": 0.42, "sol_ver": 9002}
    field = "armored_bare_enabled"
    with TestClient(rq_engine.app) as client:
        for bad in ("", None, "unknown", [], [True], {}, 2):
            assert client.post(url, json={**base, field: bad}).status_code == 400
        assert client.post(url, json={**base, "show_armored_bare": True}).status_code == 400
        assert client.post(url, json={**base, "soil_mode": 1, field: True}).status_code == 400
        for content, media in [
            ('{"initial_sat":0.5,"sol_ver":9002,"armored_bare_enabled":true,"armored_bare_enabled":false}', "application/json"),
            ("initial_sat=0.5&sol_ver=9002&armored_bare_enabled=true&armored_bare_enabled=false", "application/x-www-form-urlencoded"),
        ]:
            assert client.post(url, content=content, headers={"content-type": media}).status_code == 400
        assert not admitted and soils.initial_sat == 0.75
        assert client.post(url, data={**base, field: "true"}).status_code == 200
        disturbed.show_armored_bare = False
        assert client.post(url, json={**base, field: False}).status_code == 400
        assert client.post(url, json=base).status_code == 200
        disturbed.show_armored_bare = True
        assert client.post(url, json={**base, field: False}).status_code == 200
        assert client.post(url, json={**base, field: True, "initial_sat": 0.6}).status_code == 409
    assert admitted == [True, True, False]
    assert soils.armored_bare_enabled is False and soils.initial_sat == 0.42


def test_esdac_admission_requires_valid_replacement_for_invalid_saved_profile(monkeypatch, tmp_path):
    from contextlib import nullcontext
    from types import SimpleNamespace

    import wepppy.nodb.base as base
    from tests.nodb.test_base_boundary_characterization import _RedisStub
    from wepppy.eu.soils.esdac.subsoil import DEFAULT_SUBSOIL

    _stub_auth(monkeypatch)
    _stub_queue(monkeypatch)
    prep = _stub_prep(monkeypatch)
    monkeypatch.setattr(base, "redis_lock_client", _RedisStub())
    monkeypatch.setattr(base, "redis_nodb_cache_client", None)
    monkeypatch.setattr(soils_routes, "get_wd", lambda runid: str(tmp_path))
    monkeypatch.setattr(soils_routes, "maintenance_lock", lambda *args, **kwargs: nullcontext())
    monkeypatch.setattr(soils_routes.Disturbed, "getInstance", lambda wd: SimpleNamespace(sol_ver=7778))
    soils = soils_routes.Soils(str(tmp_path), "eu-disturbed.cfg")
    with soils.locked():
        soils._esdac_subsoil_defaults = {"clay": 25}
    path = tmp_path / "soils.nodb"
    before = path.read_bytes()
    replacement = dict(DEFAULT_SUBSOIL, clay=22.0, sand=43.0)

    def enqueue(*args, **kwargs):
        assert kwargs["kwargs"]["esdac_subsoil_defaults"] == replacement
        kwargs["before_enqueue"]()
        return SimpleNamespace(id="corrected")

    monkeypatch.setattr(soils_routes, "enqueue_tracked_rq_job", enqueue)
    endpoint = "/api/runs/run-1/cfg/build-soils"
    inputs = {"initial_sat": "0.5", "sol_ver": "7778"}
    fields = {"esdac_subsoil_" + key: str(value) for key, value in replacement.items()}
    try:
        with TestClient(rq_engine.app) as client:
            for bad in ({}, {"esdac_subsoil_clay": "25"}, dict.fromkeys(fields, "")):
                response = client.post(endpoint, data={**inputs, **bad})
                assert response.status_code == 400 and "invalid_esdac_subsoil" in response.text
                assert path.read_bytes() == before and not prep["removed"]
            response = client.post(endpoint, data={**inputs, **fields})
            assert response.status_code == 200 and response.json()["job_id"] == "corrected"
        assert soils_routes.Soils.load_detached(str(tmp_path)).esdac_subsoil_defaults == replacement
    finally:
        soils_routes.Soils.cleanup_run_instances(str(tmp_path))
