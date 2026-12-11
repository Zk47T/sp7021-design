#!/usr/bin/env python3
"""Native A4 connector/legend review against the committed A3 milestone."""
from pathlib import Path
import argparse, csv, hashlib, json, subprocess, xml.etree.ElementTree as ET
import pcbnew as k
from shapely.geometry import box
P=Path(__file__).resolve().parents[1]
ap=argparse.ArgumentParser();ap.add_argument('--board-dir',type=Path,default=P);args=ap.parse_args();B=args.board_dir
R=P/'review' if B==P else B
BASE='dc24e567171e6c16bdcefde4f223b1e00cfce672'
def historical(name):
 return subprocess.check_output(['git','show',BASE+':5.Design/sp7021/'+name],cwd=P)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def nets(root):
 return {(n.get('ref'),n.get('pin')):('NC' if net.get('name').split('/')[-1].startswith('unconnected-') else net.get('name')) for net in root.findall('./nets/net') for n in net.findall('node')}
a=ET.fromstring(historical('review/sp7021.net.xml'));z=ET.parse(P/'review/sp7021.net.xml').getroot();old=nets(a);new=nets(z)
changed=[{'ref':r,'pin':n,'before':old.get((r,n)),'after':new.get((r,n))} for r,n in sorted(old.keys()|new.keys()) if old.get((r,n))!=new.get((r,n))]
assert not changed,changed
old_design={v['ref']:v for v in json.loads(historical('review/design.json')) if not v['ref'].startswith('#')}
new_design={v['ref']:v for v in json.loads((P/'review/design.json').read_text()) if not v['ref'].startswith('#')}
field_changes=[]
for r in old_design:
 for field in ['value','footprint','mpn','bare_pad']:
  before=old_design[r].get(field);after=new_design[r].get(field)
  if before!=after:field_changes.append({'ref':r,'field':field,'before':before,'after':after})
assert {(x['ref'],x['field']) for x in field_changes}=={('J7','value'),('J7','footprint'),('J7','bare_pad')},field_changes
b=k.LoadBoard(str(B/'sp7021.kicad_pcb'));F={f.GetReference():f for f in b.GetFootprints()}
plan=json.loads((R/'placement-plan.json').read_text());before=json.loads(historical('review/placement-plan.json'))['positions'];after=plan['positions']
labels=json.loads((R/'label-review.json').read_text())
assert not any(labels.get(key) for key in ['reference_failures','legend_failures','pin_label_failures']),labels
expected={(r,n) for r,amount in [('J9',40),('J10',40),('J7',6)] for n in range(1,amount+1)}
assert {(v['ref'],v['pin']) for v in labels['pin_labels']}==expected
for v in labels['pin_labels']:
 p=next(p for p in F[v['ref']].Pads() if p.GetNumber()==str(v['pin']))
 assert p.GetNetname().split('/')[-1]==v['native_net']
def rect(o):
 bb=o.GetBoundingBox();return box(k.ToMM(bb.GetLeft()),k.ToMM(bb.GetTop()),k.ToMM(bb.GetRight()),k.ToMM(bb.GetBottom()))
def bounds(f,layer):
 shapes=[rect(g) for g in f.GraphicalItems() if isinstance(g,k.PCB_SHAPE) and g.GetLayer()==layer]
 return box(min(g.bounds[0] for g in shapes),min(g.bounds[1] for g in shapes),max(g.bounds[2] for g in shapes),max(g.bounds[3] for g in shapes))
tht=[rect(q).buffer(.45) for r in ['J9','J10','J7'] for q in F[r].Pads()]
conflicts=[r for r,f in F.items() if f.GetLayer()==k.B_Cu and any(bounds(f,k.B_CrtYd).intersects(t) for t in tht)]
assert not conflicts,conflicts
rows=[]
for pad in sorted(F['J10'].Pads(),key=lambda z:int(z.GetNumber())):
 n=pad.GetNetname().split('/')[-1];gp=n.startswith(('P5_','P6_'));idx=int(n[1])*8+int(n[-1]) if gp else None
 target=[q.GetNumber() for q in F['U1'].Pads() if q.GetNetname()==pad.GetNetname()] if gp else []
 rows.append(dict(pin=int(pad.GetNumber()),net=n,role='GPIO / peripheral mux' if gp else 'ground' if n=='GND' else 'rail / control measurement',soc_pin=target[0] if target else '',gpio_index=idx if gp else '',mux_register_selection=idx-7 if gp else '',x_mm=k.ToMM(pad.GetPosition().x),y_mm=k.ToMM(pad.GetPosition().y)))
with (R/'supplemental-header.csv').open('w') as h:
 w=csv.DictWriter(h,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
# A cable housing is not standardized to this width. Explicit review envelope only.
# 12.4 mm USB cable housings and an 11 mm microSD card, sharing the left edge.
y1=after['J1'][1];y3=after['J3'][1];sd=after['J2'][1]
plug_gaps={'power_housing_to_card_mm':round(sd-5.5-(y1+6.2),3),'card_to_debug_housing_mm':round(y3-6.2-(sd+5.5),3)}
assert min(plug_gaps.values())>=1
report={'revision':'A4','baseline_commit':BASE,'result':'PASS_ENUMERATED_STATIC_CHECKS',
 'header_centres_mm':{r:after[r] for r in ['J9','J10','J7']},
 'body_gap_nominal_mm':round(after['J10'][1]-after['J9'][1]-5.08,3),
 'header_to_soc_top_lead_gap_nominal_mm':round(after['U1'][1]-11.2-(after['J10'][1]+1.27),3),
 'J9_minimum_copper_to_top_edge_mm':round(min(rect(q).bounds[1] for q in F['J9'].Pads()),3),
 'bottom_courtyards_within_0p45mm_of_header_pad_edges':conflicts,
 'native_pin_net_changes':changed,'component_field_changes':field_changes,
 'moved_components':[{'ref':r,'before':before[r],'after':after[r]} for r in sorted(after) if before.get(r)!=after[r]],
 'pins':rows,'signal_counts':{'GPIO':14,'former_measurements':22,'GND':4},
 'native_pin_labels':len(labels['pin_labels']),'label_convention':labels['header_map_convention'],
 'left_edge_envelope_assumption':{'USB_housing_width_mm':12.4,'microSD_card_width_mm':11,**plug_gaps},
 'board_sha256':digest(B/'sp7021.kicad_pcb'),'netlist_sha256':digest(P/'review/sp7021.net.xml'),
 'notes':['Both large headers preserve all A3 pin assignments, including BPI J9.',
 'J7 is now a fitted 1x6 2.54 mm header; remove R44/R45 before external SWD attachment. VTREF is sensing only.',
 'Header map is 0.8 mm text / 0.15 mm strokes; component references remain 0.8 / 0.13 mm. Board-specific print-density exception requires fab silk capability confirmation.',
 'J10 internal rails and DDR_VREF are high-impedance measurements only; no loads or external supplies.',
 'USB housing envelope is an assumption, not proof of compatibility with every cable. Confirm actual plugs, card extraction and mounting hardware on first article.',
 'No routed, signal-integrity, thermal, boot or physical-fit acceptance is established.']}
(R/'header-placement-review.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({key:report[key] for key in ['result','native_pin_net_changes','native_pin_labels','header_to_soc_top_lead_gap_nominal_mm','bottom_courtyards_within_0p45mm_of_header_pad_edges','left_edge_envelope_assumption']},indent=2))
