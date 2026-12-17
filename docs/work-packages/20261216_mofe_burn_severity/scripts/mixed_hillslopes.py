"""Count distinct assigned severity classes in the archived hillslope OFE sequences."""
import csv
import gzip
from collections import Counter, defaultdict
from pathlib import Path

ART = Path(__file__).resolve().parents[1] / "artifacts"
ORDER = ["unburned", "low", "moderate", "high"]


def count_hills(run):
    hills = defaultdict(list)
    with gzip.open(ART / "model" / f"{run}.csv.gz", "rt") as stream:
        for row in csv.DictReader(stream):
            hills[int(row["topaz_id"])].append(row)
    totals = Counter(hills=len(hills))
    combinations = Counter()
    for rows in hills.values():
        labels = {r["severity"] for r in rows}
        if not labels or not labels <= set(ORDER):
            raise ValueError(f"Unexpected labels for {run}: {labels}")
        multi = len(rows) > 1
        burned_count = len(labels - {"unburned"})
        totals["multi_ofe"] += int(multi)
        totals[f"distinct_{len(labels)}"] += 1
        totals["mixed_any"] += int(len(labels) > 1)
        totals["mixed_burned"] += int(burned_count > 1)
        totals["baseline_plus_one_burn"] += int("unburned" in labels and burned_count == 1)
        combinations[tuple(label for label in ORDER if label in labels)] += 1
    assert totals["mixed_any"] == totals["mixed_burned"] + totals["baseline_plus_one_burn"]
    assert totals["mixed_any"] <= totals["multi_ofe"]
    return totals, combinations


def main():
    with (ART / "pairing.csv").open() as stream:
        pairs = list(csv.DictReader(stream))
    detail = []
    groups = []
    pool = Counter()
    for row in pairs:
        counts, combinations = count_hills(row["runid"])
        if row["layout"] == "single":
            assert counts["multi_ofe"] == counts["mixed_any"] == 0
            continue
        groups.append((row["watershed"], counts))
        pool.update(counts)
        for labels, freq in sorted(combinations.items()):
            detail.append([row["watershed"], row["runid"], "|".join(labels), freq])
    groups.append(("All seven (pooled hillslopes)", pool))
    keys = ["hills", "multi_ofe", "distinct_1", "distinct_2", "distinct_3", "distinct_4",
            "mixed_any", "mixed_burned", "baseline_plus_one_burn"]
    with (ART / "mixed_hillslopes.csv").open("w") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["watershed", *keys, "mixed_any_pct", "mixed_burned_pct",
                         "mixed_any_pct_of_multi_ofe", "mixed_burned_pct_of_multi_ofe"])
        for name, counts in groups:
            percentages = [100*counts[key]/counts[denom] for denom in ("hills", "multi_ofe")
                           for key in ("mixed_any", "mixed_burned")]
            writer.writerow([name, *[counts[key] for key in keys], *[round(p, 6) for p in percentages]])
    with (ART / "class_combinations.csv").open("w") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["watershed", "runid", "classes_present", "hills"])
        writer.writerows(detail)


if __name__ == "__main__":
    main()
