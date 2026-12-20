from __future__ import annotations

import math
from pathlib import Path
from typing import List, Tuple

import pyarrow as pa
import pyarrow.parquet as pq

from .versioning import INTERCHANGE_VERSION, read_version_manifest

HILLSLOPE_DOC_ORDER: List[Tuple[str, str]] = [
    ("H.element.parquet", "Daily hillslope element hydrology and sediment metrics."),
    ("H.wat.parquet", "Daily water fields per native hillslope/OFE, including hourly-model runs; local and cumulative depths require different aggregation."),
    ("H.wq.daily.parquet", "Selected hillslope chemistry by physical date, OFE and soil layer. Field metadata gives native units. Blank deep-layer fields are null."),
    ("H.pass.parquet", "Event/subevent sediment and runoff delivery by hillslope (PASS)."),
    ("H.loss.parquet", "Average annual particle class fractions at the hillslope outlet."),
    ("H.soil.parquet", "Daily soil state variables per OFE from soil.dat."),
    ("H.ebe.parquet", "Event-by-event hillslope runoff and sediment summaries."),
]

WATERSHED_DOC_ORDER: List[Tuple[str, str]] = [
    ("sediment.channel.daily.parquet",
     "Daily dry sediment by channel (kg). Sum transfers, take the last bed stock. Daily routing leaves pickup and stock null."),
    ("sediment_delivery.hill.parquet",
     "Annual outlet delivery by source hill and delivery year. Stored sediment can raise ratios above one. "
     "A positive event threshold gives lower bounds."),
    ("chan.out.parquet", "Peak discharge report for watershed channels (chan.out)."),
    ("chanwb.parquet", "Daily channel routing water balance."),
    ("chnwb.parquet", "Channel OFE water balance (chnwb.txt)."),
    ("ebe_pw0.parquet", "Watershed event-by-event runoff and sediment delivery."),
    (
        "totalwatsed3.parquet",
        "Summed daily hillslope contributions, not routed watershed outlet discharge; named Runoff uses threshold-filtered PASS; in MOFE runs latqcc uses only the outlet-facing (last) OFE per hillslope-day to avoid internal routing double-counting.",
    ),
    ("soil_pw0.parquet", "Watershed soil-profile state variables."),
    ("loss_pw0.hill.parquet", "Average annual hillslope loss summary."),
    ("loss_pw0.chn.parquet", "Average annual channel loss summary."),
    ("loss_pw0.out.parquet", "Average annual watershed outlet summary."),
    ("loss_pw0.class_data.parquet", "Average annual particle size fractions at the outlet."),
    ("loss_pw0.all_years.hill.parquet", "Per-year hillslope loss summary."),
    ("loss_pw0.all_years.chn.parquet", "Per-year channel loss summary."),
    ("loss_pw0.all_years.out.parquet", "Per-year watershed outlet summary."),
    ("loss_pw0.all_years.class_data.parquet", "Per-year particle size fractions at the outlet."),
    ("pass_pw0.events.parquet", "Watershed PASS events table (runoff and sediment delivery)."),
    ("pass_pw0.metadata.parquet", "Watershed PASS metadata (particle diameters, areas, concentrations)."),
]

MAX_SAMPLE_ROWS = 3
COMPANION_DOCS: List[Tuple[str, str]] = [
    (
        "README.totalwatsed3.md",
        "Detailed derivation and semantics for `totalwatsed3.parquet` (including sediment and MOFE lateral-flow handling).",
    ),
]


def _format_units(field: pa.Field) -> str:
    if field.metadata and b"units" in field.metadata:
        return field.metadata[b"units"].decode()
    return ""


def _format_description(field: pa.Field) -> str:
    if field.metadata and b"description" in field.metadata:
        return field.metadata[b"description"].decode()
    return ""


def _schema_markdown(schema: pa.Schema) -> str:
    lines = ["| Column | Type | Units | Description |", "| --- | --- | --- | --- |"]
    for field in schema:
        lines.append(
            f"| {field.name} | {field.type} | {_format_units(field)} | {_format_description(field)} |"
        )
    return "\n".join(lines)


def _table_preview_markdown(table: pa.Table) -> str:
    if table.num_rows == 0:
        return "_No rows_\n"
    head = table.slice(0, min(MAX_SAMPLE_ROWS, table.num_rows))
    df = head.to_pandas()

    schema = table.schema
    column_names = list(df.columns)
    headers = " | ".join(column_names)
    separator = " | ".join(["---"] * len(column_names))

    units_map = {field.name: _format_units(field) for field in schema}
    units_row = " | ".join(units_map.get(name, "") for name in column_names)

    def _format_value(value: object) -> str:
        if value is None:
            return ""
        if isinstance(value, float):
            if math.isnan(value):
                return ""
            if value.is_integer():
                return str(int(value))
            return f"{value:g}"
        try:
            import numpy as np

            if isinstance(value, np.floating):
                if np.isnan(value):
                    return ""
                if float(value).is_integer():
                    return str(int(value))
                return f"{float(value):g}"
            if isinstance(value, np.integer):
                return str(int(value))
        except ImportError:
            pass
        if isinstance(value, int):
            return str(value)
        return str(value)

    rows = [" | ".join(_format_value(value) for value in row) for row in df.values.tolist()]
    return "\n".join(line.rstrip() for line in [headers, separator, units_row, *rows])


