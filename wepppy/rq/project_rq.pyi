from __future__ import annotations

from typing import Any, Mapping, Optional, Sequence

_hostname: str
REDIS_HOST: str
RQ_DB: int
TIMEOUT: int
WBT_BOUNDARY_POLICY_SNAPSHOT_INVALID_MESSAGE: str
WBT_BOUNDARY_POLICY_APPLY_FAILED_MESSAGE: str
WBT_SUBCATCHMENT_TREE_LOCK_TTL_SECONDS: int
WBT_SUBCATCHMENT_ADMISSION_RETRY_ATTEMPTS: int
FETCH_DEM_AND_BUILD_CHANNELS_CHILD_TIMEOUT: int
TOPAZ_BUILD_CHANNELS_CHILD_TIMEOUT_MINIMUM: int
DEFAULT_ZOOM: int
DIRECTORY_ROOT_LOCK_RETRY_ATTEMPTS: int
DIRECTORY_ROOT_LOCK_RETRY_SECONDS: float
LANDUSE_MAPPING_BATCH_MAX_EDITS: int
LANDUSE_MAPPING_MAX_KEY_LENGTH: int
LANDUSE_MAPPING_CONTROL_CHAR_RE: Any

def test_run_rq(runid: str) -> tuple[str, ...]: ...

def set_run_readonly_rq(runid: str, readonly: bool) -> None: ...

def delete_run_rq(runid: str, wd: Optional[str] = ..., *, delete_files: bool = ...) -> None: ...

def gc_runs_rq(
    root: str = ...,
    limit: int = ...,
    dry_run: bool = ...,
) -> Mapping[str, Any]: ...

def compile_dot_logs_rq(
    *,
    access_log_path: Optional[str] = ...,
    run_locations_path: Optional[str] = ...,
    run_roots: Optional[list[str]] = ...,
    legacy_roots: Optional[list[str]] = ...,
) -> Mapping[str, Any]: ...

def index_usersum_docs_rq(
    *,
    usersum_base_dir: Optional[str] = ...,
    repo_root: Optional[str] = ...,
    write_index: bool = ...,
    require_vendor_files: bool = ...,
    sync_postgres: bool = ...,
    db_url: Optional[str] = ...,
) -> Mapping[str, Any]: ...

def init_sbs_map_rq(runid: str, sbs_map: str) -> None: ...

def fetch_dem_rq(
    runid: str,
    extent: Sequence[float],
    center: Optional[Sequence[float]],
    zoom: Optional[int],
    map_object: Any | None = ...,
) -> None: ...

def build_channels_rq(
    runid: str,
    csa: float,
    mcl: float,
    stream_pruning_method: Optional[str],
    wbt_fill_or_breach: Optional[str],
    wbt_blc_dist: Optional[int],
    root_job_id: Optional[str] = ...,
) -> None: ...

def fetch_dem_and_build_channels_rq(
    runid: str,
    extent: Optional[Sequence[float]],
    center: Optional[Sequence[float]],
    zoom: Optional[int],
    csa: float,
    mcl: float,
    stream_pruning_method: Optional[str],
    wbt_fill_or_breach: Optional[str],
    wbt_blc_dist: Optional[int],
    set_extent_mode: int,
    map_bounds_text: str,
    map_object: Any | None = ...,
) -> None: ...

def set_outlet_rq(runid: str, outlet_lng: float, outlet_lat: float) -> None: ...

def build_subcatchments_rq(
    runid: str,
    updates: dict[str, Any] | None = ...,
    boundary_policy: dict[str, Any] | None = ...,
    abstract_after_build: bool = ...,
) -> None: ...

def abstract_watershed_rq(
    runid: str,
    mutation_already_completed: bool = ...,
) -> None: ...

def build_subcatchments_and_abstract_watershed_rq(
    runid: str,
    updates: dict[str, Any] | None = ...,
    boundary_policy: dict[str, Any] | None = ...,
) -> None: ...

def build_rangeland_cover_rq(
    runid: str,
    rap_year: Optional[int] = ...,
    default_covers: Optional[Mapping[str, float]] = ...,
) -> None: ...

def build_landuse_rq(runid: str, *, uploaded_filename: str | None = ..., upload_receipt_sha256: str | None = ...) -> None: ...
def modify_landuse_mapping_rq(
    runid: str,
    mapping_edits: Sequence[Mapping[str, Any]] | Mapping[str, Any] | str,
    newdom: str | None = ...,
) -> None: ...

def build_soils_rq(runid: str, *, admitted_soil_mode: int | None = ..., esdac_subsoil_defaults: dict[str, float] | None = ..., armored_bare_admission: dict[str, object] | None = ...) -> None: ...

def build_climate_rq(
    runid: str,
) -> None: ...

def run_ash_rq(
    runid: str,
    fire_date: str,
    ini_white_ash_depth_mm: float,
    ini_black_ash_depth_mm: float,
) -> None: ...

def run_debris_flow_rq(runid: str, *, payload: Mapping[str, Any] | None = ...) -> None: ...

def run_rhem_rq(runid: str, *, payload: Mapping[str, Any] | None = ...) -> None: ...
def build_rusle_rq(runid: str, payload: Mapping[str, Any] | None = ...) -> None: ...
def build_treatments_rq(runid: str) -> None: ...
def fetch_and_align_polaris_rq(runid: str, payload: Mapping[str, Any] | None = ...) -> None: ...

def _finish_fork_rq(
    runid: str,
    fork_target_runid: str | None = ...,
    dependency_job_id: str | None = ...,
    root_fork_job_id: str | None = ...,
) -> None: ...

def _clean_env_for_system_tools() -> dict[str, str]: ...

def fork_rq(
    runid: str,
    new_runid: str,
    undisturbify: bool = ...,
    skip_wepp_runs_output: bool = ...,
    skip_omni_scenarios_contrasts: bool = ...,
) -> None: ...

def archive_rq(runid: str, comment: Optional[str] = ..., retention_actor: Mapping[str, Any] | None = ...) -> None: ...

def restore_archive_rq(runid: str, archive_name: str) -> None: ...

def upload_cli_rq(runid: str, cli_filename: str, *, staged: bool = ..., reference_location: str | None = ..., expected_spatial_mode: int | None = ...) -> None: ...

def fetch_and_analyze_rap_ts_rq(runid: str, payload: Mapping[str, Any] | None = ...) -> None: ...
def fetch_and_analyze_openet_ts_rq(runid: str, payload: Mapping[str, Any] | None = ...) -> None: ...
