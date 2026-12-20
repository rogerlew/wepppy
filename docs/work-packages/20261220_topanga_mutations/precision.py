"""Check how printing sediment to tenths affects the same event cohort."""

import pandas as pd
from study import work, pkg
from analyze import select, save
from incongruence import classify

records = []
for label, path in [
    ("Rust", "/workdir/topanga-mutations.V7qrD1iL/pairs.parquet"),
    ("261220", work / "current-pairs.parquet"),
]:
    ledger = pd.read_parquet(path)
    for k in ["q", "peak", "sed"]:
        f = select(ledger, "rust", k)
        c = classify(f)
        for name, x in [("all", f), *f.groupby(["scenario", "family"])]:
            mask = c.loc[x.index] >= 0
            row = dict(
                version=label,
                metric=k,
                group="-".join(name) if isinstance(name, tuple) else name,
                eligible=len(x),
                flagged=mask.sum(),
                over_one_pct=(mask & ((x.ratio - 1).abs() > 0.01)).sum(),
            )
            if k == "sed":
                fine = classify(x.assign(x=ledger.rust_raw_base, y=ledger.rust_raw_mut))
                row.update(
                    fine_same=(fine > 0).sum(),
                    fine_ties=(fine == 0).sum(),
                    fine_inverse=(fine < 0).sum(),
                    fine_flags_pct=(fine >= 0).mean() * 100,
                )
            records.append(row)
save(pkg / "tables", "precision", records)
