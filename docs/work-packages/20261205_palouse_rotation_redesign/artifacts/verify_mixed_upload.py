"""Exercise a freshly classified project and an Omni crop-footprint override in the private study."""

import argparse
import hashlib
import json
import math
import time
from pathlib import Path
from uuid import uuid4

import numpy as np
import pyarrow.parquet as pq
import rasterio
from rq.job import Job

from tools.palouse_tillage_validation import create_study_project, prepare_case_forcing
from wepp_runner.wepp_runner import _resolve_wepp_cmd
from wepppy.nodb.base import clear_nodb_file_cache
from wepppy.nodb.core import Landuse, Wepp
from wepppy.nodb.mods.omni import Omni, OmniScenario
from wepppy.nodb.redis_prep import RedisPrep
from wepppy.rq.landuse_upload_attempt import LanduseUploadAttempt
from wepppy.rq.omni_rq import run_omni_scenarios_rq
from wepppy.rq.project_rq import build_landuse_rq
from wepppy.rq.wepp_rq import run_wepp_rq
from wepppy.wepp.reports.agriculture import build_report
from wepppy.weppcloud.routes.nodb_api.agriculture_report import agriculture_targets


def completed(job):
    deadline = time.monotonic() + 1800
    while time.monotonic() < deadline:
        status = job.get_status(refresh=True)
        if status == 'finished':
            return
        if status in ('failed', 'stopped', 'canceled'):
            raise RuntimeError(f'{job.id} {status}\n{job.exc_info}')
        time.sleep(2)
    raise TimeoutError(f'{job.id} did not finish')


def completed_tree(job, queue):
    completed(job)
    children = {}
    for label, job_id in job.get_meta(refresh=True).items():
        if label.startswith('jobs:'):
            child = Job.fetch(job_id, connection=queue.connection)
            completed(child)
            children[label] = job_id
    return {'parent': job.id, 'children': children}


def upload(wd, queue):
    landuse = Landuse.getInstance(str(wd))
    grid = landuse.watershed_instance.subwta
    mapping = 'palouse-agriculture'
    attempt = LanduseUploadAttempt(wd, wd.name, str(uuid4()), 'mixed.tif')
    attempt.create()
    landuse.user_defined_raster_destination().mkdir(exist_ok=True)
    with rasterio.open(grid) as source:
        cells = source.read(1)
        data = np.select([cells == 21, cells == 22, cells == 23], [82, 221, 81], default=81).astype('int16')
        profile = dict(driver='GTiff', width=source.width, height=source.height,
                       transform=source.transform, crs=source.crs, count=1, dtype='int16', nodata=-1)
    with rasterio.open(attempt.raw, 'w', **profile) as target:
        target.write(data, 1)
    observation, signature = landuse.observe_user_defined_upload(mapping=mapping, dataset=None)
    landuse.align_user_defined_raster(attempt.raw, grid, attempt.aligned)
    codes = landuse.inspect_user_defined_raster(attempt.aligned, mapping=mapping, dataset=None, buffer_code=None)
    observation.check_unchanged()
    receipt = attempt.record(dict(mapping=mapping, dataset=None, buffer=None, codes=codes,
                                  fingerprint=signature, selection=landuse.user_defined_selection_identity(),
                                  burn_shrubs=False, burn_grass=False))
    RedisPrep.getInstance(str(wd)).set_rq_job_id('build_landuse_rq', attempt.job_id)
    job = queue.enqueue(build_landuse_rq, wd.name, uploaded_filename=attempt.filename,
                        upload_receipt_sha256=receipt, job_id=attempt.job_id)
    completed(job)
    clear_nodb_file_cache(wd.name)
    landuse = Landuse.getInstance(str(wd))
    before = dict(landuse.domlc_d)
    vote = landuse.palouse_classification
    assert before == {'21': '222', '22': '221', '23': '81'} and vote['family'] == 'annual'
    assert vote['reason'] == 'plurality' and vote['counts']['annual'] > 0
    assert landuse.agriculture_source_hillslopes() == {'21', '22'}
    landuse.modify(['21'], '81')
    clear_nodb_file_cache(wd.name)
    landuse = Landuse.getInstance(str(wd))
    assert landuse.domlc_d == {'21': '81', '22': '221', '23': '81'}
    assert landuse.agriculture_source_hillslopes() == {'21', '22'} and vote == landuse.palouse_classification
    source = landuse._palouse_source
    assert source['classes'] == {'21': '82', '22': '221', '23': '81'}
    return {'source_classes': source['classes'], 'source_identity': source['identity'], 'classified': before,
            'override': dict(landuse.domlc_d), 'original_cropland': sorted(landuse.agriculture_source_hillslopes()),
            'vote': vote, 'upload_job': job.id, 'upload_receipt': receipt}


