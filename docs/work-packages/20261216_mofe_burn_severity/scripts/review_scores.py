"""Independent standard-library check of the source-classified shared-footprint result."""
from collections import Counter,defaultdict
import csv
import gzip
import json
from pathlib import Path
import sys

root=Path(sys.argv[1])
meta=json.loads((root/'reference_metadata.json').read_text())
label_key=['unburned','low','moderate','high']
runs={}
for watershed, pair in meta.items():
    maps=[]
    for rid in (pair['single_id'],pair['mofe_id']):
        with gzip.open(root/'model'/f'{rid}.csv.gz','rt') as f:
            maps.append({(r['topaz_id'],r['ofe']):label_key.index(r['severity']) for r in csv.DictReader(f)})
    runs[watershed]=maps
counts=defaultdict(lambda:[Counter(),Counter()])
with gzip.open(root/'reference_common.csv.gz','rt') as f:
    for r in csv.DictReader(f):
        observed=int(r['source_single'])
        if observed>3 or observed!=int(r['source_mofe']):
            continue
        single,multiple=runs[r['watershed']]
        one=single.get((r['single_topaz'],'1'))
        many=multiple.get((r['mofe_topaz'],r['ofe']))
        if one is None or many is None:
            continue
        for matrix,pred in zip(counts[r['watershed']],(one,many)):
            matrix[observed,pred]+=int(r['pixels'])
names={r['runid']:r['watershed'] for r in csv.DictReader((root/'pairing.csv').open())}
errors={r['watershed']:r for r in csv.DictReader((root/'paired_errors.csv').open()) if r['method']=='source_classified'}
for name,matrices in counts.items():
    pair_name=names[meta[name]['single_id']]
    for layout,matrix in zip(('single','multiple'),matrices):
        n=sum(matrix.values())
        need=sum(max(0,sum(matrix[i,j]-matrix[j,i] for j in range(4))) for i in range(4))
        score=100*need/n
        assert abs(float(errors[pair_name][layout])-score)<1e-7
        print(pair_name,layout,n,round(score,5))

burn_errors={r['watershed']:r for r in csv.DictReader((root/'burned_only_errors.csv').open()) if r['method']=='source_classified'}
for name, matrices in counts.items():
    pair_name=names[meta[name]['single_id']]
    for layout,matrix in zip(('single','multiple'),matrices):
        observed=[sum(matrix[i,j] for j in range(4)) for i in (1,2,3)]
        assigned=[sum(matrix[i,j] for i in range(4)) for j in (1,2,3)]
        error=50*sum(abs(o/sum(observed)-a/sum(assigned)) for o,a in zip(observed,assigned))
        assert abs(float(burn_errors[pair_name][layout])-error)<1e-7
        print("Burned classes",pair_name,layout,round(error,5))
