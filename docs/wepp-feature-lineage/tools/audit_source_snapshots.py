"""Read pinned Git trees; emit source-marker evidence, not behavioral validation."""
import argparse
import io
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tarfile


def git(repo, *args):
    return subprocess.check_output(['git', '-C', str(repo), *args])


def snapshot(repo, ref, prefix):
    commit = git(repo, 'rev-parse', ref).decode().strip()
    markers = {
        'ui_switch': r'wepp_ui\.txt',
        'co2_input': r'wepp-co2\.txt',
        'channel_dailykr': r'dailykr\s*\(\s*ichan\s*\)',
        'groundwater_input': r'gwcoeff\.txt',
        'groundwater_storage': r'gwstrv3\s*\(',
        'phosphorus_input': r'phosphorus\.txt',
        'dynamic_storage_annotation': r'08/11/2008',
    }
    matches = {name: [] for name in markers}
    versions = []
    count = 0
    normalized_hashes = {}
    archive = git(repo, 'archive', commit, prefix)
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        for member in tar.getmembers():
            path = Path(member.name)
            if not member.isfile() or path.suffix.lower() not in {'.for', '.f', '.f90', '.inc'}:
                continue
            count += 1
            raw = tar.extractfile(member).read().replace(b'\r\n', b'\n')
            if path.name == 'grna.for':
                normalized_hashes[member.name] = hashlib.sha256(raw).hexdigest()
            lines = raw.decode('utf-8', errors='replace').splitlines()
            for n, line in enumerate(lines, 1):
                comment = bool(line and line[0] in 'cC*!') if path.suffix.lower() != '.f90' else line.lstrip().startswith('!')
                if path.name.lower() == 'inidat.for' and not comment and re.search(r'\bver\s*=', line, re.I):
                    versions.append({'file': member.name, 'line': n, 'text': line.strip()})
                for name, pattern in markers.items():
                    if name == 'dynamic_storage_annotation' and path.name != 'grna.for':
                        continue
                    if re.search(pattern, line, re.I) and (not comment or name == 'dynamic_storage_annotation'):
                        matches[name].append({'file': member.name, 'line': n})
    return {'commit': commit, 'source_directory': prefix,
            'commit_date': git(repo, 'show', '-s', '--format=%aI', commit).decode().strip(),
            'commit_subject': git(repo, 'show', '-s', '--format=%s', commit).decode().strip(),
            'source_file_count': count, 'internal_version': versions, 'normalized_sha256': normalized_hashes, 'markers': matches}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', type=Path, default=Path.home() / 'src')
    args = parser.parse_args()
    root = args.source_root
    specs = [('dep', '6868591b', 'src/wepp2010.1'),
             ('dep', 'ede650f8', 'src/wepp2012-src'),
             ('dep', '29c9807f', 'src/wepp20230117'),
             ('dep', '5e746b57', 'src/wepp20240930'),
             ('wepp-forest', '48c4be0d5', 'WEPP_Lake_Tahoe_5_15_2020')]
    output = {'scope': 'Pinned source text markers; absence is not proof of absent equivalent algorithms.',
              'snapshots': [dict(repository=repo, **snapshot(root / repo, ref, prefix)) for repo, ref, prefix in specs]}
    upstream = 'd9f50977140e1f66618529a193024da3014ca085'
    forest_pin = '3a0b1752d2a573333e77fb1235633625258124ff'
    wq = root / 'WEPP-WQ-forest'
    output['wq_ancestry'] = {'upstream': upstream, 'forest_build_pin': forest_pin,
        'merge_base': git(wq, 'merge-base', upstream, forest_pin).decode().strip(),
        'source_diff_numstat': git(wq, 'diff', '--numstat', upstream, forest_pin, '--', 'SRC').decode().splitlines()}
    output['dep_local_diff'] = {'baseline': '5e746b578e8999044727fc6a4a50302ccf605bae',
        'head': 'c09a9b01f220e01af18580a3d046b204bbe61c51',
        'numstat': git(root / 'dep', 'diff', '--numstat', '5e746b57', 'c09a9b01', '--', 'src/wepp20240930').decode().splitlines()}
    print(json.dumps(output, indent=2))


if __name__ == '__main__':
    main()
