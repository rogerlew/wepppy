"""One-run preset adoption. Run from the released Forest application environment while quiescent."""
import argparse
from contextlib import ExitStack
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re

from wepppy.nodb.base import lock_statuses
from wepppy.nodb.core import Climate, Landuse, Ron, Soils, Watershed, Wepp
from wepppy.nodb.mods.observed import Observed
from wepppy.nodb.mods.omni import Omni
from wepppy.nodb.mods.treatments import Treatments
from wepppy.nodb.mods.weppwq import WeppWq
from wepppy.nodb.mods.palouse_ag import PalouseAg, SOURCE, SOURCE_SHA256
from wepppy.nodb.unitizer import Unitizer
from wepppy.nodb.project_config_snapshot import resolve_preset_snapshot, parse_config_text
from wepppy.nodb import project_config_update as config_ops
from wepppy.nodb.single_input_policy import require_wepp_input_policy
from wepp_runner.wepp_runner import hillslope_supports_wq

ROOT = Path('/wc1/runs/fr/fractious-injustice')
CFG = ROOT / 'palouse-agriculture.cfg'
MANIFEST = ROOT / 'config-manifest.json'
ORIGINAL_CFG = '928640adf73c2c0a75a0cff55dc58459b3fc2759f88b60a6f6e7ebca42cdd604'
ORIGINAL_MANIFEST = '690bde06bad9d6d104a83d13601245b8b7526d1c9a12de37ac2cfd8179617032'
OLD_MODS = ['weppwq', 'omni', 'treatments']
MODS = OLD_MODS + ['palouse_ag']
OLD_BIN = 'wepp_261202_wqbeta4'
BIN = 'wepp_261204_wqbeta5'
CONTROLLERS = (Climate, Landuse, Observed, Omni, Ron, Soils, Treatments, Unitizer, Watershed, Wepp, WeppWq)
FINGERPRINTS = {
    "climate.nodb": "efad8dc494001b1c42281eb9c36cd1e97090ef7c8d29554f5c923d304e09bbd6",
    "landuse.nodb": "b99249610d828f2c0aab3666489a252941b075f92878d992728e0f6805058c5b",
    "observed.nodb": "7ffc4aa0af83f7952d61176b919e2281de02afa48ae00fc0438dbf484de7a050",
    "omni.nodb": "ebf4373424dfd8dcbea4f0ba5765e2cf2f6ce57931fdbc9e52110bd3d20fe574",
    "ron.nodb": "5cf3400a53764721c20288e3c2e734098f5c733112cb57f9191de87e9c7452cb",
    "soils.nodb": "167d67ad80015b3f41686d83fbcff21041a2a3fe578524246b67258582c34f44",
    "treatments.nodb": "effa8a4fdf3e0f815e0183198b562e1cea96a1706f0432c22f9d030caeed1865",
    "unitizer.nodb": "4083750f4adfc06e47844a0c13e9b490f0f7755239439474653f699fc6f43d14",
    "watershed.nodb": "1c3145a81359a268f70321c651c3af0d70a7993581181b29c0966e34aebfea74",
    "wepp.nodb": "a2981de33374d3f33ffd46aa16259130d3ca6393606f74d803ebce4a31eab802",
    "weppwq.nodb": "b1f714e85501605e4a05a23fcc94255a4dac8135876aacd25578b9cd58578c75"
}

def require(ok, message):
    if not ok:
        raise RuntimeError(message)

def digest(data):
    return sha256(data).hexdigest()

def fingerprint(document):
    state = dict(document['py/state'])
    for key in ['_nodb_size', '_nodb_mtime', '_mods']:
        state.pop(key, None)
    if document['py/object'].endswith('.Ron'):
        state.pop('_reference_overlays', None)
    if document['py/object'].endswith('.Wepp'):
        state.pop('_wepp_bin', None)
    return digest(json.dumps([document['py/object'],state], sort_keys=True, separators=(',',':')).encode())

def inspect_state(cls, candidate):
    path = ROOT / cls.filename
    require(path.is_file() and not path.is_symlink(), f'Unexpected controller path: {path}')
    doc = json.loads(path.read_bytes())
    state = doc['py/state']
    require(fingerprint(doc) == FINGERPRINTS[cls.filename], f'{cls.filename}: retained settings differ from backup')
    require(state['_mods'] in (OLD_MODS, MODS), f'{cls.filename}: unexpected modules')
    complete = state['_mods'] == MODS
    if cls is Ron:
        overlays = state.get('_reference_overlays', [])
        require(overlays in ([], candidate.reference_overlays), 'Unexpected saved overlays')
        complete = complete and overlays == candidate.reference_overlays
    if cls is Wepp:
        require(state['_wepp_bin'] in (OLD_BIN, BIN), 'Unexpected saved binary')
        complete = complete and state['_wepp_bin'] == BIN
    return complete

