"""Publish the regional Palouse beta 6 tables and figures from annual native results."""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
from itertools import product
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = Path("docs/work-packages/20261210_palouse_beta6_integration")
ARCHIVE = ROOT / "docs/work-packages/20261206_palouse_fallow_tillage/artifacts/revision6/regional"
REGIONAL = ROOT / PACKAGE / "artifacts/regional"
STATIC_PATH = "reports/wepppy/palouse-agriculture/261210"
STATIC = ROOT / "wepppy/weppcloud/static" / STATIC_PATH
STATIONS = {454338: "LaCrosse", 456789: "Pullman", 106152: "Moscow"}
SOILS = [68497, 68563, 68483, 2487278]
MODELS = ["default", "stock", "soiln"]
MODEL_NAME = {"default": "Default", "stock": "Stock transfer", "soiln": "SoilN transfer"}
HISTORIC_PEA = set(range(223, 229))
HISTORIC_FALLOW = set(range(231, 237)) | set(range(241, 253))
# kg/m² to pounds per acre; one international acre is 4,046.8564224 m².
LB_ACRE_PER_KG_M2 = 4046.8564224 / 0.45359237
LB_ACRE_PER_KG_HA = LB_ACRE_PER_KG_M2 / 10000
TON_ACRE_PER_T_HA = LB_ACRE_PER_KG_HA / 2
# Reference bushel mass in pounds, and water as fraction of marketed mass.
GRAIN = {"winter wheat": (60, .13), "spring barley": (48, .145),
         "spring lentil": (60, .14), "field pea": (60, .16)}
PUBLIC = {"winter wheat": "Wheat", "spring barley": "Barley",
          "spring lentil": "Spring legume", "field pea": "Field pea"}
KEYS = ["station", "soil", "treatment", "year"]
TILL = {"no-till": "No-till", "mulch": "Mulch", "conventional": "Conventional"}
COLORS = {"default": "#283b65", "stock": "#19745e", "soiln": "#a44825"}


def family(key):
    if key in {82, 201, 203, 211, 212, 213}:
        return "Wheat/barley/fallow"
    if key in {221, 222}:
        return "Spring legume/wheat"
    if key in HISTORIC_PEA:
        return "Wheat/barley/field pea"
    if key in {231, 232, 241, 242, 243, 244}:
        return "2 fallows in 10"
    if key in {233, 234, 245, 246, 247, 248}:
        return "3 fallows in 10"
    if key in {235, 236, 249, 250, 251, 252}:
        return "5 fallows in 10"
    raise ValueError(f"Unclassified crop management {key}")


def info():
    path = ROOT / "wepppy/wepp/management/data/palouse_agriculture_map.json"
    return {int(k): v for k, v in json.loads(path.read_text()).items() if "FertilizerProgram" in v}


def score_window(table):
    annual = table["treatment"].isin({221, 222} | HISTORIC_PEA)
    return table.loc[annual | (table["year"] > 10)].copy()


def bushels(grain, crop):
    weights = crop.map({name: wt * (1 - moisture) for name, (wt, moisture) in GRAIN.items()})
    return grain * LB_ACRE_PER_KG_M2 / weights


def load_data(path, models):
    catalog = info()
    data = pd.read_csv(path, keep_default_na=False, na_values=[""])
    expected = pd.MultiIndex.from_product([STATIONS, SOILS, catalog, range(1, 31), models], names=KEYS + ["model"])
    actual = pd.MultiIndex.from_frame(data[KEYS + ["model"]])
    if actual.has_duplicates or len(expected.difference(actual)) or len(actual.difference(expected)):
        raise ValueError("Annual results do not cover every expected site, treatment, year and model once.")
    for key, group in data.groupby("treatment"):
        phases = [p["crop"] for p in catalog[key]["FertilizerProgram"]["phases"]]
        expected_crop = group["year"].map(lambda year: phases[(year - 1) % len(phases)])
        supplied = group["crop"].fillna("summer fallow")
        if not expected_crop.equals(supplied):
            raise ValueError(f"Unexpected harvest phase in treatment {key}: {set(supplied[expected_crop != supplied])}")
    data["bu_acre"] = bushels(data["grain_kg_m2"], data["crop"])
    harvested = data["crop"].isin(GRAIN)
    if not np.isfinite(data.loc[harvested, "bu_acre"]).all() or (data.loc[harvested, "bu_acre"] < 0).any():
        raise ValueError("Missing or negative crop yield.")
    pea = data["treatment"].isin(HISTORIC_PEA)
    data.loc[pea, "runoff_mm"] = data.loc[pea, "event_runoff_mm"]
    data["sediment"] = data["sediment_t_ha"].where(~pea, data["event_sediment_t_ha"]) * TON_ACRE_PER_T_HA
    for column in ("N_gas", "N_harvest", "march_nitrate_600", "aug_nitrate_600"):
        data[column + "_lb_acre"] = data[column] * LB_ACRE_PER_KG_HA
    quantities = ["runoff_mm", "sediment", "N_gas_lb_acre", "N_harvest_lb_acre",
                  "march_nitrate_600_lb_acre", "aug_nitrate_600_lb_acre"]
    if not np.isfinite(data[quantities].to_numpy()).all():
        raise ValueError("Nonfinite seasonal or annual result.")
    data["family"] = data["treatment"].map(family)
    data["level"] = data["treatment"].map({k: v["FertilizerProgram"]["level"] for k, v in catalog.items()})
    data["tillage"] = data["treatment"].map({k: TILL.get(v.get("SoilTillage"), "Mixed") for k, v in catalog.items()})
    return score_window(data)


