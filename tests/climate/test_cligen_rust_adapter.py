"""Exercise supervision on the real released process and deliberate handoff faults."""
from datetime import date, timedelta
import json
from pathlib import Path

import pytest

from wepppy.climates.cligen import rust_adapter as adapter, rust_release

pytestmark = pytest.mark.integration


@pytest.fixture
def build(tmp_path):
    root = tmp_path / "build"
    root.mkdir()
    binary = rust_release.verify_pair(rust_release._CHECKOUT, protected=False)
    with adapter.build_scope(adapter.RustBuild(binary, root, False, 0)):
        yield root


STATION = Path(adapter.__file__).parent / "2015_par_files/or354811.par"


def test_timeout_reaps_separate_attempts(build, tmp_path):
    output = tmp_path / "wepp.cli"
    output.write_bytes(b"prior")
    with pytest.raises(TimeoutError, match="2 attempts"):
        adapter.generate(tmp_path, STATION, output.name, burn=0, years=30, timeout=0.00001, retries=1)
    records = [json.loads(p.read_bytes()) for p in build.glob("series-*/status.json")]
    assert sorted(r["attempt"] for r in records) == [1, 2]
    assert all(r["state"] == "timed_out" for r in records)
    assert output.read_bytes() == b"prior"


def test_reject_link_and_traversal(build, tmp_path):
    with pytest.raises(ValueError, match="local"):
        adapter.generate(tmp_path, STATION, "../other.cli", burn=0, years=1)
    link = tmp_path / "link.par"
    link.symlink_to(STATION)
    with pytest.raises(ValueError, match="regular"):
        adapter.generate(tmp_path, link, "wepp.cli", burn=0, years=1)
    assert not (tmp_path / "wepp.cli").exists()


def test_repeatable_max_burn(build, tmp_path):
    for _ in range(2):
        adapter.generate(tmp_path, STATION, "wepp.cli", burn=99999, years=1)
    records = [json.loads(p.read_bytes()) for p in build.glob("series-*/status.json")]
    assert len(records) == 2 and records[0] == records[1]
    assert records[0]["effective_burn"] == 99999


@pytest.mark.parametrize("silent", [False, True])
def test_observed_exhaustion(build, tmp_path, monkeypatch, silent):
    prn = tmp_path / "station.prn"
    days = [date(2019, 1, 1) + timedelta(days=i) for i in range(365)]
    prn.write_text("".join(f"{d.month} {d.day} 2019 {i % 13 if i % 4 == 0 else 0} 65 47\n"
                           for i, d in enumerate(days)))
    execute = adapter._execute

    def inject_exhaustion(*args):
        execute(*args)
        quality = args[1] / "weather.cli.quality.json"
        report = json.loads(quality.read_bytes())
        report["process"]["cap_give_ups"] = 1
        quality.write_text(json.dumps(report))

    monkeypatch.setattr(adapter, "_execute", inject_exhaustion)
    if silent:
        assert adapter.generate(tmp_path, STATION, "wepp.cli", burn=0, prn=prn, silent=True)
    else:
        with pytest.raises(RuntimeError, match="quality guard"):
            adapter.generate(tmp_path, STATION, "wepp.cli", burn=0, prn=prn)
    assert (tmp_path / "wepp.cli").exists() == silent
    receipt, = build.glob("series-*/status.json")
    assert json.loads(receipt.read_bytes())["exhausted"]
