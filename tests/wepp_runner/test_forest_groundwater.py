"""The staged groundwater adapter must never weaken ordinary Forest admission."""

import pytest

from wepp_runner import forest_groundwater as gw
from wepp_runner.channel_soil import generated_7778


def test_generated_channel_only_changes_footer():
    active = generated_7778(3, 0.0001, 2)
    free = generated_7778(3, 0.0001, 2, recharge=True)
    assert active.count("1 10000 0.0001\n") == 3
    assert active.replace("1 10000 0.0001\n", "0 0 0\n") == free
    assert free.count("200.0\t") == free.count("400\t") == 3


@pytest.mark.parametrize(
    "field,bad",
    [
        ("reach_id", True),
        ("reach_id", 2),
        ("shallow_turnover_days", 0.0),
        ("drainable_depth_m", float("inf")),
        ("local_return_fraction", 1.2),
        ("initial_shallow_fraction", -0.01),
        ("revision", 1),
    ],
)
def test_explicit_reaches(field, bad):
    r = {
        "reach_id": 1,
        "shallow_turnover_days": 10.0,
        "drainable_depth_m": 0.6,
        "local_return_fraction": 1.0,
        "initial_shallow_fraction": 0.0,
    }
    gw._parameters([r])
    with pytest.raises(ValueError):
        gw._parameters([r | {field: bad}])


def test_legacy_pack_migration():
    inputs = {"snow": {"ssd": 250.0}}
    gw._preserve_legacy_snow(inputs)
    assert inputs["snow"] == {
        "ssd": 250.0,
        "snowpack_model": "legacy_forest",
        "precipitation_phase": "legacy_rst",
    }
    current = {"snow": {"precipitation_phase": "harder_pomeroy_hourly"}}
    gw._preserve_legacy_snow(current)
    assert current == {"snow": {"precipitation_phase": "harder_pomeroy_hourly"}}


def test_shared_input_keeps_hill_restriction(tmp_path):
    """A channel and hill may refer to the same prepared material."""
    from wepp_runner.forest_controls import make_control, write_control

    root = tmp_path / "project" / "runs"
    root.mkdir(parents=True)
    for hill in (1, None):
        stem, control = make_control(
            years=1, options={}, hill=hill, ids=(1,), hourly=True
        )
        control["inputs"]["soil"] = "both.sol"
        write_control(root, stem, control)
        for val in control["inputs"].values():
            if isinstance(val, str):
                (root / val).touch()
    (root / "both.sol").write_text(generated_7778(1, 1e-6, 19.0))
    staged = tmp_path / "staged"
    files, net, _ = gw._stage(
        root,
        staged,
        reaches=[
            {
                "reach_id": 1,
                "initial_shallow_fraction": 0.0,
                "shallow_turnover_days": 10.0,
                "drainable_depth_m": 0.6,
                "local_return_fraction": 0.8,
            }
        ],
        generated_bed=(1e-6, 19.0),
    )
    assert files[1]["soil"].read_bytes() == (root / "both.sol").read_bytes()
    assert (staged / net["inputs"]["soil"]).read_text().endswith("0 0 0\n")
    (root / "pw0.chn").write_text("99.1\n1\n")
    _, net, channel = gw._stage(root, tmp_path / "default", generated_bed=(1e-6, 19.0))
    assert "reaches" not in channel
    assert channel["schema"] == "wepp-forest-channel-groundwater-v2"
    assert "aquifer" not in net["inputs"]
    assert net["schema"] == "wepp-forest-watershed-runfile-v3"
    assert "precipitation_phase" not in net["inputs"].get("snow", {})
    with pytest.raises(ValueError, match="Missing"):
        gw._parameters([])
