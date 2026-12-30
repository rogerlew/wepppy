"""Creation-only recipe for an isolated application with an attached R9 runtime."""

import json
import logging
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path

from wepp_runner.forest_release import digest
from wepppy.forest_inventory import PROFILES, Inventory, pinned
from wepppy.nodb.project_config_capabilities import resolve_named_preset_capabilities
from wepppy.nodb.project_config_reader import project_config_manifest_payload
from wepppy.nodb.project_config_snapshot import CONFIGS_ROOT, _merge_config
from wepppy.project_config_serialization import parse_config_text, serialize_config
from wepppy.soils.forest_rs import coverage, evidence, kernel, project

from .resolver import BuilderConstraintError
from .schema import BuilderSelections, ConfigProvenance, ResolvedBuilderConfig

PRESET = "disturbed-oss"
FILE = Path(__file__).with_name(PRESET + ".cfg")
SOURCES = {
    "gridMET": "observed_gridmet",
    "Daymet": "observed_daymet",
    "PRISM": "observed_prism_800m",
}
FIELDS = {"preset", "provider", "revision", "observed_reconstruction"}
logger = logging.getLogger(__name__)


def _configuration(inventory, provider, choice, choices):
    defaults = (CONFIGS_ROOT / "_defaults.cfg").read_text()
    recipe = FILE.read_text()
    config = _merge_config(parse_config_text(defaults), parse_config_text(recipe))
    pins = json.loads(json.dumps(asdict(inventory), default=str))
    revision = evidence.digest([defaults, recipe, pins, SOURCES, PROFILES, choices])
    config["config"] = {"flattened": True, "resolver_version": 1, "schema_version": 1}
    config["forest"] = {"recipe": PRESET, "revision": revision, "provider": provider}
    config["wepp"]["bin"] = inventory.forest_tag
    config["climate"].update(
        cligen_binary="cligen-rs-" + inventory.generator_tag,
        observed_reconstruction=choice,
    )
    caps = resolve_named_preset_capabilities(config)
    caps.update(
        climate_datasets=[SOURCES[provider]],
        soil_builders=["gridded"],
        landuse_datasets=[config["landuse"]["nlcd_db"]],
    )
    config["capabilities"] = caps
    return config


@dataclass(frozen=True)
class Qualification:
    inventory: Inventory
    catalog: tuple

    def probe(self):
        if not self.catalog[0] or self.catalog[1] != self.inventory.catalog:
            raise ValueError("Survey catalog mismatch")
        if digest(project.MAPPING) != self.inventory.mapping_sha:
            raise ValueError("Mapping mismatch")
        return self.inventory.probe()


def installed():
    """Freeze the application-owned catalog once per qualification process."""
    inventory = pinned()
    frozen = coverage.catalog("/opt/catalog", kernel())
    runtime = Qualification(inventory, (frozen.pool, frozen.identity))
    runtime.probe()
    return runtime


def _supported(inventory, verified):
    choices = {}
    for provider in SOURCES:
        for choice in PROFILES:
            try:
                inventory.require(verified, choice, provider)
            except ValueError:
                continue
            choices.setdefault(provider, []).append(choice)
    return choices


def describe(runtime):
    if not isinstance(runtime, Qualification):
        return {"reason": "Paired runtime unavailable."}
    choices = {}
    try:
        verified = runtime.probe()
        choices = _supported(runtime.inventory, verified)
        if not choices:
            return {"reason": "The paired executables have no common weather profile."}
        sample = next(iter(choices))
        config = _configuration(runtime.inventory, sample, choices[sample][0], choices)
    except (
        OSError,
        ImportError,
        KeyError,
        ValueError,
        TypeError,
        IndexError,
        AttributeError,
        RuntimeError,
        subprocess.SubprocessError,
    ):
        logger.warning("Unavailable paired Disturbed OSS dependencies", exc_info=True)
        return {
            "reason": "Check the survey catalog, mapping, generator and both Forest roles."
        }
    return {
        "revision": config["forest"]["revision"],
        "choices": choices,
    }


def resolve(runtime, payload, registry_revision):
    from .snapshot import _assemble_candidate

    def reject(field):
        raise BuilderConstraintError(
            field,
            "invalid_selection",
            "Select an available Disturbed OSS configuration and validate again.",
        )

    if set(payload) != FIELDS or payload["preset"] != PRESET:
        reject("preset")
    desc = describe(runtime)
    if not desc.get("choices") or payload["revision"] != desc["revision"]:
        reject("preset")
    provider, choice = payload["provider"], payload["observed_reconstruction"]
    if not isinstance(provider, str) or provider not in desc["choices"]:
        reject("provider")
    if choice not in desc["choices"][provider]:
        reject("observed_reconstruction")
    inv = runtime.inventory
    config = _configuration(inv, provider, choice, desc["choices"])
    if config["forest"]["revision"] != payload["revision"]:
        reject("preset")
    selections = BuilderSelections(
        locale="continental-us",
        dem="usgs-ned1-2024",
        delineation_backend="wbt",
        watershed_representation="multiple-ofe",
        wepp_binary=inv.forest_tag,
        soil="ssurgo-gnatsgso-2025",
        landuse="nlcd-2019",
        climate=SOURCES[provider],
        mods=("disturbed",),
        cligen_binary=config["climate"]["cligen_binary"],
        cligen_observed_input="parquet",
    )
    parents = (
        ConfigProvenance(
            "defaults", "shared-defaults", digest(CONFIGS_ROOT / "_defaults.cfg")
        ),
        ConfigProvenance("recipe", PRESET, config["forest"]["revision"]),
    )
    resolved = ResolvedBuilderConfig(
        registry_revision,
        selections,
        config,
        serialize_config(config),
        parents,
        {},
        30,
        30,
        "dem_default",
    )
    return _assemble_candidate(resolved, extra=payload)


def check_project(root, inventory, provider, choice, verified):
    """Read the authority again at the job boundary including after a copy."""
    manifest = project_config_manifest_payload(
        root, "config.cfg", require_exact_digest=True
    )
    config = _configuration(
        inventory, provider, choice, _supported(inventory, verified)
    )
    selected = manifest and manifest["selections"]
    if (
        not selected
        or selected.get("preset") != PRESET
        or selected.get("revision") != config["forest"]["revision"]
        or selected.get("wepp_binary") != inventory.forest_tag
        or selected.get("cligen_binary") != config["climate"]["cligen_binary"]
        or selected.get("cligen_observed_input") != "parquet"
        or selected.get("climate") != SOURCES[provider]
        or selected.get("provider") != provider
        or selected.get("observed_reconstruction") != choice
        or (root / "config.cfg").read_bytes() != serialize_config(config)
    ):
        raise ValueError("Stale Disturbed OSS project or runtime")
