"""R9 admission and project artifact tests. Manual matrix requires the pinned fixtures."""

import json
import math
import shutil
import time
import tomllib
from dataclasses import replace
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from tests.nodb.test_climate_catalog import climate_factory as climate_factory  # noqa: PLC0414
from wepp_runner.forest_release import digest
from wepppy.cligen_selection import project_selection
from wepppy.forest_inventory import pinned
from wepppy.nodb.core import Soils
from wepppy.nodb.core import forest_inputs as job
from wepppy.soils.forest_rs import evidence, project

pytestmark = pytest.mark.integration
ROOT = Path("/opt/r9")
PINS = pinned()
PAIR = PINS.forest


def _controllers(factory, choice):
    climate = factory(cligen_db="2015", mods=["disturbed"])
    path = Path(climate.wd)
    with (path / "0.cfg").open("a") as stream:
        stream.write(
            'cligen_binary = "cligen-rs-6.0.1"\ncligen_observed_input = "parquet"\n'
            f'observed_reconstruction = "{choice}"\n'
            '[soils]\nproducer = "forest_rs"\n'
            "[config]\nflattened = true\nschema_version = 1\nresolver_version = 1\n"
        )
    return climate, Soils(str(path), "0.cfg")


def test_reserved_route(climate_factory, monkeypatch):
    monkeypatch.setenv("WEPPPY_PROJECT_CONFIG_READER_ENABLED", "true")
    climate, soils = _controllers(climate_factory, "daily")
    assert climate.forest_input_receipt is soils.forest_input_receipt is None
    with pytest.raises(ValueError, match="paired"):
        project_selection(climate)
    assert (
        job._read_selection(climate, paired=True)["observed_reconstruction"] == "daily"
    )


def test_mapping():
    mapping = json.loads(project.MAPPING.read_bytes())
    assert digest(project.MAPPING) == PINS.mapping_sha
    for key in ("31", "41", "42", "43", "998"):
        assert (
            project.assignment(
                {"selected": key, "effective": key, "authority": "manual"}, mapping
            )
            == mapping[key]["DisturbedClass"]
        )
    assert (
        project.assignment(
            {"selected": "31", "effective": "998", "authority": "armored_bare"}, mapping
        )
        == "armored bare"
    )
    for key, authority in [("42", "armored_bare"), ("31", "manual")]:
        with pytest.raises(ValueError):
            project.assignment(
                {"selected": key, "effective": "998", "authority": authority}, mapping
            )


def _source(climate, provider, distributed, *, configured=False):
    from wepppy.nodb.core.climate import ClimateMode, ClimateSpatialMode

    with climate.locked():
        if not configured:
            climate._climate_mode = {
                "gridMET": ClimateMode.GridMetPRISM,
                "PRISM": ClimateMode.Prism800m,
                "Daymet": ClimateMode.Observed,
            }[provider]
        climate._climate_spatialmode = (
            ClimateSpatialMode.Multiple if distributed else ClimateSpatialMode.Single
        )
        climate._cligen_seed_override = 17
        climate._observed_start_year = 2019
        climate._observed_end_year = 2020
    source = Path(climate.wd) / "forest-source"
    source.mkdir()
    examples = Path("/opt/examples")
    for folder, names in [
        ("run-files", ["chan.inp", "pw0.chn", "pw0.str", "pw0.slp"]),
        ("delicate-game", ["p1.man", "p1.slp", "pmetpara.txt"]),
    ]:
        for name in names:
            shutil.copyfile(examples / folder / name, source / name)
    from wepp_runner.channel_soil import generated_7778

    (source / "pw0.sol").write_text(generated_7778(1, 1e-6, 19.0, recharge=True))
    shutil.copyfile("/opt/channel/channel.man", source / "pw0.man")
    shutil.copyfile(
        "wepppy/nodb/mods/disturbed/data/disturbed_land_soil_lookup.csv",
        source / "lookup.csv",
    )
    survey = Path("/opt/survey")
    shutil.copyfile(survey / "metadata.json", source / "metadata.json")
    evidence.publish(
        source / "survey.json", [job._read(survey / k) for k in ("61857", "61825")]
    )
    root = Path("/opt/r6") / provider / "v3"
    shutil.copyfile(root / "station.par", source / "station.par")
    d = pq.read_table(root / "daily.prn.parquet")
    names = {
        "day": "date",
        "rain": "precip_mm",
        "low": "tmin_c",
        "high": "tmax_c",
        "dew": "tdew_c",
        "measured": "source_observed",
        "vp": "vp_pa",
        "rh_lo": "rhmin_pct",
        "rh_hi": "rhmax_pct",
    }
    d = d.rename_columns([names[k] for k in d.column_names])
    if provider == "PRISM":
        d = d.drop(["rhmin_pct", "rhmax_pct"])
        d = d.append_column("vpdmin", pa.array([0.5, 1.0, 3.0] + [0.5] * (len(d) - 3)))
        d = d.append_column("vpdmax", pa.array([3.0, 15.0, 1.0] + [3.0] * (len(d) - 3)))
    pq.write_table(d, source / "daily.parquet")
    donor = pq.read_table(root / "hourly.parquet").select(["start", "air"])
    pq.write_table(
        donor.rename_columns(["timestamp_utc", "t2m_k"]), source / "hourly.parquet"
    )
    plane = {
        "area_m2": 100,
        "weights_m2": {"61857": 75, "61825": 25},
        "selected": "42",
        "effective": "42",
        "authority": "landcover",
    }
    series = {
        "source": provider,
        "daily": "daily.parquet",
        "hourly": "hourly.parquet",
        "station": "station.par",
        "burn": 17,
        "utc_offset_minutes": -480,
        "deficit_unit": "hPa" if provider == "PRISM" else None,
    }
    plan = {
        "catalog": PINS.catalog,
        "raster_sha256": evidence.digest("synthetic R6 footprints"),
        "saturation": 0.75,
        "frost": True,
        "hills": {"1": [plane]},
        "series": {"center": series},
        "bindings": {"p1": "center", "pw0": "center"},
    }
    if distributed:
        plan["bindings"]["p1"] = "hill"
        # Separate synthetic cell. Keep the same station, RNG and precipitation.
        hill = d
        for k in ("tmin_c", "tmax_c"):
            hill = hill.set_column(
                hill.column_names.index(k),
                k,
                pa.array([v + 0.5 for v in hill[k].to_pylist()]),
            )
        pq.write_table(hill, source / "hill.parquet")
        plan["series"]["hill"] = dict(series, daily="hill.parquet")
    evidence.publish(source / "plan.json", plan)
    return source


