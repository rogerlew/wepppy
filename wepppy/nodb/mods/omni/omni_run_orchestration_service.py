from __future__ import annotations

from wepppy.observability.safe_traceback import safe_text
from wepppy.observability.safe_logging import current_profile
from wepppy.observability.secret_profiles import WORKER

import os
import time
from os.path import join as _join
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Set

from wepppy.nodb.base import NoDbAlreadyLockedError
from . import omni_forest

if TYPE_CHECKING:
    from wepppy.nodb.mods.omni.omni import Omni, ScenarioDef


class OmniRunOrchestrationService:
    """Coordinate scenario/contrast run orchestration while keeping facade seams stable."""

    def run_omni_contrasts(self, omni: "Omni") -> None:
        from wepppy.nodb.mods.omni.omni import _run_contrast

        native = omni_forest.native(omni, execution=True)
        omni.logger.info("run_omni_contrasts")

        def _set_dependency_tree_with_retry(tree: Dict[str, Dict[str, Any]]) -> None:
            max_tries = 5
            for attempt in range(max_tries):
                try:
                    with omni.locked():
                        omni._contrast_dependency_tree = tree
                except NoDbAlreadyLockedError:
                    if attempt + 1 == max_tries:
                        raise
                    time.sleep(1.0)
                else:
                    break

        if not omni.contrast_names:
            omni.logger.info("  run_omni_contrasts: No contrasts to run")
            if omni.contrast_dependency_tree:
                _set_dependency_tree_with_retry({})
            omni._clean_stale_contrast_runs([])
            return

        dependency_tree: Dict[str, Dict[str, Any]] = dict(omni.contrast_dependency_tree)
        active_contrasts: Set[str] = set()
        landuse_cache: Dict[str, Optional[Dict[int, Optional[str]]]] = {}

        contrast_names: List[Optional[str]] = omni.contrast_names or []
        active_ids = [
            contrast_id
            for contrast_id, contrast_name in enumerate(contrast_names, start=1)
            if contrast_name
        ]
        total_contrasts = len(active_ids)
        output_options = omni.contrast_output_options()

        if total_contrasts == 0:
            omni.logger.info("  run_omni_contrasts: No contrasts to run")
            if dependency_tree:
                dependency_tree.clear()
                _set_dependency_tree_with_retry(dependency_tree)
            omni._clean_stale_contrast_runs(active_ids)
            return

        for ordinal, contrast_id in enumerate(active_ids, start=1):
            contrast_name = contrast_names[contrast_id - 1]
            if not contrast_name:
                continue
            active_contrasts.add(contrast_name)
            skip_reason = omni._contrast_landuse_skip_reason(
                contrast_id,
                contrast_name,
                landuse_cache=landuse_cache,
            )
            if skip_reason:
                omni.logger.info(
                    "  run_omni_contrasts: %s skipped (%s)",
                    contrast_name,
                    skip_reason,
                )
                omni._clean_contrast_run(contrast_id)
                dependency_tree.pop(contrast_name, None)
                continue
            run_status = omni._contrast_run_status(contrast_id, contrast_name)
            if run_status == "up_to_date":
                omni.logger.info("  run_omni_contrasts: %s up-to-date, skipping", contrast_name)
                continue
            if run_status == "in_progress":
                omni.logger.info("  run_omni_contrasts: %s already running, skipping", contrast_name)
                continue

            if native:
                self.run_omni_contrast(omni, contrast_id)
                dependency_tree = dict(omni.contrast_dependency_tree)
                continue
            try:
                contrast_payload = omni._load_contrast_sidecar(contrast_id)
            except FileNotFoundError:
                omni.logger.info(
                    "  run_omni_contrasts: Missing sidecar for contrast_id=%s, skipping.",
                    contrast_id,
                )
                continue

            omni.logger.info(
                "  run_omni_contrasts: Running contrast %s of %s (id=%s): %s",
                ordinal,
                total_contrasts,
                contrast_id,
                contrast_name,
            )
            control_key, contrast_key = omni._contrast_scenario_keys(contrast_name)
            omni_wd = _run_contrast(
                str(contrast_id),
                contrast_name,
                contrast_payload,
                omni.wd,
                omni.runid,
                control_key,
                contrast_key,
                output_options=output_options,
            )
            omni._post_omni_run(omni_wd, contrast_name)

            dependency_entry = omni._contrast_dependency_entry(contrast_id, contrast_name)
            dependency_tree[contrast_name] = dependency_entry
            _set_dependency_tree_with_retry(dependency_tree)

        stale = set(dependency_tree.keys()) - active_contrasts
        for contrast_name in stale:
            dependency_tree.pop(contrast_name, None)
        _set_dependency_tree_with_retry(dependency_tree)
        omni._clean_stale_contrast_runs(active_ids)

    def run_omni_contrast(
        self,
        omni: "Omni",
        contrast_id: int,
        *,
        rq_job_id: Optional[str] = None,
    ) -> str:
        from wepppy.nodb.mods.omni.omni import OMNI_REL_DIR, _run_contrast

        omni.logger.info(f"run_omni_contrast {contrast_id}")
        contrast_names = omni.contrast_names or []
        if contrast_id < 1 or contrast_id > len(contrast_names):
            raise ValueError(f"Contrast id {contrast_id} is out of range")
        contrast_name = contrast_names[contrast_id - 1]
        if not contrast_name:
            raise ValueError(f"Contrast id {contrast_id} is skipped")

        native = omni_forest.native(omni, execution=True)
        expected = omni_forest.binding(omni, contrast_id, contrast_name) if native else None
        if rq_job_id:
            from rq import get_current_job
            job = get_current_job()
            if job and job.meta.get("omni_forest") != expected:
                raise ValueError("Omni contrast changed after submission")
        skip_reason = omni._contrast_landuse_skip_reason(contrast_id, contrast_name)
        if skip_reason:
            omni.logger.info("run_omni_contrast: %s skipped (%s)", contrast_name, skip_reason)
            omni._clean_contrast_run(contrast_id)
            omni._remove_contrast_dependency_entry(contrast_name)
            omni._clear_contrast_run_status(contrast_id)
            return _join(omni.wd, OMNI_REL_DIR, "contrasts", str(contrast_id))

        contrast_payload = omni._load_contrast_sidecar(contrast_id)
        control_key, contrast_key = omni._contrast_scenario_keys(contrast_name)
        output_options = omni.contrast_output_options()
        omni._write_contrast_run_status(
            contrast_id,
            contrast_name,
            "started",
            job_id=rq_job_id,
        )
        try:
            omni_wd = _run_contrast(
                str(contrast_id),
                contrast_name,
                contrast_payload,
                omni.wd,
                omni.runid,
                control_key,
                contrast_key,
                output_options=output_options,
            )
            if not native:
                dependency_entry = omni._contrast_dependency_entry(contrast_id, contrast_name)
            omni._post_omni_run(omni_wd, contrast_name)
            if native:
                dependency_entry = omni_forest.contrast_entry(omni, contrast_id, contrast_name, expected, omni_wd)
            omni._update_contrast_dependency_tree(contrast_name, dependency_entry)
            omni._write_contrast_run_status(
                contrast_id,
                contrast_name,
                "completed",
                job_id=rq_job_id,
            )
            if native:
                omni_forest.publish_contrast(omni_wd, dependency_entry)
        except Exception as exc:  # Boundary: status tracking must record any run failure before re-raising.
            omni._write_contrast_run_status(
                contrast_id,
                contrast_name,
                "failed",
                job_id=rq_job_id,
                error=safe_text(str(exc), source_profile=current_profile(WORKER)),
            )
            raise
        return omni_wd

    @staticmethod
    def _normalize_start_year(value: Any) -> Optional[int]:
        try:
            if value is None:
                return None
            if isinstance(value, str) and value.strip() == "":
                return None
            return int(value)
        except (TypeError, ValueError):
            return None

    def run_omni_scenario(
        self,
        omni: "Omni",
        scenario_def: "ScenarioDef",
        *, _sbs_execution=None,
    ) -> tuple[str, str]:
        """Run one scenario without changing the caller's process CWD."""
        previous_cwd = os.getcwd()
        try:
            if _sbs_execution is not None:
                return self._run_omni_scenario(omni, scenario_def, _sbs_execution=_sbs_execution)
            return self._run_omni_scenario(omni, scenario_def)
        finally:
            os.chdir(previous_cwd)

    def _run_omni_scenario(
        self,
        omni: "Omni",
        scenario_def: "ScenarioDef",
        *, _sbs_execution=None,
    ) -> tuple[str, str]:
        from wepppy.nodb.core import Climate, Landuse, Soils, Wepp
        from wepppy.nodb.mods.disturbed import Disturbed
        from wepppy.nodb.mods.omni.omni import (
            OmniScenario,
            _OMNI_MODE_BUILD_SERVICES,
            _hillslope_input_relpath_to_base_runs,
            _omni_clone,
            _omni_clone_sibling,
            _post_watershed_run_cleanup,
            _scenario_name_from_scenario_definition,
            run_wepp_hillslope_interchange,
        )

        wd = omni.wd
        base_scenario = omni.base_scenario
        scenario_name = _scenario_name_from_scenario_definition(scenario_def)

        scenario = OmniScenario.parse(scenario_def.get("type"))
        omni_base_scenario_name = scenario_def.get("base_scenario", None)

        if scenario in [OmniScenario.PrescribedFire, OmniScenario.Thinning]:
            if base_scenario != OmniScenario.Undisturbed:
                omni_base_scenario_name = "undisturbed"
                omni.logger.info(f"  {scenario_name}: omni_base_scenario_name:{omni_base_scenario_name}")

        crop_targets = None
        if str(scenario) == "agriculture":
            parent = Landuse.getInstance(wd)
            key = str(scenario_def.get("treatment_key", ""))
            if key not in parent.agriculture_treatments() or omni_base_scenario_name is not None:
                raise ValueError(f"Invalid baseline or Agriculture treatment {key!r}.")
            crop_targets = parent.agriculture_source_hillslopes()
            if not crop_targets:
                raise ValueError("The source landcover has no agricultural hillslopes.")

        admitted = None
        if omni_forest.native(omni, execution=True):
            disturbed = Disturbed.getInstance(wd, allow_nonexistent=True)
            if disturbed is not None and disturbed.sol_ver == 9005.0:
                raise ValueError("Omni revegetation inputs require a compatible Fortran executable.")
            dependency = omni._scenario_dependency_target(scenario, scenario_def)
            admitted = omni_forest.scenario_binding(omni, dependency)

        os.chdir(wd)

        if not isinstance(scenario, OmniScenario):
            raise TypeError(f"Invalid omni scenario type: {scenario!r}")
        if scenario == OmniScenario.SBSmap:
            from .omni_sbs_freshness import SbsExecution, invalidate_sbs_association
            if _sbs_execution is None:
                _sbs_execution = SbsExecution.capture(scenario_def)
            _sbs_execution.before_reset(omni)
        with omni.timed(f"  {scenario_name}: _omni_clone({scenario_def}, {wd}, {omni.runid})"):
            if _sbs_execution is not None:
                new_wd = _omni_clone(scenario_def, wd, omni.runid,
                    before_reset=lambda: invalidate_sbs_association(omni, _sbs_execution))
            else:
                new_wd = _omni_clone(scenario_def, wd, omni.runid)

        if omni_base_scenario_name is not None:
            if not omni_base_scenario_name == str(base_scenario):
                with omni.timed(
                    f"  {scenario_name}: _omni_clone_sibling({new_wd}, {omni_base_scenario_name}, {omni.runid}, {omni.wd})"
                ):
                    _omni_clone_sibling(new_wd, omni_base_scenario_name, omni.runid, omni.wd)

        landuse = Landuse.getInstance(new_wd)
        soils = Soils.getInstance(new_wd)

        if crop_targets is not None:
            from .omni_mode_build_services import _run_with_directory_roots_lock

            def apply_crop_treatment():
                landuse.modify(sorted(crop_targets), key)
                soils.build(max_workers=omni.rq_job_pool_max_worker_per_scenario_task)

            _run_with_directory_roots_lock(new_wd, ("landuse", "soils"), apply_crop_treatment,
                                           purpose="omni-agriculture-landuse-soils")
        else:
            _OMNI_MODE_BUILD_SERVICES.apply_scenario_mode(
                omni,
                scenario_name=scenario_name,
                scenario=scenario,
                scenario_def=scenario_def,
                new_wd=new_wd,
                disturbed=Disturbed.getInstance(new_wd),
                landuse=landuse,
                soils=soils,
                omni_base_scenario_name=omni_base_scenario_name,
                **({'_sbs_execution': _sbs_execution} if _sbs_execution is not None else {}),
            )

        landuse.build_managements()
        wepp = Wepp.getInstance(new_wd)

        if omni_forest.forest.selected(wepp) != (admitted is not None):
            raise ValueError("Omni executable changed during scenario preparation")
        if admitted is not None:
            omni_forest.run_scenario(omni, wepp)
            if _sbs_execution is not None:
                _sbs_execution.validate_admission(omni)
            if admitted != omni_forest.scenario_binding(omni, dependency):
                raise ValueError("Omni source changed while running scenario")
            omni_forest.forest._write(
                omni_forest.forest._state(new_wd).with_name("forest-scenario.json"),
                dict(admitted, child=omni_forest.source_token(new_wd)),
            )
            return new_wd, scenario_name

        man_relpath = ""
        cli_relpath = _hillslope_input_relpath_to_base_runs(omni.runs_dir, wepp.runs_dir)
        slp_relpath = cli_relpath
        sol_relpath = ""

        with omni.timed(f"  {scenario_name}: prep hillslopes"):
            wepp.prep_hillslopes(
                man_relpath=man_relpath,
                cli_relpath=cli_relpath,
                slp_relpath=slp_relpath,
                sol_relpath=sol_relpath,
                max_workers=omni.rq_job_pool_max_worker_per_scenario_task,
            )
        with omni.timed(f"  {scenario_name}: run hillslopes"):
            wepp.run_hillslopes(
                man_relpath=man_relpath,
                cli_relpath=cli_relpath,
                slp_relpath=slp_relpath,
                sol_relpath=sol_relpath,
                max_workers=omni.rq_job_pool_max_worker_per_scenario_task,
            )

        with omni.timed(f"  {scenario_name}: run hillslope interchange"):
            start_year = None
            climate = Climate.getInstance(new_wd)
            for candidate in (
                getattr(climate, "observed_start_year", None),
                getattr(climate, "future_start_year", None),
            ):
                normalized = self._normalize_start_year(candidate)
                if normalized is not None:
                    start_year = normalized
                    break
            # Watershed routing still depends on raw hillslope pass files for the
            # selected family. Deleting hillslope sources immediately after interchange breaks
            # the subsequent watershed run for omni scenarios.
            delete_after_interchange = bool(
                omni.delete_after_interchange and not wepp.run_wepp_watershed
            )
            run_wepp_hillslope_interchange(
                wepp.output_dir,
                pass_family=wepp.pass_family,
                start_year=start_year,
                delete_after_interchange=delete_after_interchange,
            )

        with omni.timed(f"  {scenario_name}: prep watershed"):
            wepp.prep_watershed()

        with omni.timed(f"  {scenario_name}: run watershed"):
            wepp.run_watershed()
            _post_watershed_run_cleanup(wepp)

        if _sbs_execution is not None:
            _sbs_execution.validate_admission(omni)
        return new_wd, scenario_name

    def run_omni_scenarios(self, omni: "Omni") -> None:
        from wepppy.nodb.mods.omni.omni import (
            OmniScenario,
            ScenarioDependency,
            _hash_file_sha1,
            _scenario_name_from_scenario_definition,
        )

        native = omni_forest.native(omni, execution=True)
        omni.logger.info("run_omni_scenarios")

        if not omni.scenarios:
            omni.logger.info("  run_omni_scenarios: No scenarios to run")
            raise RuntimeError("No scenarios to run")

        from .omni_sbs_freshness import (
            SbsExecution, SbsReuse, admit_sbs_association, is_sbs, prune_sbs_dependency_state,
        )
        sbs_guards = {}
        has_sbs = any(is_sbs(item) for item in omni.scenarios)
        dependency_tree: ScenarioDependency = dict(omni.scenario_dependency_tree)

        run_states: List[Dict[str, Any]] = []
        omni.scenario_run_state = run_states

        active_scenarios = set()
        processed_scenarios = set()
        base_scenario_key = str(omni.base_scenario)

        def dependency_info(scenario_enum: Any, scenario_def: "ScenarioDef"):
            scenario_name = _scenario_name_from_scenario_definition(scenario_def)
            active_scenarios.add(scenario_name)
            dependency_target = omni._scenario_dependency_target(scenario_enum, scenario_def)
            dependency_path = omni._loss_pw0_path_for_scenario(dependency_target)
            dependency_hash = _hash_file_sha1(dependency_path)
            signature = omni._scenario_signature(scenario_def)
            base_years = omni._year_set_for_scenario(base_scenario_key)
            scenario_years = omni._year_set_for_scenario(scenario_name)
            years_match = (
                base_years is not None and
                scenario_years is not None and
                scenario_years == base_years
            )
            prev_entry = dependency_tree.get(scenario_name)
            up_to_date = (
                str(scenario_enum) != "agriculture" and
                prev_entry is not None and
                prev_entry.get("dependency_sha1") == dependency_hash and
                prev_entry.get("signature") == signature and
                (not native or omni_forest.scenario_current(omni, scenario_name, dependency_target))
            )
            if up_to_date and is_sbs(scenario_def):
                sbs_guards[scenario_name] = SbsReuse.capture(omni, scenario_def, signature)
            return scenario_name, dependency_target, dependency_path, dependency_hash, signature, up_to_date, years_match

        for scenario_def in omni.scenarios:
            scenario_enum = OmniScenario.parse(scenario_def.get("type"))
            if scenario_enum == OmniScenario.Mulch:
                continue

            if omni.base_scenario != OmniScenario.Undisturbed and scenario_enum in [
                OmniScenario.Thinning,
                OmniScenario.PrescribedFire,
            ]:
                continue

            (
                scenario_name,
                dependency_target,
                dependency_path,
                dependency_hash,
                signature,
                up_to_date,
                years_match,
            ) = dependency_info(scenario_enum, scenario_def)
            processed_scenarios.add(scenario_name)

            target_key = omni._normalize_scenario_key(dependency_target)

            if up_to_date and years_match:
                omni.logger.info(f"  run_omni_scenarios: {scenario_name} dependency unchanged, skipping")
                ts = time.time()
                dependency_tree[scenario_name] = {
                    "dependency_target": target_key,
                    "dependency_path": dependency_path,
                    "dependency_sha1": dependency_hash,
                    "signature": signature,
                    "timestamp": ts,
                }
                if not is_sbs(scenario_def):
                    omni.scenario_dependency_tree = dependency_tree
                run_states.append(
                    {
                        "scenario": scenario_name,
                        "status": "skipped",
                        "reason": "dependency_unchanged",
                        "dependency_target": target_key,
                        "dependency_path": dependency_path,
                        "dependency_sha1": dependency_hash,
                        "timestamp": ts,
                    }
                )
                if is_sbs(scenario_def):
                    admit_sbs_association(omni, sbs_guards[scenario_name], scenario_name,
                                          dependency_tree[scenario_name], run_states[-1])
                    dependency_tree = dict(omni.scenario_dependency_tree)
                    run_states = list(omni.scenario_run_state)
                else:
                    omni.scenario_run_state = run_states
                continue

            run_reason = "dependency_changed"
            if up_to_date and not years_match:
                run_reason = "year_set_mismatch"
                omni.logger.info(
                    f"  run_omni_scenarios: {scenario_name} year set mismatch vs base scenario, rerunning"
                )
            else:
                omni.logger.info(f"  run_omni_scenarios: {scenario_name}")
            if is_sbs(scenario_def):
                sbs_guards[scenario_name] = SbsExecution.capture(scenario_def, signature, require_selection=True)
                omni_dir, scenario_name = omni.run_omni_scenario(
                    scenario_def, _sbs_execution=sbs_guards[scenario_name])
            else:
                omni_dir, scenario_name = omni.run_omni_scenario(scenario_def)
            omni._post_omni_run(omni_dir, scenario_name)

            updated_hash = _hash_file_sha1(dependency_path)
            ts = time.time()
            dependency_tree[scenario_name] = {
                "dependency_target": target_key,
                "dependency_path": dependency_path,
                "dependency_sha1": updated_hash,
                "signature": signature,
                "timestamp": ts,
            }
            if not is_sbs(scenario_def):
                omni.scenario_dependency_tree = dependency_tree
            run_states.append(
                {
                    "scenario": scenario_name,
                    "status": "executed",
                    "reason": run_reason,
                    "dependency_target": target_key,
                    "dependency_path": dependency_path,
                    "dependency_sha1": updated_hash,
                    "timestamp": ts,
                }
            )
            if is_sbs(scenario_def):
                admit_sbs_association(omni, sbs_guards[scenario_name], scenario_name,
                                      dependency_tree[scenario_name], run_states[-1])
                dependency_tree = dict(omni.scenario_dependency_tree)
                run_states = list(omni.scenario_run_state)
            else:
                omni.scenario_run_state = run_states

        for scenario_def in omni.scenarios:
            scenario_enum = OmniScenario.parse(scenario_def.get("type"))
            scenario_name = _scenario_name_from_scenario_definition(scenario_def)
            if scenario_name in processed_scenarios:
                continue

            (
                scenario_name,
                dependency_target,
                dependency_path,
                dependency_hash,
                signature,
                up_to_date,
                years_match,
            ) = dependency_info(scenario_enum, scenario_def)
            processed_scenarios.add(scenario_name)

            target_key = omni._normalize_scenario_key(dependency_target)

            if up_to_date and years_match:
                omni.logger.info(f"  run_omni_scenarios: {scenario_name} dependency unchanged, skipping")
                ts = time.time()
                dependency_tree[scenario_name] = {
                    "dependency_target": target_key,
                    "dependency_path": dependency_path,
                    "dependency_sha1": dependency_hash,
                    "signature": signature,
                    "timestamp": ts,
                }
                if not is_sbs(scenario_def):
                    omni.scenario_dependency_tree = dependency_tree
                run_states.append(
                    {
                        "scenario": scenario_name,
                        "status": "skipped",
                        "reason": "dependency_unchanged",
                        "dependency_target": target_key,
                        "dependency_path": dependency_path,
                        "dependency_sha1": dependency_hash,
                        "timestamp": ts,
                    }
                )
                if is_sbs(scenario_def):
                    admit_sbs_association(omni, sbs_guards[scenario_name], scenario_name,
                                          dependency_tree[scenario_name], run_states[-1])
                    dependency_tree = dict(omni.scenario_dependency_tree)
                    run_states = list(omni.scenario_run_state)
                else:
                    omni.scenario_run_state = run_states
                continue

            run_reason = "dependency_changed"
            if up_to_date and not years_match:
                run_reason = "year_set_mismatch"
                omni.logger.info(
                    f"  run_omni_scenarios: {scenario_name} year set mismatch vs base scenario, rerunning"
                )
            else:
                omni.logger.info(f"  run_omni_scenarios: {scenario_name}")
            if is_sbs(scenario_def):
                sbs_guards[scenario_name] = SbsExecution.capture(scenario_def, signature, require_selection=True)
                omni_dir, scenario_name = omni.run_omni_scenario(
                    scenario_def, _sbs_execution=sbs_guards[scenario_name])
            else:
                omni_dir, scenario_name = omni.run_omni_scenario(scenario_def)
            omni._post_omni_run(omni_dir, scenario_name)

            updated_hash = _hash_file_sha1(dependency_path)
            ts = time.time()
            dependency_tree[scenario_name] = {
                "dependency_target": target_key,
                "dependency_path": dependency_path,
                "dependency_sha1": updated_hash,
                "signature": signature,
                "timestamp": ts,
            }
            if not is_sbs(scenario_def):
                omni.scenario_dependency_tree = dependency_tree
            run_states.append(
                {
                    "scenario": scenario_name,
                    "status": "executed",
                    "reason": run_reason,
                    "dependency_target": target_key,
                    "dependency_path": dependency_path,
                    "dependency_sha1": updated_hash,
                    "timestamp": ts,
                }
            )
            if is_sbs(scenario_def):
                admit_sbs_association(omni, sbs_guards[scenario_name], scenario_name,
                                      dependency_tree[scenario_name], run_states[-1])
                dependency_tree = dict(omni.scenario_dependency_tree)
                run_states = list(omni.scenario_run_state)
            else:
                omni.scenario_run_state = run_states

        if has_sbs:
            prune_sbs_dependency_state(omni)
        else:
            stale = set(dependency_tree.keys()) - active_scenarios
            for scenario_name in stale:
                dependency_tree.pop(scenario_name, None)
            omni.scenario_dependency_tree = dependency_tree

        omni.logger.info("  run_omni_scenarios: compiling hillslope summaries")
        omni.compile_hillslope_summaries()
        omni.logger.info("  run_omni_scenarios: compiling channel summaries")
        omni.compile_channel_summaries()
        omni.logger.info("  run_omni_scenarios: compiling scenario report")
        omni.scenarios_report()
