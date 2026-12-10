#!/usr/bin/env python3
raise SystemExit("Historical A0 script disabled for A1. Use compact_place.py in a separate output directory.")
"""Reproducible two-sided ECO from the committed A0 placement; writes /tmp only."""
from pathlib import Path
import subprocess, shutil, json, hashlib, math
import pcbnew as k
from scipy.optimize import linear_sum_assignment
P=Path(__file__).resolve().parents[1]; root=P.parents[1]; W=Path('/tmp/sp7021-placement');W.mkdir(exist_ok=True)
base='ddba914'; prefix='5.Design/sp7021/'
def old(name):return subprocess.check_output(['git','show',base+':'+prefix+name],cwd=root)
raw=old('sp7021.kicad_pcb');assert hashlib.sha256(raw).hexdigest()=='b3b959016d6334e12ece5aed0757821d9f4bf068640f6e8169bdfae6e8e1a952'
(W/'sp7021.kicad_pcb').write_bytes(raw)
for n in ['sp7021.kicad_pro','sp7021.kicad_dru','fp-lib-table','sym-lib-table']+[f.name for f in P.glob('*.kicad_sch')]:shutil.copy2(P/n,W/n)
for n in ['footprints','3dmodels','SP7021.kicad_sym']:
 if not (W/n).exists():(W/n).symlink_to(P/n)
b=k.LoadBoard(str(W/'sp7021.kicad_pcb'));F={f.GetReference():f for f in b.GetFootprints()};plan=json.loads(old('review/placement-plan.json'));changes=[]
def V(x,y):return k.VECTOR2I(k.FromMM(x),k.FromMM(y))
def xy(p):return k.ToMM(p.x),k.ToMM(p.y)
def pad(r,n):return next(p for p in F[r].Pads() if p.GetNumber()==str(n))
refs=[r for r,a in plan['decoupling_anchors'].items() if a['side']=='T']
# Regular 2.8 mm columns and 4 mm rows leave soldering/label access.
# No bottom body or pad enters the exposed-pad projection.
sites=[(92+i*2.8,y,270 if y<=89 else 90) for y in [85,89,93] for i in range(7)]
assert len(refs)<=len(sites)
for r in refs:F[r].Flip(F[r].GetPosition(),False)
cost=[]; orientations=[]
for r in refs:
 px,py=xy(pad('U1',plan['decoupling_anchors'][r]['soc_pin']).GetPosition());row=[]; angles=[]
 for x,y,a in sites:
  F[r].SetPosition(V(x,y)); choices=[]
  for angle in [90,270]:
   F[r].SetOrientationDegrees(angle);cx,cy=xy(pad(r,1).GetPosition());choices.append((math.hypot(cx-px,cy-py)**2,angle))
  distance,angle=min(choices);row.append(distance);angles.append(angle)
 cost.append(row);orientations.append(angles)
ii,jj=linear_sum_assignment(cost)
for i,j in zip(ii,jj):
 r=refs[i];x,y,_=sites[j];a=orientations[i][j];F[r].SetPosition(V(x,y));F[r].SetOrientationDegrees(a);changes.append(r)
for r,f in F.items():
 x,y=xy(f.GetPosition());plan['positions'][r]=[x,y,f.GetOrientationDegrees()]
plan['assembly_sides']={r:('Bottom' if f.GetLayer()==k.B_Cu else 'Top') for r,f in F.items()}
plan['eco']={'base_commit':base,'changed_references':changes,'reason':'Shorten north supply bypass connections; two-sided hand assembly authorized.'}
# Reserve the reverse-side EP projection for inspection/heating and off-pad routing.
z=k.ZONE(b);z.SetIsRuleArea(True);z.SetZoneName('EP_BACK_ASSEMBLY_CLEAR');z.SetLayer(k.B_Cu)
z.SetDoNotAllowFootprints(True);z.SetDoNotAllowTracks(False);z.SetDoNotAllowVias(False);z.SetDoNotAllowPads(False);z.SetDoNotAllowZoneFills(False)
poly=z.Outline();poly.NewOutline()
for x,y in [(95.15,95.15),(104.85,95.15),(104.85,104.85),(95.15,104.85)]:poly.Append(k.FromMM(x),k.FromMM(y))
b.Add(z)
k.SaveBoard(str(W/'sp7021.kicad_pcb'),b);(W/'placement-plan.json').write_text(json.dumps(plan,indent=2)+'\n');print(plan['eco'])
