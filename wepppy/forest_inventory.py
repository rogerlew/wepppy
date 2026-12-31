"""Paired qualification inventory. Only the application supplies these pins."""

import json
import subprocess
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

from wepp_runner.forest_groundwater import Candidate
from wepp_runner.forest_release import digest

PROFILES = {
    "daily": ("observed_parquet_v1", 2),
    "hourly": ("observed_hourly_parquet_v1", 3),
}
METHOD = "bounded_smooth_v1"
CLOCK = "utc_hour_start_fixed_local_offset"


def _sidecar(path, expected):
    meta = path.with_name(path.name + ".json")
    if path.resolve(strict=True) != path or meta.is_symlink():
        raise ValueError("Require canonical executable and sidecar paths")
    raw = meta.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Untrusted sidecar for {path.name}")
    return json.loads(raw)


@dataclass(frozen=True)
class Inventory:
    """Development pair only. The installed release registry stays independent."""

    forest: Candidate
    hill_metadata: str
    watershed_metadata: str
    forest_tag: str
    generator: Path
    generator_sha: str
    generator_metadata: str
    generator_commit: str
    generator_tag: str
    catalog: str
    builder_sha: str
    mapping_sha: str

    def probe(self):
        """Verify one live inventory for all choices in a single request."""
        from wepppy.soils.forest_rs import kernel

        native = kernel()
        if (
            getattr(native, "SURVEY_API_VERSION", None) != 2
            or digest(Path(native.__file__)) != self.builder_sha
        ):
            raise ValueError("Unqualified survey library")
        readers = []
        for path, expected in (
            (self.forest.writer, self.hill_metadata),
            (self.forest.router, self.watershed_metadata),
        ):
            info = _sidecar(path, expected)
            if info["release_tag"] != self.forest_tag:
                raise ValueError(f"Untrusted Forest tag for {path.name}")
            readers.append(info["features"])
        self.forest.check()  # both live roles, release identity, HBP and native interchange
        info = _sidecar(self.generator, self.generator_metadata)
        expected = {
            "schema": "cligen-binary-release-metadata-v1",
            "binary_role": "climate",
            "binary_name": self.generator.name,
            "release_tag": self.generator_tag,
            "source_commit": self.generator_commit,
            "sha256": self.generator_sha,
            "validation": {"status": "candidate"},
        }
        if (
            any(info.get(k) != v for k, v in expected.items())
            or digest(self.generator) != self.generator_sha
        ):
            raise ValueError("Untrusted CLIGEN generator")
        raw = subprocess.check_output(
            [self.generator, "capabilities", "--json"], timeout=10, env={}
        )
        live = json.loads(raw)
        features = info["features"]
        if sha256(raw).hexdigest() != info["capabilities_sha256"]:
            raise ValueError("Stale generator capabilities")
        return readers, features, live

    def verify(self, choice, source):
        self.require(self.probe(), choice, source)

    @staticmethod
    def require(verified, choice, source):
        readers, features, live = verified
        profile, schema = PROFILES[choice]
        method = "daily_vp_v1" if source == "Daymet" else "melodist_h4_v1"
        for cap in readers:
            if (
                "wepp-forest-soil-v2" not in cap.get("soil_yaml_schemas", [])
                or schema not in cap.get("climate_parquet_versions", [])
                or "melodist_h4_v1" not in cap.get("climate_hourly_humidity", [])
                or cap.get("default_hourly_temperature") != "smoothed"
                or cap.get("default_snow_precipitation_phase")
                != "harder_pomeroy_hourly"
                or cap.get("default_snowpack_model") != "single_layer_hourly"
                or not cap.get("default_distributed_hydrology")
                or (
                    choice == "hourly"
                    and METHOD not in cap.get("climate_hourly_air", [])
                )
            ):
                raise ValueError("Incompatible Forest reader")
        if (
            features["profiles"].get(profile) != schema
            or profile not in live["generation_profiles"]
            or schema not in live["cli_parquet_versions"]
            or method not in features["humidity_input_methods"]
            or method not in live["humidity_input_methods"]
            or "melodist_h4_v1" not in live["humidity_output_methods"]
            or "masked_gregorian_v1" not in live["observed_calendars"]
            or live.get("observed_parquet_files_per_series") != 1
            or (
                choice == "hourly"
                and (
                    features.get("hourly_method") != METHOD
                    or features.get("hourly_variable") != "air_temperature"
                    or features.get("clock") != CLOCK
                    or METHOD not in live.get("hourly_air_methods", [])
                    or live.get("observed_hourly_parquet_files_per_series") != 2
                )
            )
        ):
            raise ValueError("Incompatible CLIGEN profile or clock")


def pinned():
    """Only the application selects the isolated Forest inventory."""
    raw = json.loads(Path(__file__).with_name("forest_r11.json").read_bytes())[
        "inventory"
    ]
    forest = raw.pop("forest")
    forest["router"] = Path(forest["router"])
    raw["generator"] = Path(raw["generator"])
    return Inventory(forest=Candidate(**forest), **raw)
