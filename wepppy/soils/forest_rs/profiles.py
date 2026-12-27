"""Compose editable OFEs and ask Forest-RS for a V7778 compatibility export."""

import hashlib
import json
import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml

from wepppy.wepp.soils.utils.wepp_soil_util import (
    _compute_rosetta_wp_fc,
    _pars_to_string,
    _parse_disturbed_bd_override,
)

from . import batch

# Application-owned companion. Never take an executable or command from run data.
_EXPORTER = (
    Path(__file__).resolve().parents[3]
    / "wepp_runner"
    / "soil_tools"
    / "wepp_forest_rs_soil_v1"
)
_MARKER = "# forest-rs-soil-v1 sha256 "
_FIELDS = {
    "ki": "interrill_erodibility_kg_s_m4",
    "kr": "rill_erodibility_s_m",
    "shcrit": "critical_shear_pa",
    "kslast": "bottom_conductivity_mm_h",
    "avke": "surface_ksat_mm_h",
}


def _export(jobs):
    keys = [k for k, _ in jobs]
    if len(set(keys)) != len(keys):
        raise ValueError("Duplicate soil identity")
    result = subprocess.run(
        [str(_EXPORTER), "export-soil", "-"],
        input=json.dumps(jobs),
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode:
        raise ValueError(f"Forest-RS soil export failed: {result.stderr.strip()}")
    rows = json.loads(result.stdout)
    if [key for key, _ in rows] != keys:
        raise ValueError("Forest-RS soil identities differ from requests")
    return dict(rows)


def check_exporter():
    if not _EXPORTER.is_file() or not os.access(_EXPORTER, os.X_OK):
        raise RuntimeError("Install the Forest-RS soil v1 exporter for this producer")
    _export([])


def _digest(data):
    return hashlib.sha256(data).hexdigest()


def check_directory(root):
    root = Path(root)
    if root.is_symlink() or root.parent.is_symlink() or not root.is_dir():
        raise ValueError("Expected an unlinked generated soil directory")


def _regular(path):
    check_directory(path.parent)
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Expected a regular soil input {path.name}")


def verify_pairs(runs, ids):
    """Check only the admitted run siblings. Never rewrite a no-prep checkout."""
    check_directory(runs)
    for i in ids:
        sol = Path(runs) / f"p{i}.sol"
        source = sol.with_suffix(".soil.yaml")
        if (
            source.is_symlink()
            or sol.is_symlink()
            or not source.is_file()
            or not sol.is_file()
        ):
            raise ValueError(f"Missing or linked soil pair for {i}. Prepare again.")
        first, _, remainder = sol.read_bytes().partition(b"\n")
        marker, _, rest = remainder.partition(b"\n")
        first += b"\n"
        marker += b"\n"
        if (
            marker
            != f"{_MARKER}{_digest(source.read_bytes())} {_digest(first + rest)}\n".encode()
        ):
            raise ValueError(f"Stale soil pair for {i}. Prepare again.")


class _Loader(getattr(yaml, "CSafeLoader", yaml.SafeLoader)):
    def construct_mapping(self, node, deep=False):
        result = super().construct_mapping(node, deep=deep)
        if len(result) != len(node.value):
            raise ValueError("Duplicate soil YAML key")
        return result


def _load(path):
    _regular(path)
    with path.open() as stream:
        doc = yaml.load(stream, Loader=_Loader)
    if not isinstance(doc, dict) or doc.get("schema") != "wepp-forest-soil-v1":
        raise ValueError(f"Expected wepp-forest-soil-v1 in {path.name}")
    return doc


def _dump(doc):
    return yaml.dump(
        doc, sort_keys=False, Dumper=getattr(yaml, "CSafeDumper", yaml.SafeDumper)
    )


def _source(path):
    if os.path.lexists(str(path) + ".retention.json"):
        raise ValueError("Experimental retention is unsupported by forest_rs")
    _regular(Path(path))
    text = Path(path).read_text(encoding="utf-8")
    if _MARKER in text:
        raise ValueError(f"Missing authoritative soil YAML for {Path(path).name}")
    return text


def _destination(directory, key):
    if not key or key in (".", "..") or any(ch in key for ch in "/\\\0\r\n"):
        raise ValueError("Invalid generated soil key")
    return Path(directory) / (key + ".sol")


def _publish(files):
    root = files[0][0].parent
    check_directory(root)
    seen = set()
    for path, _ in files:
        if (
            path.parent != root
            or path in seen
            or os.path.lexists(str(path) + ".retention.json")
        ):
            raise ValueError(
                f"Duplicate, mixed or experimental destination {path.name}"
            )
        seen.add(path)
        if os.path.lexists(path):
            _regular(path)
    # Preserve existing access restrictions. New files respect the project umask.
    with TemporaryDirectory(dir=root, prefix=".forest-soils-") as staging:
        staging = Path(staging)
        staged = []
        for i, (path, text) in enumerate(files):
            new = staging / f"new-{i}"
            old = staging / f"old-{i}"
            with new.open("xb") as stream:
                stream.write(text.encode())
                if path.exists():
                    os.fchmod(stream.fileno(), path.stat().st_mode & 0o777)
                    os.link(path, old, follow_symlinks=False)
            staged.append((path, new, old))
        published = []
        try:
            for path, new, old in staged:
                os.replace(new, path)
                published.append((path, old))
        except OSError:
            for path, old in reversed(published):
                if old.exists():
                    os.replace(old, path)
                else:
                    path.unlink(missing_ok=True)
            raise


def _pairs(outputs):
    """Validate every result and selected binary capacity before staging files."""
    if not outputs:
        return
    jobs = []
    for key, _, doc, _, comments in outputs:
        jobs.append((key, comments + _dump(doc)))
    exports = _export(jobs)
    batch(
        "inspect",
        [
            (key, {"source": exports[key], "capacity": cap})
            for key, _, _, cap, _ in outputs
        ],
    )
    files = []
    for (key, path, _, _, comments), (_, text) in zip(outputs, jobs, strict=True):
        first, rest = exports[key].split("\n", 1)
        body = first + "\n" + comments + rest
        marker = f"{_MARKER}{_digest(text.encode())} {_digest(body.encode())}\n"
        files.extend(
            [
                (path.with_suffix(".soil.yaml"), text),
                (path, first + "\n" + marker + comments + rest),
            ]
        )
    _publish(files)


def _specialization(task):
    if task["sol_ver"] != 7778 or task.get("base_quality") is not None:
        raise ValueError("forest_rs requires generated SSURGO V7778")
    values = dict(task["replacements"] or {})
    if values.get("avke") is None:
        values["avke"] = values.get("ksat")
    spec = {
        "lookup": task.get("lookup_class") or task["disturbed_mukey"],
        "land_use": task.get("land_use") or values.get("luse"),
        "texture": task.get("texture") or values.get("stext"),
    }
    for key, field in _FIELDS.items():
        value = str(values.get(key)).strip()
        if value.lower() not in ("", "none"):
            spec[field] = (
                {"multiply": float(value[1:])}
                if value.startswith("*")
                else float(value)
            )
    bd = _parse_disturbed_bd_override(values.get("bd"))
    if bd is not None:
        spec["first_layer_bulk_density_g_cm3"] = bd
    if task.get("h0_max_om") is not None:
        spec["remove_first_layer_at_organic_matter_pct"] = task["h0_max_om"]
    return spec


def _retention(docs, keys, capacity):
    """Let Forest select the surviving first layer before estimating retention."""
    if not keys:
        return
    preview = _export([(key, _dump(docs[key])) for key in keys])
    selected = batch(
        "inspect",
        [(k, {"source": v, "capacity": capacity}) for k, v in preview.items()],
    )
    for key, doc in selected.items():
        layer = doc["ofes"][0]["layers"][0]
        wp, fc = _compute_rosetta_wp_fc(
            {
                "sand": layer["sand_pct"],
                "clay": layer["clay_pct"],
                "bd": layer["fine_earth_bulk_density_g_cm3"],
            }
        )
        docs[key]["ofes"][0]["specialization"]["first_layer_retention"] = {
            "prepared_wp_m3_m3": round(wp, 4),
            "prepared_fc_m3_m3": round(fc, 4),
        }


def disturb(tasks, plans, directory, capacity, ksflag):
    docs, outputs, jobs, estimate = {}, {}, [], []
    for task in tasks:
        key = task["disturbed_mukey"]
        destination = _destination(directory, key)
        path = Path(task["source_soil_path"])
        if (
            destination != Path(task["output_path"])
            or destination == path
            or key in outputs
        ):
            raise ValueError("Invalid or duplicate disturbed destination")
        outputs[key] = destination
        if os.path.lexists(str(path) + ".retention.json"):
            raise ValueError("Experimental retention is unsupported by forest_rs")
        sibling = path.with_suffix(".soil.yaml")
        if sibling.exists():
            docs[key] = _load(sibling)
        else:
            jobs.append((key, {"source": _source(path), "capacity": capacity}))
    docs.update(batch("inspect", jobs))
    for task in tasks:
        key = task["disturbed_mukey"]
        (ofe,) = docs[key]["ofes"]
        ofe.setdefault("source_key", Path(task["source_soil_path"]).stem)
        spec = ofe["specialization"] = _specialization(task)
        if "first_layer_bulk_density_g_cm3" in spec and task.get(
            "recompute_wp_fc_using_rosetta_on_bd_override"
        ):
            estimate.append(key)
    _retention(docs, estimate, capacity)
    files = [(key, path, docs[key], capacity, "") for key, path in outputs.items()]
    for plan in plans:
        key = plan["key"]
        dst = _destination(directory, key)
        if dst.name != plan["sol_fn"] or key != f"hill_{plan['topaz_id']}.mofe":
            raise ValueError("Invalid stack identity")
        ofes = []
        for name, use in zip(plan["stack"], plan["land_uses"], strict=True):
            path = Path(name)
            if path.parent != Path(directory) or path == dst or path.suffix != ".sol":
                raise ValueError("Invalid stack member")
            doc = docs.get(path.stem)
            if doc is None:
                doc = _load(path.with_suffix(".soil.yaml"))
            (ofe,) = doc["ofes"]
            # A lookup miss can share an unchanged intermediate across land uses.
            if ofe.get("specialization") is not None:
                ofe = dict(
                    ofe, specialization=dict(ofe["specialization"], land_use=use)
                )
            ofes.append(ofe)
        stack = {
            "schema": "wepp-forest-soil-v1",
            "frost_and_conductivity_adjustment": bool(ksflag),
            "ofes": ofes,
        }
        files.append((key, dst, stack, capacity, ""))
    _pairs(files)


def prepare(tasks, *, multi=False):
    outputs = []
    for args in tasks:
        if multi:
            from wepppy.runtime_paths.wepp_inputs import with_input_file_path

            (
                topaz,
                wepp_id,
                wd,
                runs,
                _,
                k,
                sat,
                _,
                _,
                clip,
                depth,
                minimum,
                minimum_depth,
                pars,
                _,
                uploaded,
                ratios,
                _,
                capacity,
            ) = args
            if not str(topaz).isdigit() or not str(wepp_id).isdigit():
                raise ValueError("Invalid hillslope identity")
            destination = _destination(runs, f"p{wepp_id}")
            with with_input_file_path(
                wd,
                f"soils/hill_{topaz}.mofe.soil.yaml",
                purpose="wepp-prep-multi-ofe-soils",
                tolerate_mixed=True,
                mixed_prefer="archive",
                allow_materialize_fallback=True,
            ) as path:
                doc = _load(Path(path))
        else:
            (
                topaz,
                path,
                dst,
                k,
                pars,
                sat,
                clip,
                depth,
                minimum,
                minimum_depth,
                uploaded,
                capacity,
                tillage,
            ) = args
            if tillage is not None:
                raise ValueError("forest_rs does not support Palouse tillage")
            destination = Path(dst)
            if destination == Path(path) or not (
                destination.name.startswith("p")
                and destination.stem[1:].isdigit()
                and destination.suffix == ".sol"
            ):
                raise ValueError("Invalid hillslope destination")
            if str(path).endswith(".soil.yaml"):
                doc = _load(Path(path))
            else:
                doc = batch(
                    "inspect",
                    [(str(topaz), {"source": _source(path), "capacity": capacity})],
                )[str(topaz)]
            ratios = (None, None)
        if uploaded:
            raise ValueError("forest_rs requires generated soils")
        controls = {
            "initial_saturation_fraction": sat,
            "bottom_conductivity_mm_h": k,
            "minimum_depth_mm": minimum_depth if minimum else None,
            "maximum_depth_mm": depth if clip else None,
            "upper_lateral_to_vertical_ratio": ratios[0],
            "lower_lateral_to_vertical_ratio": ratios[1],
        }
        doc["preparation"] = {name: v for name, v in controls.items() if v is not None}
        comments = ""
        if pars is not None:
            comments = (
                "# forest_rs::modify_kslast"
                + _pars_to_string(pars).replace("\n", " ").replace("\r", " ")
                + "\n"
            )
        outputs.append((str(topaz), destination, doc, capacity, comments))
    _pairs(outputs)
