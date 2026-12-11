#!/usr/bin/env python3
"""Keep readable references near bodies and clear of pad openings; native DRC follows."""
from pathlib import Path
import pcbnew as k,json,math,argparse
from shapely.geometry import box
ROOT=Path(__file__).resolve().parents[1]
ap=argparse.ArgumentParser();ap.add_argument('--board-dir',type=Path,default=ROOT/'results/compact-placement');args=ap.parse_args();P=args.board_dir.resolve()
b=k.LoadBoard(str(P/'sp7021.kicad_pcb'));F={f.GetReference():f for f in b.GetFootprints()};plan=json.loads((P/'placement-plan.json').read_text());placed=[];failed=[]
def V(x,y):return k.VECTOR2I(k.FromMM(x),k.FromMM(y))
def bbox(obj):

 if isinstance(obj,k.PCB_TEXT):
  poly=k.SHAPE_POLY_SET();obj.TransformTextToPolySet(poly,0,5000,k.ERROR_OUTSIDE);a=poly.BBox()
 else:a=obj.GetBoundingBox()
 return box(k.ToMM(a.GetX()),k.ToMM(a.GetY()),k.ToMM(a.GetRight()),k.ToMM(a.GetBottom()))
# Pad openings and body drawings are obstacles. Exclude user fab text from body geometry.
obstacles=[];silk=[];bodies={}
active_side=k.F_Cu
def obs(g,side):return (g,side)
for ref,f in F.items():
 for p in f.Pads():
  if True:obstacles.append(obs(bbox(p).buffer(.15),None if p.GetAttribute()==k.PAD_ATTRIB_PTH else f.GetLayer()))
 fab=[]
 for g in f.GraphicalItems():
  if isinstance(g,k.PCB_SHAPE) and g.GetLayer()==(k.B_Fab if f.GetLayer()==k.B_Cu else k.F_Fab):fab.append(bbox(g))
  if isinstance(g,k.PCB_SHAPE) and g.GetLayer()==(k.B_SilkS if f.GetLayer()==k.B_Cu else k.F_SilkS):silk.append(obs(bbox(g).buffer(.15),f.GetLayer()))
 if fab:
  body=box(min(g.bounds[0] for g in fab),min(g.bounds[1] for g in fab),max(g.bounds[2] for g in fab),max(g.bounds[3] for g in fab));bodies[ref]=body;obstacles.append(obs(body.buffer(.15),f.GetLayer()))
 else:
  ps=[bbox(p) for p in f.Pads()];bodies[ref]=box(min(p.bounds[0] for p in ps),min(p.bounds[1] for p in ps),max(p.bounds[2] for p in ps),max(p.bounds[3] for p in ps))
# Remove generator's legends; reserve functional legends before references with the same geometry check.
for t in list(b.GetDrawings()):
 if isinstance(t,k.PCB_TEXT):b.Remove(t)
inside=box(.6,.6,89.4,49.4)
def clear(g):return inside.contains(g) and not any(g.intersects(o) for o,side in obstacles+silk+placed if side is None or side==active_side)
def candidates(ref,t):
 f=F[ref];x,y=k.ToMM(f.GetPosition().x),k.ToMM(f.GetPosition().y)
 ps=[bbox(p) for p in f.Pads() if p.GetNumber()];body=bodies[ref];x0=min([body.bounds[0]]+[p.bounds[0] for p in ps]);x1=max([body.bounds[2]]+[p.bounds[2] for p in ps]);y0=min([body.bounds[1]]+[p.bounds[1] for p in ps]);y1=max([body.bounds[3]]+[p.bounds[3] for p in ps]);cx=(x0+x1)/2;cy=(y0+y1)/2
 side='T';order=['T','B','L','R']
 # Positions use actual native text extent, not character-count estimates.
 t.SetPosition(V(0,0));g=bbox(t);w=g.bounds[2]-g.bounds[0];h=g.bounds[3]-g.bounds[1]
 arr=[]
 for i,s in enumerate(order):
  for gap in [.18,.35,.55,.8,1.05,1.5,2.0,2.5,3.0]:
   for shift in [0,-.5,.5,-1,1]:
    xx,yy={'T':(cx+shift,y0-gap-h/2),'B':(cx+shift,y1+gap+h/2),'L':(x0-gap-w/2,cy+shift),'R':(x1+gap+w/2,cy+shift)}[s]
    arr.append((i*.5+gap+abs(shift)*.8,xx,yy))
 return sorted(arr)
