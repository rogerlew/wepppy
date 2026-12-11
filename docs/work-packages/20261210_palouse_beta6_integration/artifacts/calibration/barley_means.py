"""Summarize the individual barley harvest and next-season nitrogen diagnostics."""
import csv
from collections import defaultdict
from pathlib import Path
from statistics import mean
import sys

groups=defaultdict(list)
with Path(sys.argv[1]).open() as stream:
    for row in csv.DictReader(stream):
        groups[row['key'],row['model'],row['change']].append(row)

with Path(sys.argv[2]).open('w') as stream:
    writer=csv.writer(stream,lineterminator='\n')
    writer.writerow(('key','model','setting','harvests','dry_grain_lb_ac','grain_bu_ac_48lb_14.5pct',
                     'preharvest_dry_biomass_short_ton_ac','apparent_harvest_index','harvest_N_lb_ac','harvest_nitrate_N_0_1.5m_lb_ac'))
    for treatment, rows in groups.items():
        y,b,hi,n,no3=[mean(float(r[k]) for r in rows) for k in
            ('yield_dry_kg_ha','preharvest_biomass_kg_ha','apparent_hi','grain_n_kg_ha','profile_0_1500_nitrate_kg_ha')]
        lb_ac_per_kg_ha=1/1.120851156
        writer.writerow([*treatment,len(rows),round(y*lb_ac_per_kg_ha,2),round(y*lb_ac_per_kg_ha/(48*.855),2),
                         round(b*lb_ac_per_kg_ha/2000,3),round(hi,4),round(n*lb_ac_per_kg_ha,2),round(no3*lb_ac_per_kg_ha,2)])
