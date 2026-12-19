"""Restored inode identities preserve the original receipt comparisons."""
import json

import pytest

from wepp_runner.wepp_rs_runner import file_identity
from wepppy.rq._archive_forest_receipts import archive_identity, rebind_restored_forest


def _write(path, value):
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(json.dumps(value))


@pytest.mark.parametrize("stale", [None, "generation", "loss", "parent", "old_zip"])
def test_restore_preserves_freshness(tmp_path, stale):
    scenario = tmp_path / "_pups/omni/scenarios/burn"
    contrast = tmp_path / "_pups/omni/contrasts/1"
    base = tmp_path / "wepp/forest-generation.json"
    child = scenario / "wepp/forest-generation.json"
    loss = contrast / "wepp/output/interchange/loss_pw0.out.parquet"
    sidecar = tmp_path / "omni/contrasts/contrast_00001.tsv"
    for path in (base, child, loss, sidecar):
        _write(path, "example")

    scenario_record = child.with_name("forest-scenario.json")
    _write(scenario_record, {"baseline": file_identity(base), "source": file_identity(base),
                             "child": file_identity(child)})
    bound = {"name": "pair", "index": 1, "sources": {"base": file_identity(base),
                                                     "burn": file_identity(child)}}
    saved = {"loss": file_identity(loss), "forest": bound, "sidecar_identity": file_identity(sidecar)}
    contrast_record = contrast / "wepp/forest-contrast.json"
    _write(contrast_record, saved)
    tree = {"pair": saved if stale != "parent" else {}}
    nodb = tmp_path / "omni.nodb"
    _write(nodb, {"py/state": {"wd": str(tmp_path), "_contrast_dependency_tree": tree}})
    nodb.chmod(0o640)

    if stale == "generation":
        child.write_text("superseded generation")
    if stale == "loss":
        loss.write_text("superseded loss")
    comments = {}
    for path in (base, child, loss, sidecar):
        name = path.relative_to(tmp_path).as_posix()
        comments[name] = archive_identity(tmp_path, name)
        assert comments[name]
        replacement = path.with_suffix(".restored")
        replacement.write_bytes(path.read_bytes())
        replacement.replace(path)
    if stale == "old_zip":
        comments = {}
    rebind_restored_forest(tmp_path, comments)
    restored = json.loads(contrast_record.read_bytes())
    parent_entry = json.loads(nodb.read_bytes())["py/state"]["_contrast_dependency_tree"]["pair"]
    scenario_current = json.loads(scenario_record.read_bytes()) == {
        "baseline": file_identity(base), "source": file_identity(base), "child": file_identity(child)}
    assert scenario_current == (stale not in ("generation", "old_zip"))
    if stale:
        assert restored == saved and parent_entry == tree["pair"]
    else:
        assert restored == parent_entry
        assert restored["forest"]["sources"] == {"base": file_identity(base), "burn": file_identity(child)}
        assert restored["loss"] == file_identity(loss)
        assert restored["sidecar_identity"] == file_identity(sidecar)
    assert nodb.stat().st_mode & 0o777 == 0o640


def test_archive_leaves_unrelated_members_untagged(tmp_path):
    for name in ("other/wepp/forest-generation.json", "_pups/omni/scenarios/../wepp/forest-generation.json",
                 "wepp/output/interchange/loss_pw0.out.parquet", "wepp/runs/p1.run.toml"):
        assert archive_identity(tmp_path, name) == b""
