"""Write vector paths for the landscape and scientific charts using the standard library."""
import csv
from pathlib import Path
from random import Random

def points(rows):
    return ' -- '.join(f'({x:.2f},{y:.2f})' for x,y in rows)

def read(filename):
    with open('data/'+filename+'.csv') as f:
        return list(csv.DictReader(f))

def trace(rows, key, x, y, width, scale, count, style, fill=False):
    xy=[(x+i*width/count, y-float(r[key])*scale) for i,r in enumerate(rows)]
    assert len(xy)==count+1
    line=points(xy)
    if fill:
        print(r'\fill[Ice]',line,f'-- ({x+width},{y}) -- ({x},{y}) -- cycle;',file=out)
    print(r'\draw[line width=3bp,line join=round,line cap=round,'+style+']',line+';',file=out)

with Path('build/charts.tex').open('w') as out:
    print(r'\newcommand{\frostplot}{',file=out)
    trace(read('frost'),'frozen_mm',86,392,439,7.6,30,'Sea',True)
    print(r'}\newcommand{\blackplot}{',file=out)
    for column,style in [('new-ref_q','Clay,dashed'),('new-t15p120_q','Sea'),('q','Ink')]:
        trace(read('blackwood'),column,80,394,453,76,11,style)
    print(r'}\newcommand{\flowplot}{',file=out)
    flow=read('routing')[:49]
    assert all(int(r['end_s'])==600*i for i,r in enumerate(flow))
    for column,style in [('matched','Clay,dashed'),('hourly','Sea')]:
        trace(flow,column,82,390,472,240,48,style)
    print('}',file=out)

# A stylized mountain watershed. Each ridge follows its own elevation profile.
rng=Random(846)
with Path('build/woods.tex').open('w') as out:
    def ridge(coords, color, height, step):
        print(r'\fill['+color+']',points(coords),'-- (980,560) -- (430,560) -- cycle;',file=out)
        for ((x0,y0),(x1,y1)) in zip(coords,coords[1:]):
            for x in range(x0,x1,step):
                y=y0+(x-x0)*(y1-y0)/(x1-x0)+4
                h=height*rng.uniform(.44,1.22)
                w=h*rng.uniform(.12,.22)
                tree=[(x+w*a,y-h*b) for a,b in [(0,1),(-.54,.55),(-.26,.62),(-.84,.28),(-.46,.34),(-1,0),(1,0),(.5,.35),(.8,.30),(.25,.64),(.48,.55)]]
                print(r'\fill['+color+']',points(tree),'-- cycle;',file=out)
    ridge([(430,270),(540,212),(619,246),(676,284),(800,267),(950,196),(980,196)],'Sea!62!Ice',13,3)
    ridge([(430,284),(533,257),(616,280),(720,335),(826,285),(953,253),(980,248)],'Sea',25,5)
    ridge([(430,355),(570,298),(658,322),(722,345),(792,339),(980,278)],'Ink!58!Sea',34,6)
    print(r'''\fill[Mint] (730,337)..controls(860,350)and(652,372)..(739,389)
    ..controls(903,419)and(808,439)..(780,454)..controls(725,473)and(840,501)..(880,568)
    --(628,560)..controls(550,448)and(893,425)..(722,399)
    ..controls(628,374)and(833,350)..(730,337);''',file=out)
    ridge([(430,372),(534,350),(615,380),(681,435),(652,479),(670,675),(980,678)],'Deep',79,10)
    ridge([(430,680),(791,680),(850,440),(909,372),(980,344)],'Deep',86,13)

# Compare the archived stock and coupled equations against the same observations.
with Path('build/comparisons.tex').open('w') as out:
    def put(text):
        print(text, file=out)

    def bar(x, y, width, color, value):
        put(rf'\fill[{color}] ({x},{y-8}) rectangle ({x+width:.3f},{y+8});')
        put(rf'\atxt{{{x+width+9:.3f}}}{{{y}}}{{{color}}}{{\heavy\sz{{17}}{{20}}}}{{{value}}}')

    put(r'\newcommand{\stormbars}{')
    storm = read('mckenzie')
    for i, (row, color) in enumerate(zip(storm, ['Clay','Sea'])):
        y = 245 + i*53
        put(rf'\atxt{{46}}{{{y-8}}}{{{color}}}{{\heavy\sz{{18}}{{21}}}}{{{row["model"]}}}')
        basis = row['peak_basis'].capitalize()
        put(rf'\atxt{{46}}{{{y+11}}}{{Mid}}{{\sz{{14}}{{16}}}}{{{basis}}}')
        for x, key, width in [(233, 'peak_mm_h', 249), (633, 'detachment_kg', 216)]:
            v = float(row[key])
            bar(x, y, width*v/float(storm[0][key]), color, f'{v:.1f}')
    put('}')

    samples = read('fuhrberg')
    series = [('stock', 'Original WEPP-WQ', 'Clay'),
              ('coupled', 'Revised WEPP-WQ', 'Sea'),
              ('measured', 'Measured', 'Ink')]
    put(r'\newcommand{\gasbars}{')
    for i, (key, name, color) in enumerate(series):
        row, = [r for r in samples if r['series'] == key and r['straw_g_kg'] == '5']
        y = 257 + 53*i
        put(rf'\atxt{{46}}{{{y}}}{{{color}}}{{\heavy\sz{{17}}{{21}}}}{{{name}}}')
        for x, field, scale in [(234,'gas_day0_13_kg_N_ha',4.35),(610,'gas_day13_30_kg_N_ha',4.35)]:
            val = float(row[field])
            bar(x,y,val*scale,color,f'{val:.2f}')
    put('}')

    put(r'\newcommand{\nitratelines}{')
    for idx, (key, name, color) in enumerate(series):
        xy = [(89+87*float(row['straw_g_kg']), 385-2.16*float(row['nitrate_day30_mg_N_kg']))
              for row in samples if row['series'] == key]
        # The measured zero and the original model nearly coincide at 5 g/kg.
        # A hollow square keeps both markers visible.
        style = ['Clay,dash pattern=on 6bp off 3bp','Sea','Ink'][idx]
        put(r'\draw[line width=2.8bp,line join=round,'+style+'] '+points(xy)+';')
        for x,y in xy:
            if idx == 0:
                put(rf'\draw[Clay,line width=2bp,fill=Paper] ({x-5.4},{y-5.4}) rectangle ({x+5.4},{y+5.4});')
            elif idx == 1:
                put(rf'\fill[Sea] ({x},{y}) circle[radius=4.75bp];')
            else:
                put(rf'\fill[Ink] ({x},{y-4.7}) -- ({x-4.2},{y+3}) -- ({x+4.2},{y+3}) -- cycle;')
    put('}')
