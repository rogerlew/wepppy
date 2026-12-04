"""Convert endpoint implementation for CRS-aware shapefile serialization."""

from __future__ import annotations

import asyncio
import collections.abc as cabc
import errno
import hashlib
import json
import math
import os
import shutil
import signal
import stat
import struct
import tempfile
from dataclasses import dataclass
from pathlib import Path

from pyproj import CRS
from pyproj.exceptions import CRSError
from shapely.errors import EmptyPartError, GEOSException
from shapely.geometry import shape
from shapely.geometry.base import BaseGeometry
from starlette.datastructures import UploadFile

from .archive_validation import (
    ArchiveLimits,
    read_upload_bytes_with_limit,
    shp_xml_sidecar_warning_message,
    validate_and_extract_zip_archive,
)
from .async_runtime import run_blocking_phase as _run_blocking_phase
from .cleanup import RequestScratchLayout
from .crs import (
    TARGET_CRS_OPTIONS,
    ResolvedTargetCrs,
    crs_identifier,
    crs_to_response_payload,
    reproject_geometries,
    resolve_target_crs,
)
from .errors import ShapeConverterError
from .parser_ipc import read_payload
from .parser_provenance import read_parser_provenance
from .inspect import read_dbf_metadata, read_projection_metadata, select_single_shapefile_dataset
from .serialization import (
    _MAX_GEOJSON_OUTPUT_BYTES,
    _MAX_GEOPARQUET_OUTPUT_BYTES,
    serialize_geojson,
    serialize_geoparquet,
)

OUTPUT_FORMAT_OPTIONS = frozenset({"geojson", "geoparquet"})
_MAX_UPLOAD_COMPRESSED_BYTES = ArchiveLimits().max_compressed_bytes
_MAX_CONVERT_FEATURES = int(os.getenv("SHAPE_CONVERTER_MAX_CONVERT_FEATURES", "1000000"))
_MAX_VERTICES_PER_FEATURE = max(
    1,
    int(os.getenv("SHAPE_CONVERTER_MAX_VERTICES_PER_FEATURE", "250000")),
)
_MAX_PARSER_PAYLOAD_BYTES = max(
    1,
    int(os.getenv("SHAPE_CONVERTER_MAX_PARSER_PAYLOAD_BYTES", str(16 * 1024 * 1024))),
)
_REQUEST_SCRATCH_QUOTA_BYTES = max(
    1,
    int(os.getenv("SHAPE_CONVERTER_REQUEST_SCRATCH_QUOTA_BYTES", str(320 * 1024 * 1024))),
)
_SCRATCH_PRECHECK_FREE_BYTES = max(
    1,
    int(os.getenv("SHAPE_CONVERTER_SCRATCH_PRECHECK_FREE_BYTES", str(32 * 1024 * 1024))),
)
_PARSER_SUBPROCESS_TIMEOUT_SECONDS = max(
    1,
    int(os.getenv("SHAPE_CONVERTER_PARSER_TIMEOUT_SECONDS", "90")),
)
_PARSER_SUBPROCESS_KILL_GRACE_SECONDS = max(
    1,
    int(os.getenv("SHAPE_CONVERTER_PARSER_KILL_GRACE_SECONDS", "5")),
)
_MAX_PARSER_INPUT_BYTES = max(
    1,
    int(os.getenv("SHAPE_CONVERTER_MAX_PARSER_INPUT_BYTES", str(128 * 1024 * 1024))),
)
_MAX_GEOPARQUET_INPUT_BYTES = min(_MAX_PARSER_INPUT_BYTES, 100 * 1024 * 1024)
_PARSER_MEMORY_LIMIT_BYTES = max(
    64 * 1024 * 1024,
    int(os.getenv("SHAPE_CONVERTER_PARSER_MEMORY_LIMIT_BYTES", str(384 * 1024 * 1024))),
)
_PARSER_CPU_LIMIT_SECONDS = max(
    1,
    int(os.getenv("SHAPE_CONVERTER_PARSER_CPU_LIMIT_SECONDS", "60")),
)
_PARSER_OPEN_FILE_LIMIT = max(
    8,
    int(os.getenv("SHAPE_CONVERTER_PARSER_OPEN_FILE_LIMIT", "32")),
)
_INSTALLED_PARSER_CLI = Path("/usr/local/bin/shape_parser_cli")
_SOURCE_PARSER_CLI = (
    Path(__file__).resolve().parent
    / "rust"
    / "shape_parser_cli"
    / "target"
    / "release"
    / "shape_parser_cli"
)
_INSTALLED_GEOPARQUET_PARSER_CLI = Path("/usr/local/bin/geoparquet_parser_cli")
_SOURCE_GEOPARQUET_PARSER_CLI = (
    Path(__file__).resolve().parent
    / "rust"
    / "geoparquet_parser_cli"
    / "target"
    / "release"
    / "geoparquet_parser_cli"
)
_INSTALLED_GEOPARQUET_READINESS = Path(
    "/usr/local/share/shape-converter/geoparquet-readiness.parquet"
)
_SOURCE_GEOPARQUET_READINESS = (
    Path(__file__).resolve().parents[3]
    / "docs"
    / "work-packages"
    / "20261116_vector_upload_normalization"
    / "artifacts"
    / "red_fixtures"
    / "data-page-v2-control.parquet"
)
_REVIEWED_RESOURCE_MAXIMA = {
    "max_features": 1_000_000,
    "max_vertices_per_feature": 250_000,
    "parser_payload_bytes": 16 * 1024 * 1024,
    "request_scratch_bytes": 320 * 1024 * 1024,
    "scratch_precheck_bytes": 32 * 1024 * 1024,
    "parser_timeout_seconds": 90,
    "parser_input_bytes": 128 * 1024 * 1024,
    "parser_memory_bytes": 384 * 1024 * 1024,
    "parser_cpu_seconds": 60,
    "parser_open_files": 32,
    "geojson_output_bytes": 32 * 1024 * 1024,
    "geoparquet_output_bytes": 32 * 1024 * 1024,
}


@dataclass(frozen=True, slots=True)
class LoadedShapefile:
    """In-memory representation of extracted shapefile features."""

    properties: tuple[dict[str, object], ...]
    geometries: tuple[BaseGeometry | None, ...]
    source_bounds: tuple[float, float, float, float]
    source_crs: CRS | None


@dataclass(frozen=True, slots=True)
class ConvertedArtifact:
    """Serialized conversion artifact and sidecar metadata."""

    request_id: str
    filename: str
    content_type: str
    content: bytes
    metadata: dict[str, object]


@dataclass(frozen=True, slots=True)
class _PreparedConversion:
    """Validated archive state needed after the Rust parser completes."""

    prefix_path: Path
    dbf_metadata: dict[str, object]
    detected_crs: dict[str, object] | None
    projection_status: str
    projection_warnings: tuple[str, ...]
    sidecar_warning: str | None
    source_size: int
    source_sha256: str
    source_format: str


