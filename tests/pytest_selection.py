"""Keep broad discovery inexpensive and explicit domain validation complete."""
from __future__ import annotations

from pathlib import Path

import pytest

TESTS = Path(__file__).resolve().parent
MATRIX_PATH = TESTS / "disturbed/test_disturbed_matrix.py"

# Whole studies or expensive fixture families. Keep these names exact so a
# renamed example fails discovery instead of silently thinning coverage.
BROAD_EXAMPLES = {
    TESTS / "roads/test_roads_matrix.py": {
        "test_profile[short-clay-gravel-none-bare_direct-core]",
        "test_profile[median-loam-gravel-low-rutted-core]",
        "test_profile[long-sand-paved-high-unrutted_four-core]",
    },
    TESTS / "nodb/mods/disturbed/test_treatment_soil_artifacts.py": {
        "test_treatment_soil_parameters_reach_prepared_inputs[thinning_30_90-thinning-9002-single]",
        "test_treatment_soil_parameters_reach_prepared_inputs[forest moderate sev fire-mulch_30-forest moderate sev fire-9005-mofe]",
        "test_repeated_mofe_parameterization_uses_retained_single_ofe_source",
    },
    TESTS / "nodb/mods/test_postfire_debris_flow_runtime_m3.py": {
        "test_fresh_basin_run_prepares_sources_and_reuses_them[western-key7]",
        "test_wepp_hardlink_during_m3_preserves_unchanged_climate[eastern-key11-locked-rematerialize]",
        "test_hashless_admission_stays_strict_after_source_preparation[western-key7]",
    },
    TESTS / "soils/test_native_capacity_integration.py": {
        "test_real_disturbed_and_spawn_argument_preparation",
    },
    TESTS / "soils/test_ssurgo_retention.py": {
        "test_actual_full_generated_artifact_chain",
        "test_default_stack_and_stage_keep_material_and_no_companions",
        "test_missing_companion_cannot_bypass_real_consumer_or_planner",
    },
    TESTS / "nodb/test_build_climate_race_conditions.py": {
        "test_concurrent_build_climate_requests",
    },
    TESTS / "scripts/test_deploy_production_execution.py": set(),
}

# In mixed modules restrict only the named functions. Other tests stay broad.
MOFE = TESTS / "nodb/test_mofe_scenario_artifacts.py"
BROAD_PARAMETERS = {
    (MOFE, "test_cover_reaches_combined_and_prepared_management"): {
        "coverage-0.0-cancov", "defaults-0.3-inrcov", "coverage-1.0-rilcov",
    },
    (MOFE, "test_omni_mixed_segments_reach_combined_and_prepared_inputs"): {
        "thinning-90-455-70-93", "prescribed_fire-90-410-40-75", "mulch-418-418030-40-75",
    },
    (TESTS / "rq/test_optional_discord_imports.py", "test_task_imports_with_optional_discord"): {
        "missing_token",
    },
    (TESTS / "rq/test_declarative_dem_integration.py",
     "test_adapter_full_lifecycle_with_fixture_runtime_identity"): {"True-None"},
    (TESTS / "nodb/mods/path_ce/test_report_render_integration.py", "test_real_render_end_to_end"): set(),
}


def pytest_addoption(parser):
    parser.addoption(
        "--full-suite", action="store_true",
        help="Run all domain cases in broad discovery. Native Disturbed still requires --run-disturbed-matrix.",
    )
    parser.addoption(
        "--run-disturbed-matrix", action="store_true", default=False,
        help="Include the Disturbed native simulation matrix and dependent summaries.",
    )


def pytest_configure(config):
    config.addinivalue_line(
        "markers", "disturbed_matrix: Native Disturbed matrix; requires --run-disturbed-matrix",
    )


def _broad_discovery(config):
    if len(config.args) != 1 or config.getoption("--full-suite"):
        return False
    # Preserve focused runs, reruns and the comprehensive nightly coverage job.
    if any(config.getoption(key, default=False) for key in ("keyword", "markexpr", "lf", "failedfirst", "cov_source")):
        return False
    target = config.invocation_params.dir / config.args[0]
    return target.resolve() in (TESTS, TESTS.parent)


def _domain_cases(items):
    missing = {}
    for item in items:
        path = item.path
        if path in BROAD_EXAMPLES:
            group, examples, name = path, BROAD_EXAMPLES[path], item.name
        else:
            group = (path, getattr(item, "originalname", None))
            if group not in BROAD_PARAMETERS:
                continue
            examples = BROAD_PARAMETERS[group]
            name = item.callspec.id if hasattr(item, "callspec") else None
        if group not in missing:
            missing[group] = examples.copy()
        if name in examples:
            missing[group].discard(name)
        else:
            yield item

    for group, names in missing.items():
        if names:
            raise pytest.UsageError(f"Missing broad examples for {group}: {sorted(names)}")


@pytest.hookimpl(tryfirst=True)
def pytest_collection_modifyitems(config, items):
    # Selection stays outside source-pinned scientific producers.
    for item in items:
        if item.path.name == MATRIX_PATH.name and item.path.resolve() == MATRIX_PATH:
            item.add_marker("disturbed_matrix")

    deselected = set(_domain_cases(items)) if _broad_discovery(config) else set()
    if not config.getoption("--run-disturbed-matrix"):
        deselected.update(item for item in items if item.get_closest_marker("disturbed_matrix"))
    if deselected:
        excluded = [item for item in items if item in deselected]
        items[:] = [item for item in items if item not in deselected]
        config.hook.pytest_deselected(items=excluded)
