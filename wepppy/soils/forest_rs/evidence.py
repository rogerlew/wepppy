"""R7 survey acquisition and offline v2 staging. No project settings or API 1 fallback."""

import hashlib
import json
import math
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.error import HTTPError
from urllib.request import Request, urlopen

# Canonical R6 metadata, including release, projection, source SHA-256 and units.
METADATA = "ef3c4209453422716f12253e25fc516ff2c178b763c8c717ace09175e6c286bf"
POLICY = "rock-mineral-v1"
LIMIT = 16 * 1024 * 1024
IDENTITY = ("dataset", "release", "profile")


def encoded(value):
    return json.dumps(
        value, sort_keys=True, allow_nan=False, separators=(",", ":")
    ).encode()


def digest(value):
    return hashlib.sha256(encoded(value)).hexdigest()


def publish(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write(encoded(payload))
            f.flush()
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)


def _unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate survey field")
    return obj


def _fetch(url, payload=None):
    req = Request(
        url,
        data=encoded(payload) if payload is not None else None,
        headers={"Content-Type": "application/json"},
    )
    with urlopen(req, timeout=12) as response:
        if (
            response.status != 200
            or response.headers.get_content_type() != "application/json"
        ):
            raise ValueError("unexpected survey response")
        raw = response.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise ValueError("oversized survey body")
        return json.loads(raw, object_pairs_hook=_unique)


def verify(meta, keys, body):
    if any(body.get(k) != meta[k] for k in IDENTITY):
        raise ValueError("survey release or profile changed")
    t = body["tables"]
    if set(t) != set(meta["tables"]) or body["counts"] != {
        k: len(v) for k, v in t.items()
    }:
        raise ValueError("incomplete survey projection")
    ids = {}
    for table, rows in t.items():
        spec = meta["tables"][table]
        pk = spec["key"]
        for r in rows:
            if r.keys() != spec["fields"].keys():
                raise ValueError(f"wrong fields in {table}")
            for field, (kind, _) in spec["fields"].items():
                value = r[field]
                if value is None and kind != "id":
                    continue
                if kind == "id":
                    valid = (
                        isinstance(value, str)
                        and value.isascii()
                        and value.isdigit()
                        and not value.startswith("0")
                    )
                elif kind == "REAL":
                    valid = type(value) in (float, int) and math.isfinite(value)
                else:
                    valid = type(value) is (int if kind == "INTEGER" else str)
                if not valid:
                    raise ValueError(f"invalid {table}.{field}")
        seq = [r[pk] for r in rows]
        ids[pk] = set(seq)
        if seq != sorted(ids[pk], key=int):
            raise ValueError(f"duplicate or unordered {pk}")
    if body["missing"] or ids["mukey"] != set(keys):
        raise ValueError(f"survey key mismatch, missing {body['missing']}")
    for table, rows in t.items():
        for field in meta["tables"][table]["fields"].keys() & ids.keys():
            if any(r[field] not in ids[field] for r in rows):
                raise ValueError(f"orphan {table}.{field}")
    return t


def acquire(base_url, keys, cache, catalog_id, fetch=_fetch):
    """Use the configured trusted service. Keep raw and resolved identities separate."""
    meta = fetch(base_url + "/v2/metadata")
    if digest(meta) != METADATA:
        raise ValueError("unsupported survey metadata, reacquire the pinned release")
    keys = sorted(set(map(str, keys)), key=int)
    if not keys:
        raise ValueError("empty survey selection")
    groups = []
    pending = []

    def read(batch):
        req = {**{k: meta[k] for k in IDENTITY}, "mukeys": batch}
        identity = digest([base_url, METADATA, req, POLICY, catalog_id])
        path = Path(cache) / "survey-v2" / (identity + ".json")
        if path.is_file():
            record = json.loads(path.read_bytes(), object_pairs_hook=_unique)
            body = record["body"]
            if record["sha256"] != digest([identity, body]):
                raise ValueError("survey cache checksum mismatch")
        else:
            try:
                body = fetch(base_url + "/v2/survey", req)
            except HTTPError as error:
                if error.code != 413 or len(batch) == 1:
                    raise
                mid = len(batch) // 2
                read(batch[:mid])
                read(batch[mid:])
                return
            pending.append((path, {"body": body, "sha256": digest([identity, body])}))
        groups.append(verify(meta, batch, body))

    limit = meta["max_mukeys"]
    for i in range(0, len(keys), limit):
        read(keys[i : i + limit])
    for path, record in pending:
        publish(path, record)
    return groups