active_side=k.F_Cu
legends=[('SP7021-IF A2',12.5,2.2,.8),('UNROUTED',12.5,4.6,.8),('BPI GPIO',76,3,0.8),('POWER 5V',25,48,.8),('DEBUG',34,48,.8),('USB OTG',56.5,48.5,.8),('HDMI',85,17,.9),('SD',3,15,.9),('RESET',74.5,45.6,.8),('BOOT',80.5,45.6,.8),('A7 SWD',75.5,12.5,.8),('CH347F',23,39.8,.8)]
legend_failed=[]
# Rail names replace TP reference designators on silk; the assembly map records both.
rail_names=['5V','3V3','1V25','IO3V3','C0V9','PER1V25','A1V25','S1V25','E1V25','H1V25','M1V25','P1V25','DP1V25','DK1V5','DP1V5','DP3V3','P3V3','U3V3','AO3V3','PWREN','RESET','VREF']
for i,label in enumerate(rail_names):
 x=7.5+(i%11)*5;y=7.4 if i<11 else 13.65
 t=k.PCB_TEXT(b);t.SetText(label);t.SetLayer(k.F_SilkS);t.SetTextSize(V(.8,.8));t.SetTextThickness(k.FromMM(.13));t.SetPosition(V(x,y));g=bbox(t).buffer(.02)
 if clear(g):b.Add(t);placed.append(obs(g,active_side))
 else:legend_failed.append('TP'+str(i+1)+' '+label)
for ref in ['TP23','TP24']:
 x,y=k.ToMM(F[ref].GetPosition().x),k.ToMM(F[ref].GetPosition().y);legends.append(('GND',x,y-1.8,.8))

for label,x,y,size in legends:
 t=k.PCB_TEXT(b);t.SetText(label);t.SetLayer(k.F_SilkS);t.SetTextSize(V(size,size));t.SetTextThickness(k.FromMM(.13));ok=False
 options=sorted([(math.hypot(dx,dy),x+dx,y+dy) for dx in [0,-1,1,-2,2,-3,3] for dy in [0,-1,1,-2,2,-3,3]])
 for _,xx,yy in options:
  t.SetPosition(V(xx,yy));g=bbox(t).buffer(.02)
  if clear(g):b.Add(t);placed.append(obs(g,active_side));ok=True;break
 if not ok:legend_failed.append(label)
# Label the target JTAG pads on their own (bottom) side.
active_side=k.B_Cu
t=k.PCB_TEXT(b);t.SetText('A926 JTAG');t.SetLayer(k.B_SilkS);t.SetMirrored(True);t.SetTextSize(V(.8,.8));t.SetTextThickness(k.FromMM(.13));t.SetPosition(V(23,35.8));g=bbox(t).buffer(.02)
if clear(g):b.Add(t);placed.append(obs(g,active_side))
else:legend_failed.append('A926 JTAG')
refs=sorted(F,key=lambda r:(0 if r in plan['decoupling_anchors'] else 1 if r.startswith(('U','Y','J')) else 2,r))
for ref in refs:
 if ref.startswith('TP'):
  F[ref].Reference().SetVisible(False);continue
 active_side=F[ref].GetLayer()
 t=F[ref].Reference();t.SetLayer(k.B_SilkS if active_side==k.B_Cu else k.F_SilkS);t.SetMirrored(active_side==k.B_Cu);t.SetTextThickness(k.FromMM(.13));t.SetVisible(True)
 north=plan['decoupling_anchors'].get(ref,{}).get('side')=='T'
 t.SetTextSize(V(.8,.8))
 success=False
 for angle in ([90,0] if north else [0,90]):
  t.SetTextAngle(k.EDA_ANGLE(angle,k.DEGREES_T))
  for score,x,y in candidates(ref,t):
   t.SetPosition(V(x,y));g=bbox(t).buffer(.02)
   if clear(g):placed.append(obs(g,active_side));success=True;break
  if success:break
 if not success:failed.append(ref)
# Exact pad positions and comprehensive header pin names are included in the assembly map.
# Do not automatically move a pin label to another pad or print it under a populated header.
k.SaveBoard(str(P/'sp7021.kicad_pcb'),b)
(P/'label-review.json').write_text(json.dumps({'reference_failures':failed,'legend_failures':legend_failed,'text_height_mm':.8,'stroke_mm':.13,'status':'Component references and rail names placed; verify visual ownership and service-pad pin map'},indent=2)+'\n')
print('Unplaced references',failed,'legends',legend_failed)
