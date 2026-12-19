"""Discover run-local chemistry on the existing authorized dashboard read path."""
import logging
import pyarrow.parquet as pq
from pathlib import Path

from wepppy.wepp.interchange.hill_chemistry import DATASET
from wepppy.weppcloud.routes._run_context import RunContext
from wepppy.weppcloud.utils.helpers import get_wd

LOGGER = logging.getLogger(__name__)


def water_quality_targets(ctx: RunContext, scenarios: list[dict[str, str]] | None, output_scope: str, *, native=None) -> list[str]:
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
        if Path(relative).is_absolute() or ".." in Path(relative).parts:
            continue
        source = base / relative / "wepp" / "output" / "interchange" / DATASET
        try:
            if source.is_file() and source.resolve() == source:
                schema = pq.read_schema(source)
                metadata = schema.metadata or {}
                if "level" in schema.names or b"wq_schema" in metadata:
                    if (metadata.get(b"wq_schema") != b"wepp-forest-wq-daily-v2"
                            or metadata.get(b"schema_version") != b"2"
                            or not {"date", "wepp_id", "level", "area_ha"}.issubset(schema.names)):
                        continue
                    fields = sorted(set(schema.names) & {
                        "runoff_n", "sediment_n", "vertical_n", "runoff_p", "sediment_p", "vertical_p"})
                    if not fields:
                        continue
                    if native is not None:
                        native[relative] = fields
                elif not {"date", "wepp_id", "soil_layer", "ofe_id", "ofe_width", "ofe_length"}.issubset(schema.names):
                    continue
                available.append(relative)
        except (OSError, RuntimeError, ValueError) as exc:
            LOGGER.warning("Could not inspect optional chemistry for %s, scenario %s: %s", ctx.runid, relative, exc)
    return available
