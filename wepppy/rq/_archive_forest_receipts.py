"""Rebind Forest's inode-based Omni receipts while restoring a completed project."""
from __future__ import annotations

import json
import logging
import os
from pathlib import Path
import re
import stat
import tempfile
from typing import Mapping

from wepp_runner.wepp_rs_runner import file_identity

_PREFIX = b"wepppy-forest-stat-v1:"
_GENERATION = re.compile(r"(?:_pups/omni/scenarios/([^/]+?)/)?wepp/forest-generation\.json")
_LOSS = re.compile(r"_pups/omni/contrasts/([1-9][0-9]*)/wepp/output/interchange/loss_pw0\.out\.parquet")
_SIDECAR = re.compile(r"omni/contrasts/contrast_[0-9]+\.tsv")
_LOG = logging.getLogger(__name__)


def _generation(path: str) -> bool:
    match = _GENERATION.fullmatch(path)
    return bool(match and match[1] not in (".", ".."))


def archive_identity(wd: Path, relative: str) -> bytes:
    """Return member metadata only for regular files used as cheap freshness tokens."""
    if not (_generation(relative) or _LOSS.fullmatch(relative) or _SIDECAR.fullmatch(relative)):
        return b""
    return _PREFIX + json.dumps(file_identity(wd / relative)).encode("ascii")


def _token(value) -> tuple | None:
    if isinstance(value, list) and len(value) == 5 and all(type(n) is int for n in value):
        return tuple(value)
    return None


def _read_record(path: Path) -> dict:
    try:
        data = json.loads(path.read_bytes())
    except FileNotFoundError:
        return {}
    except (ValueError, UnicodeError) as exc:
        _LOG.warning("Skipping unreadable Forest restore receipt %s: %s", path, exc)
        return {}
    return data if isinstance(data, dict) else {}


def _replace_record(path: Path, record: dict) -> None:
    # Keep the restored mode and NoDb's JSON key order (jsonpickle references).
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            json.dump(record, stream)
            stream.flush()
            os.fchmod(stream.fileno(), stat.S_IMODE(path.stat().st_mode))
            os.fsync(stream.fileno())
            stream.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def rebind_restored_forest(wd: Path, member_comments: Mapping[str, bytes]) -> None:
    """Translate matching archived identities under the caller's restore lifecycle guard."""
    generations = {}
    scenarios = []
    contrasts = {}
    sidecars = {}
    for name, comment in member_comments.items():
        if not comment.startswith(_PREFIX):
            continue
        generation = _generation(name)
        contrast = _LOSS.fullmatch(name)
        if not (generation or contrast or _SIDECAR.fullmatch(name)):
            continue
        try:
            old = _token(json.loads(comment[len(_PREFIX):]))
        except (ValueError, UnicodeError):
            old = None
        if old is None:
            continue
        path = wd / name
        new = file_identity(path)
        if generation:
            # Ambiguous original hardlinks cannot identify a unique restored generation.
            generations[old] = None if old in generations else new
            if name.startswith("_pups/"):
                scenarios.append(path.with_name("forest-scenario.json"))
        elif contrast:
            contrasts[contrast[1]] = (old, new)
        else:
            sidecars[name] = (old, new)

    for path in scenarios:
        saved = _read_record(path)
        rebound = {key: generations.get(_token(saved.get(key))) for key in ("baseline", "source", "child")}
        if set(saved) == set(rebound) and all(rebound.values()):
            _replace_record(path, rebound)

    if not contrasts:
        return
    parent_path = wd / "omni.nodb"
    parent = _read_record(parent_path)
    state = parent.get("py/state")
    if not isinstance(state, dict) or state.get("wd") != str(wd):
        return
    tree = state.get("_contrast_dependency_tree")
    if not isinstance(tree, dict):
        return
    changed = False
    for index, (old_loss, new_loss) in contrasts.items():
        path = wd / "_pups/omni/contrasts" / index / "wepp/forest-contrast.json"
        saved = _read_record(path)
        binding = saved.get("forest")
        if not isinstance(binding, dict) or _token(saved.get("loss")) != old_loss:
            continue
        name = binding.get("name")
        sources = binding.get("sources")
        if (not isinstance(name, str) or tree.get(name) != saved or
                str(binding.get("index")) != index or not isinstance(sources, dict) or not sources):
            continue
        translated = {key: generations.get(_token(value)) for key, value in sources.items()}
        if not all(translated.values()):
            continue
        saved["forest"]["sources"] = translated
        saved["loss"] = new_loss
        sidecar = sidecars.get(f"omni/contrasts/contrast_{index.zfill(5)}.tsv")
        if sidecar and _token(saved.get("sidecar_identity")) == sidecar[0]:
            saved["sidecar_identity"] = sidecar[1]
        _replace_record(path, saved)
        tree[name] = saved
        changed = True
    if changed:
        _replace_record(parent_path, parent)
