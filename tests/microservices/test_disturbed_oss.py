"""Exercise the fixed recipe through the existing authenticated Builder endpoints."""

import json
import time
from dataclasses import replace
from pathlib import Path

import pytest

from tests.microservices.test_rq_engine_builder_routes import client as client  # noqa: PLC0414
from tests.microservices.test_rq_engine_builder_routes import request_body, selections
from tests.rq.test_project_rq_archive import (
    archive_rq_environment as archive_rq_environment,  # noqa: PLC0414
)
from wepppy.microservices.rq_engine import builder_routes

API = "/api/project-config/builder"
pytestmark = pytest.mark.microservice


def _body(desc, **updates):
    return request_body(
        registry_revision=desc["registry_revision"],
        selections={
            "preset": "disturbed-oss",
            "revision": desc.get("disturbed_oss", {}).get("revision", "stale"),
            "provider": "gridMET",
            "observed_reconstruction": "daily",
            **updates,
        },
    )


def test_ordinary_and_withdrawn(client, monkeypatch):
    http, _, path, redis = client
    monkeypatch.setenv("WEPPPY_PROJECT_CONFIG_BUILDER_WRITER_ENABLED", "true")
    desc = http.get(API).json()
    assert "disturbed_oss" not in desc
    payload = _body(desc)
    assert http.post(API + "/validate", json=payload).status_code == 400
    payload.update(creation_idempotency_key="withdrawn")
    assert http.post(API + "/create", json=payload).status_code == 400
    assert not redis.values and not (path / "config.cfg").exists()
    assert (
        http.post(
            API + "/validate",
            json=request_body(
                registry_revision=desc["registry_revision"], selections=selections()
            ),
        ).status_code
        == 200
    )


@pytest.mark.slow
@pytest.mark.skipif(
    not Path("/opt/r9").is_dir(), reason="R10 isolated qualification mounts"
)
def test_recipe(client, monkeypatch, archive_rq_environment):
    from tests.nodb.test_forest_inputs import PINS, _source
    from wepppy.nodb.config_builder.disturbed_oss import installed
    from wepppy.nodb.core import Climate, Ron, Soils
    from wepppy.nodb.core import forest_inputs as job
    from wepppy.nodb.project_config_reader import project_config_manifest_payload
    from wepppy.project_config_serialization import parse_config_text

    http, _, path, redis = client
    monkeypatch.setattr(builder_routes, "Ron", Ron)
    for flag in ("BUILDER_WRITER", "READER"):
        monkeypatch.setenv("WEPPPY_PROJECT_CONFIG_" + flag + "_ENABLED", "true")
    recipe = installed()
    catalog = recipe.catalog
    from fastapi.testclient import TestClient

    http = TestClient(builder_routes.qualification_app(recipe))
    assert {"/api" + route.path for route in builder_routes.router.routes} == {
        API,
        API + "/create",
        API + "/validate",
    }
    state = http.app.state
    monkeypatch.setattr(
        state,
        "disturbed_oss",
        replace(recipe, inventory=replace(PINS, hill_metadata=PINS.watershed_metadata)),
        raising=False,
    )
    bad = http.get(API).json()
    assert "reason" in bad["disturbed_oss"]
    assert (
        http.post(
            API + "/validate",
            json=request_body(
                registry_revision=bad["registry_revision"], selections=selections()
            ),
        ).status_code
        == 200
    )
    state.disturbed_oss = recipe
    desc = http.get(API).json()
    assert len(desc["disturbed_oss"]["choices"]) == 3
    for change in (
        {"revision": "stale"},
        {"landuse": "forest"},
        {"provider": "bad"},
        {"observed_reconstruction": "prn"},
        {"preset": "../config"},
    ):
        assert (
            http.post(
                API + "/create",
                json=dict(_body(desc, **change), creation_idempotency_key="invalid"),
            ).status_code
            == 400
        )
    assert not redis.values
    results = []
    retrieved = []
    for i, (provider, choice) in enumerate(
        (p, c) for p in ("gridMET", "Daymet", "PRISM") for c in ("daily", "hourly")
    ):
        runid = f"r10-forest-{i}"
        wd = path / runid
        wd.mkdir()
        monkeypatch.setattr(
            builder_routes,
            "_create_run_dir",
            lambda email, rid=runid, dest=wd: (rid, str(dest)),
        )
        payload = _body(desc, provider=provider, observed_reconstruction=choice)
        response = http.post(API + "/validate", json=payload)
        assert response.status_code == 200, response.text
        assert response.json()["review"]["provider"] == provider
        payload["creation_idempotency_key"] = f"r10-local-project-choice-{i}"
        response = http.post(API + "/create", json=payload)
        assert response.status_code == 201, response.text
        assert http.post(API + "/create", json=payload).status_code == 200
        assert (
            project_config_manifest_payload(
                wd, "config.cfg", require_exact_digest=True
            )["selections"]["observed_reconstruction"]
            == choice
        )
        config = parse_config_text((wd / "config.cfg").read_text())
        assert config["landuse"]["mapping"] == "disturbed-oss-v1"
        assert config["climate"]["observed_reconstruction"] == choice
        climate = Climate.getInstance(str(wd))
        soils = Soils.getInstance(str(wd))
        assert climate.config_get_str("forest", "provider") == provider
        assert climate.project_config_status.manifest_valid
        assert climate.catalog_id == config["capabilities"]["climate_datasets"][0]
        mode = climate.climate_mode
        source = _source(climate, provider, False, configured=True)
        assert climate.climate_mode == mode
        admission = job.admit(climate, soils, PINS)
        dest = job.run(
            climate,
            soils,
            PINS,
            catalog,
            admission,
            threads=1,
            deadline=time.monotonic() + 180,
            cancelled=lambda: False,
        )
        current = job.verify_current(climate, soils, PINS)
        assert current.parent.parent == dest
        results.append(job.report(climate, soils, PINS))
        if provider == "gridMET":
            _lifecycle(wd, archive_rq_environment, PINS, catalog, results[-1])
        if choice == "hourly" and Path("/opt/air").is_dir():
            retrieved.append(_real_air(climate, soils, source, provider, PINS, catalog))
    if retrieved:
        assert len(retrieved) == 3
        Path("/opt/receipt/retrieved.json").write_text(json.dumps(retrieved, indent=2))
    Path("/opt/receipt/r10.json").write_text(json.dumps(results, indent=2))


