"""Resolve operator-owned map reference layers when a project is created."""
from __future__ import annotations

from configparser import RawConfigParser
from pathlib import Path
import re
from urllib.parse import urlsplit

from wepppy.project_config_serialization import parse_config_text

__all__ = ["OverlayConfigError", "packaged_preset_settings", "preset_reference_overlays",
           "reserved_key", "resolve_reference_overlays"]

_CONFIG_ROOT = Path(__file__).with_name("configs")
_FIELDS = ("label", "type", "url", "max_zoom", "opacity", "visible", "credit",
           "credit_url", "legend_labels", "legend_colors")


class OverlayConfigError(ValueError):
    """An invalid definition in the selected preset."""


def reserved_key(key: str) -> bool:
    key = key.strip().casefold().replace(":", ".")
    return (key in {"map.overlays", "default.overlays"} or key.startswith("map.overlay.")
            or key in {f"default.{field}" for field in _FIELDS})


def _public_url(value: object, *, tiles: bool) -> bool:
    if not isinstance(value, str) or re.search(r'[\s\\?#\x00-\x1f]', value):
        return False
    try:
        url = urlsplit(value)
        if url.scheme != "https" or not url.hostname or url.username is not None or url.password is not None:
            return False
        if not re.fullmatch(r"[a-zA-Z0-9.-]+", url.hostname):
            return False
        if tiles:
            return (url.hostname == "tiles.arcgis.com" and url.port in (None, 443)
                    and sorted(re.findall(r"\{[^{}]*\}", url.path)) == ["{x}", "{y}", "{z}"]
                    and not re.search(r"[{}]", re.sub(r"\{[xyz]\}", "", url.path)))
        return url.port in (None, 443) and not re.search(r"[{}]", value)
    except ValueError:
        return False


def resolve_reference_overlays(config: dict) -> list[dict]:
    ids = config.get("map", {}).get("overlays", [])
    if not isinstance(ids, list):
        raise OverlayConfigError("Invalid [map] overlays")
    result = []
    seen_ids = set()
    labels = set()
    for key in ids:
        if not isinstance(key, str) or not re.fullmatch(r"[a-z][a-z0-9-]*", key) or key in seen_ids:
            raise OverlayConfigError("Invalid or duplicate ID in [map] overlays")
        seen_ids.add(key)
        section = f"map.overlay.{key}"
        values = config.get(section, {})
        for field in _FIELDS:
            if field not in values:
                raise OverlayConfigError(f"Missing [{section}] {field}")
        layer = {k: values[k] for k in _FIELDS}
        for field in ("label", "credit"):
            if not isinstance(layer[field], str) or not layer[field].strip():
                raise OverlayConfigError(f"Invalid [{section}] {field}")
            layer[field] = layer[field].strip()
        checks = {
            "label": layer["label"] not in labels,
            "type": layer["type"] == "raster-tiles",
            "url": _public_url(layer["url"], tiles=True),
            "credit_url": _public_url(layer["credit_url"], tiles=False),
            "visible": type(layer["visible"]) is bool,
            "max_zoom": type(layer["max_zoom"]) is int and 0 <= layer["max_zoom"] <= 30,
            "opacity": type(layer["opacity"]) in (float, int) and 0 <= layer["opacity"] <= 1,
        }
        names, colors = layer.pop("legend_labels"), layer.pop("legend_colors")
        checks["legend_labels"] = isinstance(names, list) and bool(names) and all(
            isinstance(n, str) and n.strip() for n in names)
        checks["legend_colors"] = isinstance(colors, list) and isinstance(names, list) and len(colors) == len(names) and all(
            isinstance(c, str) and re.fullmatch(r"#[a-fA-F0-9]{6}", c) for c in colors)
        for field, valid in checks.items():
            if not valid:
                raise OverlayConfigError(f"Invalid [{section}] {field}")
        labels.add(layer["label"])
        layer["legend"] = [dict(label=n.strip(), color=c) for n, c in zip(names, colors)]
        result.append(dict(id=key, **layer))
    return result


def packaged_preset_settings(token: str) -> RawConfigParser:
    """Legacy/direct creation uses packaged presets only, never request overrides or run files."""
    parser = RawConfigParser(default_section="__no_inheritance__", allow_no_value=True)
    parser.optionxform = str
    name = Path(token.partition("?")[0])
    if name.is_absolute() or ".." in name.parts:
        return parser
    path = _CONFIG_ROOT / name.with_suffix(".cfg") if not name.suffix else _CONFIG_ROOT / name
    if path.is_file():
        parser.read([_CONFIG_ROOT / "_defaults.cfg", path])
    return parser


def preset_reference_overlays(token: str | RawConfigParser) -> list[dict]:
    parser = packaged_preset_settings(token) if isinstance(token, str) else token
    if not parser.has_option("map", "overlays"):
        return []
    sections = {}
    for section in parser.sections():
        fields = ("overlays",) if section == "map" else _FIELDS if section.startswith("map.overlay.") else ()
        for field in fields:
            if parser.has_option(section, field):
                try:
                    parsed = parse_config_text(f"[value]\nitem = {parser.get(section, field)}\n")
                except ValueError as exc:
                    raise OverlayConfigError(f"Invalid [{section}] {field}") from exc
                sections.setdefault(section, {})[field] = parsed["value"]["item"]
    return resolve_reference_overlays(sections)