def validate_conversion_resource_envelope(
    *,
    max_inflight_global: int,
    max_inflight_per_ip: int,
) -> tuple[bool, str | None]:
    """Reject effective settings outside the independently reviewed envelope."""

    if max_inflight_global != 1 or max_inflight_per_ip != 1:
        return False, "shape_converter_resource_envelope_invalid: inflight limits must equal one"

    effective = {
        "max_features": _MAX_CONVERT_FEATURES,
        "max_vertices_per_feature": _MAX_VERTICES_PER_FEATURE,
        "parser_payload_bytes": _MAX_PARSER_PAYLOAD_BYTES,
        "request_scratch_bytes": _REQUEST_SCRATCH_QUOTA_BYTES,
        "scratch_precheck_bytes": _SCRATCH_PRECHECK_FREE_BYTES,
        "parser_timeout_seconds": _PARSER_SUBPROCESS_TIMEOUT_SECONDS,
        "parser_input_bytes": _MAX_PARSER_INPUT_BYTES,
        "parser_memory_bytes": _PARSER_MEMORY_LIMIT_BYTES,
        "parser_cpu_seconds": _PARSER_CPU_LIMIT_SECONDS,
        "parser_open_files": _PARSER_OPEN_FILE_LIMIT,
        "geojson_output_bytes": _MAX_GEOJSON_OUTPUT_BYTES,
        "geoparquet_output_bytes": _MAX_GEOPARQUET_OUTPUT_BYTES,
    }
    for name, value in effective.items():
        if value > _REVIEWED_RESOURCE_MAXIMA[name]:
            return False, f"shape_converter_resource_envelope_invalid: {name} exceeds reviewed maximum"
    return True, None


async def convert_uploaded_archive(
    *,
    archive: UploadFile,
    scratch: RequestScratchLayout,
    request_id: str,
    output_format: str,
    target_crs: str,
) -> ConvertedArtifact:
    """Convert one uploaded archive to requested format/CRS."""

    if output_format not in OUTPUT_FORMAT_OPTIONS:
        raise ShapeConverterError(
            code="invalid_request",
            message="Unsupported output_format value.",
            details=(
                f"output_format={output_format!r} is invalid; "
                f"expected one of {sorted(OUTPUT_FORMAT_OPTIONS)}."
            ),
        )

    if target_crs not in TARGET_CRS_OPTIONS:
        raise ShapeConverterError(
            code="invalid_request",
            message="Unsupported target_crs value.",
            details=(
                f"target_crs={target_crs!r} is invalid; "
                f"expected one of {sorted(TARGET_CRS_OPTIONS)}."
            ),
        )

    archive_name = archive.filename or "upload.zip"
    archive_suffix = Path(archive_name).suffix.lower()
    upload_limit = (
        _MAX_GEOPARQUET_INPUT_BYTES
        if archive_suffix in {".parquet", ".geoparquet"}
        else _MAX_UPLOAD_COMPRESSED_BYTES
    )
    try:
        archive_bytes = await read_upload_bytes_with_limit(
            upload=archive,
            max_bytes=upload_limit,
        )
    except ShapeConverterError as exc:
        if archive_suffix not in {".parquet", ".geoparquet"} or exc.code != "archive_quota_exceeded":
            raise
        raise ShapeConverterError(
            code="vector_limit_exceeded",
            message="GeoParquet upload exceeds the input byte limit.",
            details="The uploaded binary vector exceeds the 100 MiB normalization limit.",
            status_code=413,
        ) from exc

    if not archive_bytes:
        raise ShapeConverterError(
            code="invalid_vector" if archive_suffix in {".parquet", ".geoparquet"} else "invalid_archive",
            message="Uploaded vector is empty." if archive_suffix in {".parquet", ".geoparquet"} else "Archive payload is empty.",
            details="Uploaded content contained zero bytes.",
        )

    if archive_suffix in {".parquet", ".geoparquet"}:
        return await _convert_uploaded_geoparquet(
            source_name=archive_name,
            source_bytes=archive_bytes,
            scratch=scratch,
            request_id=request_id,
            output_format=output_format,
            target_crs=target_crs,
        )

    prepared = await _run_blocking_phase(
        _prepare_conversion_archive,
        archive_name=archive_name,
        archive_bytes=archive_bytes,
        scratch=scratch,
        target_crs=target_crs,
    )
    del archive_bytes

    loaded = await _load_shapefile(
        shp_path=prepared.prefix_path.with_suffix(".shp"),
        scratch=scratch,
        ignore_source_crs=(
            target_crs == "same_as_shapefile" and prepared.projection_status == "invalid"
        ),
    )
    return await _run_blocking_phase(
        _finish_conversion,
        loaded=loaded,
        prepared=prepared,
        scratch=scratch,
        request_id=request_id,
        output_format=output_format,
        target_crs=target_crs,
    )


async def _convert_uploaded_geoparquet(
    *,
    source_name: str,
    source_bytes: bytes,
    scratch: RequestScratchLayout,
    request_id: str,
    output_format: str,
    target_crs: str,
) -> ConvertedArtifact:
    if target_crs != "wgs84" or output_format != "geojson":
        raise ShapeConverterError(
            code="unsupported_vector",
            message="GeoParquet normalization requires WGS84 GeoJSON output.",
            details="Use output_format=geojson and target_crs=wgs84.",
        )
    if len(source_bytes) < 12 or source_bytes[:4] != b"PAR1" or source_bytes[-4:] != b"PAR1":
        raise ShapeConverterError(
            code="invalid_vector",
            message="Uploaded GeoParquet content is invalid.",
            details="GeoParquet magic bytes are missing.",
        )
    _assert_request_scratch_quota(
        scratch=scratch,
        additional_bytes=len(source_bytes) + _MAX_PARSER_PAYLOAD_BYTES,
        stage="geoparquet_stage",
    )
    staged = scratch.request_dir / "source.parquet"
    try:
        descriptor = os.open(
            staged,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
            0o600,
        )
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(source_bytes)
            stream.flush()
            os.fsync(stream.fileno())
    except OSError as exc:
        raise _map_capacity_os_error(
            exc=exc,
            stage="geoparquet_stage",
            fallback_code="invalid_vector",
            fallback_message="Unable to stage uploaded GeoParquet.",
            fallback_status_code=500,
        ) from exc
    source_sha256 = hashlib.sha256(source_bytes).hexdigest()
    staged_size, staged_sha256 = _hash_regular_nofollow(staged)
    if staged_size != len(source_bytes) or staged_sha256 != source_sha256:
        raise ShapeConverterError(
            code="vector_source_integrity_error",
            message="GeoParquet source integrity verification failed.",
            details="The staged request snapshot does not match the complete upload.",
            status_code=502,
        )
    del source_bytes
    payload_path = scratch.request_dir / "geoparquet_payload.json"
    await _run_geoparquet_parser_worker(
        input_path=staged,
        output_path=payload_path,
        scratch=scratch,
    )
    if _hash_regular_nofollow(staged) != (staged_size, source_sha256):
        raise ShapeConverterError(
            code="vector_source_integrity_error",
            message="GeoParquet source integrity verification failed.",
            details="The staged request snapshot changed during normalization.",
            status_code=502,
        )
    payload = await _run_blocking_phase(
        _read_geoparquet_payload,
        payload_path=payload_path,
    )
    loaded = _loaded_geoparquet_from_payload(payload)
    prepared = _PreparedConversion(
        prefix_path=scratch.request_dir / Path(source_name).stem,
        dbf_metadata={"fields": _infer_attribute_schema(loaded.properties)},
        detected_crs=crs_to_response_payload(loaded.source_crs),
        projection_status="known",
        projection_warnings=(),
        sidecar_warning=None,
        source_size=staged_size,
        source_sha256=source_sha256,
        source_format="geoparquet",
    )
    return await _run_blocking_phase(
        _finish_conversion,
        loaded=loaded,
        prepared=prepared,
        scratch=scratch,
        request_id=request_id,
        output_format=output_format,
        target_crs=target_crs,
    )


