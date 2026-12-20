"""Separate the effects of rounding values and excluding pairs rounded to zero."""

from pathlib import Path

import pandas as pd
from study import work, pkg
from analyze import select, save
from delivery import replace_sediment
from incongruence import classify

records = []
for version, path in [
    ("Rust", Path("/workdir/topanga-mutations.V7qrD1iL/pairs.parquet")),
    ("261210", work / "legacy-pairs.parquet"),
    ("261220", work / "current-pairs.parquet"),
]:
    original = pd.read_parquet(path)
    native = replace_sediment(original, "rust", version)
    printed = select(original, "rust", "sed")
    full = select(native, "rust", "sed")
    added = full.loc[~full.index.isin(printed.index)]
    assert len(full) == len(printed) + len(added)
    if version == "261220":
        pair_table = full.rename(
            columns={"x": "control_kg_m", "y": "mutated_kg_m"}
        ).assign(
            incongruent=classify(full) >= 0,
            added_by_full_precision=full.index.isin(added.index),
        )
        pair_table.to_parquet(
            work / "erosion-pairs.parquet", index=False, compression="zstd"
        )
        pair_table.to_csv(
            work / "erosion-pairs.csv.gz", index=False, compression="gzip"
        )
    for cohort, data in [
        ("printed", printed),
        ("raw_on_printed", full.loc[printed.index]),
        ("newly_positive", added),
        ("all_positive", full),
    ]:
        sign = classify(data)
        delta = (data.y - data.x).abs()
        for band, sel in [
            ("all", data.x > 0),
            ("beyond_2x", ~data.ratio.between(0.5, 2)),
            ("beyond_5x", ~data.ratio.between(0.2, 5)),
        ]:
            flag = sel & (sign >= 0)
            records.append(
                dict(
                    version=version,
                    cohort=cohort,
                    band=band,
                    eligible=sel.sum(),
                    flagged=flag.sum(),
                    percent=100 * flag.sum() / sel.sum() if sel.any() else None,
                    ties=(sel & (sign == 0)).sum(),
                    above_abs_floor=(sel & (delta >= 0.2)).sum()
                    if cohort != "printed"
                    else None,
                    flagged_above_abs_floor=(flag & (delta >= 0.2)).sum()
                    if cohort != "printed"
                    else None,
                    median_abs_delta_flagged=delta[flag].median(),
                    max_abs_delta_flagged=delta[flag].max(),
                )
            )
save(pkg / "tables", "precision", records)

# Supply the exact cross-release population used for the erosion comparison.
old = pd.read_parquet(work / "261210-delivery.parquet")
old = old.loc[(old.raw_base > 0) & (old.raw_mut > 0)]
matched = pair_table.merge(
    old[["trial", "year", "day", "ofe", "raw_base", "raw_mut"]],
    on=["trial", "year", "day", "ofe"],
    validate="one_to_one",
).rename(
    columns={
        "raw_base": "control_261210_kg_m",
        "raw_mut": "mutated_261210_kg_m",
        "control_kg_m": "control_261220_kg_m",
        "mutated_kg_m": "mutated_261220_kg_m",
        "incongruent": "incongruent_261220",
        "ratio": "ratio_261220",
        "has_return": "has_return_261220",
        "added_by_full_precision": "added_by_full_precision_261220",
    }
)
matched["ratio_261210"] = matched.mutated_261210_kg_m / matched.control_261210_kg_m
matched["incongruent_261210"] = (
    classify(
        matched.assign(x=matched.control_261210_kg_m, y=matched.mutated_261210_kg_m)
    )
    >= 0
)
assert (
    len(matched) == 132342
    and matched.incongruent_261210.sum() == 46686
    and matched.incongruent_261220.sum() == 7527
)
matched.to_parquet(
    work / "erosion-261210-vs-261220.parquet", index=False, compression="zstd"
)
matched.to_csv(
    work / "erosion-261210-vs-261220.csv.gz", index=False, compression="gzip"
)
