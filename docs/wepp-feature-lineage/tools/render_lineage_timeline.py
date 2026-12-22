"""Render the evidence-backed lineage dataset using fixed-position Graphviz."""
import json
from pathlib import Path
import subprocess

BASE = Path(__file__).resolve().parents[1]
FIG = BASE / 'figures'
data = json.loads((FIG / 'lineage-timeline.json').read_text())
H = data['height']
FONT_SCALE = 1.75
lanes = {x['id']: x for x in data['lanes']}
nodes = {x['id']: x for x in data['nodes'] + data.get('junctions', [])}
def q(value):
    return json.dumps(value, ensure_ascii=False)
lines = ['digraph lineage {', 'graph [layout=neato, overlap=true, splines=true, outputorder=edgesfirst, bgcolor="white", pad="0.25", dpi=72];', 'node [fontname="Helvetica", fontsize=16, pin=true];', 'edge [arrowsize=0.6];']


def node(id, x, y, **attrs):
    attrs['pos'] = f'{x},{H-y}!'
    lines.append(f'{id} [' + ','.join(f'{k}={q(str(v))}' for k,v in attrs.items()) + '];')


def text(id, x, y, label, size=16, color='#243448', background=False):
    attrs = dict(shape='box', style='filled', fillcolor='white', color='white', margin='0.03', width=0, height=0) if background else dict(shape='plaintext')
    node(id,x,y,label=label,fontsize=round(size * FONT_SCALE, 1),fontcolor=color,**attrs)

# Invisible corner nodes retain a stable canvas across revisions.
node('corner_a',0,0,shape='point',width=0,label='',style='invis')
node('corner_b',data['width'],H,shape='point',width=0,label='',style='invis')
text('title',data['width']/2,32,data['title'],30)
text('subtitle',data['width']/2,82,'NSERL contributions and research derivatives • Forest lineage emphasized • Evidence through December 22, 2026',17,'#526174')
for i,(x,year) in enumerate(data['ticks']):
    text('year'+str(i),x,130,year,16,'#58677b')
    node('gridtop'+str(i),x,150,shape='point',width=0,label='',style='invis')
    node('gridbot'+str(i),x,H-120,shape='point',width=0,label='',style='invis')
    lines.append(f'gridtop{i} -> gridbot{i} [pos="{x},{H-150} {x},{H-500} {x},{H-1100} {x},{120}", color="#edf0f4", penwidth=0.7, arrowhead=none];')
for lane in data['lanes']:
    text('lane_'+lane['id'],data.get('label_x',125),lane['y'],lane['label'],19,lane['color'])
    if lane.get('contributors'):
        names=lane['contributors']
        text('contributors_'+lane['id'],data.get('label_x',125),lane['y']+FONT_SCALE*(23+7*(len(names.splitlines())-1)),names,13,'#526174')
# Lab grouping is an annotation, never a source-ancestry edge.
for group in data.get('groups', []):
    x=group['x']; top=H-group['top']; bottom=H-group['bottom']
    node(group['id']+'_top',x,group['top'],shape='point',width=0,label='',style='invis')
    node(group['id']+'_bottom',x,group['bottom'],shape='point',width=0,label='',style='invis')
    lines.append(f'{group["id"]}_top -> {group["id"]}_bottom [pos="{x},{top} {x},{top-100} {x},{bottom+100} {x},{bottom}", color="#aab2bc", penwidth=2, arrowhead=none];')
for annotation in data.get('annotations', []):
    text(annotation['id'],annotation['x'],annotation['y'],annotation['label'],annotation.get('size',16),background=True)