def _prepare_conversion_archive(
    *,
    archive_name: str,
    archive_bytes: bytes,
    scratch: RequestScratchLayout,
    target_crs: str,
) -> _PreparedConversion:
    _assert_scratch_free_space(
        scratch=scratch,
        required_free_bytes=len(archive_bytes) + _SCRATCH_PRECHECK_FREE_BYTES,
        stage="archive_preflight",
    )
    _assert_request_scratch_quota(
        scratch=scratch,
        additional_bytes=len(archive_bytes),
        stage="archive_write",
    )

    try:
        scratch.upload_archive_path.write_bytes(archive_bytes)
    except OSError as exc:
        raise _map_capacity_os_error(
            exc=exc,
            stage="archive_write",
            fallback_code="invalid_archive",
            fallback_message="Unable to persist uploaded archive.",
            fallback_status_code=500,
        ) from exc

    extraction_request_quota = _REQUEST_SCRATCH_QUOTA_BYTES - len(archive_bytes)
    if extraction_request_quota <= 0:
        raise ShapeConverterError(
            code="archive_quota_exceeded",
            message="Request scratch quota exceeded.",
            details="Request scratch quota does not allow archive extraction after upload persistence.",
            status_code=413,
        )

    extracted_archive = validate_and_extract_zip_archive(
        archive_name=archive_name,
        archive_bytes=archive_bytes,
        extraction_root=scratch.extraction_root,
        request_quota_bytes=extraction_request_quota,
    )
    sidecar_warning = shp_xml_sidecar_warning_message(
        removed_sidecars=extracted_archive.removed_shp_xml_sidecars
    )
    dataset = select_single_shapefile_dataset(extracted_archive)
    dbf_metadata = read_dbf_metadata(dataset.prefix_path.with_suffix(".dbf"))
    detected_crs, projection_status, projection_warnings = read_projection_metadata(
        dataset.prefix_path.with_suffix(".prj")
    )

    if projection_status == "invalid" and target_crs != "same_as_shapefile":
        raise ShapeConverterError(
            code="invalid_source_crs",
            message="Source CRS is invalid and cannot be used for reprojection.",
            details=(
                f"target_crs={target_crs!r} requires a valid source CRS, "
                "but the uploaded dataset projection (.prj) is malformed."
            ),
        )

    _assert_request_scratch_quota(
        scratch=scratch,
        additional_bytes=_MAX_PARSER_PAYLOAD_BYTES,
        stage="parser_payload_budget",
    )
    return _PreparedConversion(
        prefix_path=dataset.prefix_path,
        dbf_metadata=dbf_metadata,
        detected_crs=detected_crs,
        projection_status=projection_status,
        projection_warnings=tuple(projection_warnings),
        sidecar_warning=sidecar_warning,
        source_size=len(archive_bytes),
        source_sha256=hashlib.sha256(archive_bytes).hexdigest(),
        source_format="shapefile_zip",
    )


def _finish_conversion(
    *,
    loaded: LoadedShapefile,
    prepared: _PreparedConversion,
    scratch: RequestScratchLayout,
    request_id: str,
    output_format: str,
    target_crs: str,
) -> ConvertedArtifact:
    crs_plan = resolve_target_crs(
        target_crs_token=target_crs,
        source_crs=loaded.source_crs,
        source_bounds=loaded.source_bounds,
        source_projection_status=prepared.projection_status,
    )
    conversion_warnings = list(crs_plan.warnings)
    conversion_warnings.extend(prepared.projection_warnings)
    if prepared.sidecar_warning:
        conversion_warnings.append(prepared.sidecar_warning)

    try:
        transformed_geometries = reproject_geometries(
            geometries=loaded.geometries,
            source_crs=crs_plan.source_crs,
            target_crs=crs_plan.target_crs,
            require_best_operation=prepared.source_format == "geoparquet",
        )
    except ShapeConverterError as exc:
        if prepared.source_format != "geoparquet" or exc.code != "reprojection_failed":
            raise
        raise ShapeConverterError(
            code="vector_crs_invalid",
            message="GeoParquet CRS cannot be transformed safely.",
            details="The best offline coordinate operation is unavailable or failed.",
        ) from exc

    if output_format == "geojson":
        serialized = serialize_geojson(
            properties=loaded.properties,
            geometries=transformed_geometries,
            target_crs=crs_plan.target_crs,
            rfc7946_compliant=crs_plan.rfc7946_compliant_geojson,
            warnings=tuple(conversion_warnings),
        )
    else:
        serialized = serialize_geoparquet(
            properties=loaded.properties,
            geometries=transformed_geometries,
            target_crs=crs_plan.target_crs,
            warnings=tuple(conversion_warnings),
        )

    metadata = _build_convert_metadata(
        request_id=request_id,
        output_format=output_format,
        target_crs=target_crs,
        crs_plan=crs_plan,
        transformed_geometries=transformed_geometries,
        feature_count=len(loaded.properties),
        projection_status=prepared.projection_status,
        attribute_schema=prepared.dbf_metadata["fields"],
        detected_crs=prepared.detected_crs,
        warnings=serialized.warnings,
    )
    metadata.update(
        source_size=prepared.source_size,
        source_sha256=prepared.source_sha256,
        source_format=prepared.source_format,
        canonical_size=len(serialized.content),
        canonical_sha256=hashlib.sha256(serialized.content).hexdigest(),
    )
    parser_path = (
        _geoparquet_parser_cli_path()
        if prepared.source_format == "geoparquet"
        else _parser_cli_path()
    )
    try:
        metadata["parser_provenance"] = read_parser_provenance(parser_path)
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
        raise ShapeConverterError(
            code="vector_converter_unavailable",
            message="Vector normalization provenance is unavailable.",
            details="The parser binary binding could not be revalidated.",
            status_code=503,
        ) from exc

    prefix_name = prepared.prefix_path.name
    filename = f"{prefix_name}_{target_crs}.{serialized.extension}"
    output_path = scratch.output_root / filename

    _assert_request_scratch_quota(
        scratch=scratch,
        additional_bytes=len(serialized.content),
        stage="output_write",
    )
    _assert_scratch_free_space(
        scratch=scratch,
        required_free_bytes=len(serialized.content) + _SCRATCH_PRECHECK_FREE_BYTES,
        stage="output_preflight",
    )

    try:
        scratch.output_root.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(serialized.content)
    except OSError as exc:
        raise _map_capacity_os_error(
            exc=exc,
            stage="output_write",
            fallback_code="reprojection_failed",
            fallback_message="Unable to persist converted output artifact.",
            fallback_status_code=500,
        ) from exc

    if output_format == "geojson":
        _verify_canonical_geojson(
            serialized.content,
            expected_count=len(loaded.properties),
            expected_types=set(metadata["geometry_types"]),
            expected_bounds=metadata["bbox"],
        )

    return ConvertedArtifact(
        request_id=request_id,
        filename=filename,
        content_type=serialized.content_type,
        content=serialized.content,
        metadata=metadata,
    )


