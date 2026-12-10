#!/usr/bin/env python3
raise SystemExit("Historical A0 script disabled for A1. Use compact_place.py in a separate output directory.")
"""Compare ECO placement to the exact previous commit and check assembly geometry."""
from pathlib import Path
import pcbnew as k,json,hashlib,subprocess,math
from shapely.geometry import box
P=Path(__file__).resolve().parents[1];W=Path('/tmp/sp7021-placement');raw=subprocess.check_output(['git','show','ddba914:5.Design/sp7021/sp7021.kicad_pcb'],cwd=P.parents[1]);(W/'baseline.kicad_pcb').write_bytes(raw)
a=k.LoadBoard(str(W/'baseline.kicad_pcb'));b=k.LoadBoard(str(W/'sp7021.kicad_pcb'))
A={f.GetReference():f for f in a.GetFootprints()};B={f.GetReference():f for f in b.GetFootprints()};plan=json.loads((W/'placement-plan.json').read_text());allowed=set(plan['eco']['changed_references']);errors=[]
def padinfo(f):return sorted((p.GetNumber(),p.GetNetname()) for p in f.Pads())
def xy(v):return k.ToMM(v.x),k.ToMM(v.y)
def region(f):
 shapes=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==k.B_CrtYd]
 return box(min(k.ToMM(s.GetX()) for s in shapes),min(k.ToMM(s.GetY()) for s in shapes),max(k.ToMM(s.GetRight()) for s in shapes),max(k.ToMM(s.GetBottom()) for s in shapes))
assert set(A)==set(B)
for r,f in B.items():
 old=A[r]
 if padinfo(f)!=padinfo(old) or f.m_Uuid.AsString()!=old.m_Uuid.AsString() or f.GetPath().AsString()!=old.GetPath().AsString():errors.append('Identity/connectivity '+r)
 if r not in allowed and (xy(f.GetPosition()),f.GetOrientationDegrees(),f.GetLayer())!=(xy(old.GetPosition()),old.GetOrientationDegrees(),old.GetLayer()):errors.append('Unexpected movement '+r)
 if r in allowed and (f.GetLayer()!=k.B_Cu or '0603' not in str(f.GetFPID().GetLibItemName())):errors.append('Bottom package '+r)
bottom={r:region(B[r]) for r in allowed};ep=box(95.15,95.15,104.85,104.85)
for r,g in bottom.items():
 if g.intersects(ep):errors.append('EP projection intrusion '+r)
 if not B[r].Reference().IsMirrored():errors.append('Bottom text not mirrored '+r)
gap=min((g.distance(h),r,s) for r,g in bottom.items() for s,h in bottom.items() if r<s)
oldreview=json.loads(subprocess.check_output(['git','show','ddba914:5.Design/sp7021/review/placement-review.json'],cwd=P.parents[1]));old={x['reference']:x['straight_line_pad_center_distance_mm'] for x in oldreview['decoupling']};new=json.loads((W/'placement-review.json').read_text());distances=[]
for d in new['decoupling']:
 r=d['reference']
 if r in allowed:
  after=d['straight_line_pad_center_distance_mm'];distances.append({'reference':r,'soc_pin':d['soc_pin'],'before_xy_mm':old[r],'after_xy_mm':after})
  if after>=old[r]:errors.append('Bypass distance regression '+r)
report={'status':'FAIL' if errors else 'PASS','errors':errors,'base_commit':'ddba914','board_sha256':hashlib.sha256((W/'sp7021.kicad_pcb').read_bytes()).hexdigest(),'moved_parts':sorted(allowed),'unchanged_other_footprints':len(B)-len(allowed),'bottom_courtyard_minimum_gap_mm':round(gap[0],3),'bottom_closest_pair':gap[1:],'ep_projection_clear':True,'decoupling_comparison':distances,'note':'XY distances only; bottom routing adds vertical transitions. This does not qualify loop inductance or assembly process.'}
(W/'two-sided-review.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));assert not errors
