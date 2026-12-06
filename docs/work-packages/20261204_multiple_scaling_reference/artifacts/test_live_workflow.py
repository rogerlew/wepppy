"""Opt-in qualification with live PRISM, Redis/RQ, NoDb and the native WEPP model."""
import hashlib
import json
from urllib.parse import urldefrag
from bs4 import BeautifulSoup
from pathlib import Path
import shutil
import subprocess
from types import SimpleNamespace
from uuid import uuid4

import pandas as pd
import redis
from fastapi.testclient import TestClient
from rq import Queue, SimpleWorker
from rq.job import Job

from wepppy.config.redis_settings import RedisDB, redis_connection_kwargs
from wepppy.microservices import rq_engine
from wepppy.microservices.rq_engine import upload_climate_routes as uploads
from wepppy.nodb.core import Climate, Ron, Watershed, Wepp
from wepppy.nodb.core.climate import ClimateSpatialMode
from wepppy.rq import project_rq
from wepppy.weppcloud.utils import helpers as run_paths
from wepppy.rq.job_info import get_wepppy_rq_job_status


def test_live_workflow(tmp_path, monkeypatch):
    root = Path(__file__).resolve().parents[4]
    fixture = root / "tests/wepp_runner/fixtures/hillslope_smoke/runs"
    runid = "reference-" + uuid4().hex
    wd = tmp_path / runid
    wd.mkdir()
    cfg = "disturbed9002-wbt-mofe.cfg"
    ron = Ron(str(wd), cfg, initialize_components=False)
    ron.set_map([-105.76, 40.20, -105.75, 40.21], [-105.755, 40.205], 12)
    watershed = Watershed(str(wd), cfg)
    with watershed.locked():
        watershed._centroid = (-105.755, 40.205)
        watershed._subs_summary = {"11": None}
    records = pd.DataFrame({"topaz_id": [11], "centroid_lon": [-105.752], "centroid_lat": [40.207]})
    (wd / "watershed").mkdir(exist_ok=True)
    records.to_parquet(wd / "watershed/hillslopes.parquet")
    climate = Climate(str(wd), cfg)
    climate.climate_spatialmode = ClimateSpatialMode.Multiple
    wepp = Wepp(str(wd), cfg)
    runs = Path(wepp.runs_dir)
    shutil.copytree(fixture, runs, dirs_exist_ok=True)
    (runs.parent / "output").mkdir(exist_ok=True)
    cli = (fixture / "p1.cli").read_bytes()
    # Isolate only the admission identity, temporary run lookup, queue and unrelated NOAA service.
    monkeypatch.setattr(uploads, "require_jwt", lambda *a, **k: {})
    monkeypatch.setattr(uploads, "authorize_run_access", lambda *a: None)
    for module in (uploads, project_rq, run_paths):
        monkeypatch.setattr(module, "get_wd", lambda *a: str(wd))
    monkeypatch.setattr(Climate, "_download_noaa_atlas14_intensity", lambda self: None)
    connection = redis.Redis(**redis_connection_kwargs(RedisDB.RQ))
    queue = Queue(runid, connection=connection)
    monkeypatch.setattr(uploads, "Queue", lambda **kwargs: queue)
    evidence = []
    jobs = []
    try:
        with TestClient(rq_engine.app) as client:
            for choice in ("watershed_centroid", "climate_file_location", "invalid_station", None):
                data = {} if choice is None else {"multiple_scaling_reference_location": (
                    "climate_file_location" if choice == "invalid_station" else choice), "climate_spatialmode": "1"}
                content = cli.replace(b"-105.83", b"-205.83", 1) if choice == "invalid_station" else cli
                before = (wd / "climate.nodb").read_bytes()
                response = client.post(f"/api/runs/{runid}/cfg/tasks/upload-cli/", data=data,
                                       files={"input_upload_cli": ("grand-lake.cli", content)})
                assert response.status_code == 200, response.text
                job = Job.fetch(response.json()["job_id"], connection=connection)
                jobs.append(job)
                SimpleWorker([queue], connection=connection).work(burst=True, max_jobs=1, logging_level="WARNING")
                status = get_wepppy_rq_job_status(job.id)["status"]
                if choice == "invalid_station":
                    assert status == "failed", status
                    assert (wd / "climate.nodb").read_bytes() == before
                    assert (wd / "climate/grand-lake.cli").read_bytes() == cli
                    assert hashlib.sha256((wd / "climate/_11.cli").read_bytes()).hexdigest() == evidence[-1]["sha"]
                    continue
                assert status == "finished", job.exc_info
                accepted = Climate.load_detached(str(wd))
                assert accepted.multiple_scaling_reference_location == (choice or "watershed_centroid")
                from flask import render_template
                from wepppy.weppcloud.app import app
                with app.test_request_context(f"/runs/{runid}/cfg/"):
                    common = dict(runid=runid, config="cfg", ron=ron, climate=accepted)
                    control = render_template("controls/climate_pure.htm", **common)
                    soup = BeautifulSoup(control, "html.parser")
                    field = soup.select_one("#multiple_scaling_reference_location")
                    assert field.select_one("option[selected]")["value"] == accepted.multiple_scaling_reference_location
                    href = field.find_parent("section").a["href"]
                    page_path, section = urldefrag(href)
                    guide = app.test_client().get(page_path.removeprefix(app.config["APPLICATION_ROOT"]), follow_redirects=True)
                    assert guide.status_code == 200 and BeautifulSoup(guide.data, "html.parser").find(id=section)
                    report_html = render_template(
                        "reports/climate.htm", station_meta=accepted.climatestation_meta,
                        mean=lambda seq: sum(seq) / len(seq), unitizer=lambda value, unit: str(value),
                        unitizer_units=lambda unit: unit, **common)
                    assert accepted.multiple_scaling_summary in BeautifulSoup(report_html, "html.parser").get_text()
                wepp._prep_climates(SimpleNamespace(wepp=lambda top: 1))
                assert (runs / "p1.cli").read_bytes() == (wd / "climate/_11.cli").read_bytes()
                with (runs / "p1.run").open() as stream:
                    result = subprocess.run([str(root / "wepp_runner/bin/wepp_260803_hill")],
                                            cwd=runs, stdin=stream, capture_output=True, check=True)
                assert b"WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" in result.stdout
                water = (runs.parent / "output/H1.wat.dat").read_bytes()
                report = json.loads((wd / "climate/multiple-scaling-reference.json").read_text())
                evidence.append(dict(choice=choice, job=job.id, point=report["coordinates"],
                                     summary=accepted.multiple_scaling_summary,
                                     sha=hashlib.sha256((runs / "p1.cli").read_bytes()).hexdigest(),
                                     water_sha=hashlib.sha256(water).hexdigest()))
        assert evidence[0]["sha"] == evidence[2]["sha"] != evidence[1]["sha"]
        assert evidence[0]["water_sha"] == evidence[2]["water_sha"] != evidence[1]["water_sha"]
        print("QUALIFICATION", json.dumps(evidence))
    finally:
        for job in jobs:
            job.delete()
        queue.delete()