def _summarize_file(parquet_path: Path, description: str) -> str:
    # Documentation needs the schema and three rows, never a whole-run table.
    with pq.ParquetFile(parquet_path) as source:
        schema = source.schema_arrow
        batch = next(source.iter_batches(batch_size=MAX_SAMPLE_ROWS), None)
        table = pa.Table.from_batches([] if batch is None else [batch], schema=schema)
    if parquet_path.name == "sediment_delivery.hill.parquet":
        cutoff = (schema.metadata or {}).get(b"hillslope_event_threshold_kg")
        if cutoff is not None:
            description += f" Event threshold in kg: {float(cutoff)}."
    header = f"### `{parquet_path.name}`\n\n{description}\n\n"
    schema_md = _schema_markdown(schema)
    preview_md = _table_preview_markdown(table)
    return f"{header}{schema_md}\n\nPreview:\n\n{preview_md}\n"


def generate_interchange_documentation(interchange_dir: Path | str, to_readme_md: bool = True, *,
                                       forest_contrast: bool = False) -> str:
    base = Path(interchange_dir)
    if not base.exists():
        raise FileNotFoundError(base)

    sections: List[str] = ["# Interchange Documentation\n"]

    from wepp_runner.forest_release import MODEL, recorded_model

    # A fresh contrast is documented between native validation and receipt publication.
    model = MODEL if forest_contrast else recorded_model(base, publishing=True)
    if model:
        sections.append(
            f"## WEPP-Forest {model['package_version']} ({model['source_tag']})\n\n"
            f"[Cite this version](https://doi.org/{model['source_doi']}) · "
            f"[Corresponding Source with locked dependencies]({model['source_url']})\n\n"
            f"{model['license']}. Follow `offline-build/README.txt` in the archive. "
            f"Source commit `{model['source_commit']}`. Archive SHA-256 `{model['source_sha256']}`.\n"
        )
    manifest_version = read_version_manifest(base)
    if manifest_version is None:
        version_text = f"unknown (manifest missing; documentation generator {INTERCHANGE_VERSION})"
    else:
        version_text = str(manifest_version)
    sections.append(f"_Interchange Version: {version_text}_\n")
    sections.append(
        "## Understanding these outputs\n\n"
        "This is a run-specific column reference with at most three sample rows per file. "
        "For interpretation, open WEPPcloud Help (Usersum) and search for "
        "**Understanding water balance and runoff** or **Water and PASS variables**. "
        "The same guides are linked from WEPP Results.\n\n"
        "H.wat contains daily native hillslope/OFE rows. Area is the local OFE area, "
        "not the denominator of every depth: terminal Q is physical whole-hill runoff; "
        "terminal latqcc needs terminal-area weighting; ET and Dp need all-OFE area weighting. "
        "H.pass is threshold-filtered delivery, not a complete physical water budget.\n\n"
        "Interchange version describes schema layout, not the model executable or "
        "report accounting version. A missing manifest does not identify the original "
        "file version. Metadata below is read from the actual files and may retain "
        "historical descriptions or incorrect unit labels (notably PASS sediment fractions). "
        "Regenerating this README does not rewrite data, refresh old reports, "
        "or certify producer normalization or accounting provenance.\n"
    )
    existing_companion_docs = [
        (doc_name, description) for doc_name, description in COMPANION_DOCS if (base / doc_name).exists()
    ]
    if existing_companion_docs:
        sections.append("## Companion Documentation\n")
        for doc_name, description in existing_companion_docs:
            sections.append(f"- `{doc_name}`: {description}")
        sections.append("")

    sections.append("## Hillslope Products\n")
    for filename, description in HILLSLOPE_DOC_ORDER:
        parquet_path = base / filename
        if parquet_path.exists():
            sections.append(_summarize_file(parquet_path, description))

    sections.append("## Watershed Products\n")
    for filename, description in WATERSHED_DOC_ORDER:
        parquet_path = base / filename
        if parquet_path.exists():
            sections.append(_summarize_file(parquet_path, description))

    md = "\n".join(sections)

    if to_readme_md:
        readme_path = base / "README.md"
        readme_path.write_text(md)

    return md