def _assert_scratch_free_space(
    *,
    scratch: RequestScratchLayout,
    required_free_bytes: int,
    stage: str,
) -> None:
    try:
        free_bytes = shutil.disk_usage(scratch.request_dir).free
    except OSError as exc:
        raise ShapeConverterError(
            code="service_saturated",
            message="Unable to verify scratch free space.",
            details=f"Scratch free-space probe failed during {stage}: {exc}",
            status_code=503,
        ) from exc

    if free_bytes < required_free_bytes:
        raise ShapeConverterError(
            code="service_saturated",
            message="Insufficient scratch free space for conversion request.",
            details=f"Scratch free-space preflight failed during {stage}.",
            status_code=503,
        )


def _assert_request_scratch_quota(
    *,
    scratch: RequestScratchLayout,
    additional_bytes: int,
    stage: str,
) -> None:
    try:
        current_usage = _scratch_tree_size_bytes(scratch.request_dir)
    except OSError as exc:
        raise ShapeConverterError(
            code="service_saturated",
            message="Unable to evaluate request scratch usage.",
            details=f"Scratch quota evaluation failed during {stage}: {exc}",
            status_code=503,
        ) from exc
    projected_usage = current_usage + max(0, additional_bytes)
    if projected_usage > _REQUEST_SCRATCH_QUOTA_BYTES:
        raise ShapeConverterError(
            code="archive_quota_exceeded",
            message="Request scratch quota exceeded.",
            details=f"Request scratch usage exceeded configured quota during {stage}.",
            status_code=413,
        )


def _map_capacity_os_error(
    *,
    exc: OSError,
    stage: str,
    fallback_code: str,
    fallback_message: str,
    fallback_status_code: int,
) -> ShapeConverterError:
    if exc.errno == errno.ENOSPC:
        return ShapeConverterError(
            code="service_saturated",
            message="Scratch capacity exhausted during conversion request.",
            details=f"Scratch capacity exhausted during {stage}.",
            status_code=503,
        )

    return ShapeConverterError(
        code=fallback_code,
        message=fallback_message,
        details=str(exc),
        status_code=fallback_status_code,
    )


def _scratch_tree_size_bytes(path: Path) -> int:
    total = 0
    for candidate in path.rglob("*"):
        if candidate.is_file():
            total += candidate.stat().st_size
    return total


