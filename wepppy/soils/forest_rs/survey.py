"""Materialize native derivations for the existing SSURGO writers and receipts."""

from functools import lru_cache

from wepppy.soils.ssurgo import ssurgo

from . import batch


@lru_cache(maxsize=4096)
def _estimate(sand, clay, bd):
    kw = {"sand": sand, "clay": clay, "silt": 100.0 - sand - clay}
    if bd is None:
        prediction = ssurgo.Rosetta2().predict_kwargs(**kw)
    else:
        prediction = ssurgo.Rosetta3().predict_kwargs(**kw, bd=bd)
    return {k: float(prediction[k]) for k in ("wp", "fc", "ks")}


def _derive(view, keys):
    jobs = [
        (
            str(key),
            [
                [dict(row) for row in view.get_layers(c["cokey"])]
                for c in view.get_components(key)
            ],
        )
        for key in keys
    ]
    results = batch("derive", jobs)
    retry = []
    for key, components in jobs:
        selected = results[key]
        if selected is None:
            continue
        layers = components[selected["index"]]
        for raw, h in zip(layers, selected["rows"], strict=True):
            if h["needs_estimate"]:
                raw["estimate"] = _estimate(
                    h["sandtotal_r"], h["claytotal_r"], raw["dbthirdbar_r"]
                )
        if any("estimate" in row for row in layers):
            retry.append((key, components))
    results.update(batch("derive", retry))
    return results


class _Horizon(ssurgo.Horizon):
    def __init__(self, view, raw, values):
        self.__dict__.update(raw)
        self.__dict__.update({k: v for k, v in values.items() if k != "valid"})
        self.texture = view.get_texture(self.chkey)
        self.fragvol_r = view.get_fragvol_r(self.chkey)
        self.reskind = view.get_reskind(self.cokey)
        self.retention_source = {k: raw.get(k) for k in ssurgo._retention.SOURCE_FIELDS}
        model = "rosetta2" if raw["dbthirdbar_r"] is None else "rosetta3"
        self.retention_branches = {
            k: model if values["estimated_" + k] else "source-capped-mass"
            for k in ("wp", "fc")
        }
        self.horizon_build_notes = []
        if values["valid"]:
            if values["needs_estimate"]:
                raise RuntimeError(f"wepppyo3 missing estimate for chkey {self.chkey}")
            for key, source in self.retention_branches.items():
                if source == model:
                    self.horizon_build_notes.append(
                        f"  {self.chkey}::{key} estimated from {model}"
                    )
            if raw["ksat_r"] is None:
                self.horizon_build_notes.append(
                    f"  {self.chkey}::ksat_r estimated from {model}"
                )
            if raw["sieveno10_r"] is None:
                self.horizon_build_notes.append(
                    f"  {self.chkey}::default rock content {self.smr}%"
                )


class _Generated(ssurgo.WeppSoil):
    """Reuse the V7778 formatter, source metadata, summary and boundary writer."""

    def __init__(self, selection, view, key, sat, ksflag):
        self._selection = selection
        super().__init__(
            view,
            key,
            sat,
            ksflag=ksflag,
            horizon_defaults={
                "sandtotal_r": 66.8,
                "claytotal_r": 7.0,
                "om_r": 7.0,
                "cec7_r": 11.3,
                "sandvf_r": 10.0,
                "smr": 55.5,
            },
        )

    def _v7778_bottom_conductivity_mm_h(self) -> float:
        """ADR-0194. Convert mapped survey K from µm/s, including measured zero."""
        if self.res_lyr_i is None:
            return 0.10
        return self.res_lyr_ksat * 3.6

    def build(self):
        view = self.ssurgo_c
        components = view.get_components(self.mukey)
        self.build_notes = []
        self.log = [
            f"mukey: {self.mukey}",
            f"forest_soils API 1, {len(components)} components",
        ]
        result = self._selection
        if result is None:
            names = [c["compname"].lower() for c in components]
            self.is_urban = any("urban" in n for n in names)
            self.is_water = not self.is_urban and any("water" in n for n in names)
            if self.is_urban or self.is_water:
                self._build_description()
            return
        component = components[result["index"]]
        self.majorComponent = ssurgo.MajorComponent(component)
        layers = view.get_layers(component["cokey"])
        self.horizons = [
            _Horizon(view, raw, h)
            for raw, h in zip(layers, result["rows"], strict=True)
        ]
        self.horizons_mask = [h["valid"] for h in result["rows"]]
        self.num_layers = result["count"]
        self.res_lyr_i = result["restriction"]
        self.res_lyr_ksat = result["bed_ksat"]
        self.log.extend(
            [
                f"selected cokey {self.majorComponent.cokey}",
                f"horizons mask: {self.horizons_mask}",
            ]
        )
        for h in self.horizons:
            self.build_notes.extend(h.horizon_build_notes)
        if not ssurgo.isfloat(self.majorComponent.albedodry_r):
            self._compute_albedo()
        self.build_notes.append(f"  res_lyr_i {self.res_lyr_i}")
        self._build_description()


def build(collection, sat, ksflag, capacity):
    factory = ssurgo.SurgoCollectionWorkerViewFactory(
        **(
            {"db_path": collection._db_path}
            if collection._db_path
            else {"conn": collection.conn}
        )
    )
    keys = sorted(collection.mukeys)
    view = factory.build(set(keys), collection.source_data)
    results = _derive(view, keys)
    valid, invalid, checks = {}, {}, []
    for key in keys:
        soil = _Generated(results[str(key)], view, key, sat, ksflag)
        if soil.valid():
            source = soil.build_file_contents(max_horizons=capacity)
            checks.append((str(key), {"source": source, "capacity": capacity}))
            valid[key] = soil
        else:
            invalid[key] = soil
    batch("inspect", checks)
    collection.weppSoils, collection.invalidSoils = valid, invalid