for item in data['nodes']:
    lane=lanes[item['lane']];x=item['x'];y=item.get('y',lane['y']);color=lane['color']
    ref=' / '.join(item['refs'])
    label=item['label']+'\n'+ref
    node(item['id'],x,y,shape='diamond' if item['kind']=='external' else 'circle',width=item.get('size',0.17),height=item.get('size',0.17),fixedsize='true',label='',color=color,penwidth=2.2,style='filled',fillcolor='white' if item['kind']=='publication' else color,tooltip=str(item['year'])+': '+item['label'].replace('\n',' ')+'; '+ref,URL='../evidence-ledger.md',target='_top')
    text('label_'+item['id'],x+item.get('label_dx',0),y+FONT_SCALE*item.get('label_dy',53 if item['below'] else -53),label,item.get('font_size',15),background=True)
# Invisible junctions let contributions enter a release line without extra milestones.
for item in data.get('junctions', []):
    node(item['id'],item['x'],lanes[item['lane']]['y'],shape='point',width=0,height=0,label='',style='invis')
for i,edge in enumerate(data['edges']):
    a=nodes[edge['source']];b=nodes[edge['target']]
    x1=a['x'];y1=H-a.get('y',lanes[a['lane']]['y']);x2=b['x'];y2=H-b.get('y',lanes[b['lane']]['y'])
    kind=edge['kind'];color=lanes[b['lane']]['color']
    style='dotted' if kind=='source_access' else ('dashed' if kind in {'uncertain', 'specification'} else 'solid')
    width=1.5 if kind=='uncertain' else (3.6 if b['lane'] in {'nserl','forest'} else 2.4)
    width=edge.get('penwidth',width)
    if edge.get('label'):
        text('edge_label_'+str(i),edge['label_x'],edge['label_y'],edge['label'],16,color,background=True)
    arrow='open' if kind in {'source_access', 'specification'} else ('vee' if kind=='transfer' else 'none')
    # Explicit Bezier controls retain horizontal branch-lane entry/exit.
    if edge.get('via') is not None:
        via=edge['via'];points=[(x1,y1),(via,y1),(via,y2),(x2,y2)]
    elif x1==x2:
        points=[(x1,y1),(x1,y1+(y2-y1)/3),(x2,y1+2*(y2-y1)/3),(x2,y2)]
    else:
        d=(x2-x1)*0.48;points=[(x1,y1),(x1+d,y1),(x2-d,y2),(x2,y2)]
    tip = ''
    if kind in {'transfer', 'source_access', 'specification'}:
        dx=x2-points[-2][0];dy=y2-points[-2][1];length=(dx*dx+dy*dy)**0.5
        ux=dx/length;uy=dy/length
        points[-1]=(x2-14*ux,y2-14*uy)
        tip=f'e,{x2-6*ux},{y2-6*uy} '
    pos=tip+' '.join(f'{x:.2f},{y:.2f}' for x,y in points)
    refs=' / '.join(edge['refs'])
    lines.append(f'{a["id"]} -> {b["id"]} [pos={q(pos)},color={q(color)},style={q(style)},penwidth={width},arrowhead={q(arrow)},tooltip={q(kind+": "+refs)},URL="../evidence-ledger.md"];')
text('legend',data['width']/2,H-140,'●  Source milestone     ○  Publication / reported model     ━  Documented lineage     →  Feature or component incorporation     ┄  Research link / uncertain ancestry     ⋯▷  Source-code access / adaptation     ┄▷  Specification utilized     ◆  External donor',16)
text('footer',data['width']/2,H-85,data['note'],15,'#526174')
text('footer2',data['width']/2,H-35,'Year labels identify evidence milestones, not necessarily the first implementation. Baseflow is not in NSERL. E-numbers refer to the evidence ledger.',15,'#526174')
lines.append('}')
(FIG/'lineage-timeline.dot').write_text('\n'.join(lines)+'\n')
for fmt in ['svg','png']:
    subprocess.run(['neato','-n2','-T'+fmt,str(FIG/'lineage-timeline.dot'),'-o',str(FIG/('lineage-timeline.'+fmt))],check=True)
print(subprocess.check_output(['neato','-V'],stderr=subprocess.STDOUT,text=True).strip())
print('Rendered',FIG/'lineage-timeline.svg')