def run(args):
    require(re.fullmatch(r'[0-9a-f]{40}', args.revision), 'Supply resolved deployment revision')
    resolved_at = datetime.fromisoformat(args.at)
    require(resolved_at.utcoffset() is not None, 'Use timestamp with timezone')
    require(ROOT.resolve() == ROOT and ROOT.is_dir(), 'Unexpected run path')
    require(not (ROOT/'READONLY').exists(), 'Project is read-only')
    require(all(not p.is_symlink() for p in (CFG, MANIFEST)), 'Symlinked config')
    require(digest(SOURCE.read_bytes()) == SOURCE_SHA256, 'CAF source digest failed')
    require(hillslope_supports_wq(BIN), 'Invalid WQ binary capabilities')
    candidate = resolve_preset_snapshot('palouse-agriculture', {}, source_revision=args.revision, resolved_at=resolved_at)
    wanted = parse_config_text(candidate.config_bytes.decode())
    require(wanted['nodb']['mods'] == wanted['capabilities']['mods'] == MODS and wanted['wepp']['bin'] == BIN, 'Unexpected preset')
    require(wanted['map']['overlays'] == ['caf-aec-2017'], 'Unexpected overlays')
    fields = set(wanted['map.overlay.caf-aec-2017'])
    require(fields == {'label','type','url','max_zoom','opacity','visible','credit','credit_url','legend_labels','legend_colors'}, 'Unexpected overlay fields')
    require(not any(lock_statuses(ROOT.name).values()), 'Run has active controller locks')
    with config_ops.project_config_lifecycle_guard(ROOT):
        old_cfg, old_manifest = CFG.read_bytes(), MANIFEST.read_bytes()
        installed = old_cfg == candidate.config_bytes and old_manifest == candidate.manifest_bytes
        if not installed:
            require((digest(old_cfg),digest(old_manifest)) == (ORIGINAL_CFG,ORIGINAL_MANIFEST), 'Foreign configuration or timestamp/revision drift')
            before = parse_config_text(old_cfg.decode())
            for group in ['capabilities','nodb']:
                require(before[group]['mods'] == OLD_MODS, 'Unexpected old modules')
                before[group]['mods'] = MODS
            require(before['wepp']['bin'] == OLD_BIN, 'Unexpected old binary')
            before['wepp']['bin'] = BIN
            require('overlays' not in before['map'] and 'map.overlay.caf-aec-2017' not in before,'Existing overlay settings')
            before['map']['overlays'] = ['caf-aec-2017']
            before['map.overlay.caf-aec-2017'] = wanted['map.overlay.caf-aec-2017']
            require(before == wanted, 'Unrelated differences between old and deployed preset')
        paths = {p.name for p in ROOT.glob('*.nodb')}
        require(paths in (set(FINGERPRINTS),set(FINGERPRINTS)|{PalouseAg.filename}), 'Unexpected parent controllers')
        todo = [cls for cls in CONTROLLERS if not inspect_state(cls, candidate)]
        mod_path = ROOT / PalouseAg.filename
        if mod_path.exists():
            require(not mod_path.is_symlink(), 'Symlinked Palouse controller')
            mod = PalouseAg.load_detached(str(ROOT))
            require(mod._source_sha256 == SOURCE_SHA256 and mod.mods == MODS, 'Unexpected Palouse controller state')
        print(json.dumps(dict(mode=args.mode, run=ROOT.name, replaced_config=not installed,
                              config_sha=digest(candidate.config_bytes), prior_manifest=ORIGINAL_MANIFEST,
                              target_manifest=digest(candidate.manifest_bytes),
                              controllers=[cls.filename for cls in todo], create_module=not mod_path.exists())), flush=True)
        if args.mode == 'check':
            return
        # Hold every changing controller's distributed lock across both the pair commit and NoDb dumps.
        with ExitStack() as stack:
            instances = []
            for cls in todo:
                controller = cls.getInstance(str(ROOT))
                controller.lock()
                stack.enter_context(controller.mutation_state(release_lock=True))
                require(not inspect_state(cls,candidate), f'{cls.filename} changed during preflight')
                instances.append(controller)
            if not installed:
                # Same WAL image layout and order as apply_project_config_update, allowing canonical recovery.
                journal = config_ops._journal_bytes(old_cfg,old_manifest,candidate.config_bytes,candidate.manifest_bytes)
                config_ops._decode_journal(journal)
                config_ops._replace_bytes(ROOT, ROOT/config_ops.JOURNAL_NAME, journal)
                config_ops._fsync_directory(ROOT)
                config_ops._replace_bytes(ROOT, CFG, candidate.config_bytes)
                config_ops._replace_bytes(ROOT, MANIFEST, candidate.manifest_bytes)
                config_ops._fsync_directory(ROOT)
                (ROOT/config_ops.JOURNAL_NAME).unlink()
                config_ops._fsync_directory(ROOT)
            for obj in instances:
                obj._load_mods()
                require(obj.mods == MODS, f'{obj.filename}: adopted config failed to load')
                if isinstance(obj, Ron):
                    obj._reference_overlays = candidate.reference_overlays
                if isinstance(obj, Wepp):
                    require_wepp_input_policy(obj, binary=BIN)
                    obj._wepp_bin = BIN
                obj.dump()
                require(inspect_state(type(obj),candidate), f'{obj.filename}: saved settings drift')
            if not mod_path.exists():
                PalouseAg(str(ROOT), CFG.name)
            mod = PalouseAg.load_detached(str(ROOT))
            require(mod._source_sha256 == SOURCE_SHA256 and mod.mods == MODS, 'Invalid persisted Palouse controller')
            require(all(inspect_state(cls,candidate) for cls in CONTROLLERS),'State verification failed')
    print('Qualified parent configuration and all controller states. Existing products and scenarios require regeneration.', flush=True)

if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=['check','apply'])
    p.add_argument('--revision',required=True)
    p.add_argument('--at',required=True)
    run(p.parse_args())
