"""Change only the no-till pea planting day at Moscow and recover native outputs."""
import csv
from concurrent.futures import ProcessPoolExecutor
from datetime import date
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
from statistics import mean
import subprocess
import sys

transfer, stage, binary, checker, out = [Path(s).resolve() for s in sys.argv[1:]]
sys.path.insert(0,str(checker.parent))
from check_wepp_wq_budget import check


def grain(folder):
    values=[float(x) for x in re.findall(r'yield=\s*([\d.]+)',(folder/'yield.txt').read_text())]
    assert len(values)==30
    return mean(values[2::3])*10000/1.120851156


def run(src):
    station,soil,key,model=src.name.split('-')
    root=stage/src.name
    runs=root/'wepp/runs'
    runs.mkdir(parents=True)
    output=root/'wepp/output'
    output.mkdir()
    record=json.loads((src/'receipt.json').read_text())
    for name in list(record['inputs'])+['gwcoeff.txt','tc.txt','pmetpara.txt','wepp_ui.txt']:
        donor=src/'wepp/runs'/name
        if name in record['inputs']:
            assert hashlib.sha256(donor.read_bytes()).hexdigest()==record['inputs'][name]
        shutil.copyfile(donor,runs/name)
    lines=(runs/'p2.man').read_text().splitlines(keepends=True)
    i=lines.index('Year 5\n')
    j=next(j for j in range(i,i+20) if '(jdplt)' in lines[j])
    assert '100' in lines[j] and lines[j-1].strip().startswith('227')
    assert any('(itype)' in s and 'Plant Growth' in s and s.lstrip().startswith('3') for s in lines[i:j])
    lines[j]=lines[j].replace('100','125',1)
    (runs/'p2.man').write_text(''.join(lines))
    proc=subprocess.run([binary],input=(runs/'p2.run').read_bytes(),cwd=runs,capture_output=True,
            env={**os.environ,'WEPP_WQ_CONFIG':'p2.wq','WEPP_WQ_BUDGET_FILE':'budget.csv'},check=True)
    assert b'COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY' in proc.stdout
    check(runs/'budget.csv',date(1,1,1),date(30,12,31),1,[1,2])
    ct='223' if key=='227' else '224'
    control=grain(transfer/f'{station}-{soil}-{ct}-{model}/wepp/output')
    early=grain(src/'wepp/output')
    late=grain(output)
    return [soil,key,model,round(control,3),round(early,3),round(late,3),round(100*(early/control-1),2),round(100*(late/control-1),2)]


if __name__=='__main__':
    cases=sorted(p.parent for p in transfer.glob('106152-*-22[78]-*/receipt.json'))
    assert len(cases)==16
    with ProcessPoolExecutor(8) as pool, out.open('w') as stream:
        w=csv.writer(stream,lineterminator='\n')
        w.writerow(['map_unit','no_till_key','model','conventional_dry_lb_ac','original_no_till_dry_lb_ac','delayed_no_till_dry_lb_ac','original_difference_pct','delayed_difference_pct'])
        w.writerows(pool.map(run,cases))