def baseline():
    fallow = pd.read_csv(ARCHIVE / "annual.csv").rename(columns={"map_unit": "soil", "phase": "crop"})
    pea = pd.read_csv(ARCHIVE / "pcw-annual.csv").rename(columns={"map_unit": "soil"})
    history = score_window(pd.concat([fallow, pea], ignore_index=True))
    history["bu_acre"] = bushels(history["grain_t_ha"] / 10, history["crop"])
    history["sediment"] = history["sediment_t_ha"] * TON_ACRE_PER_T_HA
    if len(history[KEYS[:-1]].drop_duplicates()) != 288 or history.duplicated(KEYS).any():
        raise ValueError("Revision 6 baseline has incomplete or duplicate sites.")
    return history


def table(headers, rows):
    return "\n".join("| " + " | ".join(str(value) for value in row) + " |"
                     for row in [headers, ["---"] * len(headers), *rows])


def write_figures(data, dest):
    dest.mkdir(parents=True, exist_ok=True)
    families = list(dict.fromkeys(map(family, sorted(info()))))
    y = np.arange(len(families))
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.8), sharey=True, layout="constrained")
    for model, offset in zip(MODELS, [-.18, 0, .18]):
        subset = data[data.model == model]
        for ax, measure in zip(axes, ["bu_acre", "aug_nitrate_600_lb_acre"]):
            rows = subset[subset.crop == "winter wheat"] if measure == "bu_acre" else subset
            sites = rows.groupby(["family", "station", "soil"])[measure].mean()
            for i, name in enumerate(families):
                values = sites.loc[name]
                ax.hlines(i+offset, values.min(), values.max(), color=COLORS[model], alpha=.55)
                ax.scatter(values.mean(), i+offset, s=31, color=COLORS[model],
                           label=MODEL_NAME[model] if i == 0 else None)
            ax.grid(axis="x", alpha=.18)
    axes[0].set_yticks(y, families)
    axes[0].invert_yaxis()
    axes[0].set_xlabel("Winter wheat yield (bu/acre per harvest)")
    axes[1].set_xlabel("August soil nitrate-N (lb/acre, top 23.6 in)")
    axes[0].legend(loc="best", frameon=False)
    fig.savefig(dest / "yield-and-nitrate.png", dpi=160)
    plt.close(fig)
    subset = data[data.treatment.isin(HISTORIC_FALLOW)]
    fig, axes = plt.subplots(2, 3, figsize=(10.5, 6.3), sharex=True, sharey="row", layout="constrained")
    tills = ["No-till","Mulch","Conventional"]
    for col, freq in enumerate((2,3,5)):
        for ax, metric in zip(axes[:, col], ["runoff_mm","sediment"]):
            seq = subset[subset.family == f"{freq} fallows in 10"]
            for level, linestyle in [("Reference", "-"), ("Reduced","--")]:
                for model in MODELS:
                    vals = seq[(seq.model == model) & (seq.level == level)].groupby("tillage")[metric].mean()
                    ax.plot(range(3), vals.reindex(tills), marker="o", linestyle=linestyle, color=COLORS[model],
                            label=f"{MODEL_NAME[model]}, {level}")
            ax.grid(axis="y",alpha=.18)
            ax.set_xticks(range(3), ["No-till","Mulch","Conv."])
        axes[0,col].set_title(f"{freq} fallows in 10 years")
    axes[0,0].set_ylabel("Runoff (mm/year)")
    axes[1,0].set_ylabel("Sediment (US ton/acre/year)")
    fig.legend(*axes[0,0].get_legend_handles_labels(), loc="outside lower center", ncol=3, frameon=False)
    fig.savefig(dest / "tillage-comparisons.png", dpi=160)
    plt.close(fig)


