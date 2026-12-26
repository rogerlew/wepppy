"""Replay the pilot without allowing modeled surface residue to intercept rain."""

from concurrent.futures import ThreadPoolExecutor
from itertools import product

import pandas as pd
from partition import trace
from run import sites, study

with ThreadPoolExecutor(10) as pool:
    out = pd.DataFrame(
        pool.map(trace, product(sites, ["stock_mineral", "limited_mineral"]))
    )
out.to_csv(study / "mineral.csv", index=False, float_format="%.10g")
print(out.groupby("name").mean(numeric_only=True).round(4).to_string())
