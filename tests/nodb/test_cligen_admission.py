"""Bind parsed CLIGEN settings to the admitted job, including older seed clients."""

from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from tests.microservices.test_rq_engine_climate_routes import _stub_auth, _stub_prep, _stub_queue
from tests.nodb.test_climate_catalog import _baseline_form, climate_factory
from wepppy.cligen_selection import admitted_selection, project_selection
from wepppy.microservices.rq_engine import climate_routes
from wepppy.nodb.core.climate import Climate, ClimateMode, ClimateSpatialMode

pytestmark = pytest.mark.integration


@pytest.fixture
def pinned(climate_factory, monkeypatch):
    monkeypatch.setenv("WEPPPY_PROJECT_CONFIG_READER_ENABLED", "1")
    climate = climate_factory(cligen_db="2015")
    with (Path(climate.wd) / "0.cfg").open("a") as stream:
        stream.write('cligen_binary = "cligen-rs-6.0.0"\n'
                     '[config]\nflattened = true\nschema_version = 1\nresolver_version = 1\n')
    with climate.locked():
        climate._climate_mode = ClimateMode.Vanilla
        climate._climate_spatialmode = ClimateSpatialMode.Single
        climate._cligen_seed_override = 17
    return climate


def _payload():
    return dict(_baseline_form(), climate_mode="0", climate_spatialmode="0", input_years="2")


def _meta(climate):
    return {"cligen_selection": project_selection(climate),
            "cligen_inputs": {"climate_mode": 0, "climate_spatialmode": 0, "cligen_seed": 17}}


def test_omitted_seed_captured_at_admission(pinned, monkeypatch, tmp_path):
    from wepppy.rq import submission_recovery

    _stub_auth(monkeypatch)
    _stub_prep(monkeypatch)
    monkeypatch.setattr(climate_routes, "get_wd", lambda runid: pinned.wd)
    monkeypatch.setattr(Climate, "getInstance", lambda wd: pinned)
    monkeypatch.setattr(submission_recovery, "_LIFECYCLE_LOCK_DIR", str(tmp_path / "leases"))
    queue = _stub_queue(monkeypatch)
    app = FastAPI()
    app.include_router(climate_routes.router, prefix="/api")
    with TestClient(app) as client:
        response = client.post("/api/runs/run-1/cfg/build-climate", json=_payload())
    assert response.status_code == 200, response.text
    metadata = queue["jobs"][0].meta
    assert "cligen_seed" not in metadata["build_payload"]
    assert metadata["cligen_inputs"] == _meta(pinned)["cligen_inputs"]


@pytest.mark.parametrize("name, changed", [
    ("_cligen_seed_override", 0),
    ("_climate_mode", ClimateMode.PRISM),
    ("_climate_spatialmode", ClimateSpatialMode.Multiple),
])
def test_admission_rejects_drift_before_replay(pinned, name, changed):
    metadata = _meta(pinned)
    with pinned.locked():
        setattr(pinned, name, changed)
    with pytest.raises(ValueError, match="stale"):
        with admitted_selection(pinned, metadata, _payload()):
            pytest.fail("Stale job reached replay")


def test_mutated_payload_rejected_before_parse_commit(pinned):
    metadata = _meta(pinned)
    payload = dict(_payload(), cligen_seed=0)
    previous = Path(pinned._nodb).read_bytes()
    with pytest.raises(ValueError, match="stale"):
        with admitted_selection(pinned, metadata, payload):
            pinned.parse_inputs(payload)
    assert pinned.cligen_seed == 17
    assert Path(pinned._nodb).read_bytes() == previous


def test_lost_project_authority_cannot_replay_pinned_job(pinned, monkeypatch):
    metadata = _meta(pinned)
    monkeypatch.delattr(pinned, "_config")
    with pytest.raises(ValueError, match="stale"):
        with admitted_selection(pinned, metadata, _payload()):
            pytest.fail("Missing authority was treated as an unpinned project")


@pytest.mark.parametrize("mode", [ClimateMode.Vanilla, ClimateMode.PRISM, ClimateMode.EOBS, ClimateMode.AGDC])
@pytest.mark.parametrize("years", [0, 1001])
def test_continuous_limits_before_parse_or_build(pinned, mode, years):
    previous = pinned.input_years
    with pytest.raises(ValueError, match="1 to 1000"):
        pinned.parse_inputs(dict(_payload(), climate_mode=str(int(mode)), input_years=years))
    assert pinned.input_years == previous
    with pinned.locked():
        pinned._input_years = years
        pinned._climate_mode = mode
    with pytest.raises(ValueError, match="1 to 1000"):
        pinned.build()
    assert not list(Path(pinned.cli_dir).glob("cligen-build-*"))
