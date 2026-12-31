"""Isolated GW3 checks. Cross-repository pass cases run from Forest-RS."""

from pathlib import Path

import pytest

from wepp_runner import forest_recharge as gw


def test_reject_missing_or_ambiguous_capabilities():
    support = {"hbp_read_profiles": [gw.PROFILE], "recharge_schemas": gw.SCHEMAS}
    gw._require("reader", support, "hbp_read_profiles", ("projection",))
    for profile in (
        None,
        {},
        dict(gw.PROFILE, day_minor=False),
        dict(gw.PROFILE, alias=True),
    ):
        with pytest.raises(ValueError, match="Install matching"):
            gw._require(
                "reader",
                dict(support, hbp_read_profiles=[profile]),
                "hbp_read_profiles",
                ("projection",),
            )


def test_launch_key_tracks_material_and_writer_bytes(tmp_path: Path):
    writer = tmp_path / "writer"
    writer.write_bytes(b"binary A")
    run = tmp_path / "p1.run.toml"
    run.write_bytes(b"run")
    soil = tmp_path / "p1.sol"
    soil.write_bytes(b"soil A")
    inputs = {1: {"soil": soil, "run": run}}
    launch = gw.HillInputs.resolve(2023, 2, writer, inputs)
    assert launch == gw.HillInputs.resolve(
        2023, 2, writer, {1: {"run": run, "soil": soil}}
    )
    assert launch != gw.HillInputs.resolve(2024, 2, writer, inputs)
    soil.write_bytes(b"soil B")
    modified = gw.HillInputs.resolve(2023, 2, writer, inputs)
    assert modified != launch
    writer.write_bytes(b"binary B")
    assert modified != gw.HillInputs.resolve(2023, 2, writer, inputs)
    with pytest.raises(ValueError, match="complete hill set"):
        gw.HillInputs.resolve(2023, 2, writer, {2: inputs[1]})


@pytest.mark.parametrize(
    "role,old",
    [
        ("watershed", "wepp-forest-watershed-runfile-v2"),
        ("channel", "wepp-forest-channel-groundwater-v1"),
        ("gauge", "wepp-forest-gauge-groundwater-v1"),
        ("interval", "wepp-forest-gauge-interval-v1"),
        ("restart", "wepp-forest-recharge-restart-v1"),
    ],
)
def test_retired_returning_aquifer_rejected_before_routing(role, old):
    writer = {"hbp_write_profiles": [gw.PROFILE], "recharge_schemas": gw.SCHEMAS}
    stale = {"hbp_read_profiles": [gw.PROFILE], "recharge_schemas": gw.SCHEMAS | {role: old}}
    with pytest.raises(ValueError, match="watershed requires"):
        gw.preflight(
            writer=writer, writer_sidecar=writer, router=stale, router_sidecar=stale,
            extension=None,
        )
