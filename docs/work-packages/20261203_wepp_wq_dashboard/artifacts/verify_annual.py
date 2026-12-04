"""Replay the dashboard payload through the QE planner/executor from the repository root."""
import datetime
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

import pyarrow as pa
import pyarrow.parquet as pq

from wepppy.query_engine.catalog import CatalogEntry, DatasetCatalog
from wepppy.query_engine.core import build_query_plan
from wepppy.query_engine.executor import DuckDBExecutor
from wepppy.query_engine.payload import QueryRequest

DATA = "wepp/output/interchange/H.wq.daily.parquet"
EVIDENCE = Path("/home/workdir/wq-output-evidence")
JS = """
import {annualPayload, measures} from './wepppy/weppcloud/static/js/gl-dashboard/data/water-quality.js';
const [shape, year] = JSON.parse(process.argv[1]);
console.log(JSON.stringify(measures.map(m => annualPayload(new Map(shape), year, m))));
"""


def results(root, shape, year):
    source = root / DATA
    catalog = DatasetCatalog(root, [CatalogEntry(DATA, ".parquet", source.stat().st_size, "")])
    raw = subprocess.check_output(
        ["node", "--input-type=module", "-e", JS, json.dumps([shape, year])], text=True
    )
    result = {}
    executor = DuckDBExecutor(root)
    for payload in json.loads(raw):
        plan = build_query_plan(QueryRequest(**payload), catalog)
        table = executor.execute(plan.sql, plan.params, use_spatial=False, sources=plan.sources)
        for row in table.to_pylist():
            result.setdefault(row["wepp_id"], []).append(row["flux"])
    return result


def assert_values(actual, expected):
    assert len(actual) == len(expected)
    for value, reference in zip(actual, expected):
        if reference is None:
            assert value is None, value
        else:
            assert abs(value - reference) < 1e-9, (value, reference)


def qualified_sources():
    for child, expected in [
        (221, [.029, .294, .028, .044, .183, 0]),
        (222, [.031, .298, .011, .044, .184, 0]),
    ]:
        root = EVIDENCE / f"project/_pups/omni/scenarios/agriculture_{child}"
        actual = results(root, [[1, [10]], [2, [10]]], 2009)[1]
        assert_values(actual, expected)
        print(child, actual)
    with tempfile.TemporaryDirectory() as dest:
        root = Path(dest)
        file = root / DATA
        file.parent.mkdir(parents=True)
        shutil.copyfile(EVIDENCE / "layouts-final/multi/wepp/output/H.wq.daily.parquet", file)
        actual = results(root, [[11, [3, 3, 3]]], 2000)[11]
        assert_values([actual[2], actual[5]], [.06766666666666667, 0])
        print("three equal-area OFEs", actual)


def unequal_areas():
    rows = []
    for offset in range(366):
        date = datetime.date(2000, 1, 1) + datetime.timedelta(days=offset)
        for ofe, depth, area in [(1, 2, 10.), (2, 3, 30.)]:
            for layer in range(1, depth + 1):
                rows.append(dict(wepp_id=1, date=date, ofe_id=ofe, soil_layer=layer, ofe_length=area,
                                 ofe_width=1., runoff_n=float(ofe), sediment_n=0., runoff_p=0.,
                                 sediment_mineral_p=0., sediment_organic_p=0., vertical_p=0.,
                                 vertical_n=float(ofe) if layer == depth else 1000.))
    with tempfile.TemporaryDirectory() as dest:
        root = Path(dest)
        file = root / DATA
        file.parent.mkdir(parents=True)

        def check(expected):
            pq.write_table(pa.Table.from_pylist(rows), file)
            assert_values(results(root, [[1, [2, 3]]], 2000)[1], expected)

        check([640.5, 0, 640.5, 0, 0, 0])
        rows[0]["sediment_organic_p"] = None
        rows.pop()  # Missing deepest row cannot promote the previous layer.
        check([640.5, 0, None, 0, None, None])
        rows[0]["ofe_length"] = 0.
        check([None, None, None, None, None, None])
        print("unequal areas, mixed depth, missing layer/component and invalid area passed")


if __name__ == "__main__":
    qualified_sources()
    unequal_areas()