def by_setting(v):
    return " / ".join(f"{v.get(model, np.nan):.1f}" for model in MODELS)


def summarize(data, historical):
    harvest = data[data.crop.isin(GRAIN)]
    hydro = data.groupby(["treatment", "model"])[["runoff_mm", "sediment","aug_nitrate_600_lb_acre"]].mean()
    grain = harvest.groupby(["treatment","crop","model"]).bu_acre.mean()
    crop_tables = []
    for name, rows in data.groupby("family", sort=False):
        values = []
        for key in sorted(rows.treatment.unique()):
            one = rows[rows.treatment == key].iloc[0]
            crops = grain.loc[key]
            result = [key, one.tillage, one.level]
            for crop in GRAIN:
                result.append(by_setting(crops.loc[crop]) if crop in crops.index else "—")
            result.append(by_setting(hydro.loc[key].aug_nitrate_600_lb_acre))
            values.append(result)
        crop_tables.append("### "+name+"\n\n"+table(["Key","Tillage","Applied N program",*PUBLIC.values(),"August nitrate-N"], values))
    matched = data[data.treatment.isin(HISTORIC_FALLOW | HISTORIC_PEA)].merge(
        historical[KEYS + ["crop","bu_acre","runoff_mm","sediment"]], on=KEYS, how="outer",
        suffixes=("", "_old"), validate="many_to_one", indicator=True)
    if (matched._merge != "both").any() or len(matched) != len(historical) * len(MODELS):
        raise ValueError("A current and historical scored land-year failed to match.")
    if not matched.crop.fillna("summer fallow").equals(matched.crop_old.fillna("summer fallow")):
        raise ValueError("Historical and current crop phases differ.")
    deltas = []
    for cohort, keys in [("Managed fallow", HISTORIC_FALLOW), ("Wheat/barley/pea", HISTORIC_PEA)]:
        sub = matched[matched.treatment.isin(keys)]
        for crop in GRAIN:
            vals = sub[sub.crop == crop]
            if len(vals):
                row = [cohort, PUBLIC[crop]+" (bu/acre)", len(vals)//len(MODELS),
                       f"{vals[vals.model=='stock'].bu_acre_old.mean():.1f}"]
                row.extend(f"{vals[vals.model==m].bu_acre.mean():.1f}" for m in MODELS)
                deltas.append(row)
        for metric, label, precision in [("runoff_mm","Runoff (mm/year)",2),("sediment","Sediment (ton/acre/year)",4)]:
            row=[cohort,label,len(sub)//len(MODELS),f"{sub[sub.model=='stock'][metric+'_old'].mean():.{precision}f}"]
            row.extend(f"{sub[sub.model==m][metric].mean():.{precision}f}" for m in MODELS)
            deltas.append(row)
    # Equal-weight site means for paired three-tillage comparisons.
    trials = data[data.treatment.isin(HISTORIC_FALLOW)]
    till_rows = []
    for model, metric in product(MODELS, ["runoff_mm","sediment"]):
        subset = trials[trials.model == model]
        for window in ["Site mean", "Individual year"]:
            keys = ["station","soil","family","level"]
            if window == "Individual year":
                keys.append("year")
            pivot = subset.pivot_table(index=keys,columns="tillage",values=metric)
            lower,middle,upper = (pivot[t] for t in ("No-till","Mulch","Conventional"))
            strict = ((lower < middle) & (middle < upper)).sum()
            ordered = ((lower <= middle) & (middle <= upper)).sum()
            till_rows.append([MODEL_NAME[model], "Runoff" if metric=="runoff_mm" else "Sediment",window,
                              len(pivot),strict,ordered-strict,len(pivot)-ordered])
    return crop_tables,deltas,till_rows


def audit_historical_inputs(archive, transfer, destination):
    """Join each new treatment to its retained revision 6 input identities."""
    def identity(row):
        return tuple(int(row[k]) for k in ("station", "map_unit", "treatment"))

    old = {}
    for row in json.loads((ARCHIVE / "manifest.json").read_text()):
        old[identity(row)] = {name: row["files"]["wepp/runs/" + name]
                              for name in ("p2.cli", "p2.man", "p2.chmmgt", "p2.sol")}
    for row in json.loads((ARCHIVE / "pcw-receipts.json").read_text()):
        old[identity(row)] = {name: row[field] for name,field in
                              [("p2.cli", "climate"), ("p2.man", "management"),
                               ("p2.chmmgt", "fertilizer"), ("p2.sol", "soil")]}
    results = []
    for (station,soil,key), hashes in sorted(old.items()):
        # The beta 5 PCW driver took its physical soil from the matching fallow tillage.
        donor = {223:243,224:243,225:241,226:241,227:231,228:231}.get(key, key)
        a = (archive / f"ft-{station}-{soil}-{donor}/wepp/runs/p2.sol").read_bytes()
        candidate = transfer / f"{station}-{soil}-{key}-stock"
        b = (candidate / "wepp/runs/p2.sol").read_bytes()
        new = json.loads((candidate / "receipt.json").read_text())["inputs"]
        for name in ("p2.cli","p2.man","p2.chmmgt"):
            if hashes[name] != new[name]:
                raise ValueError(f"Different {name} for historical comparison {station}/{soil}/{key}")
        if hashlib.sha256(a).hexdigest() != hashes["p2.sol"] or hashlib.sha256(b).hexdigest() != new["p2.sol"]:
            raise ValueError("Soil file differs from receipt.")
        def model_records(raw):
            return [line.strip() for line in raw.splitlines() if not line.lstrip().startswith(b"#")]
        if model_records(a) != model_records(b):
            raise ValueError(f"Physical soil records differ at {station}/{soil}/{key}")
        results.append(dict(station=station, soil=soil, treatment=key, climate=hashes["p2.cli"],
                            management=hashes["p2.man"], fertilizer=hashes["p2.chmmgt"],
                            old_soil=hashes["p2.sol"], new_soil=new["p2.sol"],
                            soil_sha_equal=(a==b), physical_soil_equal=True))
    pd.DataFrame(results).to_csv(destination / "historical-inputs.csv", index=False)


def collect_fallow_cover(transfer_stage, default_stage, destination):
    """Recreate the revision 6 summer cover endpoint from the sampled native element records."""
    from collections import defaultdict
    from statistics import mean

    catalog = info()
    results = []
    for station, soil, key, model in product(STATIONS, SOILS, sorted(HISTORIC_FALLOW), MODELS):
        stage = default_stage if model == "default" else transfer_stage
        native_model = "stock" if model == "default" else model
        source = stage / f"{station}-{soil}-{key}-{native_model}/wepp/output/H2.element.dat"
        cycle = catalog[key]["FertilizerProgram"]["phases"]
        years = {y for y in range(11, 31) if cycle[(y-1) % len(cycle)]["crop"] == "summer fallow"}
        by_year = defaultdict(list)
        with source.open() as stream:
            header = stream.readline().split()
            columns = [header.index(name) for name in ("YYYY", "MM", "IntCov", "LivBio")]
            next(stream)
            for line in stream:
                row = line.split()
                if not row:
                    continue
                year, month, cover, live = (row[i] for i in columns)
                if int(year) in years and 5 <= int(month) <= 8:
                    if not 0 <= float(cover) <= 100 or float(live) != 0:
                        raise ValueError(f"Invalid or cropped summer fallow record in {source}: {line}")
                    by_year[int(year)].append(float(cover))
        if set(by_year) != years:
            raise ValueError(f"Incomplete sampled summer fallow in {source}")
        results.append(dict(station=station, soil=soil, treatment=key, model=model, years=len(years),
                            cover_pct=mean(mean(observations) for observations in by_year.values())))
    pd.DataFrame(results).to_csv(destination / "summer-fallow-cover.csv", index=False)


def nitrogen(data):
    units = LB_ACRE_PER_KG_HA
    rows = []
    for (name, level), group in data.groupby(["family","level"], sort=True):
        mean = group.groupby("model").mean(numeric_only=True)
        pair = lambda series: by_setting(series * units)
        rows.append([name, level, pair(mean.N_applied), pair(mean.N_fixation),
                     pair(mean.N_harvest), pair(mean.N_gas), pair(mean.N_runoff + mean.N_sediment),
                     pair(mean.N_bottom)])
    return table(["Rotation","N program","Fertilizer","Fixation","Harvest","Gas","Surface export","Bottom loss"], rows)


def reduced_response(data):
    """Pair Reference and Reduced N within a site, physical treatment and time window."""
    measures = {"runoff_mm": ("Runoff (mm/year)", 1), "sediment": ("Delivered sediment (US ton/acre/year)", 1),
                "N_applied": ("Applied N (lb/acre/year)", LB_ACRE_PER_KG_HA),
                "N_harvest": ("Harvested N (lb/acre/year)", LB_ACRE_PER_KG_HA),
                "N_bottom": ("Bottom N (lb/acre/year)", LB_ACRE_PER_KG_HA),
                "P_surface": ("Surface P (lb/acre/year)", LB_ACRE_PER_KG_HA),
                "P_bottom": ("Bottom P (lb/acre/year)", LB_ACRE_PER_KG_HA),
                "aug_nitrate_600": ("August upper nitrate-N (lb/acre)", LB_ACRE_PER_KG_HA)}
    rows = []
    values = data.assign(P_surface=data.P_sediment+data.P_runoff)
    means = values.groupby(["model","station","soil","family","tillage","level"])[list(measures)].mean()
    for metric,(label, conversion) in measures.items():
        pairs = means[metric].unstack("level") * conversion
        if pairs.isna().any().any() or len(pairs) != 192*len(MODELS):
            raise ValueError("Unpaired nitrogen programs in full treatment suite.")
        delta = (pairs.Reduced - pairs.Reference).groupby("model").mean()
        default = pairs.loc["default"].mean()
        rows.append([label, f"{default.Reference:.2f}", f"{default.Reduced:.2f}",
                     *[f"{delta[m]:+.2f}" for m in MODELS]])
    return table(["Metric","Default Reference","Default Reduced","Default change","Stock transfer change","SoilN transfer change"],rows)


def seasonal(data):
    rows = []
    for crop, group in data.groupby("crop"):
        mean = group.groupby("model").mean(numeric_only=True)
        crop_label = PUBLIC.get(crop,"Fallow")
        upper = mean.march_nitrate_600
        lower = mean.march_nitrate_1200 - upper
        aug_upper = mean.aug_nitrate_600
        aug_lower = mean.aug_nitrate_1200 - aug_upper
        rows.append([crop_label, len(group)//len(MODELS), *[by_setting(x*LB_ACRE_PER_KG_HA) for x in (upper,lower,aug_upper,aug_lower)]])
    return table(["Season","Land-years per equation","March, upper","March, lower","August, upper","August, lower"],rows)


def render(data, regional):
    failed = {}
    all_inputs = {}
    for prefix, models in [(Path(), ["stock", "soiln"]), (Path("native-stock"), ["stock"])]:
        with gzip.open(regional / prefix / "receipts.jsonl.gz", "rt") as stream:
            receipts = [json.loads(line) for line in stream]
        expected = set(product(STATIONS, SOILS, info(), models))
        keys = {(int(r["station"]), int(r["soil"]), int(r["treatment"]), r["model"]) for r in receipts}
        if keys != expected or len(keys) != len(receipts):
            raise ValueError("Missing or duplicate regional evidence receipts.")
        for row in receipts:
            key = tuple(int(row[k]) for k in ("station", "soil", "treatment"))
            comparable = {name:value for name,value in row["inputs"].items() if name != "p2.wq"}
            if comparable != all_inputs.setdefault(key, comparable):
                raise ValueError(f"An input other than the gas selection differs across models for {key}.")
        for model in models:
            label = "default" if prefix == Path("native-stock") else model
            failed[label] = [r for r in receipts if r["model"] == model and "failure" in r["balance"]]
    by_model = data.groupby("model").mean(numeric_only=True)
    yields = data[data.crop == "winter wheat"].groupby("model").bu_acre.mean()
    hist = baseline()
    tables, comparison, tillage = summarize(data, hist)
    hi = by_model.aug_nitrate_600 * LB_ACRE_PER_KG_HA
    src = f"https://github.com/rogerlew/wepppy/tree/master/{PACKAGE}/artifacts"
    site_summary = []
    for station,label in STATIONS.items():
        subset = data[data.station==station]
        grain = subset.groupby(["crop","model"]).bu_acre.mean()
        soiln = subset.groupby("model").aug_nitrate_600_lb_acre.mean()
        site_summary.append([label,*[by_setting(grain.loc[crop]) for crop in GRAIN],by_setting(soiln)])
    cover = pd.read_csv(regional / "summer-fallow-cover.csv")
    cover["till"] = cover.treatment.map({key: TILL.get(row.get("SoilTillage")) for key,row in info().items()})
    cover_means = cover.groupby(["till","model"]).cover_pct.mean()
    prev_cover = pd.read_csv(ARCHIVE / "cases.csv").groupby("tillage").summer_fallow_interrill_cover_pct.mean()
    cover_rows = [[label, f"{prev_cover[till]:.1f}", *[f"{cover_means[label,m]:.1f}" for m in MODELS]]
                  for till,label in TILL.items()]
    peas = data.loc[data.treatment.isin(HISTORIC_PEA) & (data.crop == "field pea")]
    growth = peas.groupby("model").autumn_max_live_kg_m2.agg(["count", lambda values: int((values > 0).sum())])
    growth.columns = ["observations","green"]
    if not (growth.observations == 720).all():
        raise ValueError("Missing autumn observations after field pea.")
    gas = by_model.N_gas_lb_acre
    barley = data.loc[data.crop == "spring barley"].groupby("model").bu_acre.mean()
    checked = pd.read_csv(regional / "historical-inputs.csv")
    if len(checked) != 288 or not checked.physical_soil_equal.all():
        raise ValueError("Historical input comparison incomplete.")
    same = int(checked.soil_sha_equal.sum())
    paper = [
        "# Palouse Agriculture crop rotation study",
        "## December 2026 regional study using WEPP-WQ beta 6",
        "How much grain does a crop rotation produce, and how much nitrogen remains for the next crop? "
        "We simulated 32 Palouse management treatments with weather generated for LaCrosse and Pullman, Washington, "
        "and Moscow, Idaho. Each weather sequence was crossed with four surveyed soils on the same modeled hillslope. "
        "Each case ran for 30 years. These are simulations of management choices; the 12 combinations are scenarios "
        "and have no matching series of measured yields or soil tests.",
        f"Across scored winter wheat harvests the project default yielded {yields['default']:.1f} bu/acre. Changing the stock gas-loss coefficient gave {yields.stock:.1f} bu/acre; the alternative "
        f"SoilN equation yielded {yields.soiln:.1f} bu/acre. Across scored land-years the August nitrate nitrogen "
        f"in the upper soil averaged {hi['default']:.1f}, {hi.stock:.1f} and {hi.soiln:.1f} lb/acre, respectively. The two comparisons "
        f"measure different outcomes. Grain removed at harvest cannot tell us whether the model placed the remaining nitrate at the right depth.",
        "### What changed between runs",
        "Each of the 384 site–treatment combinations ran under three settings, giving 1,152 runs. The default uses the stock equation with coefficient 0.8. "
        "In wet soil, microbes can convert nitrate to gas that escapes from the soil. This process, denitrification, reduces the nitrate available to roots. Two experimental gas rates were transferred from an earlier Pullman wheat calibration, with stock at 0.0055 and linear SoilN at 0.0096. "
        "Each coefficient belongs to its own equation. The stock rate in this experiment differs from the general project default of 0.8. "
        "The gas comparisons therefore apply to the indicated rates. Local soil and crop records are needed to judge the credibility of either prediction. "
        f"[Field calibration evidence]({src}/field-calibration.md)",
        "Each phase called summer fallow rests the field for a season. In rotations containing fallow, we report years 11–30 after ten warm-up years. "
        "For the two annual cropping systems we include years 1–30. A grain yield averages the actual harvests of that crop; each scheduled harvest contributes even when its reported yield is zero. "
        "Water, sediment and nutrient fluxes average land-years, including fallow. These denominators matter when comparing a rotation with annual crops to one with fewer harvests.",
        "## Yield and soil nitrate by management",
        f"Barley averaged {barley['default']:.1f} bu/acre under the project default, {barley.stock:.1f} under stock transfer, "
        f"and {barley.soiln:.1f} under SoilN transfer. Separate trials at Pullman found that an earlier modeled barley maturity "
        "shifted more biomass into grain than increasing biomass production did. For field peas, the modeled Moscow no-till yield advantage "
        "was much larger than the tillage difference measured in a local field trial. An earlier pea sowing date explains part of the simulated advantage. "
        "These calendars and soil treatments should be interpreted as whole management systems. A result for one crop and soil does not establish field accuracy for another. "
        f"[Barley maturity and Moscow pea comparisons]({src}/field-calibration.md)",
        "Numbers are ordered **default / stock transfer / SoilN transfer**. The four crop columns show bu/acre per harvest. A dash indicates that the rotation had no harvest of that crop. "
        "The last column shows nitrate-N remaining on August 31 in the upper 23.6 inches of soil, in lb/acre. "
        "Reference and Reduced identify paired fertilizer schedules within a rotation. The assigned rates vary with the crop and preceding phase.",
        *tables,
        f"![Winter wheat yield and late-summer nitrate by crop rotation and gas equation](/weppcloud/static/{STATIC_PATH}/yield-and-nitrate.png)",
        "Dots are means of the twelve station–soil means, with the line spanning the smallest and largest site mean within each rotation. "
        "Wheat yield uses wheat harvests only. August nitrate includes all scored land-years, including fallow. The upper profile is the first 23.6 inches.",
        "### Climate variation",
        "The same four soils and all catalog treatments are represented at each station. Crop columns average each crop's harvests (bu/acre); "
        "August nitrate-N is lb/acre in the upper 23.6 inches. Each cell gives default / stock transfer / SoilN transfer.",
        table(["Weather station",*PUBLIC.values(),"August nitrate-N"],site_summary),
        "## What happens to nitrogen between crops?",
        "The model follows fertilizer added, nitrogen fixed from the atmosphere by legumes, and nitrogen removed from the field. "
        "These averages are lb N/acre/year, including fallow years. Gas is the nitrogen leaving by gaseous pathways in the budget. "
        "Surface export combines nitrogen in runoff and on sediment. Bottom loss is nitrogen crossing the deepest modeled layer. "
        "The table shows selected fluxes; deposition, other flow paths and changes in the soil inventory also enter the nitrogen balance. "
        "Each entry gives default / stock transfer / SoilN transfer.",
        nitrogen(data),
        f"Across all scored land-years the mean gaseous N loss was {gas['default']:.1f} lb N/acre/year under the project default, "
        f"{gas.stock:.1f} with the lower stock coefficient and {gas.soiln:.1f} with SoilN. Field yield alone cannot determine which gas-loss estimate is closer to the field value.",
        "The next table compares spring and late-summer nitrate stocks in lb N/acre. Upper means surface to 23.6 inches, lower means 23.6 to 47.2 inches. "
        "We count the share of each modeled soil layer within the interval and stop at the actual soil bottom. Values are snapshots on March 1 and August 31 of the same calendar year. "
        "A late-August inventory supplies a potential source for future crops; overwinter losses and root depth affect how much the next crop can use. "
        "Each cell gives default / stock transfer / SoilN transfer.",
        seasonal(data),
        "### What changes under Reduced nitrogen?",
        "Each of the 192 pairs shares its crop sequence, tillage, soil and weather. The first two columns give the equal-weight mean "
        "of case means under the default program settings. Each change is Reduced minus Reference at that gas setting. "
        "A negative change means that the reduced fertilizer program produced a smaller modeled amount. "
        "Surface phosphorus includes dissolved and sediment-associated exports. Bottom phosphorus crosses the lowest soil layer.",
        reduced_response(data),
        "## Tillage, runoff and erosion",
        "The following comparisons isolate management contrasts within the rotations with two, three or five fallow years per decade. "
        "Each comparison uses the same weather, surveyed soil, crop rotation, gas equation and fertilizer level. "
        "Modeled tillage treatments also change surface conductivity where the project specifies it. The comparisons include the joint response of soil and crop cover.",
        f"![Runoff and sediment under no-till, mulch and conventional tillage](/weppcloud/static/{STATIC_PATH}/tillage-comparisons.png)",
        "The figure shows mean annual runoff leaving the hillslope (mm/year) and sediment delivered (US short ton/acre/year) over years 11–30. "
        "Each line averages twelve station–soil combinations at the indicated fertilizer level. This is hillslope delivery before watershed routing.",
        "For strict ordering, no-till loses less than mulch till, and mulch till loses less than conventional till. "
        "Ordered ties allow equal losses, including zero. The last column counts comparisons that reverse at least one step.",
        table(["Equation","Measure","Window","Matched trios","Strict order","Ordered tie","Reversal"],tillage),
        "### Soil cover during summer fallow",
        "Eroded sediment also depends on straw and other surface cover between rows. Here each reported value is the mean percentage "
        "of interrill surface covered during May–August, averaged over sampled days within each fallow year, then equally over years "
        "and managed-fallow cases. The native element records showed zero live aboveground biomass on those sample days.",
        table(["Tillage", "Beta 5 rev. 6 (%)","Beta 6 default (%)","Stock transfer (%)","SoilN transfer (%)"],cover_rows),
        "### Wheat establishment after field pea",
        f"In the wheat/barley/field pea rotation, wheat showed live aboveground biomass in October–December after pea harvest in "
        f"{growth.loc['default','green']} of 720 seasons with the default, {growth.loc['stock','green']} of 720 with stock transfer "
        f"and {growth.loc['soiln','green']} of 720 with SoilN transfer. Revision 6 reported 720 of 720. This check tests whether the "
        "crop emerged before winter; a positive biomass value alone does not establish its yield the following summer.",
        "## Comparison with the previous regional study",
        "The beta 5 revision 6 study supports a matched historical comparison at **288 site–treatment combinations**: "
        "216 managed-fallow cases and 72 wheat/barley/field pea cases. Each comparison matches the same station, surveyed soil, treatment, simulation year and crop. "
        "The other **96** regional cases (wheat/barley/fallow and mixed spring legume/wheat) are new regional coverage. "
        "The older mixed-tillage Pullman example alone cannot supply twelve regional matches.",
        "The 288 matched cases have identical climate, prepared management and fertilizer schedule file hashes across editions. "
        f"For {same} of the prepared soil files the bytes also match exactly; for {len(checked)-same} the physical records match after removing comment lines. "
        "The previous study used its original chemistry, including its original gas-loss setting; the beta 6 default comparison keeps the native reference stock coefficient (0.8). "
        "Default minus beta 5 therefore measures the change in the model and its prepared inputs at the reference rate. Stock transfer minus default isolates the coefficient change in beta 6. Comparing SoilN transfer with stock transfer changes both equation and calibrated coefficient. The revision 6 values come from the archived annual results. "
        "The PCW wheat/barley/pea erosion and runoff comparison uses the event summary from both releases; "
        "the managed-fallow comparison uses delivery through the hillslope outlet. The area unit for sediment is the US short ton per land acre.",
        table(["Historical group","Measure","Matched harvests or land-years","Beta 5 rev. 6","Beta 6 default","Stock transfer","SoilN transfer"],comparison),
        "## Measurement and reproduction notes",
        "WEPP reports dry grain mass. We convert pounds of dry grain per acre to market bushels using a crop-specific dry weight per bushel. "
        "For wheat we use the local reporting convention of 60 lb at 13% moisture, or 52.2 lb dry. "
        "For barley the reference is 48 lb at 14.5% (41.04 lb dry); for field pea it is 60 lb at 16% (50.4 lb dry); for the modeled spring legume "
        "it is 60 lb at 14% (51.6 lb dry). This last value is used for the species represented in the catalog. "
        "Changing the public crop label does not change the grain conversion. These are reference masses per bushel and do not predict measured test weight. "
        "A US short ton is 2,000 lb. [USDA barley convention](https://www.nass.usda.gov/Surveys/Guide_to_NASS_Surveys/Prices/Chapter%20Two%20Prices%20Received%20v10.pdf#page=113) · "
        "[Dry pea moisture convention](https://methods.fieldtomarket.org/yield.html) · "
        "[Montana Extension pulse mass and bushel yields](https://extension-store.montana.edu/montguides/water-productivity-of-montana-crops) · "
        "[USDA pulse inspection handbook](https://www.ams.usda.gov/sites/default/files/media/PeaLentil.pdf#page=147)",
        f"The annual archive includes all 30 simulation years. The receipt for each calculation identifies the executed program, input files, outputs, and nutrient balance check. "
        f"Of 384 runs per setting the 30-year checker flagged {len(failed['default'])} with default, {len(failed['stock'])} with stock transfer and {len(failed['soiln'])} with SoilN transfer. See the receipts for case-specific diagnostics. "
        f"[Download annual values and run receipts]({src}/regional) · "
        "[Revision 6 study](https://github.com/rogerlew/wepppy/blob/9bb36e5771e2f63bce66ab76f52f0c1120a159ab/docs/work-packages/20261206_palouse_fallow_tillage/artifacts/revision6/regional/report.md)",
    ]
    return "\n\n".join(paper)+"\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--regional", type=Path, default=REGIONAL)
    parser.add_argument("--figures", type=Path, default=STATIC)
    parser.add_argument("--collect-cover", nargs=2, type=Path, metavar=("TRANSFER_STAGE", "DEFAULT_STAGE"),
                        help="Refresh the cover CSV from both native staging directories before rendering.")
    parser.add_argument("--audit-soils", nargs=2, type=Path, metavar=("REVISION6_RUNS", "TRANSFER_STAGE"),
                        help="Verify the historical physical inputs against both sets of receipts.")
    opts = parser.parse_args()
    if opts.audit_soils:
        audit_historical_inputs(*opts.audit_soils, opts.regional)
    if opts.collect_cover:
        collect_fallow_cover(*opts.collect_cover, opts.regional)
    transfer = load_data(opts.regional / "annual.csv.gz", ["stock","soiln"])
    default = load_data(opts.regional / "native-stock/annual.csv.gz", ["stock"])
    default["model"] = "default"
    data = pd.concat([default, transfer], ignore_index=True)
    write_figures(data, opts.figures)
    text = render(data, opts.regional)
    (opts.regional / "report.md").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
