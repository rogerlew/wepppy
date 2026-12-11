"""Read the named fields needed by WEPPpy from a Forest WQ manifest."""
import tomllib


def parse_wq_manifest(text: str) -> dict:
    try:
        manifest = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        raise ValueError("Expected a schema 1 TOML .wq file. Replace or regenerate positional inputs.") from exc
    version = manifest.get("schema_version")
    if type(version) is not int or version != 1:
        raise ValueError("Expected schema_version = 1 in the .wq file.")
    return manifest


def ordered_ofes(manifest: dict) -> list[dict]:
    ofes = manifest.get("ofe")
    if not isinstance(ofes, list) or not ofes:
        raise ValueError("Expected at least one [[ofe]] table.")
    if any(not isinstance(row, dict) or type(row.get("id")) is not int for row in ofes):
        raise ValueError("Expected integer OFE IDs.")
    ordered = sorted(ofes, key=lambda row: row["id"])
    if [row["id"] for row in ordered] != list(range(1, len(ordered) + 1)):
        raise ValueError("Expected consecutive OFE IDs starting at one.")
    return ordered
