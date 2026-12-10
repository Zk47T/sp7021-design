#!/usr/bin/env python3
raise SystemExit("Historical A0 script disabled for A1. Use compact_place.py in a separate output directory.")
"""Audit the saved placement against the exported native netlist and declared anchors."""
from pathlib import Path
import pcbnew as k,json,math,hashlib,xml.etree.ElementTree as ET,collections,csv
P=Path(__file__).resolve().parents[1];W=Path('/tmp/sp7021-placement');B=W/'sp7021.kicad_pcb';b=k.LoadBoard(str(B));F={f.GetReference():f for f in b.GetFootprints()};plan=json.loads((W/'placement-plan.json').read_text());D={c['ref']:c for c in json.loads((P/'review/design.json').read_text()) if not c['ref'].startswith('#')};x=ET.parse(P/'review/sp7021.net.xml').getroot();errors=[]
netmap={}
for n in x.findall('./nets/net'):
 for p in n.findall('node'):netmap[p.get('ref'),p.get('pin')]=n.get('name')
for ref,c in D.items():
 if ref not in F:errors.append(f'Missing {ref}');continue
 f=F[ref]
 if str(f.GetFPID().GetLibNickname())+':'+str(f.GetFPID().GetLibItemName())!=c['footprint']:errors.append('Footprint '+ref)
 if f.GetValue()!=c['value']:errors.append('Value '+ref)
 if f.GetFieldText('MPN')!=c['mpn']:errors.append('MPN '+ref)
 if ('Bottom' if f.GetLayer()==k.B_Cu else 'Top')!=plan.get('assembly_sides',{}).get(ref,'Top'):errors.append('Assembly side '+ref)
 if f.Reference().GetLayer()!=(k.B_SilkS if f.GetLayer()==k.B_Cu else k.F_SilkS):errors.append('Reference side '+ref)
 for p in f.Pads():
  n=p.GetNumber()
  if n and p.GetNetname()!=netmap[ref,n]:errors.append(f'Pad net {ref}.{n}')
 if not f.Reference().IsVisible():errors.append('Hidden assembly reference '+ref)
 if '0402' in c['footprint']:errors.append('0402 '+ref)
for ref in set(F)-set(D):
 if not ref.startswith('H') or not (F[ref].GetAttributes()&k.FP_BOARD_ONLY):errors.append('Unexpected extra footprint '+ref)
drc=json.loads((W/'drc.json').read_text());labels=json.loads((W/'label-review.json').read_text())
errors += [v['type'] for v in drc['violations']+drc['schematic_parity']]
errors += labels['reference_failures']+labels['legend_failures']
def pad(ref,n):return next(p for p in F[ref].Pads() if p.GetNumber()==str(n))
def mm(p):return (k.ToMM(p.x),k.ToMM(p.y))
def dist(a,c):return math.hypot(a[0]-c[0],a[1]-c[1])
anchor=[]
for ref,a in plan['decoupling_anchors'].items():
 p1=mm(pad('U1',a['soc_pin']).GetPosition());p2=mm(pad(ref,1).GetPosition())
 anchor.append({'reference':ref,'soc_pin':a['soc_pin'],'net':pad(ref,1).GetNetname(),'soc_edge':a['side'],'assembly_side':plan.get('assembly_sides',{}).get(ref,'Top'),'straight_line_pad_center_distance_mm':round(dist(p1,p2),3),'routed_distance_mm':None})
anchor.sort(key=lambda a:a['straight_line_pad_center_distance_mm'],reverse=True)
# Rank rotations against fixed destination groups; metric is a placement heuristic, not SI.
scores={}
for angle in [0,90,180,270]:
 score=0
 for pin,dref,dpin,weight in [(127,'J4',2,5),(128,'J4',3,5),(81,'J2',8,3),(82,'J2',7,3),(83,'J2',5,3),(84,'J2',3,3),(85,'J2',2,3),(86,'J2',1,3),(98,'U5',3,1),(99,'U6',3,1)]:
  px,py=mm(pad('U1',pin).GetPosition());dx,dy=px-100,py-100;a=math.radians(angle);q=(100+dx*math.cos(a)+dy*math.sin(a),100-dx*math.sin(a)+dy*math.cos(a));score+=weight*dist(q,mm(pad(dref,dpin).GetPosition()))
 scores[str(angle)]=round(score,2)
converter={name:round(dist(mm(pad('U1',n).GetPosition()),mm(pad(l,1).GetPosition())),3) for name,n,l in [('core_switch_to_L5',60,'L5'),('DDR_switch_to_L6',168,'L6')]}
via_count=sum(isinstance(t,k.PCB_VIA) for t in b.GetTracks());track_count=len(list(b.GetTracks()))
if track_count:errors.append('Unexpected routing in placement-only artifact')
report={'status':'PASS' if not errors else 'FAIL','errors':errors,'board_sha256':hashlib.sha256(B.read_bytes()).hexdigest(),'outline_mm':[100,90],'copper_layers':b.GetCopperLayerCount(),'electrical_footprints':len(D),'board_only_mounting_holes':4,'assembly_side':'two-sided','bottom_references':sorted(r for r,f in F.items() if f.GetLayer()==k.B_Cu),'0603_passives':sum('0603' in c['footprint'] for c in D.values()),'0805_passives':sum('0805' in c['footprint'] for c in D.values()),'1206_passives':sum('1206' in c['footprint'] for c in D.values()),'0402_passives':0,'tracks':track_count,'vias':via_count,'drc_placement_violations':len(drc['violations']),'schematic_parity_issues':len(drc['schematic_parity']),'unconnected_items_expected_before_routing':len(drc['unconnected_items']),'rotation_weighted_distance_scores':scores,'converter_straight_line_distances_mm':converter,'decoupling':anchor,'limitations':['Distances are straight-line pad-centre separations, not routed loop lengths.','Bottom bypass parts require dedicated off-pad power/ground vias; XY distance excludes board thickness, vias and routed loop length.','No reference planes have been filled or electrically qualified; 4-layer stackup is provisional.','U1 and inductors have documented envelope-model limitations.','No electrical/thermal/assembly test and no fabrication release.']}
(W/'placement-review.json').write_text(json.dumps(report,indent=2)+'\n')
with (W/'placement.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['Reference','Value','Footprint','X_mm','Y_mm','Rotation_deg','Side'])
 for ref,fp in sorted(F.items()):w.writerow([ref,fp.GetValue(),str(fp.GetFPID().GetLibNickname())+':'+str(fp.GetFPID().GetLibItemName()),*mm(fp.GetPosition()),fp.GetOrientationDegrees(),'Bottom' if fp.GetLayer()==k.B_Cu else 'Top'])
print(json.dumps({key:value for key,value in report.items() if key not in ['decoupling','limitations']},indent=2));print('Longest bypass distances',anchor[:5]);raise SystemExit(bool(errors))