def catalog(directory, native):
    """Load once per national build. Caller supplies the approved PyO3 module."""
    src = Path(directory)
    manifest = json.loads((src / "manifest.json").read_bytes())
    if digest(manifest["metadata"]) != METADATA or native.SURVEY_API_VERSION != 2:
        raise ValueError("incompatible native survey inputs")
    pool = native.SurveyCatalog()
    for name, expected in manifest["parts"].items():
        if Path(name).name != name or not name.endswith(".ndjson"):
            raise ValueError("invalid partition path")
        raw = (src / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError(f"partition drift {name}")
        pool.add(raw.decode())
    if (
        pool.freeze() != manifest["counts"]["mapunit"]
        or manifest["counts"]["mapunit"] != 331762
    ):
        raise ValueError("incomplete national catalog")
    with Path(native.__file__).open("rb") as f:
        binary = hashlib.file_digest(f, "sha256").hexdigest()
    return pool, digest([manifest, binary, POLICY])


def resolve(groups, pool):
    units = {}
    for group in groups:
        result = json.loads(pool.derive(encoded(group).decode()))
        if (
            result.keys() != {r["mukey"] for r in group["mapunit"]}
            or units.keys() & result.keys()
        ):
            raise ValueError("native survey result identity mismatch")
        units.update(result)
    return units


def stage(path, footprints, units, catalog_id, *, saturation, frost, raster_sha256):
    """Each OFE gives areas in m² by source MUKEY and the full mapped area."""
    if not footprints or not 0 <= saturation <= 1 or type(frost) is not bool:
        raise ValueError("invalid soil preparation")
    ofes = []
    evidence = []
    for total, areas in footprints:
        if (
            not math.isfinite(total)
            or total <= 0
            or any(not math.isfinite(a) or a <= 0 for a in areas.values())
            or not math.isclose(
                math.fsum(areas.values()), total, abs_tol=0, rel_tol=1e-12
            )
        ):
            raise ValueError("unresolved footprint area")
        weights = []
        candidates = []
        for key, a in sorted(areas.items()):
            unit = units[key]
            if (
                unit["status"] != "candidate"
                or unit["mukey"] != key
                or not 0 <= unit["rock_pct"] <= 100
                or unit["total_pct"] != 100
            ):
                raise ValueError(f"unresolved survey unit {key}: {unit['reasons']}")
            weights.append(a * unit["rock_pct"] / 100)
            if unit["rock_pct"] < 100:
                candidates.append((a * (100 - unit["rock_pct"]), key, unit["mineral"]))
        if candidates:
            largest = max(c[0] for c in candidates)
            leaders = [c for c in candidates if c[0] == largest]
            if len({digest(c[2]) for c in leaders}) > 1:
                raise ValueError("ambiguous mineral leader")
            _, key, base = leaders[0]
            profile = dict(base, initial_saturation_fraction=saturation)
            fraction = math.fsum(weights) / total
            if not 0 <= fraction < 1:
                raise ValueError("inconsistent mineral area")
        else:
            key = min(areas, key=int)
            profile = None
            fraction = 1.0
        ofes.append(
            {"source_key": key, "rock_area_fraction": fraction, "mineral": profile}
        )
        evidence.append(
            {
                "area_m2": total,
                "weights_m2": areas,
                "leader": key if candidates else None,
            }
        )
    base = {
        "schema": "wepp-forest-soil-v2",
        "frost_and_conductivity_adjustment": frost,
        "ofes": ofes,
    }
    receipt = {
        "schema": "forest-evidence-v1",
        "base_sha256": digest(base),
        "metadata_sha256": METADATA,
        "catalog": catalog_id,
        "policy": POLICY,
        "raster_sha256": raster_sha256,
        "footprints": evidence,
        "units": {k: units[k] for _, a in footprints for k in a},
    }
    # JSON is the flow-style YAML subset. Publish only after all OFEs pass.
    path = Path(path)
    publish(path.with_suffix(".evidence.json"), receipt)
    publish(path, base)
    return receipt
