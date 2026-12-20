"""Omni-specific boundaries around the existing Forest generation contract."""
from pathlib import Path
from types import SimpleNamespace

import pytest

from wepppy.nodb.mods.omni import omni_forest as native
from wepppy.nodb.mods.omni.omni_state_contrast_mixin import OmniStateContrastMixin


class Workspace(OmniStateContrastMixin):
    def __init__(self, root):
        self.wd = str(root)
        self.omni_dir = str(root / "omni")


@pytest.mark.parametrize("operation", ["skip", "stale", "build"])
def test_reject_redirect_before_mutation(tmp_path, operation):
    ws = Workspace(tmp_path)
    other = tmp_path / "other"
    target = other / "omni/contrasts/1"
    target.mkdir(parents=True)
    (target / "keep").touch()
    (tmp_path / "_pups").symlink_to(other)
    with pytest.raises(ValueError, match="Redirected"):
        if operation == "skip":
            ws._clean_contrast_run(1)
        elif operation == "stale":
            ws._clean_stale_contrast_runs([])
        else:
            ws._write_contrast_sidecar(1, {21: "H1"})
    assert (target / "keep").is_file()


def test_sidecar_never_writes_through_existing_link(tmp_path):
    ws = Workspace(tmp_path)
    other = tmp_path / "keep"
    other.write_text("original")
    path = Path(ws._contrast_sidecar_path(1))
    path.parent.mkdir(parents=True)
    path.symlink_to(other)
    ws._write_contrast_sidecar(1, {21: "H1"})
    assert other.read_text() == "original"
    assert ws._load_contrast_sidecar(1) == {"21": "H1"}
    path.write_text("21\tH1\n21\tH2\n")
    with pytest.raises(ValueError, match="duplicate"):
        ws._load_contrast_sidecar(1)


def test_selected_passes_only_in_translator_order(tmp_path, monkeypatch):
    sources, selected, mapping = {}, [], {}
    for hill, topaz in enumerate([31, 11], 1):
        root = tmp_path / str(hill)
        path = root / f"wepp/output/H{hill}.hbp"
        path.parent.mkdir(parents=True)
        path.write_bytes(b"pass")
        record = {"identities": {path.name: native.forest.file_identity(path)},
                  "hashes": {path.name: native.forest.digest(path)}}
        sources[root] = {"record": record}
        selected.append(path)
        mapping[str(topaz)] = str(path.with_suffix(""))
    with monkeypatch.context() as mp:
        mp.setattr(native.forest, "digest", lambda _: pytest.fail("rehash of unchanged pass"))
        assert list(native._selected_passes(dict(sorted(mapping.items())), sources, [31, 11])) == selected
    with pytest.raises(ValueError, match="Unexpected"):
        native._selected_passes(mapping, sources, [11, 31])
    with pytest.raises(ValueError, match="Incomplete"):
        native._selected_passes({}, sources, [31, 11])
    selected[0].write_bytes(b"changed")
    with pytest.raises(ValueError, match="Changed"):
        native._selected_passes(mapping, sources, [31, 11])


def test_stale_scenario_loss_does_not_prove_completion(tmp_path):
    omni = SimpleNamespace(wd=str(tmp_path), base_scenario="base", _normalize_scenario_key=str)
    child = native.child_root(tmp_path, "scenarios", "treatment")
    for root in (child, tmp_path):
        native.forest._state(root).parent.mkdir(parents=True)
        native.forest._write(native.forest._state(root), {"attempt": "one"})
    loss = child / "wepp/output/interchange/loss_pw0.out.parquet"
    loss.parent.mkdir(parents=True)
    loss.touch()
    assert not native.scenario_current(omni, "treatment", "base")
    receipt = dict(native.scenario_binding(omni, "base"), child=native.source_token(child))
    native.forest._write(child / "wepp/forest-scenario.json", receipt)
    assert native.scenario_current(omni, "treatment", "base")
    native.forest._write(native.forest._state(tmp_path), {"attempt": "two"})
    assert not native.scenario_current(omni, "treatment", "base")