@pytest.mark.slow
@pytest.mark.skipif(not ROOT.is_dir(), reason="manual R9 offline fixture mounts")
def test_qualification(climate_factory, monkeypatch):
    monkeypatch.setenv("WEPPPY_PROJECT_CONFIG_READER_ENABLED", "true")
    PINS.verify("daily", "gridMET")
    from wepppy.nodb.config_builder.disturbed_oss import installed

    catalog = installed().catalog
    assert catalog[1] == PINS.catalog
    results = []
    for provider in ["gridMET", "Daymet", "PRISM"]:
        for distributed in [False, True]:
            daily = {}
            for choice in ["daily", "hourly"]:
                climate, soils = _controllers(climate_factory, choice)
                source = _source(climate, provider, distributed)

                def execute(
                    submission, cancelled=lambda: False, climate=climate, soils=soils
                ):
                    return job.run(
                        climate,
                        soils,
                        PINS,
                        catalog,
                        submission,
                        threads=1,
                        deadline=time.monotonic() + 180,
                        cancelled=cancelled,
                    )

                admitted = job.admit(climate, soils, PINS)
                dest = execute(admitted)
                receipt = climate.forest_input_receipt
                assert receipt == soils.forest_input_receipt
                run = job.verify_current(climate, soils, PINS)
                for stem, name in receipt["bindings"].items():
                    deck = tomllib.loads(
                        (run / "runs" / (stem + ".run.toml")).read_text()
                    )
                    inputs = deck["inputs"]
                    assert (
                        inputs["climate"] == name + ".cli.parquet"
                        and "hourly_temperature" not in inputs
                    )
                    q = pq.read_table(run / "runs" / inputs["climate"])
                    assert len(q) == 731
                    if name == "center":
                        version = "v2" if choice == "daily" else "v3"
                        ref = pq.read_table(
                            Path("/opt/r6") / provider / version / "site.cli.parquet"
                        )
                        assert ref.drop(["run_id"]).equals(q.drop(["run_id"]))
                    if choice == "daily":
                        daily[stem] = q
                    else:
                        exclude = ["run_id", "generation_profile"]
                        assert (
                            daily[stem]
                            .drop(exclude)
                            .equals(q.drop(exclude + ["hourly_air_c"]))
                        )
                        for row in q.select(
                            ["tmin_c", "tmax_c", "hourly_air_c"]
                        ).to_pylist():
                            assert min(row["hourly_air_c"]) == pytest.approx(
                                row["tmin_c"], abs=1e-5
                            )
                            assert max(row["hourly_air_c"]) == pytest.approx(
                                row["tmax_c"], abs=1e-5
                            )
                assert daily["p1"].equals(daily["pw0"]) is not distributed
                index = pq.read_table(dest / "soils/soils.parquet").to_pylist()[0]
                assert index["rock_area_fraction"] == 0.05
                assert index["soil_sha256"] == digest(run / "runs/p1.soil.yaml")
                summary = job._read(run / "output/groundwater-summary.json")
                results.append(
                    {
                        "provider": provider,
                        "distributed": distributed,
                        "choice": choice,
                        "gauge_m3": summary["gauge_m3"],
                        "sediment_kg": summary["sediment_kg"],
                        "hbp": receipt["passes"]["H1.hbp"],
                        "soil": index["soil_sha256"],
                        "output": evidence.digest(receipt["outputs"]),
                        "climate": receipt["weather"]["center"]["climate_sha256"],
                    }
                )
                print(provider, choice, distributed, summary["gauge_m3"], flush=True)
    _rebuild(climate_factory, climate, soils, source, dest, receipt, execute)
    evidence.publish(Path("/opt/receipt/results.json"), results)