def prepared(wd, assignments):
    landuse = Landuse.load_detached(str(wd))
    assert landuse.domlc_d == assignments
    rows = pq.read_table(wd / 'landuse/landuse.parquet', columns=['wepp_id', 'topaz_id', 'key']).to_pylist()
    ids = {int(row['wepp_id']): str(row['topaz_id']) for row in rows}
    assert {str(row['topaz_id']): str(row['key']) for row in rows} == assignments
    runs = wd / 'wepp/runs'
    selected = {int(value) for value in (runs / 'wq-selected-hillslopes.txt').read_text().split()}
    assert {ids[i] for i in selected} == {hill for hill, key in assignments.items() if key != '81'}
    assert 'WEPP COMPLETED WATERSHED SIMULATION SUCCESSFULLY' in (runs / 'pw0.err').read_text()
    record = {}
    for wepp_id, topaz in ids.items():
        deck = runs / f'p{wepp_id}.man'
        schedule = runs / f'p{wepp_id}.chmmgt'
        digest = hashlib.sha256(deck.read_bytes()).hexdigest()
        if wepp_id not in selected:
            assert not schedule.exists()
            record[topaz] = {'wepp_id': wepp_id, 'key': assignments[topaz], 'management_sha256': digest}
            continue
        native_dates = [line for line in schedule.read_text().splitlines()[10:] if line.strip()]
        assert len(native_dates) == 5
        doses = [float(line.split()[7]) for line in native_dates]
        assert len(set(doses)) == 1 and doses[0] > 0
        record[topaz] = {'wepp_id': wepp_id, 'key': assignments[topaz], 'management_sha256': digest,
                         'applications': len(doses), 'product_kg_ha_per_application': doses[0]}
    return record


def native_release(wd):
    """Match each actual native log to the release selected by the project."""
    release = Wepp.load_detached(str(wd)).wepp_bin
    runs = wd / 'wepp/runs'
    hashes = {}
    for role, files in [('hillslope', [f'p{i}.err' for i in (1, 2, 3)]), ('watershed', ['pw0.err'])]:
        command = _resolve_wepp_cmd(release, prefer_hill=role == 'hillslope')
        binary = Path(command[0])
        digest = hashlib.sha256(binary.read_bytes()).hexdigest()
        metadata = binary.with_name(binary.name + '.json').read_bytes()
        release_info = json.loads(metadata)
        assert release_info['sha256'] == digest and release_info['release_revision'] == 3
        for filename in files:
            log = (runs / filename).read_text()
            assert f'binary_sha256={digest}' in log and 'binary_identity_status=ok' in log
        hashes[role] = {'filename': binary.name, 'sha256': digest, 'revision': release_info['release_revision'],
                        'metadata_sha256': hashlib.sha256(metadata).hexdigest(),
                        'source_commit': release_info['source_commit']}
    return {'release': release, **hashes}


def compare(wd, parent):
    """Inspect generated inputs, assigned hillslopes and the project/child report."""
    child = wd / '_pups/omni/scenarios/agriculture_222'
    other = prepared(child, {'21': '222', '22': '222', '23': '81'})
    binary = native_release(wd)
    assert binary == native_release(child)
    assert parent['22']['management_sha256'] == other['22']['management_sha256']
    assert math.isclose(other['22']['product_kg_ha_per_application'], 2 * parent['22']['product_kg_ha_per_application'])
    assert parent['21']['management_sha256'] != other['21']['management_sha256']
    targets = agriculture_targets(wd)
    assert [key for key, _, _ in targets] == ['base', 'agriculture_222']
    report = build_report(targets)
    coverage = report['coverage']['applied_n']
    assert coverage['years'] == list(range(1, 11)) and coverage['hillslopes'] == 1
    assert coverage['excluded_hillslopes'] == 1
    reference, treatment = report['targets']
    assert reference['label'].endswith('Reduced N') and treatment['label'].endswith('Reference N')
    assert all(row['values']['runoff'] is not None and row['values']['applied_n'] > 0 for row in (reference, treatment))
    assert reference['management_id'] and reference['management_id'] == treatment['management_id']
    for row in (reference, treatment):
        assert all(math.isfinite(row['values'][measure]) for measure in ('runoff_n', 'runoff_p'))
    assert math.isclose(2 * reference['values']['applied_n'], treatment['values']['applied_n'], rel_tol=1e-7)
    return dict(base=parent, child=other, native_release=binary, comparison_coverage=coverage,
                comparison=[{k: row[k] for k in ('id', 'label', 'values')} for row in report['targets']])


def run(donor, database, revision):
    runid = 'pa-omni-' + uuid4().hex[:10]
    wd, queue = create_study_project(runid, donor, revision)
    print(wd, flush=True)
    receipt = upload(wd, queue)
    print('Accepted mixed upload and original-footprint override', flush=True)
    prepare_case_forcing(wd, database, '456789', 68563, years=10)
    Wepp.getInstance(str(wd)).delete_after_interchange = False
    receipt['wepp_jobs'] = completed_tree(queue.enqueue(run_wepp_rq, wd.name, job_timeout=3600), queue)
    parent = prepared(wd, receipt['override'])
    print('Parent native files verified', flush=True)
    omni = Omni.getInstance(str(wd))
    omni.parse_scenarios([(OmniScenario.Agriculture, {'type': OmniScenario.Agriculture, 'treatment_key': '222'})])
    receipt['omni_jobs'] = completed_tree(queue.enqueue(run_omni_scenarios_rq, wd.name, job_timeout=3600), queue)
    clear_nodb_file_cache(wd.name)
    receipt.update(compare(wd, parent), runid=wd.name, revision=revision)
    return receipt


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--donor', type=Path, required=True)
    cli.add_argument('--soil-cache', type=Path, required=True)
    cli.add_argument('--revision', required=True)
    cli.add_argument('--output', type=Path, required=True)
    args = cli.parse_args()
    args.output.write_text(json.dumps(run(args.donor, args.soil_cache, args.revision), indent=2) + '\n')
