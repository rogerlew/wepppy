"""Replay one-factor barley settings on qualified Pullman stock/SoilN transfer decks."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from datetime import date
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys


def document(path, change):
    rows = path.read_text().splitlines()
    if change == 'cnyld_024':
        idx, = [i for i, row in enumerate(rows) if row.startswith('31 BARL ')]
        columns = rows[idx].split()
        assert float(columns[15]) == 0.02
        columns[15] = '0.024'
    else:
        label, = [i for i, row in enumerate(rows) if row.strip().lower().startswith('barley') and i < 65]
        idx = rows.index('WeppWillSet', label) + (2 if change == 'gdd_1450' else 1)
        columns = rows[idx].split()
        col = 5 if change == 'gdd_1450' else 2
        assert float(columns[col]) == (1700 if col == 5 else 35)
        columns[col] = '1450' if col == 5 else '42'
    rows[idx] = ' '.join(columns)
    path.write_text('\n'.join(rows) + '\n')


def summarize(root, key, change, model):
    run = root / 'wepp/runs'
    yields = [float(x) for x in re.findall(r'yield=\s*([\d.]+)', (root / 'wepp/output/yield.txt').read_text())]
    with (run / 'budget.csv').open() as stream:
        gr = {date(*[int(r[k]) for k in ('year', 'month', 'day')]):float(r['harvest'])
              for r in csv.DictReader(stream) if r['species'] == '1' and float(r['harvest'])>0}
    physical = dict(zip(gr, yields, strict=True))  # Native printed dry kg/m²
    barley_phases = {2} if key in (223,224) else {2,4,7,9}
    cycle = 3 if key in (223,224) else 10
    # Identical years for both fertilizer programs. Fallow study excluded first ten years.
    barley = [d for d in gr if ((d.year-1)%cycle+1) in barley_phases and (cycle==3 or d.year>10)]
    assert len(barley) == (10 if cycle==3 else 8)
    required = {(d.year,d.month,d.day) for d in barley}
    nitrate = {}
    with (run / 'p2.wq.dailyChemicals.txt').open() as stream:
        headers=next(stream).split();next(stream)
        line=next(stream)
        ends=dict(zip(headers, [m.end() for m in re.finditer(r'\S+',line)], strict=True))
        for line in stream:
            y,m,d,ofe,layer = map(int,line[:38].split()); k=(y,m,d)
            if k not in required:continue
            if layer==1:
                bottom=0.
                nitrate[k]=0.
            top=bottom;e=ends['BOTTOM-DEPTH'];bottom=float(line[e-8:e])
            e=ends['NITRATE-N'];nitrate[k]+=float(line[e-8:e])*max(0,min(bottom,1500)-top)/(bottom-top)
    plant={}
    for line in (root/'wepp/output/crop.txt').read_text().splitlines():
        fields=line.split()
        if len(fields)<11 or fields[0]!='1' or not fields[1].isdigit():
            continue
        year,jday=int(fields[2]),int(fields[1])
        plant[year,jday]=float(fields[9])*10000
    details=[]
    for d in barley:
        k=(d.year,d.month,d.day)
        kg=physical[d]*10000
        day_in_model=(d-date(d.year,1,1)).days+1
        biomass=plant[d.year,day_in_model-1]
        assert biomass>kg
        details.append(dict(key=key,model=model,change=change,year=d.year,date=d.isoformat(),
             yield_dry_kg_ha=kg, preharvest_biomass_kg_ha=biomass, apparent_hi=kg/biomass,
             grain_n_kg_ha=gr[d],profile_0_1500_nitrate_kg_ha=nitrate[k]))
    return details


def work(args):
    original,stage,binary,checker,key,model,change=args
    label=f'456789-68497-{key}-{model}'
    src=original/label
    root=stage/f'{label}-{change}'
    run=root/'wepp/runs';run.mkdir(parents=True)
    (root/'wepp/output').mkdir()
    inputs=json.loads((src/'receipt.json').read_text())['inputs']
    for name in list(inputs)+['gwcoeff.txt','tc.txt','pmetpara.txt','wepp_ui.txt']:
        source=src/'wepp/runs'/name
        if name in inputs:
            assert hashlib.sha256(source.read_bytes()).hexdigest()==inputs[name]
        shutil.copyfile(source,run/name)
    if change!='catalog':
        document(run/('crop' if change.startswith('cnyld') else 'p2.man'), change)
    deck=(run/'p2.run').read_text().splitlines()
    assert deck[10:13]==['../output/H2.wat.dat','No','Yes']
    deck[11:12]=['Yes','../output/crop.txt']
    (run/'p2.run').write_text('\n'.join(deck)+'\n')
    native=subprocess.run([binary],input=(run/'p2.run').read_bytes(),cwd=run,capture_output=True,
                          env={**os.environ,'WEPP_WQ_CONFIG':'p2.wq','WEPP_WQ_BUDGET_FILE':'budget.csv'},check=True)
    assert b'COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY' in native.stdout
    if change=='catalog':
        assert hashlib.sha256((root/'wepp/output/yield.txt').read_bytes()).digest()==hashlib.sha256((src/'wepp/output/yield.txt').read_bytes()).digest()
    sys.path.insert(0,str(checker.parent))
    from check_wepp_wq_budget import check
    check(root/'wepp/runs/budget.csv',date(1,1,1),date(30,12,31),1,[1,2])
    return summarize(root,key,change,model)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('transfer','stage','binary','budget_checker','output'):p.add_argument('--'+n.replace('_','-'),required=True,type=Path)
    ns=p.parse_args()
    cases=[(ns.transfer.resolve(),ns.stage.resolve(),ns.binary.resolve(),ns.budget_checker.resolve(),k,m,c)
           for k in (223,224,243,244) for m in ('stock','soiln')
           for c in ('catalog','beinp_42','gdd_1450','cnyld_024')]
    with ProcessPoolExecutor(8) as pool:
        with ns.output.open('w') as stream:
            writer=None
            for rows in pool.map(work,cases):
                if writer is None:
                    writer=csv.DictWriter(stream,fieldnames=rows[0],lineterminator='\n');writer.writeheader()
                writer.writerows(rows)
