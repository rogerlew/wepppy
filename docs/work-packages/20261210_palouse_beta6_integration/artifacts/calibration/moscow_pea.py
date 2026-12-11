"""Compare the direction of the Moscow tillage response using unmodified study outputs."""
import csv
import itertools
from pathlib import Path
import re
from statistics import mean
import sys

root=Path(sys.argv[1])
with Path(sys.argv[2]).open('w') as stream:
    write=csv.writer(stream,lineterminator='\n')
    write.writerow(['model','n_program','conventional_dry_lb_per_acre','mulch_dry_lb_per_acre',
                    'no_till_dry_lb_per_acre','no_till_minus_conventional_pct','sites_per_tillage','harvests_per_tillage'])
    for model,(program,keys) in itertools.product(('stock','soiln'), [('Reference',(223,225,227)),('Reduced',(224,226,228))]):
        means=[]
        for key in keys:
            values=[]
            cases=sorted(root.glob(f'106152-*-{key}-{model}'))
            assert len(cases)==4
            for case in cases:
                assert (case/'receipt.json').is_file()
                rows=(case/'wepp/output/yield.txt').read_text()
                grain=[float(x) for x in re.findall(r'yield=\s*([\d.]+)', rows)]
                assert len(grain)==30
                values.extend(grain[2::3])
            means.append(mean(values)*10000/1.120851156)
        write.writerow([model,program,*[round(x,2) for x in means],round(100*(means[-1]/means[0]-1),2),4,len(values)])
