# Can Forest route an Omni contrast?

**Yes for whole hillslopes.** On 2026-12-19 UTC the vendored Linux 1.2.1 pair routed H1 from A and H2 from B into an empty directory. Each source was a separate complete hillslope batch. A third batch generated the same selection together. All 14 routed Parquet tables compared equal by PyArrow, including 365 event rows, two hillslope loss rows and 66 outlet timing rows. The two selected passes were byte-identical to the third batch's passes. No copied hillslope tables, reporting receipt, weighted reconstruction or new Rust command was needed at the destination.

| Hill 1 | Hill 2 | Average annual sediment discharge from outlet (tonne/yr) |
| --- | --- | ---: |
| A | A | 15.783423184 |
| A | B | 12.028358166 |
| B | B | 6.278415568 |
| Joint reference A | Joint reference B | 12.028358166 |

The test halves profile gradients to distinguish sources while keeping IDs, areas and climate fixed. It tests pass selection, not a real treatment response. A wrong H2 in slot 1 failed with HBP-E-014 before publishing. Disabling outlet timing left 13 routed tables. This is a direct CLI probe. No Omni request, NoDb publication, worker or new performance build was exercised.

## Reproduce

From WEPPpy at 234166eb12eebb79f1ebd862be747f43ee59d705, use the existing Python environment with PyArrow. Adjust the read-only Forest repository path if necessary. Each run extracts the committed example to new scratch. The script leaves the results there for inspection.

```bash
set -eu
scratch=$(mktemp -d)
echo "$scratch"
git -C /home/workdir/wepp-forest-rs archive ed4c4779eb63c1e8ded61b7debd0d4f094f7741d \
  examples/run-files examples/delicate-game tests/fixtures/channel-runon | tar -xf - -C "$scratch"
/workdir/wepppy/.venv/bin/python - "$scratch" <<'PY'
from hashlib import sha256
from pathlib import Path
import re
import subprocess
import sys
import pyarrow.parquet as pq

wd = Path(sys.argv[1]) / "examples/run-files"
router = Path("wepp_runner/bin/wepp_forest_rs_261219").resolve()
hill = router.with_name(router.name + "_hill")
digest = "fc8bf9b4b3bdd4b60fe52c89c1eeb4f74aae9a545658a862bb60aac8a6908406"
for exe in (router, hill):
    assert sha256(exe.read_bytes()).hexdigest() == digest

def launch(*args, failure=False):
    result = subprocess.run(args, cwd=wd, capture_output=True, text=True)
    if failure:
        assert result.returncode and "HBP-E-014" in result.stderr, result.stderr
    else:
        assert result.returncode == 0, result.stderr

slope = (wd.parent / "delicate-game/p1.slp").read_text()
(wd / "b.slp").write_text(re.sub(r", ([\d.]+)", lambda m: f", {float(m[1])/2:.5f}", slope))
template = (wd / "p1.run.toml").read_text()
for case, sources in (("A", "AA"), ("B", "BB"), ("joint", "AB")):
    for i, source in enumerate(sources, 1):
        cfg = template.replace("hillslope_id = 1", f"hillslope_id = {i}").replace("H1.hbp", f"H{i}.hbp")
        if source == "B":
            cfg = cfg.replace("../delicate-game/p1.slp", "b.slp")
        (wd / f"p{i}.run.toml").write_text(cfg)
    launch(hill, "hillslopes", case, "p1.run.toml", "p2.run.toml", "--threads", "2")

(wd / "pw0.str").write_text("99.1\n2 1 0 2 0 0 0 0 0 0\n")
(wd / "chan.inp").write_text("1 600\n0\n1\n3\n")
ws = (wd / "pw0.run.toml").read_text().split("[[inputs.hillslopes_block]]")[0]
for case, sources in (("control", "AA"), ("alternative", "BB"), ("mix", "AB"),
                      ("reference", ("joint", "joint")), ("standard", "AB"), ("bad", "AB")):
    cfg = ws
    for i, source in enumerate(sources, 1):
        slot = 2 if case == "bad" else i
        cfg += f'[[inputs.hillslopes_block]]\nhillslope_id = {i}\npass_file = "{source}/H{slot}.hbp"\n'
    cfg += '[outputs]\nformat = "parquet"\n'
    if case != "standard":
        cfg += "outlet_timing = true\n"
    (wd / f"{case}.toml").write_text(cfg)
    launch(router, "watershed", f"{case}.toml", case, "--threads", "2", failure=case == "bad")
    tables = wd / case / "interchange"
    if case == "bad":
        assert not list(tables.glob("*.parquet"))
        continue
    assert len(list(tables.glob("*.parquet"))) == (13 if case == "standard" else 14)
    rows = pq.read_table(tables / "loss_pw0.out.parquet").to_pylist()
    print(case, next(row for row in rows if "sediment discharge" in row["key"]))
for i, source in enumerate("AB", 1):
    assert (wd / source / f"H{i}.hbp").read_bytes() == (wd / "joint" / f"H{i}.hbp").read_bytes()
for table in (wd / "mix/interchange").glob("*.parquet"):
    assert pq.read_table(table).equals(pq.read_table(wd / "reference/interchange" / table.name)), table
    print(table.name, pq.ParquetFile(table).metadata.num_rows)
PY
```

## Upstream boundary

The watershed v1 input accepts explicit pass paths in each hillslopes_block. Forest owns pass decoding, hill ID and calendar consistency and routing. WEPPpy owns which project, mapping, source attempt and output directory the worker can use. The example uses sibling directories under a common scratch root. The application must derive authorized paths independently of user files.

The in-progress perf/hillslope-batch commit 8ca81f88827bdf85f587eb083812b6d4cf163009 changes ordered consolidation and private spill. It does not add an Omni interface. Recheck the released successor on this probe and on concurrent scenario batches with realistic disk and thread usage before adopting it. Keep that release qualification separate.

The 1.2.1 output choices in Forest docs/run-files/v1/watershed.md include outlet timing. There is no plot_pw0.txt option. A native plot equivalent would require a separate output decision. Forest docs/run-files/v1/reporting.md binds TotalWatSed3 to one generation. A future combined summary across several generations would need separate scientific design and qualification. Neither capability is necessary to route an ordinary contrast.
