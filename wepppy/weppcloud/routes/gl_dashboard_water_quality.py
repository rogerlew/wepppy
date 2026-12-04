"""Discover run-local chemistry on the existing authorized dashboard read path."""
import logging
from pathlib import Path

from wepppy.wepp.interchange.hill_chemistry import DATASET
from wepppy.weppcloud.routes._run_context import RunContext
from wepppy.weppcloud.utils.helpers import get_wd

LOGGER = logging.getLogger(__name__)


def water_quality_targets(ctx: RunContext, scenarios: list[dict[str, str]] | None, output_scope: str) -> list[str]:
    if output_scope != "baseline":
        return []
    base = Path(ctx.active_root)
    if ctx.pup_relpath:
        expected = Path(ctx.run_root) / "_pups" / ctx.pup_relpath
    elif ctx.runid.split(";;")[-2:-1] == ["omni"]:
        expected = Path(get_wd(ctx.runid, prefer_active=False, read_only=True))
    else:
        expected = base
    if expected != base:
        return []
    available = []
    for relative in ["", *(scenario["path"] for scenario in scenarios or [])]:
        source = base / relative / "wepp" / "output" / "interchange" / DATASET
        try:
            if source.is_file() and source.resolve() == source:
                available.append(relative)
        except (OSError, RuntimeError) as exc:
            LOGGER.warning("Could not inspect optional chemistry for %s, scenario %s: %s", ctx.runid, relative, exc)
    return available
