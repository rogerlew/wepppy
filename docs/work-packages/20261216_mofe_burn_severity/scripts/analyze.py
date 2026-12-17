"""Compute paired area-composition errors and cell-level agreement from retained inputs."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ART = Path(__file__).resolve().parents[1] / "artifacts"
CLASSES = ["unburned", "low", "moderate", "high"]
CLASS_INDEX = {label: i for i, label in enumerate(CLASSES)}


def distribution(classes, weights):
    classes = np.asarray(classes, dtype=int)
    weights = np.asarray(weights, dtype=float)
    if not np.isin(classes, range(4)).all() or not (weights >= 0).all() or weights.sum() <= 0:
        raise ValueError("Invalid class or empty area distribution")
    return np.bincount(classes, weights=weights, minlength=4) * 100 / weights.sum()


def summarize(rows, watershed, run, layout, method, mapped_pct, modeled_pct):
    for label, ref, model in zip(CLASSES, mapped_pct, modeled_pct):
        rows.append(dict(watershed=watershed, runid=run, layout=layout, method=method,
                         severity=label, reference_pct=ref, modeled_pct=model,
                         bias_pp=model-ref))


def read_model(rid):
    model = pd.read_csv(ART / "model" / f"{rid}.csv.gz")
    model["assigned"] = model.severity.map(CLASS_INDEX)
    keys = ["topaz_id", "ofe"]
    hills = model.groupby("topaz_id")
    if (model.duplicated(keys).any() or model.assigned.isna().any()
            or not np.allclose(hills.length_fraction.sum(), 1)
            or not (hills.size() == hills.num_ofes.first()).all()):
        raise ValueError(f"Invalid OFE table for {rid}")
    model["area"] = model.hill_area_m2 * model.length_fraction
    return model


def cell_assign(rows, model, hill_key, segment_key):
    lookup = model.set_index(["topaz_id", "ofe"]).assigned
    idx = pd.MultiIndex.from_arrays([rows[hill_key], rows[segment_key]])
    return lookup.reindex(idx).to_numpy()


def main():
    pairs = pd.read_csv(ART / "pairing.csv")
    common = pd.read_csv(ART / "reference_common.csv.gz")
    native = pd.read_csv(ART / "reference_native.csv.gz")
    metadata = json.loads((ART / "reference_metadata.json").read_text())
    expected = set(pairs.runid)
    references = {record[key] for record in metadata.values() for key in ("single_id", "mofe_id")}
    if (len(expected) != 14 or len(metadata) != 7 or references != expected
            or set(native.runid) != expected or set(common.watershed) != set(metadata)):
        raise ValueError("Incomplete seven-pair analysis")
    rows, agreement, coverage, physical, confusion = [], [], [], [], []
    for name, meta in metadata.items():
        paired = pairs[pairs.runid.isin([meta["single_id"], meta["mofe_id"]])]
        if len(paired) != 2 or paired.watershed.nunique() != 1:
            raise ValueError(f"Pair mismatch for {name}")
        watershed = paired.iloc[0].watershed
        cells = common[common.watershed == name].copy()
        cells["single_ofe"] = 1
        if cells.pixels.sum() != meta["intersection_pixels"]:
            raise ValueError(f"Intersection mismatch for {name}")
        for run in paired.itertuples():
            model = read_model(run.runid)
            nat = native[native.runid == run.runid]
            if (nat.pixels <= 0).any():
                raise ValueError("Invalid pixel count")
            layout = run.layout
            hill, segment = ("single_topaz", "single_ofe") if layout == "single" else ("mofe_topaz", "ofe")
            cells[layout] = cell_assign(cells, model, hill, segment)
            # Full model area shares and native reference assume source gaps carry no burn.
            # Report this separately from scores limited to observed classes.
            ref = nat.reference.replace({255: 0})
            native_ref = distribution(ref, nat.pixels)
            model_pct = distribution(model.assigned, model.area)
            summarize(rows, watershed, run.runid, layout, "whole_model", native_ref, model_pct)
            slope_area = model.length_m * model.width_m
            summarize(rows, watershed, run.runid, layout, "slope_area",
                      native_ref, distribution(model.assigned, slope_area))
            physical.append(dict(watershed=watershed, layout=layout, runid=run.runid,
                                 hills=model.topaz_id.nunique(), ofes=len(model),
                                 model_hillslope_ha=model.area.sum()/10000,
                                 slope_file_ha=slope_area.sum()/10000,
                                 native_pixels=nat.pixels.sum(),
                                 native_unknown_pct=100*nat.loc[nat.reference == 255,"pixels"].sum()/nat.pixels.sum()))
        # Restrict both layouts to the same pixels with recoverable assignments.
        have_models = cells.single.notna() & cells.multiple.notna()
        same = cells.reference_single == cells.reference_mofe
        measured = same & (cells.reference_single != 255)
        valid = have_models & measured
        if not valid.any():
            raise ValueError(f"No classified shared pixels for {name}")
        source_same = cells.source_single == cells.source_mofe
        source_valid = have_models & source_same & (cells.source_single != 255)
        coverage.append(dict(watershed=watershed, intersection_pixels=cells.pixels.sum(),
                             missing_assignment_pixels=cells.loc[~have_models,"pixels"].sum(),
                             disagreeing_reference_pixels=cells.loc[~same,"pixels"].sum(),
                             both_unknown_pixels=cells.loc[same & ~measured,"pixels"].sum(),
                             normalized_scored_pixels=cells.loc[valid,"pixels"].sum(),
                             source_disagreements=cells.loc[~source_same,"pixels"].sum(),
                             source_scored_pixels=cells.loc[source_valid,"pixels"].sum(),
                             common_cell_m2=meta["common_pixel_m2"],
                             common_ha=cells.pixels.sum()*meta["common_pixel_m2"]/10000,
                             source_scored_ha=cells.loc[source_valid,"pixels"].sum()*meta["common_pixel_m2"]/10000))
        comparisons = [
            ("source_classified", source_valid),
            ("common_classified", valid),
            ("common_background", have_models),
        ]
        for method, mask in comparisons:
            sub = cells[mask]
            # For the background sensitivity use the single project's reference on the common grid.
            ref = sub.source_single if method == "source_classified" else sub.reference_single.replace({255: 0})
            mapped = distribution(ref, sub.pixels)
            for run in paired.itertuples():
                predicted = sub[run.layout].astype(int)
                summarize(rows, watershed, run.runid, run.layout, method, mapped,
                          distribution(predicted, sub.pixels))
                agreement.append(dict(watershed=watershed, layout=run.layout, method=method,
                                      agreement_pct=100*sub.loc[predicted == ref,"pixels"].sum()/sub.pixels.sum()))
                matrix = sub.assign(observed=ref, predicted=predicted).groupby(["observed","predicted"]).pixels.sum()
                for (obs, pred), count in matrix.items():
                    confusion.append((watershed, run.layout, method, CLASSES[obs], CLASSES[pred], count))
    shares = pd.DataFrame(rows)
    # Compare the mix within burned area independently of the total area assigned a burn.
    burned = shares.loc[shares.severity != "unburned"].copy()
    group = ["watershed","method","layout"]
    for column in ["reference_pct", "modeled_pct"]:
        total_burned = burned.groupby(group)[column].transform("sum")
        if (total_burned <= 0).any():
            raise ValueError("Undefined burned-only composition")
        burned[column] *= 100 / total_burned
    burned["bias_pp"] = burned.modeled_pct - burned.reference_pct
    burned_tv = burned.assign(error=burned.bias_pp.abs()/2).groupby(group).error.sum().unstack()
    burned_tv["gain_pp"] = burned_tv.single - burned_tv.multiple
    tv = shares.assign(error=shares.bias_pp.abs()/2).groupby(group).error.sum().unstack()
    tv["gain_pp"] = tv.single - tv.multiple
    for name, data in [("class_shares", shares), ("paired_errors", tv.reset_index()),
                       ("burned_only_errors", burned_tv.reset_index()), ("burned_only_shares", burned),
                       ("agreement", pd.DataFrame(agreement)), ("coverage", pd.DataFrame(coverage)),
                       ("run_sizes", pd.DataFrame(physical)), ("confusion", pd.DataFrame(confusion,
                        columns=["watershed","layout","method","observed","predicted","pixels"]))]:
        data.to_csv(ART / f"{name}.csv", index=False, float_format="%.8f")


if __name__ == "__main__":
    main()