def _lifecycle(wd, archive, pins, catalog, result):
    from types import SimpleNamespace

    from tests.weppcloud.routes.pure_controls.environment import _build_jinja_env
    from wepppy.cligen_selection import project_selection
    from wepppy.nodb.core import Climate, Landuse, Ron, Soils, Wepp
    from wepppy.nodb.core import forest_inputs as job
    from wepppy.nodb.mods.disturbed import Disturbed
    from wepppy.nodb.single_input_policy import require_wepp_input_policy
    from wepppy.rq.project_rq_fork import prepare_fork_run
    from wepppy.soils.forest_rs import evidence

    runner, base, _, _ = archive
    copy_id = "r10-copy-" + wd.name.split("-")[-1]
    fork = base / copy_id
    prepare_fork_run(
        wd.name,
        copy_id,
        undisturbify=False,
        status_channel="r10",
        publish_status=lambda *_: None,
        get_wd=lambda _: str(wd),
        get_primary_wd=lambda _: str(fork),
        wait_for_paths=lambda *a, **kw: None,
        ron_cls=Ron,
        disturbed_cls=Disturbed,
        landuse_cls=Landuse,
        soils_cls=Soils,
        initialize_ttl=None,
    )
    climate = Climate.getInstance(str(fork))
    soils = Soils.getInstance(str(fork))
    assert Path(climate.wd) == fork
    assert climate.forest_input_receipt == job.current(soils)
    with pytest.raises(ValueError, match="paired"):
        require_wepp_input_policy(Wepp.getInstance(str(fork)), binary="wepp_260430")
    with pytest.raises(ValueError, match="paired"):
        project_selection(climate)
    manifest = fork / "config-manifest.json"
    good = manifest.read_bytes()
    for key in ("revision", "wepp_binary", "cligen_binary"):
        altered = json.loads(good)
        altered["selections"][key] = "drift"
        evidence.publish(manifest, altered)
        with pytest.raises(ValueError, match="Stale"):
            job.admit(climate, soils, pins)
        manifest.write_bytes(good)
    ticket = job.admit(climate, soils, pins)
    published = job.run(
        climate,
        soils,
        pins,
        catalog,
        ticket,
        threads=1,
        deadline=time.monotonic() + 180,
        cancelled=lambda: False,
    )
    new = job.report(climate, soils, pins)
    assert published.name != result["generation"]
    assert {k: v for k, v in result.items() if k != "generation"} == {
        k: v for k, v in new.items() if k != "generation"
    }

    root = fork / "forest-inputs"
    source = fork / "forest-source"
    old = (root / "current").read_bytes()
    for target in (
        root / "current",
        source / "plan.json",
        published / "model",
        published / "soils",
    ):
        saved = target.with_name(target.name + "-real")
        target.rename(saved)
        target.symlink_to(saved)
        with pytest.raises(ValueError):
            job.report(climate, soils, pins)
        target.unlink()
        saved.rename(target)
    plan = job._read(source / "plan.json")
    plan["hills"]["1"][0]["weights_m2"] = {"61829": 100}
    evidence.publish(source / "plan.json", plan)
    evidence.publish(source / "survey.json", [job._read(Path("/opt/survey/61829"))])
    job.run(
        climate,
        soils,
        pins,
        catalog,
        job.admit(climate, soils, pins),
        threads=1,
        deadline=time.monotonic() + 180,
        cancelled=lambda: False,
    )
    revised = job.report(climate, soils, pins)
    (row,) = revised["ofes"]
    assert row["mukey"] == "61829" and row["rock_area_fraction"] == 0.70
    old = (root / "current").read_bytes()
    bad = job._read(source / "survey.json")
    bad[0]["counts"]["component"] += 1
    evidence.publish(source / "survey.json", bad)
    with pytest.raises(ValueError, match="incomplete survey projection"):
        job.run(
            climate,
            soils,
            pins,
            catalog,
            job.admit(climate, soils, pins),
            threads=1,
            deadline=time.monotonic() + 180,
            cancelled=lambda: False,
        )
    assert (root / "current").read_bytes() == old
    assert {job._read(p)["status"] for p in root.glob("attempts/*/state.json")} == {
        "completed",
        "failed",
    }
    evidence.publish(source / "survey.json", [job._read(Path("/opt/survey/61829"))])
    assert job.report(climate, soils, pins) == revised
    expected = job._files(root)
    cfg = fork / "config.cfg"
    original = cfg.read_bytes()
    runner.archive_rq(copy_id, comment="R10 paired records")
    zipped = next((fork / "archives").glob("*.zip"))
    cfg.write_bytes(
        original.replace(
            b'observed_reconstruction = "daily"', b'observed_reconstruction = ""'
        ).replace(
            b'observed_reconstruction = "hourly"', b'observed_reconstruction = ""'
        )
    )
    assert climate.config_get_str("forest", "provider")
    assert (
        not climate.project_config_status.manifest_valid
        or climate.project_config_status.warnings
    )
    with pytest.raises(ValueError):
        job.admit(climate, soils, pins)
    env = _build_jinja_env()
    env.globals.update(
        csrf_token=lambda: "csrf", controllers_gl_expected_build_id="test"
    )
    catalog = [
        {
            "catalog_id": climate.catalog_id,
            "label": "gridMET",
            "description": "Observed",
            "help_text": "Daily",
            "group": "Observed",
            "group_hint": "",
            "climate_mode": int(climate.climate_mode),
            "ui_exposed": True,
        }
    ]
    include = env.get_template("controls/climate_pure.htm").render(
        climate=climate, climate_catalog=catalog
    )
    assert 'id="climate_station_selection"' in include and "observed_gridmet" in include
    user = SimpleNamespace(is_authenticated=True)
    page = env.get_template("config_builder.htm").render(
        user=user,
        current_user=user,
        url_for=lambda endpoint, **kw: f"/{endpoint}/",
        static_url=lambda path: f"/static/{path}",
    )
    assert "data-oss" in page and "data-builder-create" in page
    (root / "current").unlink()
    runner.restore_archive_rq(copy_id, zipped.name)
    assert cfg.read_bytes() == original
    assert job._files(root) == expected
    assert job.current(climate)["passes"] == revised["hbp"]