def test_contrast_reuse_and_publication_cost(tmp_path, monkeypatch):
    from wepppy.nodb.mods.omni import omni as module

    ws = Workspace(tmp_path)
    ws.base_scenario = "base"
    ws._contrast_names = ["name"]
    ws._contrast_selection_mode = "cumulative"
    ws._contrast_scenario_keys = lambda _: ("base", "base")
    monkeypatch.setattr(Workspace, "getInstance", staticmethod(lambda _: ws), raising=False)
    state = native.forest._state(tmp_path)
    state.parent.mkdir()
    native.forest._write(state, {"attempt": "first"})
    ws._write_contrast_sidecar(1, {21: "H1"})
    root = native.child_root(tmp_path, "contrasts", "1")
    loss = root / "wepp/output/interchange/loss_pw0.out.parquet"
    loss.parent.mkdir(parents=True)
    loss.touch()
    (loss.parent / native.forest.DAILY).write_bytes(b"daily")
    runs = root / "wepp/runs"
    runs.mkdir()
    (runs / "pw0.run.toml").write_text(
        'schema = "wepp-forest-watershed-runfile-v1"\nyears = 1\n[[inputs.hillslopes_block]]\nhillslope_id = 1\n'
    )
    bound = native.binding(ws, 1, "name")
    entry = native.contrast_entry(ws, 1, "name", bound, root)
    assert not native.contrast_completed(root)
    native.publish_contrast(root, entry)
    from wepp_runner.forest_release import MODEL, MODEL_132, RELEASE_132, recorded_model
    assert recorded_model(loss.parent) == MODEL
    daily = loss.parent / native.forest.DAILY
    daily.write_bytes(b"changed")
    assert not native.contrast_completed(root)
    assert recorded_model(loss.parent) is None
    daily.write_bytes(b"daily")
    assert recorded_model(loss.parent) == MODEL
    import json
    import jsonpickle
    second = native.contrast_entry(ws, 1, "name", native.binding(ws, 1, "name"), root)
    raw = json.loads(jsonpickle.encode([entry, second]))
    assert raw[0]["model"] == raw[1]["model"] == MODEL
    ws._contrast_dependency_tree = {"name": entry}
    with monkeypatch.context() as mp:
        mp.setattr(module, "_hash_file_sha1", lambda _: pytest.fail("unchanged sidecar reread"))
        mp.setattr(native.forest, "_read", lambda _: pytest.fail("source scanned during status"))
        assert native.contrast_status(ws, 1, "name") == "up_to_date"
    ws._write_contrast_sidecar(1, {21: "H1"})
    assert native.contrast_status(ws, 1, "name") == "up_to_date"
    receipt = root / "wepp/forest-contrast.json"
    published = receipt.read_bytes()
    receipt.write_text("{}")
    assert not native.contrast_completed(root)
    assert native.contrast_status(ws, 1, "name") == "needs_run"
    receipt.write_bytes(published)
    ws._contrast_output_tcr_out = not bound["options"]["tcr_out"]
    assert native.contrast_status(ws, 1, "name") == "needs_run"
    ws._contrast_output_tcr_out = bound["options"]["tcr_out"]
    prior = dict(entry, forest=dict(bound, release=RELEASE_132))
    native.forest._write(receipt, prior)
    assert not native.contrast_completed(root)
    assert recorded_model(loss.parent) is None
    annual = loss.parent / native.forest.ANNUAL
    annual.write_bytes(b"annual")
    prior.update(model=MODEL_132, trace_threshold_kg=0,
                 routed={**entry["routed"], annual.name: native.forest.digest(annual)})
    native.forest._write(receipt, prior)
    ws._contrast_dependency_tree = {"name": prior}
    assert native.contrast_status(ws, 1, "name", historical=True) == "up_to_date"
    assert native.contrast_status(ws, 1, "name") == "needs_run"
    assert recorded_model(loss.parent) == MODEL_132
    annual.write_bytes(b"changed")
    assert native.contrast_status(ws, 1, "name", historical=True) == "needs_run"
    assert recorded_model(loss.parent) is None
    annual.unlink()
    legacy = dict(entry, forest=dict(bound, release=native.forest.PREVIOUS_RELEASE))
    native.forest._write(receipt, legacy)
    assert not native.contrast_completed(root)
    for key in ("model", "routed", "routed_identities", "trace_threshold_kg"):
        legacy.pop(key)
    native.forest._write(receipt, legacy)
    ws._contrast_dependency_tree = {"name": legacy}
    assert native.contrast_status(ws, 1, "name", historical=True) == "up_to_date"
    assert native.contrast_status(ws, 1, "name") == "needs_run"
    assert recorded_model(loss.parent) is None
    native.forest._write(state, {"attempt": "second"})
    assert native.contrast_status(ws, 1, "name", historical=True) == "needs_run"
    assert native.contrast_status(ws, 1, "name") == "needs_run"
    with pytest.raises(ValueError, match="changed"):
        native.contrast_entry(ws, 1, "name", bound, root)
