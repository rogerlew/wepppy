"""Recompute the release comparison from each regional report's retained native evidence."""
import csv
import json
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).resolve().parent
METRICS = {
    "applied_n_kg_ha": "Applied N (kg/ha/yr)",
    "uptake_n_kg_ha": "Plant N uptake (kg/ha/yr)",
    "harvested_n_kg_ha": "Harvested N (kg/ha/yr)",
    "harvested_p_kg_ha": "Harvested P (kg/ha/yr)",
    "runoff_mm": "Runoff (mm/yr)",
    "sediment_t_ha": "Sediment (t/ha/yr)",
    "runoff_n_kg_ha": "Dissolved N in surface runoff (kg/ha/yr)",
    "sediment_n_kg_ha": "Sediment-associated N (kg/ha/yr)",
    "vertical_n_kg_ha": "N across the bottom soil layer (kg/ha/yr)",
    "runoff_p_kg_ha": "Dissolved P in surface runoff (kg/ha/yr)",
    "sediment_p_kg_ha": "Sediment-associated P (kg/ha/yr)",
    "vertical_p_kg_ha": "P across the bottom soil layer (kg/ha/yr)",
}
SAME = ("area_ha", "start_year", "source_mm_h", "applied_mm_h", "cokey", "survey_release",
        "soil_profile", "climate_hash", "slope_hash", "fertilizer_hash", "physical_management", "physical_soil")


def read(cohort, report, expected):
    directory = ROOT / cohort / report
    with (directory / "cases.csv").open() as stream:
        cases = {(row["station"], row["map_unit"], row["treatment"]): row for row in csv.DictReader(stream)}
    manifests = json.loads((directory / "manifest.json").read_text())
    failures = directory / "failed-cases.json"
    if failures.exists():
        manifests.extend(json.loads(failures.read_text()))
    if len({r["runid"] for r in manifests}) != expected:
        raise ValueError(f"{cohort} lacks its complete planned case register of {expected}")
    return cases, manifests


def native_summary(label, revision, cases, manifest, lines):
    for nutrient in ("N", "P"):
        closure = {r["runid"]: r["native_budget"]["closure"][nutrient] for r in manifest}
        count = len(closure)
        passed = sum(c["daily"] == c["period"] == "passed" for c in closure.values())
        qualified = [c for c in closure.values() if "period_residual_kg" in c]
        daily = max(c["max_daily_abs_kg_ha"] for c in qualified)
        period = max(abs(c["period_residual_kg"]) for c in qualified)
        if revision >= 5:
            if any(c["external_burial"] != {"checked_days": 10957, "nonzero_days": 0} for c in closure.values()):
                raise ValueError("Incomplete external burial evidence")
        lines.append(f"| {label} | {len(cases)} / {count} | {nutrient} | {passed} / {count} | {daily:.6f} | {period:.6f} |")


def contrast(lines, before, after, keys, management_changed):
    for key in keys:
        for name in SAME:
            if name != "physical_management" and before[key][name] != after[key][name]:
                raise ValueError(f"Unexpected input difference: {name} / {key}")
        changed = before[key]["physical_management"] != after[key]["physical_management"]
        if changed != management_changed:
            raise ValueError(f"Unexpected management identity for {key}")
    lines.extend(["", "| Tillage | Matched cases | Outcome | Earlier mean | Later mean | Median difference | Difference range |",
                  "|---|---:|---|---:|---:|---:|---:|"])
    for tillage in ("no-till", "mulch", "conventional"):
        subset = [k for k in keys if before[k]["tillage"] == tillage]
        for field, label in METRICS.items():
            a = [float(before[k][field]) for k in subset]
            b = [float(after[k][field]) for k in subset]
            changes = [y-x for x,y in zip(a, b, strict=True)]
            lines.append(f"| {tillage} | {len(subset)} | {label} | {mean(a):.4f} | {mean(b):.4f} | "
                         f"{median(changes):+.4f} | {min(changes):+.4f} to {max(changes):+.4f} |")


def main():
    r4, m4 = read("revision4", "regional", 216)
    original, m5 = read("revision5", "focused", 19)
    final, mf = read("final", "regional", 216)
    focus = sorted(k for k in original if k[:2] == ("456789", "68563"))
    pairs = sorted(r4.keys() & final.keys())
    if len(focus) != 18 or not set(focus) <= r4.keys() & final.keys():
        raise ValueError("Incomplete matched Pullman cohort")
    lines = ["# Effects of the native revision and the autumn wheat correction", "",
             "Each case mean covers simulation years 11–30 on the same 12.149 ha hillslope. Physical geometry, "
             "station weather, mapped soil, prescribed conductivity and fertilizer remain matched. The "
             "two Pullman comparisons isolate the native solver release and winter wheat calendar changes. "
             "The regional comparison measures their combined effect. Differences are later minus earlier.", "",
             "## Changing the native release on the original calendars", "",
             "These 18 paired Pullman / Palouse silt loam cases use the same field operations in revisions 4 "
             "and 5. An additional original-calendar revision 5 case at map unit 68497 tests the "
             "earlier output overflow and is recorded separately."]
    contrast(lines, r4, original, focus, False)
    lines += ["", "## Correcting the autumn wheat calendar on revision 5", "",
              "The 18 Pullman cases use the same native revision and fertilizer schedule. The final inputs "
              "retain spring volunteer control and remove its misplaced herbicide action from autumn winter wheat."]
    contrast(lines, original, final, focus, True)
    lines += ["", "## Combined changes across the region", "",
              f"{len(pairs)} cases produced comparable physical and chemistry records in both the original "
              "revision 4 cohort and the final revision 5 cohort. These results include differences in both "
              "the native nutrient calculation and autumn establishment. A missing revision 4 chemistry "
              "interchange precludes comparison for the incident case."]
    contrast(lines, r4, final, pairs, True)
    lines += ["", "## Native budget checks", "",
              "The daily column gives the largest absolute residual in kg/ha. The period column gives "
              "the largest absolute 30-year residual in kilograms for the modeled field. Each native "
              "replay used the queued hillslope executable and reproduced its daily chemistry, water and "
              "element outputs byte for byte. Complete raw hillslope outputs also support checks in cases "
              "where downstream production interchange failed.", "",
              "| Cohort | Production outputs | Nutrient | Daily and period budgets passed | Largest daily (kg/ha) | Largest period (kg/field) |",
              "|---|---:|---|---:|---:|---:|"]
    native_summary("Revision 4 original calendars", 4, r4, m4, lines)
    native_summary("Revision 5 original calendars (diagnostic)", 5, original, m5, lines)
    native_summary("Revision 5 corrected calendars", 5, final, mf, lines)
    lines += ["", f"The 216 final cases additionally check {len(mf)*10957:,} dated rows per nutrient for "
              "external N and P burial. Every entry must equal zero because tillage redistributes existing "
              "field nutrients across pools.", "",
              "The [original regional report](revision4/regional/report.md), [original-calendar revision 5 case means]"
              "(revision5/focused/cases.csv), and [final regional report](final/regional/report.md) retain "
              "case-level results and input identities."]
    (ROOT / "revision-comparison.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
