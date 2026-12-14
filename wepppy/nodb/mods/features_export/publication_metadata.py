"""Pure cache and manifest checks for Features Export publication."""

from __future__ import annotations

from collections.abc import Mapping

from .cache_key import CacheKeyParts
from .cache_rehydration import cache_entry_artifact_relpath


def normalize_publication_entry(
    canonical_profile: str,
    value: Mapping[str, object],
) -> dict[str, str]:
    """Retain only defined registry fields and normalize missing values to empty strings."""
    fields = (
        "job_id", "artifact_id", "artifact_relpath", "manifest_relpath", "format",
        "request_hash", "dependency_fingerprint", "cache_key", "published_at_utc",
    )
    return {
        "profile": canonical_profile,
        **{field: str(value.get(field) or "").strip() for field in fields},
    }


def cache_entries_for_artifact(
    cache_index: Mapping[str, object],
    *,
    artifact_relpath: str,
) -> list[tuple[str, dict[str, object]]]:
    entries_raw = cache_index.get("entries")
    if not isinstance(entries_raw, dict):
        return []

    matches: list[tuple[str, dict[str, object]]] = []
    for cache_key, raw_entry in entries_raw.items():
        if not isinstance(cache_key, str) or not cache_key:
            continue
        if not isinstance(raw_entry, dict):
            continue
        candidate_relpath = cache_entry_artifact_relpath(raw_entry)
        if candidate_relpath != artifact_relpath:
            continue
        matches.append((cache_key, raw_entry))
    return matches


def select_latest_cache_entry(
    matches: list[tuple[str, dict[str, object]]],
) -> tuple[str, dict[str, object]]:
    if not matches:
        raise ValueError("matches must be non-empty.")

    def _sort_key(item: tuple[str, dict[str, object]]) -> tuple[str, str]:
        cache_key, cache_entry = item
        updated_at_utc = str(cache_entry.get("updated_at_utc") or "").strip()
        return updated_at_utc, cache_key

    return max(matches, key=_sort_key)


def resolve_cache_identity(
    cache_key: str, *, existing: Mapping[str, object] | None = None
) -> CacheKeyParts | None:
    """Only an existing download can use saved fingerprints for a legacy key."""
    request, _, dependency = cache_key.partition("+")
    request = request.strip()
    dependency = dependency.strip()
    if not request or not dependency:
        if existing is None:
            return None
        request = str(existing.get("request_hash") or "").strip()
        dependency = str(existing.get("dependency_fingerprint") or "").strip()
        if not request or not dependency:
            return None
    return CacheKeyParts(request_hash=request, dependency_fingerprint=dependency, cache_key=cache_key)


def companion_source_matches(
    manifest: Mapping[str, object],
    *,
    fingerprint: str,
    resolved_request: Mapping[str, object],
    artifact_id: object,
) -> bool:
    """Require verified GeoPackage provenance and the context for its companion README."""
    verification = manifest.get("dependency_verification")
    if not isinstance(verification, dict) or verification.get("status") != "verified":
        return False
    snapshot = manifest.get("dependency_snapshot")
    if not isinstance(snapshot, dict) or snapshot.get("fingerprint") != fingerprint:
        return False
    request = manifest.get("request")
    if not isinstance(request, dict) or request.get("resolved") != resolved_request:
        return False
    if manifest.get("artifact_id") != artifact_id:
        return False
    context = manifest.get("run_context")
    return isinstance(context, dict) and all(
        isinstance(context.get(key), str) and context[key].strip() for key in ("runid", "config")
    )
