from configparser import RawConfigParser
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

__all__ = [
    "PROJECT_CONFIG_READER_FLAG",
    "ProjectConfigAuthorityError",
    "ProjectConfigError",
    "ProjectConfigLoadResult",
    "ProjectConfigSchemaError",
    "ProjectConfigStatus",
    "ProjectConfigWarning",
    "load_project_config",
    "read_legacy_config_files",
    "project_config_manifest_payload",
    "project_config_manifest_source_kind",
    "project_config_reader_enabled",
]
PROJECT_CONFIG_READER_FLAG: str

class ProjectConfigError(ValueError): ...
class ProjectConfigSchemaError(ProjectConfigError): ...
class ProjectConfigAuthorityError(ProjectConfigError): ...

@dataclass(frozen=True, slots=True)
class ProjectConfigWarning:
    code: str
    run_id: str
    config_filename: str
    declared_digest: str | None = ...
    observed_digest: str | None = ...

@dataclass(frozen=True, slots=True)
class ProjectConfigStatus:
    mode: str
    authority_root: str | None
    config_filename: str | None
    manifest_valid: bool
    updates_enabled: bool
    warnings: tuple[ProjectConfigWarning, ...] = ...
    config_sha256: str | None = ...

@dataclass(frozen=True, slots=True)
class ProjectConfigLoadResult:
    parser: RawConfigParser
    status: ProjectConfigStatus

def project_config_reader_enabled(environ: dict[str, str] | None = ...) -> bool: ...
def project_config_manifest_payload(authority_root: str | Path, config_filename: str, *, require_exact_digest: bool = ..., run_id: str = ...) -> dict[str, object] | None: ...
def project_config_manifest_source_kind(authority_root: str | Path, config_filename: str, *, run_id: str = ...) -> str | None: ...
def read_legacy_config_files(
    parser: RawConfigParser, defaults_path: str | Path, config_path: str | Path, *, wd: str | Path
) -> None: ...
def load_project_config(
    *,
    wd: str | Path,
    config_token: str,
    parent_wd: str | Path | None,
    config_dir: str | Path,
    defaults_resolver: Callable[[str | Path | None], str],
    parser_factory: Callable[..., RawConfigParser],
    run_id: str,
) -> ProjectConfigLoadResult: ...
def log_project_config_warning(warning: ProjectConfigWarning) -> None: ...
