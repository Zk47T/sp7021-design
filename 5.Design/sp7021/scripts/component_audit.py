#!/usr/bin/env python3
"""Count fitted components separately from copper probe pads and mounting holes."""
from pathlib import Path
import json, collections, csv
P=Path(__file__).resolve().parents[1]
d={c['ref']:c for c in json.loads((P/'review/design.json').read_text()) if not c['ref'].startswith('#')}
ns=lambda prefix,a,b:{prefix+str(i) for i in range(a,b+1)}
groups={
 'SoC, converters, power filtering and decoupling':{'U1','U2','U3','F1'}|ns('C',1,73)|ns('R',1,3)|ns('L',1,22),
 'Clocks, reset, boot and DDR references':{'U4','Y1','Y2','SW1','SW2'}|ns('C',74,81)|(ns('R',4,18)-{'R16'}),
 'microSD boot interface':{'J2','U9','U10','U11','C82','C83'}|ns('R',19,25),
 'HDMI output':{'J8','U14','C93','C94','C95'},
 'BPI GPIO header and I2C pulls':{'J9','R40','R41'},
 'Additional GPIO and rail-sense header':{'J10'},
 'Dedicated power USB-C and CC pulls':{'J1','R38','R39'},
 'USB OTG roles, VBUS switching and protection':{'J4','U7','U8','U12','U13','Q1','Q2','Q3'}|ns('C',88,92)|ns('R',29,37),
 'CH347F SWD/UART, power and isolation':{'J3','U5','U6','U15','U16','U17','Y3','Q4','C84','C86'}|ns('C',96,101)|ns('R',26,28)|ns('R',42,51),
}
flat=[r for refs in groups.values() for r in refs]
fitted=set(d)-ns('TP',1,24)-{'J5','J7'}
assert len(flat)==len(set(flat)), 'Duplicate category assignment'
assert set(flat)==fitted, (set(flat)-fitted,fitted-set(flat))
report={'revision':'A3','soldered_components':len(fitted),'bare_rail_ground_test_pads':2,'bare_service_pad_groups':2,'board_only_holes':4,'schematic_references':len(d),'categories':{name:{'count':len(refs),'references':sorted(refs)} for name,refs in groups.items()},'A1_baseline':{'commit':'595bc12a32a729004721995dafc47bfe706fe931','soldered_components':216,'bare_test_pads':28},'removed_soldered_components':['U18','U19','U20','C85','C87','C102','C103','R16','R52','R53','J5 header (now bare target pads)','J6 header','J7 header (now bare SWD pads)'],'added_soldered_components':['Q4','J10'],'net_reduction':11,'note':'References reused for changed functions are not additions/removals; U5/U6 are new device types. All parts fitted; no DNP population reduction.'}
(P/'review/component-audit.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:report[k] for k in ['soldered_components','bare_rail_ground_test_pads','bare_service_pad_groups','net_reduction']},indent=2))

assert {r for r,c in d.items() if not c.get('bare_pad',False)}==fitted, 'Assembly flags disagree with actual components'
rows=list(csv.DictReader((P/'review/bom.csv').open()))
with (P/'review/fitted-bom.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n");w.writeheader();w.writerows(x for x in rows if x['Population']=='FIT')
assert {x['Reference'] for x in rows if x['Population']=='FIT'}==fitted
