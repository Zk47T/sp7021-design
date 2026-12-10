#!/usr/bin/env python3
raise SystemExit("Historical A0 script disabled for A1. Use compact_place.py in a separate output directory.")
"""Keep readable references near bodies and clear of pad openings; native DRC follows."""
from pathlib import Path
import pcbnew as k,json,math
from shapely.geometry import box
P=Path('/tmp/sp7021-placement');b=k.LoadBoard(str(P/'sp7021.kicad_pcb'));F={f.GetReference():f for f in b.GetFootprints()};plan=json.loads((P/'placement-plan.json').read_text());placed=[];failed=[]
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
  if p.GetNumber():obstacles.append(obs(bbox(p).buffer(.15),None if p.GetAttribute()==k.PAD_ATTRIB_PTH else f.GetLayer()))
 fab=[]
 for g in f.GraphicalItems():
  if isinstance(g,k.PCB_SHAPE) and g.GetLayer()==(k.B_Fab if f.GetLayer()==k.B_Cu else k.F_Fab):fab.append(bbox(g))
  if isinstance(g,k.PCB_SHAPE) and g.GetLayer()==(k.B_SilkS if f.GetLayer()==k.B_Cu else k.F_SilkS):silk.append(obs(bbox(g).buffer(.15),f.GetLayer()))
 if fab:
  body=box(min(g.bounds[0] for g in fab),min(g.bounds[1] for g in fab),max(g.bounds[2] for g in fab),max(g.bounds[3] for g in fab));bodies[ref]=body;obstacles.append(obs(body.buffer(.15),f.GetLayer()))
 else:
  ps=[bbox(p) for p in f.Pads()];bodies[ref]=box(min(p.bounds[0] for p in ps),min(p.bounds[1] for p in ps),max(p.bounds[2] for p in ps),max(p.bounds[3] for p in ps))
# Remove generator's legends; place functional legends after references with the same geometry check.
for t in list(b.GetDrawings()):
 if isinstance(t,k.PCB_TEXT):b.Remove(t)
inside=box(50.3,55.3,149.7,144.7)
def clear(g):return inside.contains(g) and not any(g.intersects(o) for o,side in obstacles+silk+placed if side is None or side==active_side)
def candidates(ref,t):
 f=F[ref];x,y=k.ToMM(f.GetPosition().x),k.ToMM(f.GetPosition().y)
 ps=[bbox(p) for p in f.Pads() if p.GetNumber()];body=bodies[ref];x0=min([body.bounds[0]]+[p.bounds[0] for p in ps]);x1=max([body.bounds[2]]+[p.bounds[2] for p in ps]);y0=min([body.bounds[1]]+[p.bounds[1] for p in ps]);y1=max([body.bounds[3]]+[p.bounds[3] for p in ps]);cx=(x0+x1)/2;cy=(y0+y1)/2
 side='B' if ref=='J3' else plan['decoupling_anchors'].get(ref,{}).get('side','T');side='R' if side=='T' and abs(t.GetTextAngle().AsDegrees())==90 else side;order={'L':['L','R','T','B'],'R':['R','L','T','B'],'T':['T','B','R','L'],'B':['B','T','R','L']}[side]
 # Positions use actual native text extent, not character-count estimates.
 t.SetPosition(V(0,0));g=bbox(t);w=g.bounds[2]-g.bounds[0];h=g.bounds[3]-g.bounds[1]
 arr=[]
 for i,s in enumerate(order):
  for gap in [.18,.35,.55,.8,1.05,1.5,2.0]:
   for shift in [0,-.5,.5,-1,1]:
    xx,yy={'T':(cx+shift,y0-gap-h/2),'B':(cx+shift,y1+gap+h/2),'L':(x0-gap-w/2,cy+shift),'R':(x1+gap+w/2,cy+shift)}[s]
    arr.append((i*.5+gap+abs(shift)*.8,xx,yy))
 return sorted(arr)
refs=sorted(F,key=lambda r:(0 if r in plan['decoupling_anchors'] else 1 if r.startswith(('U','Y','J')) else 2,r))
for ref in refs:
 active_side=F[ref].GetLayer()
 t=F[ref].Reference();t.SetLayer(k.B_SilkS if active_side==k.B_Cu else k.F_SilkS);t.SetMirrored(active_side==k.B_Cu);t.SetTextThickness(k.FromMM(.13));t.SetVisible(True)
 north=plan['decoupling_anchors'].get(ref,{}).get('side')=='T'
 t.SetTextSize(V(.8,.8) if north else V(.85,.85))
 success=False
 for angle in ([90,0] if north else [0,90]):
  t.SetTextAngle(k.EDA_ANGLE(angle,k.DEGREES_T))
  for score,x,y in candidates(ref,t):
   t.SetPosition(V(x,y));g=bbox(t).buffer(.02)
   if clear(g):placed.append(obs(g,active_side));success=True;break
  if success:break
 if not success:failed.append(ref)