def _real_air(climate, soils, source, provider, pins, catalog):
    """Rebuild the project from mapped daily inputs and archived ERA5-Land blocks."""
    from types import SimpleNamespace

    import pandas as pd
    import pyarrow.parquet as pq

    from wepppy.climates.forest_weather import stage_series
    from wepppy.nodb.core import forest_inputs as job
    from wepppy.soils.forest_rs import evidence

    frame = pq.read_table(source / "daily.parquet").to_pandas()
    frame.index = pd.to_datetime(frame.pop("date"))
    frame.rename(columns={"vp_pa": "vp(Pa)"}, inplace=True)
    mapping = {k: k for k in frame if k not in ["vp(Pa)", "vpdmin", "vpdmax"]}
    forcing = SimpleNamespace(
        frame=frame,
        source={"gridMET": "gridmet", "Daymet": "daymet", "PRISM": "prism800m"}[
            provider
        ],
        columns=mapping,
    )
    plan = job._read(source / "plan.json")
    plan["series"] = stage_series(
        source,
        {"center": forcing},
        {"center": source / "station.par"},
        {"center": [38.8939, -119.9953]},
        choice=climate.config_get_str("climate", "observed_reconstruction"),
        seed=climate.cligen_seed,
        revision="synthetic-R6",
        deficit_unit="hPa" if provider == "PRISM" else None,
        era5={
            "revision": "TVL-20261229",
            "sampling": "nearest",
            "cache": Path("/opt/air"),
            "utc_offset_minutes": -480,
        },
    )
    assert job._read(source / "donors.json")["requests"] == 0
    evidence.publish(source / "plan.json", plan)
    job.run(
        climate,
        soils,
        pins,
        catalog,
        job.admit(climate, soils, pins),
        threads=1,
        deadline=time.monotonic() + 180,
        cancelled=lambda: False,
    )
    return job.report(climate, soils, pins)
