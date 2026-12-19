"""ZIP representation of the shared input links created by the Omni clone service."""
from collections import Counter
import os
from pathlib import Path
import stat
import zipfile


_SHARED = {"climate", "watershed", "climate.nodb", "watershed.nodb"}
_SCENARIO = _SHARED | {"dem", "dem.nodb"}
_CONTRAST = _SHARED | {"landuse.nodb", "soils.nodb", "unitizer.nodb", "treatments.nodb"}


def shared_target(alias: Path) -> Path:
    """Derive a project-relative target from the clone slot, never from ZIP data."""
    parts = alias.parts
    if (parts[:2] == ("_pups", "omni") and len(parts) >= 5
            and "\\" not in str(alias) and ".." not in parts and "vector_upload_attempts" not in parts):
        if parts[2] == "scenarios" and len(parts) == 5 and alias.name in _SCENARIO:
            return Path(alias.name)
        if parts[2] == "contrasts" and parts[3].isascii() and parts[3].isdecimal() and parts[3][0] != "0":
            if len(parts) == 5 and alias.name in _CONTRAST:
                return Path(alias.name)
            if (len(parts) == 7 and parts[4:6] == ("wepp", "runs")
                    and alias.name not in {"pw0.run", "pw0.err"}):
                return Path(*parts[4:])
    raise ValueError(f"Project archives cannot include symbolic links at {alias}")


def walk_inputs(wd: Path):
    """Separate link metadata from payload so no scan follows a shared input."""
    for root, dirs, files in os.walk(wd):
        links = {}
        for names in (dirs, files):
            ordinary = []
            for name in names:
                path = Path(root, name)
                if not path.is_symlink():
                    ordinary.append(name)
                    continue
                alias = path.relative_to(wd)
                target = shared_target(alias)
                link_text = os.path.relpath(target, alias.parent)
                if os.readlink(path) != link_text:
                    raise ValueError(f"Unexpected Omni symbolic link target at {alias}")
                links[alias] = link_text
            names[:] = ordinary
        yield root, dirs, files, links


def write_link(zf: zipfile.ZipFile, alias: Path, link_text: str) -> None:
    member = zipfile.ZipInfo(alias.as_posix())
    member.create_system = 3
    member.external_attr = (stat.S_IFLNK | 0o777) << 16
    zf.writestr(member, os.fsencode(link_text))


def _is_link(member: zipfile.ZipInfo) -> bool:
    return stat.S_ISLNK(member.external_attr >> 16)


def validated_links(zf: zipfile.ZipFile) -> dict[Path, str]:
    """Validate both sides against the complete ZIP before replacing any data."""
    members = zf.infolist()
    link_members = [member for member in members if _is_link(member)]
    if not link_members:
        return {}
    by_path = {Path(member.filename): member for member in members}
    counts = Counter(Path(member.filename) for member in members)
    links = {}
    for member in link_members:
        alias = Path(member.filename)
        target = shared_target(alias)
        text = os.path.relpath(target, alias.parent)
        expected = os.fsencode(text)
        if (member.filename != alias.as_posix() or member.file_size != len(expected)
                or zf.read(member) != expected or counts[alias] != 1):
            raise ValueError(f"Invalid Omni archive link at {alias}")
        source = by_path.get(target)
        directory = target.as_posix() in {"climate", "dem", "watershed"}
        if (source is None or counts[target] != 1 or source.is_dir() != directory
                or stat.S_IFMT(source.external_attr >> 16) not in (0, stat.S_IFDIR if directory else stat.S_IFREG)
                or source.filename.rstrip("/") != target.as_posix()):
            raise ValueError(f"Invalid shared Omni archive input at {target}")
        for path in (*alias.parents, *target.parents):
            ancestor = by_path.get(path)
            if ancestor and (counts[path] != 1 or not ancestor.is_dir() or _is_link(ancestor)):
                raise ValueError(f"Invalid Omni archive ancestry at {path}")
        links[alias] = text
    if any(parent in links for path in by_path for parent in path.parents):
        raise ValueError("Archive member under a shared Omni link")
    return links
