"""Creation-owned map reference definitions and their Ron snapshot."""
from copy import deepcopy
from pathlib import Path

import pytest

from wepppy.nodb import reference_overlays as refs
from wepppy.project_config_serialization import parse_config_text

pytestmark = pytest.mark.unit
PRESET = Path(__file__).resolve().parents[2] / "wepppy/nodb/configs/palouse-agriculture.cfg"
SOURCE = "map.overlay.caf-aec-2017"


def test_multiple_sources_round_trip_through_ron(tmp_path, monkeypatch):
    from wepppy.nodb.core.ron import Ron
    config = parse_config_text(PRESET.read_text())
    config["map"]["overlays"].append("second")
    config["map.overlay.second"] = dict(config[SOURCE], label="Second")
    layers = refs.resolve_reference_overlays(config)
    assert [layer["id"] for layer in layers] == ["caf-aec-2017", "second"]
    assert len(layers[0]["legend"]) == 10
    assert layers[0]["legend"][0] == {"label": "Stable Annual Crop", "color": "#247400"}
    Ron(str(tmp_path), "palouse-agriculture.cfg", initialize_components=False, reference_overlays=layers)
    monkeypatch.setattr(refs, "preset_reference_overlays", lambda _: pytest.fail("Read resolved a live config"))
    saved = Ron.load_detached(str(tmp_path))
    assert saved.reference_overlays == layers
    saved.reference_overlays.clear()
    assert saved.reference_overlays == layers


@pytest.mark.parametrize("key,value", [
    ("opacity", True), ("visible", 1), ("max_zoom", 31), ("type", "vector"),
    ("legend_labels", []), ("legend_colors", ["bad"]), ("label", " "),
    ("url", "https://example.org/{z}/{y}/{x}"),
    ("url", "https://tiles.arcgis.com/{x}/{x}/{z}"),
    ("credit_url", "javascript:alert(1)"),
])
def test_invalid_section(key, value):
    config = parse_config_text(PRESET.read_text())
    config[SOURCE][key] = value
    with pytest.raises(refs.OverlayConfigError, match=key):
        refs.resolve_reference_overlays(config)


def test_missing_empty_and_ambiguous():
    assert refs.resolve_reference_overlays({}) == refs.resolve_reference_overlays({"map": {"overlays": []}}) == []
    config = parse_config_text(PRESET.read_text())
    for other in ["caf-aec-2017", "missing", "second"]:
        bad = deepcopy(config)
        bad["map"]["overlays"].append(other)
        bad["map.overlay.second"] = bad[SOURCE]
        with pytest.raises(refs.OverlayConfigError):
            refs.resolve_reference_overlays(bad)


def test_later_preset_edits_only_affect_later_projects(tmp_path, monkeypatch):
    from wepppy.nodb.core.ron import Ron

    configs = tmp_path / "presets"
    configs.mkdir()
    preset = configs / PRESET.name
    original = PRESET.read_text()
    preset.write_text(original)
    monkeypatch.setattr(refs, "_CONFIG_ROOT", configs)
    previous, future = tmp_path / "previous", tmp_path / "future"
    for wd in (previous, future):
        wd.mkdir()
        Ron(str(wd), PRESET.name, initialize_components=False)
        preset.write_text(original.replace('label = "Agroecological classes (2017)"', 'label = "Updated"'))
    assert Ron.load_detached(str(previous)).reference_overlays[0]["label"] == "Agroecological classes (2017)"
    assert Ron.load_detached(str(future)).reference_overlays[0]["label"] == "Updated"