def _hash_regular_nofollow(path: Path) -> tuple[int, str]:
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    digest = hashlib.sha256()
    with os.fdopen(descriptor, "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode):
            raise ShapeConverterError(
                code="vector_source_integrity_error",
                message="GeoParquet source integrity verification failed.",
                details="The staged request snapshot is not a regular file.",
                status_code=502,
            )
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return info.st_size, digest.hexdigest()


async def _load_shapefile(
    *,
    shp_path: Path,
    scratch: RequestScratchLayout,
    ignore_source_crs: bool = False,
) -> LoadedShapefile:
    parser_output_path = scratch.request_dir / "parser_worker_payload.json"
    worker_stdout, worker_stderr = await _run_parser_worker(
        shp_path=shp_path,
        output_path=parser_output_path,
        scratch=scratch,
    )

    return await _run_blocking_phase(
        _read_and_load_parser_payload,
        payload_path=parser_output_path,
        worker_stdout=worker_stdout,
        worker_stderr=worker_stderr,
        ignore_source_crs=ignore_source_crs,
    )


def _read_and_load_parser_payload(
    *,
    payload_path: Path,
    worker_stdout: str,
    worker_stderr: str,
    ignore_source_crs: bool,
) -> LoadedShapefile:
    worker_payload = _read_parser_payload(
        payload_path=payload_path,
        worker_stdout=worker_stdout,
        worker_stderr=worker_stderr,
    )
    return _loaded_shapefile_from_payload(
        worker_payload,
        ignore_source_crs=ignore_source_crs,
    )


def _parser_cli_path() -> Path:
    configured = os.getenv("SHAPE_CONVERTER_PARSER_CLI")
    if configured:
        return Path(configured)
    if _SOURCE_PARSER_CLI.is_file() and os.access(_SOURCE_PARSER_CLI, os.X_OK):
        return _SOURCE_PARSER_CLI
    return _INSTALLED_PARSER_CLI


def _geoparquet_parser_cli_path() -> Path:
    configured = os.getenv("SHAPE_CONVERTER_GEOPARQUET_PARSER_CLI")
    if configured:
        return Path(configured)
    if _SOURCE_GEOPARQUET_PARSER_CLI.is_file() and os.access(
        _SOURCE_GEOPARQUET_PARSER_CLI, os.X_OK
    ):
        return _SOURCE_GEOPARQUET_PARSER_CLI
    return _INSTALLED_GEOPARQUET_PARSER_CLI


async def _run_geoparquet_parser_worker(
    *,
    input_path: Path,
    output_path: Path,
    scratch: RequestScratchLayout,
) -> None:
    command = [
        os.fspath(_geoparquet_parser_cli_path()),
        "--request-root",
        scratch.request_dir.as_posix(),
        "--input-path",
        input_path.as_posix(),
        "--output-path",
        output_path.as_posix(),
        "--max-payload-bytes",
        str(_MAX_PARSER_PAYLOAD_BYTES),
        "--max-input-bytes",
        str(_MAX_GEOPARQUET_INPUT_BYTES),
        "--max-features",
        str(min(_MAX_CONVERT_FEATURES, 100_000)),
        "--max-vertices-per-feature",
        str(_MAX_VERTICES_PER_FEATURE),
        "--max-memory-bytes",
        str(_PARSER_MEMORY_LIMIT_BYTES),
        "--max-cpu-seconds",
        str(_PARSER_CPU_LIMIT_SECONDS),
        "--max-open-files",
        str(_PARSER_OPEN_FILE_LIMIT),
    ]
    try:
        process = await asyncio.create_subprocess_exec(
            *command,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
            cwd=scratch.request_dir.as_posix(),
            env=_build_parser_worker_env(),
            start_new_session=True,
        )
    except OSError as exc:
        raise ShapeConverterError(
            code="vector_converter_unavailable",
            message="GeoParquet normalization is unavailable.",
            details="GeoParquet parser could not be started.",
            status_code=503,
        ) from exc
    try:
        await asyncio.wait_for(process.wait(), timeout=_PARSER_SUBPROCESS_TIMEOUT_SECONDS)
    except TimeoutError as exc:
        cancelled = await _drain_process_group_termination(process)
        _remove_parser_outputs(output_path)
        if cancelled:
            raise asyncio.CancelledError
        raise ShapeConverterError(
            code="request_timeout",
            message="GeoParquet normalization timed out.",
            details="The bounded GeoParquet parser exceeded its deadline.",
            status_code=408,
        ) from exc
    except asyncio.CancelledError:
        await _drain_process_group_termination(process)
        _remove_parser_outputs(output_path)
        raise
    if process.returncode == 4:
        _remove_parser_outputs(output_path)
        raise ShapeConverterError(
            code="vector_limit_exceeded",
            message="GeoParquet input exceeds a normalization limit.",
            details="The bounded GeoParquet parser rejected a resource limit.",
            status_code=413,
        )
    if process.returncode == 1:
        _remove_parser_outputs(output_path)
        raise ShapeConverterError(
            code="invalid_vector",
            message="GeoParquet content is invalid or unsupported. WGS84 conversion requires an identified source CRS.",
            details="The bounded GeoParquet parser rejected the input.",
        )
    if process.returncode == -signal.SIGXCPU:
        _remove_parser_outputs(output_path)
        raise ShapeConverterError(
            code="request_timeout",
            message="GeoParquet normalization timed out.",
            details="The bounded GeoParquet parser exceeded its CPU deadline.",
            status_code=408,
        )
    if process.returncode == -signal.SIGXFSZ:
        _remove_parser_outputs(output_path)
        raise ShapeConverterError(
            code="vector_limit_exceeded",
            message="GeoParquet input exceeds a normalization limit.",
            details="The bounded GeoParquet parser exceeded its file-size limit.",
            status_code=413,
        )
    if process.returncode != 0:
        _remove_parser_outputs(output_path)
        raise ShapeConverterError(
            code="vector_converter_unavailable",
            message="GeoParquet normalization is unavailable.",
            details="The bounded GeoParquet parser failed internally.",
            status_code=503,
        )


def _read_geoparquet_payload(*, payload_path: Path) -> dict[str, object]:
    def unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate key")
            result[key] = value
        return result

    def reject_constant(_value: str) -> object:
        raise ValueError("nonfinite constant")

    def finite_float(value: str) -> float:
        parsed = float(value)
        if not math.isfinite(parsed):
            raise ValueError("nonfinite number")
        return parsed

    try:
        fd = os.open(payload_path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as stream:
            stat_result = os.fstat(stream.fileno())
            if not stat.S_ISREG(stat_result.st_mode) or stat_result.st_size > _MAX_PARSER_PAYLOAD_BYTES:
                raise ValueError("payload type or size")
            raw = stream.read(_MAX_PARSER_PAYLOAD_BYTES + 1)
        if len(raw) > _MAX_PARSER_PAYLOAD_BYTES:
            raise ValueError("payload size")
        payload = json.loads(
            raw,
            object_pairs_hook=unique_object,
            parse_constant=reject_constant,
            parse_float=finite_float,
        )
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError, TypeError) as exc:
        raise ShapeConverterError(
            code="vector_converter_unavailable",
            message="GeoParquet normalization output is invalid.",
            details="GeoParquet parser output failed strict validation.",
            status_code=503,
        ) from exc
    expected = {
        "schema",
        "properties",
        "geometries",
        "feature_count",
        "geometry_types",
        "source_bounds",
        "source_crs",
        "geoparquet_version",
    }
    if not isinstance(payload, dict) or set(payload) != expected or payload.get("schema") != "geoparquet-parser-v1":
        raise ShapeConverterError(
            code="vector_converter_unavailable",
            message="GeoParquet normalization output is invalid.",
            details="GeoParquet parser output schema mismatch.",
            status_code=503,
        )
    properties = payload.get("properties")
    geometries = payload.get("geometries")
    if (
        not isinstance(properties, list)
        or not isinstance(geometries, list)
        or len(properties) != len(geometries)
        or payload.get("feature_count") != len(properties)
        or len(properties) > min(_MAX_CONVERT_FEATURES, 100_000)
    ):
        raise ShapeConverterError(
            code="vector_converter_unavailable",
            message="GeoParquet normalization output is invalid.",
            details="GeoParquet parser output cardinality mismatch.",
            status_code=503,
        )
    return payload


def _loaded_geoparquet_from_payload(payload: dict[str, object]) -> LoadedShapefile:
    crs_value = payload["source_crs"]
    try:
        source_crs = CRS.from_user_input(crs_value)
    except (CRSError, ValueError, TypeError) as exc:
        raise ShapeConverterError(
            code="vector_crs_invalid",
            message="GeoParquet CRS is invalid or unsupported.",
            details="The declared CRS cannot be resolved offline.",
        ) from exc
    declared_bounds = payload["source_bounds"]
    raw_geometries = payload["geometries"]
    if (
        not isinstance(declared_bounds, list)
        or len(declared_bounds) != 4
        or not all(_finite_coordinate_number(value) for value in declared_bounds)
        or not isinstance(raw_geometries, list)
        or not all(value is None or _geometry_coordinates_are_finite(value) for value in raw_geometries)
    ):
        raise ShapeConverterError(
            code="vector_converter_unavailable",
            message="GeoParquet normalization output is invalid.",
            details="Geometry coordinate validation failed.",
            status_code=503,
        )
    mapped = {
        "properties": payload["properties"],
        "geometries": payload["geometries"],
        "source_bounds": payload["source_bounds"],
        "source_crs_wkt": source_crs.to_wkt(),
    }
    try:
        loaded = _loaded_shapefile_from_payload(mapped)
    except ShapeConverterError as exc:
        raise ShapeConverterError(
            code="vector_converter_unavailable",
            message="GeoParquet normalization output is invalid.",
            details="GeoParquet parser geometry output failed strict validation.",
            status_code=503,
        ) from exc
    observed_types = {
        f"{geometry.geom_type}{' Z' if geometry.has_z else ''}"
        for geometry in loaded.geometries
        if geometry is not None
    }
    if observed_types != set(payload["geometry_types"]):
        raise ShapeConverterError(
            code="vector_converter_unavailable",
            message="GeoParquet normalization output is invalid.",
            details="Geometry type reconciliation failed.",
            status_code=503,
        )
    observed_bounds: tuple[float, float, float, float] | None = None
    for geometry in loaded.geometries:
        if geometry is None:
            continue
        bounds = tuple(float(value) for value in geometry.bounds)
        if len(bounds) != 4 or not all(math.isfinite(value) for value in bounds):
            raise ShapeConverterError(
                code="vector_converter_unavailable",
                message="GeoParquet normalization output is invalid.",
                details="Geometry coordinate validation failed.",
                status_code=503,
            )
        if observed_bounds is None:
            observed_bounds = bounds
        else:
            observed_bounds = (
                min(observed_bounds[0], bounds[0]),
                min(observed_bounds[1], bounds[1]),
                max(observed_bounds[2], bounds[2]),
                max(observed_bounds[3], bounds[3]),
            )
    if (
        observed_bounds is None
        or not isinstance(declared_bounds, list)
        or len(declared_bounds) != 4
        or not all(_finite_coordinate_number(value) for value in declared_bounds)
        or list(observed_bounds) != [float(value) for value in declared_bounds]
    ):
        raise ShapeConverterError(
            code="vector_converter_unavailable",
            message="GeoParquet normalization output is invalid.",
            details="Source bounds reconciliation failed.",
            status_code=503,
        )
    return loaded


def _finite_coordinate_number(value: object) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(float(value))
    except (OverflowError, ValueError, TypeError):
        return False


def _coordinate_tree_is_finite(value: object, *, depth: int = 0) -> bool:
    if depth > 16:
        return False
    if isinstance(value, (list, tuple)):
        return bool(value) and all(
            _coordinate_tree_is_finite(item, depth=depth + 1) for item in value
        )
    return _finite_coordinate_number(value)


def _geometry_coordinates_are_finite(value: object, *, depth: int = 0) -> bool:
    if depth > 16:
        return False
    if not isinstance(value, cabc.Mapping):
        return False
    if "coordinates" in value:
        return _coordinate_tree_is_finite(value["coordinates"])
    geometries = value.get("geometries")
    return isinstance(geometries, list) and bool(geometries) and all(
        _geometry_coordinates_are_finite(item, depth=depth + 1) for item in geometries
    )


def _infer_attribute_schema(properties: tuple[dict[str, object], ...]) -> list[dict[str, object]]:
    names = sorted({name for item in properties for name in item})
    return [
        {
            "name": name,
            "type": sorted({type(item.get(name)).__name__ for item in properties}),
            "width": None,
            "precision": None,
            "nullability_note": "nullable" if any(item.get(name) is None for item in properties) else "non-null",
        }
        for name in names
    ]


async def probe_parser_runtime(scratch_root: Path) -> tuple[bool, str | None]:
    try:
        scratch_root.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="parser-readiness-", dir=scratch_root) as raw_root:
            request_root = Path(raw_root)
            shp_path = request_root / "probe.shp"
            _write_readiness_dataset(shp_path)
            output_path = request_root / "payload.json"
            scratch = RequestScratchLayout(
                request_dir=request_root,
                upload_archive_path=request_root / "unused.zip",
                extraction_root=request_root,
                output_root=request_root,
            )
            await _run_parser_worker(shp_path=shp_path, output_path=output_path, scratch=scratch)
            payload = _read_parser_payload(
                payload_path=output_path,
                worker_stdout="",
                worker_stderr="",
            )
    except (OSError, ShapeConverterError, ValueError, TypeError, struct.error):
        return False, "parser_runtime_probe_failed"

    if (
        payload.get("properties") != [{"READY": "yes"}]
        or payload.get("geometries")
        != [{"type": "Point", "coordinates": [1.0, 2.0]}]
        or payload.get("source_bounds") != [1.0, 2.0, 1.0, 2.0]
    ):
        return False, "parser_runtime_probe_semantics_invalid"
    return True, None