active_side=k.F_Cu
# Larger service legends positioned in uncluttered space; connector pin names derived from actual pad nets.
legends=[('SP7021-IF  A0',70,132,1.4),('PLACEMENT - UNROUTED',72,135,1),('5V IN',55,73,1),('+',56.6,78,.85),('-',56.6,80.54,.85),('RESET',142,63.5,1),('USB: FIT J6 ONLY',72,139,1),('NO SHUNTS = SD',72,142,1),('USB HOST',141,68,1)]
for r in []:
 f=F[r]
 for p in f.Pads():
  n=p.GetNetname().split('/')[-1];n={'5V_IN':'+5V','UART_ADAPTER_3V3':'3V3 IN','ADAPTER_RX':'TO RX','ADAPTER_TX':'FROM TX','3V3':'VTREF','RESET_N':'RESET'}.get(n,n)
  x,y=k.ToMM(p.GetPosition().x),k.ToMM(p.GetPosition().y)
  legends.append((n,x+5,y,.85))
# Number + functional label for every test point; abbreviations have an explicit lookup in the report.
ab={'PERIPH_1V25':'PER1V25','DDR_PHY_1V25':'DP1V25','DDR_K_1V5':'DK1V5','DDR_PHY_1V5':'DP1V5','DDR_PLL_3V3':'DP3V3','CORE_0V9':'C0V9','HDMI_1V25':'H1V25','MIPI_1V25':'M1V25','PLL_1V25':'P1V25','PLL_3V3':'P3V3','USB_3V3':'U3V3','AO_3V3':'AO3V3','IO_3V3':'IO3V3','A_1V25':'A1V25','STH_1V25':'S1V25','EST_1V25':'E1V25','PWR_EN':'PWR_EN','RESET_N':'RESET','DDR_VREF':'VREF'}
for ref,f in F.items():
 if ref.startswith('TP'):
  p=next(iter(f.Pads()));name=p.GetNetname().split('/')[-1];legends.append((ab.get(name,name),k.ToMM(p.GetPosition().x),k.ToMM(p.GetPosition().y)+2,.8))
legend_failed=[]
for s,x,y,size in legends:
 t=k.PCB_TEXT(b);t.SetText(s);t.SetLayer(k.F_SilkS);t.SetTextSize(V(size,size));t.SetTextThickness(k.FromMM(.13));ok=False
 for dx,dy in [(0,0),(0,1.5),(0,-1.5),(0,3),(0,-3),(-2,0),(2,0)]:
  t.SetPosition(V(x+dx,y+dy));g=bbox(t).buffer(.02)
  if clear(g):b.Add(t);placed.append(obs(g,active_side));ok=True;break
 if not ok:legend_failed.append({'text':s,'x':x,'y':y})
# Exact-row pin legends: no automatic shift that could associate a label with the wrong pin.
for ref in ['J3','J7']:
 for p in F[ref].Pads():
  net=p.GetNetname().split('/')[-1]
  label={'UART_ADAPTER_3V3':'3V3 IN','ADAPTER_RX':'TO RX','ADAPTER_TX':'FROM TX','3V3':'VTREF','RESET_N':'RESET'}.get(net,net)
  x,y=k.ToMM(p.GetPosition().x),k.ToMM(p.GetPosition().y)
  t=k.PCB_TEXT(b);t.SetText(label);t.SetTextSize(V(.85,.85));t.SetTextThickness(k.FromMM(.13));t.SetLayer(k.F_SilkS)
  t.SetTextAngle(k.EDA_ANGLE(90 if ref=='J3' else 0,k.DEGREES_T));t.SetPosition(V(x,136.3) if ref=='J3' else V(141.5,y));g=bbox(t).buffer(.02)
  if clear(g):b.Add(t);placed.append(obs(g,active_side))
  else:legend_failed.append({'text':ref+' '+label,'x':x,'y':y})
for s,x,y in [('UART 3V3',134,131.5),('SWD',146,100.5)]:
 t=k.PCB_TEXT(b);t.SetText(s);t.SetTextSize(V(1,1));t.SetTextThickness(k.FromMM(.15));t.SetLayer(k.F_SilkS);t.SetPosition(V(x,y));g=bbox(t).buffer(.1)
 if clear(g):b.Add(t);placed.append(obs(g,active_side))
 else:legend_failed.append({'text':s,'x':x,'y':y})
k.SaveBoard(str(P/'sp7021.kicad_pcb'),b)
(P/'label-review.json').write_text(json.dumps({'reference_failures':failed,'legend_failures':legend_failed,'abbreviations':ab},indent=2)+'\n')
print('Unplaced references',failed,'legends',legend_failed)