def _rebuild(factory, climate, soils, source, dest, receipt, execute):
    def admit():
        return job.admit(climate, soils, PINS)

    ticket = admit()
    with pytest.raises(ValueError, match="stale"):
        execute(ticket, lambda: True)
    fork, _ = _controllers(factory, "hourly")
    shutil.copytree(dest.parent, Path(fork.wd) / "forest-inputs")
    assert fork.forest_input_receipt == receipt
    with pytest.raises(ValueError):
        replace(PINS, hill_metadata="0" * 64).verify("hourly", "PRISM")
    plan = job._read(source / "plan.json")
    path = source / "plan.json"
    plan["hills"]["1"][0].update(authority="manual")
    evidence.publish(path, plan)
    with pytest.raises(ValueError, match="stale"):
        execute(ticket)
    with pytest.raises(ValueError, match="Stale"):
        job.verify_current(climate, soils, PINS)
    assert climate.forest_input_receipt == receipt
    plan["hills"]["1"][0].update(authority="landcover")
    evidence.publish(path, plan)
    new = execute(admit())
    assert new != dest
    latest = climate.forest_input_receipt
    for field in ("staged", "soils", "passes", "outputs"):
        assert latest[field] == receipt[field], field
    assert fork.forest_input_receipt == receipt
    (new / "model" / latest["model"] / "runs/center.cli.parquet").write_bytes(b"stale")
    with pytest.raises(ValueError, match="Damaged"):
        job.verify_current(climate, soils, PINS)
    # A supplemental real geometry, with a synthetic five-OFE soil sequence.
    if Path("/opt/r8-793").is_dir():
        for name, target in [
            ("p793.man", "p1.man"),
            ("p793.slp", "p1.slp"),
            ("frost.txt", "frost.txt"),
        ]:
            shutil.copyfile(Path("/opt/r8-793") / name, source / target)
        survey = Path("/opt/survey")
        plane = plan["hills"]["1"][0]
        keys = ["61857", "61825", "61858", "61857", "61825"]
        plan["hills"]["1"] = [
            dict(plane, area_m2=170.6 * 55.12, weights_m2={k: 170.6 * 55.12})
            for k in keys
        ]
        evidence.publish(path, plan)
        evidence.publish(
            source / "survey.json", [job._read(survey / k) for k in sorted(set(keys))]
        )
        multi = execute(admit())
        table = pq.read_table(multi / "soils/soils.parquet")
        assert table["mukey"].to_pylist() == keys
        multi_run = job.verify_current(climate, soils, PINS)
        evidence.publish(
            Path("/opt/receipt/multi.json"),
            {
                "fractions": table["rock_area_fraction"].to_pylist(),
                "keys": keys,
                "gauge": job._read(multi_run / "output/groundwater-summary.json"),
                "soil_sha256": digest(multi_run / "runs/p1.soil.yaml"),
                "hbp_sha256": digest(multi_run / "passes/H1.hbp"),
            },
        )
        plan["hills"]["1"][0]["weights_m2"] = {"61829": 170.6 * 55.12}
        evidence.publish(path, plan)
        evidence.publish(
            source / "survey.json",
            [job._read(survey / k) for k in sorted(set(keys + ["61829"]))],
        )
        revised = execute(admit())
        assert (
            pq.read_table(revised / "soils/soils.parquet")["rock_area_fraction"][
                0
            ].as_py()
            == pytest.approx(0.70, abs=math.ulp(0.70))
        )
        blocked = climate.forest_input_receipt
        evidence.publish(source / "survey.json", [job._read(survey / "61829")])
        with pytest.raises(ValueError, match="Survey keys differ"):
            execute(admit())
        assert climate.forest_input_receipt == blocked