async def probe_geoparquet_parser_runtime(scratch_root: Path) -> tuple[bool, str | None]:
    canary = (
        _SOURCE_GEOPARQUET_READINESS
        if _SOURCE_GEOPARQUET_READINESS.is_file()
        else _INSTALLED_GEOPARQUET_READINESS
    )
    try:
        scratch_root.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="geoparquet-readiness-", dir=scratch_root) as raw_root:
            request_root = Path(raw_root)
            input_path = request_root / "probe.parquet"
            shutil.copyfile(canary, input_path)
            output_path = request_root / "payload.json"
            scratch = RequestScratchLayout(
                request_dir=request_root,
                upload_archive_path=input_path,
                extraction_root=request_root,
                output_root=request_root,
            )
            await _run_geoparquet_parser_worker(
                input_path=input_path,
                output_path=output_path,
                scratch=scratch,
            )
            payload = _read_geoparquet_payload(payload_path=output_path)
    except (OSError, ShapeConverterError, ValueError, TypeError):
        return False, "geoparquet_parser_runtime_probe_failed"
    try:
        loaded = _loaded_geoparquet_from_payload(payload)
    except ShapeConverterError:
        return False, "geoparquet_parser_runtime_probe_semantics_invalid"
    if (
        payload.get("feature_count") != 1
        or payload.get("geometry_types") != ["Polygon"]
        or payload.get("geoparquet_version") != "1.1.0"
        or loaded.properties != ({},)
        or loaded.source_bounds != (-116.0, 44.0, -115.9, 44.1)
        or loaded.source_crs.to_authority() != ("OGC", "CRS84")
    ):
        return False, "geoparquet_parser_runtime_probe_semantics_invalid"
    return True, None


def _write_readiness_dataset(shp_path: Path) -> None:
    record_content = struct.pack("<i2d", 1, 1.0, 2.0)
    record_header = struct.pack(">2i", 1, len(record_content) // 2)
    shp_header = _readiness_shape_header(
        file_length_words=(100 + len(record_header) + len(record_content)) // 2,
    )
    shp_path.write_bytes(shp_header + record_header + record_content)

    shx_record = struct.pack(">2i", 50, len(record_content) // 2)
    shp_path.with_suffix(".shx").write_bytes(
        _readiness_shape_header(file_length_words=(100 + len(shx_record)) // 2)
        + shx_record
    )

    dbf_header = bytearray(32)
    dbf_header[0] = 0x03
    dbf_header[1:4] = bytes((126, 11, 14))
    dbf_header[4:8] = struct.pack("<I", 1)
    dbf_header[8:10] = struct.pack("<H", 65)
    dbf_header[10:12] = struct.pack("<H", 9)
    field = bytearray(32)
    field[:5] = b"READY"
    field[11] = ord("C")
    field[16] = 8
    record = b" " + b"yes".ljust(8, b" ")
    shp_path.with_suffix(".dbf").write_bytes(
        bytes(dbf_header) + bytes(field) + b"\r" + record + b"\x1a"
    )


def _readiness_shape_header(*, file_length_words: int) -> bytes:
    header = bytearray(100)
    struct.pack_into(">i", header, 0, 9994)
    struct.pack_into(">i", header, 24, file_length_words)
    struct.pack_into("<i", header, 28, 1000)
    struct.pack_into("<i", header, 32, 1)
    struct.pack_into("<4d", header, 36, 1.0, 2.0, 1.0, 2.0)
    return bytes(header)


def _build_parser_worker_env() -> dict[str, str]:
    return {
        "LC_ALL": "C",
        "LANG": "C",
    }


async def _run_parser_worker(
    *,
    shp_path: Path,
    output_path: Path,
    scratch: RequestScratchLayout,
) -> tuple[str, str]:
    worker_command = [
        os.fspath(_parser_cli_path()),
        "--request-root",
        scratch.request_dir.as_posix(),
        "--shp-path",
        shp_path.as_posix(),
        "--output-path",
        output_path.as_posix(),
        "--max-features",
        str(_MAX_CONVERT_FEATURES),
        "--max-vertices-per-feature",
        str(_MAX_VERTICES_PER_FEATURE),
        "--max-payload-bytes",
        str(_MAX_PARSER_PAYLOAD_BYTES),
        "--max-input-bytes",
        str(_MAX_PARSER_INPUT_BYTES),
        "--max-memory-bytes",
        str(_PARSER_MEMORY_LIMIT_BYTES),
        "--max-cpu-seconds",
        str(_PARSER_CPU_LIMIT_SECONDS),
        "--max-open-files",
        str(_PARSER_OPEN_FILE_LIMIT),
    ]
    worker_env = _build_parser_worker_env()

    try:
        process = await asyncio.create_subprocess_exec(
            *worker_command,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
            cwd=scratch.request_dir.as_posix(),
            env=worker_env,
            start_new_session=True,
        )
    except OSError as exc:
        raise _map_capacity_os_error(
            exc=exc,
            stage="parser_subprocess_start",
            fallback_code="reprojection_failed",
            fallback_message="Unable to start parser subprocess.",
            fallback_status_code=500,
        ) from exc

    try:
        await asyncio.wait_for(
            process.wait(),
            timeout=_PARSER_SUBPROCESS_TIMEOUT_SECONDS,
        )
    except TimeoutError as exc:
        cancelled_during_termination = await _drain_process_group_termination(process)
        _remove_parser_outputs(output_path)
        if cancelled_during_termination:
            raise asyncio.CancelledError
        raise ShapeConverterError(
            code="request_timeout",
            message="Convert parser exceeded timeout and was terminated.",
            details=(
                "Shapefile parser subprocess exceeded "
                f"{_PARSER_SUBPROCESS_TIMEOUT_SECONDS} seconds and the process group was terminated."
            ),
            status_code=408,
        ) from exc
    except asyncio.CancelledError:
        await _drain_process_group_termination(process)
        _remove_parser_outputs(output_path)
        raise

    if process.returncode != 0:
        if process.returncode == 5:
            raise ShapeConverterError(
                code="archive_quota_exceeded",
                message="Feature vertex count exceeds configured limit.",
                details="vertex_limit_exceeded: configured vertex limit exceeded.",
                status_code=413,
            )
        if process.returncode == 4:
            raise ShapeConverterError(
                code="archive_quota_exceeded",
                message="Feature count exceeds configured limit.",
                details="Feature count exceeded limit.",
                status_code=413,
            )
        raise ShapeConverterError(
            code="invalid_shapefile",
            message="Unable to parse shapefile content for conversion.",
            details="Parser worker failed to parse the dataset.",
        )

    return "", ""


async def _terminate_process_group(process: asyncio.subprocess.Process) -> None:
    pid = process.pid
    if pid is None:
        if process.returncode is None:
            process.kill()
            await process.wait()
        return

    try:
        os.killpg(pid, signal.SIGTERM)
    except ProcessLookupError:
        if process.returncode is None:
            await process.wait()
        return

    if await _wait_for_process_group_exit(
        process,
        process_group_id=pid,
        timeout=_PARSER_SUBPROCESS_KILL_GRACE_SECONDS,
    ):
        return

    try:
        os.killpg(pid, signal.SIGKILL)
    except ProcessLookupError:
        pass

    # Do not release the request slot or scratch ownership while any descendant
    # remains in the parser's session. SIGKILL is not catchable; an uninterruptible
    # kernel wait may delay this cleanup, which is safer than returning early.
    await _wait_for_process_group_exit(
        process,
        process_group_id=pid,
        timeout=None,
    )


async def _drain_process_group_termination(
    process: asyncio.subprocess.Process,
) -> bool:
    termination_task = asyncio.create_task(_terminate_process_group(process))
    drained = asyncio.gather(termination_task, return_exceptions=True)
    cancelled = False
    while not drained.done():
        try:
            await asyncio.shield(drained)
        except asyncio.CancelledError:
            cancelled = True
    result = drained.result()[0]
    if isinstance(result, BaseException):
        raise result
    return cancelled


def _process_group_exists(process_group_id: int) -> bool:
    proc_root = Path("/proc")
    try:
        proc_entries = proc_root.iterdir()
    except OSError:
        proc_entries = None
    if proc_entries is not None:
        try:
            for entry in proc_entries:
                if not entry.name.isdigit():
                    continue
                try:
                    stat_text = (entry / "stat").read_text(encoding="utf-8")
                    stat_fields = stat_text.rpartition(") ")[2].split()
                    state = stat_fields[0]
                    member_process_group = int(stat_fields[2])
                except (IndexError, OSError, ValueError):
                    continue
                if member_process_group == process_group_id and state != "Z":
                    return True
            return False
        except OSError:
            pass

    try:
        os.killpg(process_group_id, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


async def _wait_for_process_group_exit(
    process: asyncio.subprocess.Process,
    *,
    process_group_id: int,
    timeout: float | None,
) -> bool:
    loop = asyncio.get_running_loop()
    deadline = None if timeout is None else loop.time() + timeout
    while _process_group_exists(process_group_id):
        if deadline is not None:
            remaining = deadline - loop.time()
            if remaining <= 0:
                return False
            await asyncio.sleep(min(0.01, remaining))
        else:
            await asyncio.sleep(0.01)
    if process.returncode is None:
        await process.wait()
    return True


def _remove_parser_outputs(output_path: Path) -> None:
    try:
        output_path.unlink(missing_ok=True)
    except OSError:
        pass
    for candidate in output_path.parent.glob(f"{output_path.stem}.tmp.*"):
        try:
            candidate.unlink()
        except OSError:
            pass


def _read_parser_payload(
    *,
    payload_path: Path,
    worker_stdout: str,
    worker_stderr: str,
) -> dict[str, object]:
    try:
        return read_payload(
            payload_path,
            max_bytes=_MAX_PARSER_PAYLOAD_BYTES,
            max_features=_MAX_CONVERT_FEATURES,
            max_vertices=_MAX_VERTICES_PER_FEATURE,
        )
    except (OSError, ValueError, TypeError, RecursionError, OverflowError) as exc:
        raise ShapeConverterError(
            code="invalid_shapefile",
            message="Unable to parse shapefile content for conversion.",
            details="Parser payload is invalid or exceeds limit.",
        ) from exc


def _loaded_shapefile_from_payload(
    payload: dict[str, object],
    *,
    ignore_source_crs: bool = False,
) -> LoadedShapefile:
    raw_bounds = payload.get("source_bounds")
    if (
        not isinstance(raw_bounds, (list, tuple))
        or len(raw_bounds) != 4
    ):
        raise ShapeConverterError(
            code="invalid_shapefile",
            message="Unable to parse shapefile content for conversion.",
            details="Parser payload missing valid source bounds.",
        )
    source_bounds = (
        float(raw_bounds[0]),
        float(raw_bounds[1]),
        float(raw_bounds[2]),
        float(raw_bounds[3]),
    )

    source_crs_wkt = payload.get("source_crs_wkt")
    source_crs: CRS | None
    if source_crs_wkt is None or ignore_source_crs:
        source_crs = None
    elif isinstance(source_crs_wkt, str):
        try:
            source_crs = CRS.from_wkt(source_crs_wkt)
        except (CRSError, ValueError, TypeError) as exc:
            raise ShapeConverterError(
                code="invalid_shapefile",
                message="Unable to parse shapefile content for conversion.",
                details="Invalid source CRS in parser payload.",
            ) from exc
    else:
        raise ShapeConverterError(
            code="invalid_shapefile",
            message="Unable to parse shapefile content for conversion.",
            details="Parser payload source CRS field is invalid.",
        )

    raw_properties = payload.get("properties")
    raw_geometries = payload.get("geometries")
    if not isinstance(raw_properties, list) or not isinstance(raw_geometries, list):
        raise ShapeConverterError(
            code="invalid_shapefile",
            message="Unable to parse shapefile content for conversion.",
            details="Parser payload properties/geometries fields are invalid.",
        )
    if len(raw_properties) != len(raw_geometries):
        raise ShapeConverterError(
            code="invalid_shapefile",
            message="Unable to parse shapefile content for conversion.",
            details="Parser payload properties/geometries lengths do not match.",
        )

    properties: list[dict[str, object]] = []
    geometries: list[BaseGeometry | None] = []
    for index, feature_properties in enumerate(raw_properties):
        if isinstance(feature_properties, cabc.Mapping):
            normalized_properties = {str(key): value for key, value in feature_properties.items()}
        elif feature_properties is None:
            normalized_properties = {}
        else:
            raise ShapeConverterError(
                code="invalid_shapefile",
                message="Unable to parse shapefile content for conversion.",
                details=f"Parser payload properties at index {index} is not an object.",
            )

        geometry_payload = raw_geometries[index]
        if geometry_payload is None:
            geometry = None
        elif isinstance(geometry_payload, cabc.Mapping):
            try:
                geometry = shape(dict(geometry_payload))
            except (EmptyPartError, GEOSException, IndexError, ValueError, TypeError) as exc:
                raise ShapeConverterError(
                    code="invalid_shapefile",
                    message="Unable to parse shapefile content for conversion.",
                    details="Invalid geometry in parser payload.",
                ) from exc
        else:
            raise ShapeConverterError(
                code="invalid_shapefile",
                message="Unable to parse shapefile content for conversion.",
                details=f"Parser payload geometry at index {index} is not an object.",
            )

        properties.append(normalized_properties)
        geometries.append(geometry)

    return LoadedShapefile(
        properties=tuple(properties),
        geometries=tuple(geometries),
        source_bounds=source_bounds,
        source_crs=source_crs,
    )


def _build_convert_metadata(
    *,
    request_id: str,
    output_format: str,
    target_crs: str,
    crs_plan: ResolvedTargetCrs,
    transformed_geometries: tuple[BaseGeometry | None, ...],
    feature_count: int,
    projection_status: str,
    attribute_schema: list[dict[str, object]],
    detected_crs: dict[str, object] | None,
    warnings: tuple[str, ...],
) -> dict[str, object]:
    geometry_types = sorted({geometry.geom_type for geometry in transformed_geometries if geometry is not None})
    bbox = _geometry_bounds(transformed_geometries)

    return {
        "request_id": request_id,
        "output_format": output_format,
        "target_crs": target_crs,
        "detected_crs": detected_crs if detected_crs is not None else crs_to_response_payload(crs_plan.source_crs),
        "projection_status": projection_status,
        "attribute_schema": attribute_schema,
        "output_crs": crs_to_response_payload(crs_plan.target_crs),
        "output_crs_identifier": crs_identifier(crs_plan.target_crs),
        "feature_count": feature_count,
        "geometry_types": geometry_types,
        "bbox": list(bbox) if bbox is not None else None,
        "warnings": list(warnings),
        "rfc7946_compliant_geojson": crs_plan.rfc7946_compliant_geojson,
    }


def _geometry_bounds(geometries: tuple[BaseGeometry | None, ...]) -> tuple[float, float, float, float] | None:
    min_x: float | None = None
    min_y: float | None = None
    max_x: float | None = None
    max_y: float | None = None

    for geometry in geometries:
        if geometry is None or geometry.is_empty:
            continue

        geom_min_x, geom_min_y, geom_max_x, geom_max_y = geometry.bounds
        min_x = geom_min_x if min_x is None else min(min_x, geom_min_x)
        min_y = geom_min_y if min_y is None else min(min_y, geom_min_y)
        max_x = geom_max_x if max_x is None else max(max_x, geom_max_x)
        max_y = geom_max_y if max_y is None else max(max_y, geom_max_y)

    if min_x is None or min_y is None or max_x is None or max_y is None:
        return None

    return float(min_x), float(min_y), float(max_x), float(max_y)


def _verify_canonical_geojson(
    content: bytes,
    *,
    expected_count: int,
    expected_types: set[str],
    expected_bounds: object,
) -> None:
    try:
        payload = json.loads(content)
        if not isinstance(payload, dict) or payload.get("type") != "FeatureCollection":
            raise ValueError("feature collection")
        features = payload.get("features")
        if not isinstance(features, list) or len(features) != expected_count:
            raise ValueError("feature count")
        geometries = tuple(
            None if feature.get("geometry") is None else shape(feature["geometry"])
            for feature in features
            if isinstance(feature, dict)
        )
        if len(geometries) != expected_count:
            raise ValueError("features")
        observed_types = {geometry.geom_type for geometry in geometries if geometry is not None}
        observed_bounds = _geometry_bounds(geometries)
        if observed_types != expected_types or (
            expected_bounds is not None and list(observed_bounds or ()) != expected_bounds
        ):
            raise ValueError("geometry reconciliation")
    except (UnicodeError, json.JSONDecodeError, ValueError, TypeError, KeyError, GEOSException) as exc:
        raise ShapeConverterError(
            code="vector_converter_unavailable",
            message="Canonical GeoJSON verification failed.",
            details="Serialized output did not pass semantic readback.",
            status_code=503,
        ) from exc


__all__ = [
    "OUTPUT_FORMAT_OPTIONS",
    "ConvertedArtifact",
    "convert_uploaded_archive",
]
