#!/usr/bin/env python3
"""Create compact placement candidate in a separate directory; no routing or promotion."""
from pathlib import Path
import pcbnew as k, json, math, shutil, argparse, xml.etree.ElementTree as ET
from shapely.geometry import box, Point
from scipy.optimize import linear_sum_assignment
P=Path(__file__).resolve().parents[1]
ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,default=P/'results/compact-placement');args=ap.parse_args();OUT=args.output.resolve()
if OUT==P:raise SystemExit('Refusing to overwrite the active project board; generate into a review directory.')
OUT.mkdir(parents=True,exist_ok=True)
D={c['ref']:c for c in json.loads((P/'review/design.json').read_text()) if not c['ref'].startswith('#')}
xml=ET.parse(P/'review/sp7021.net.xml').getroot();b=k.BOARD();b.SetCopperLayerCount(4)
def V(x,y):return k.VECTOR2I(k.FromMM(x),k.FromMM(y))
def xy(p):return k.ToMM(p.x),k.ToMM(p.y)
ns={};pn={}
for n in xml.findall('./nets/net'):
 net=k.NETINFO_ITEM(b,n.get('name'),len(ns)+1);b.Add(net);ns[n.get('name')]=net
 for nd in n.findall('node'):pn[nd.get('ref'),nd.get('pin')]=net
F={};placed={};regions={};sides={};through={};issues=[]
for c in xml.findall('./components/comp'):
 ref=c.get('ref');lib,name=c.findtext('footprint').split(':');f=k.FootprintLoad(str(P/'footprints'/(lib+'.pretty')),name);assert f,ref
 f.SetExcludedFromBOM(D[ref].get('bare_pad',False));f.SetExcludedFromPosFiles(D[ref].get('bare_pad',False));f.SetReference(ref);f.SetValue(c.findtext('value'));f.SetFPID(k.LIB_ID(lib,name));f.SetPath(k.KIID_PATH(c.find('sheetpath').get('tstamps')+c.findtext('tstamps').split()[0]))
 f.SetSheetfile(c.find('property[@name="Sheetfile"]').get('value'));f.SetSheetname(c.find('property[@name="Sheetname"]').get('value'))
 for fld in c.findall('./fields/field'):
  if fld.get('name')!='Footprint':f.SetField(fld.get('name'),fld.text or '')
 for pad in f.Pads():
  if pad.GetNumber():pad.SetNet(pn[ref,pad.GetNumber()])
 for fld in f.GetFields():fld.SetVisible(False)
 b.Add(f);F[ref]=f

def bounds(f):
 pts=[]
 for g in f.GraphicalItems():
  if g.GetLayer() in [k.F_CrtYd,k.B_CrtYd] and isinstance(g,k.PCB_SHAPE):
   bb=g.GetBoundingBox();pts += [(k.ToMM(bb.GetLeft()),k.ToMM(bb.GetTop())),(k.ToMM(bb.GetRight()),k.ToMM(bb.GetBottom()))]
 if not pts:
  bb=f.GetBoundingBox(False,False);pts=[xy(bb.GetOrigin()),xy(bb.GetEnd())]
 return box(min(x for x,y in pts),min(y for x,y in pts)-(1.3 if f.GetReference().startswith('TP') else 0),max(x for x,y in pts),max(y for x,y in pts))
def setpose(r,x,y,a=0,side='F'):
 f=F[r]
 if (f.GetLayer()==k.B_Cu)!=(side=='B'):f.Flip(f.GetPosition(),False)
 f.SetOrientationDegrees(a);f.SetPosition(V(x,y));return f

def put(r,x,y,a=0,side='F'):
 f=setpose(r,x,y,a,side);placed[r]=(x,y,a,side);regions[r]=bounds(f);sides[r]=side
 through[r]=[]
 for p in f.Pads():
  if p.GetAttribute() in [k.PAD_ATTRIB_PTH,k.PAD_ATTRIB_NPTH]:
   x,y=xy(p.GetPosition());w,h=xy(p.GetSize());through[r].append(box(x-w/2-.45,y-h/2-.45,x+w/2+.45,y+h/2+.45))
 return f

def padxy(r,n):return xy(next(p for p in F[r].Pads() if p.GetNumber()==str(n)).GetPosition())
# Long board: headers north, power/SD/debug west, HDMI east, OTG/clock south.
put('U1',46,34,270)
put('J9',20,4.4,90)
put('J10',20,10.5,90)
put('J2',6.9,25,90)
put('J8',86,28.5,90)
put('J1',3.5,12.2,270);put('J3',3.5,37.8,270);put('J4',66,46.5)
put('J7',73,10,90)
put('J5',21,45.5,0,'B')
# Side actuators reach the bottom outline; keep these positions fixed.
put('SW1',74.5,48.2,0);put('SW2',80.5,48.2,0)
# J10 replaces the former rail bank; edge ground lands remain.
put('TP23',11,43);put('TP24',86,39.8)
# Board-only M2.5 mounting holes; allow access independent of plugs.
for i,(x,y) in enumerate([(3.5,3.5),(86.5,3.5),(3.5,46.5),(86.5,46.5)],1):
 f=k.FootprintLoad(str(P/'footprints/MountingHole.pretty'),'MountingHole_2.7mm_M2.5');r='H'+str(i);f.SetReference(r);f.SetValue('M2.5 NPTH');f.SetFPID(k.LIB_ID('MountingHole','MountingHole_2.7mm_M2.5'));f.SetAttributes(f.GetAttributes() | k.FP_BOARD_ONLY);f.SetExcludedFromBOM(True);f.SetExcludedFromPosFiles(True);b.Add(f);F[r]=f;put(r,x,y)
# Functional placement: converter switch pads first, input loops and feedback next.
for r,x,y,a,side in [('L5',29.8,22.9,180,'F'),('L6',62.2,20.1,0,'F'),('C14',32.5,22.5,180,'B'),('C13',32.5,19.2,180,'B'),('L3',25,31.6,90,'F'),('R3',27,18,0,'F'),('C17',24.2,21,90,'F'),('C18',24.2,25,90,'F'),('C19',20.8,21,90,'F'),('C20',20.8,24.5,90,'F'),('C16',59.8,18.9,0,'B'),('C15',64.5,16.5,0,'B'),('L4',73,20,90,'F'),('C21',68,18.3,90,'B'),('C22',68,22.5,90,'B'),('C23',71.3,18.3,90,'B'),('C24',71.3,22,90,'B'),('C25',60,15,90,'B'),('C26',56.2,15,90,'B'),('R5',75,6.5,90,'B')]:put(r,x,y+(8.5 if r not in ['L4','R5'] else 0),a,side)
for u,l,cin,chf,cb,co1,co2,x,y in [('U2','L1','C6','C7','C3','C4','C5',16,17),('U3','L2','C11','C12','C8','C9','C10',16,29)]:
 for r,xx,yy,a in [(u,x,y,0),(l,x+7,y,0),(cin,x,y-5.4,0),(chf,x,y-2.7,0),(cb,x,y+3.3,180),(co1,x+13.1,y-2.4,90),(co2,x+13.1,y+2.4,90)]:put(r,xx,yy,a,'B')
put('R1',12,30.1,0,'B');put('R2',12,32.3,180,'B')
put('R40',33.3,14.4,0,'B');put('R41',36.6,14.4,0,'B')
for r,x,y,a in [('F1',12,11.5,0),('C1',13,15.5,0),('C2',17,7,90),('Y1',45.8,47.6,0),('C74',42,47.6,180),('C75',49.6,47.6,0),('R4',53,47,0),('R6',59.4,42.9,0),('R10',60,33.7,0),]:put(r,x,y,a)
# USB data protectors immediately behind each receptacle's row.
put('U8',66,39,0);put('U15',11.5,38.5,270)
# Clock/reset/debug functional groups, moved below where they do not obstruct top soldering.
for r,x,y,a,side in [('U4',73,39.4,0,'B'),('C79',73,35.5,0,'B'),('R7',76.5,39,90,'B'),('U5',29,39,90,'B'),('U6',35,46,0,'B'),('U7',73.5,37.5,0,'F'),('U12',59,42,0,'F'),('U13',64,40,0,'B'),('U14',73.2,28.5,90,'F'),('U16',12.5,46,0,'B'),('U17',19,39,270,'F'),('Y3',19,34.2,0,'F'),('Q4',37,42,0,'B'),('Q1',77.5,34.5,0,'B'),('Q2',79,27,180,'B'),('Q3',77.5,30,0,'B'),('C89',75.5,15.2,0,'B')]:put(r,x,y,a,side)
for r,x,y,a in [('R19',31.5,32.1,0),('U9',17,29,90),('U10',21.5,25.5,90),('U11',27,25.5,90)]:put(r,x,y,a)
put('C82',11.8,20,90,'B');put('C83',11.8,23,90,'B')
for r,x,y,a in [('Y2',49.2,33.5,0),('C76',46.3,34,90),('C77',52.2,34,90),('C78',53.5,37.9,90),('R8',56.4,18.9,0),('R9',64,19,0),('C80',53.5,16.5,0),('C81',53.5,21.7,180)]:put(r,x,y+8.5,a,'B')
# Place IC bypasses before secondary rail filters, with real supply-pin ownership.
for r,x,y,a,side in [('C84',33.2,35,90,'B'),('C86',38.5,46,90,'B'),('C88',73.5,34,0,'F'),('C90',69.6,38.5,90,'F'),('C91',56.8,44,90,'F'),('C92',64,36.7,0,'B'),('C93',67.3,25.8,90,'F'),('C94',77.8,33.3,0,'F'),('C95',77.6,28,90,'F'),('C96',9,46.4,90,'B'),('C97',16,46.4,90,'B'),('C98',23.2,41.5,0,'F'),('C99',15.5,34.2,180,'F'),('C100',22.5,34.2,0,'F'),('C101',18.2,35.6,90,'B'),('R46',23.2,38,90,'F'),('R44',16.2,43.2,90,'F'),('R45',12.8,41,0,'F'),('R47',28.5,34,90,'B'),('R48',39,44,90,'B'),('R49',32,46,90,'B'),('R26',21,45,90,'B')]:put(r,x,y,a,side)
# No parts beneath exposed pad; preserve top fanout space and local oscillator corridors.
ep=box(40.9,28.9,51.1,39.1)
bridge_ep=box(17.45,37.45,20.55,40.55)
legend_strip=box(16.8,13.35,70,22.4)
reserved={'F':[box(33.6,21.6,58.4,46.4),legend_strip],'B':[ep,bridge_ep]}
# Placement candidates are accepted only against actual courtyards and both-side THT access.
def free(r,g,side,margin=.15):
 x0,y0,x1,y1=g.bounds
 if not (x0>.6 and y0>.6 and x1<89.4 and y1<49.4):return False
 for rr,rg in regions.items():
  if rr==r:continue
  if sides[rr]==side and g.intersects(rg.buffer(margin)):return False
  if any(g.intersects(h) for h in through.get(rr,[])):return False
 if any(g.intersects(v) for v in reserved[side]):return False
 return True

def choose(r,sites):
 for score,x,y,a,side in sorted(sites):
  f=setpose(r,x,y,a,side);g=bounds(f)
  if free(r,g,side):return put(r,x,y,a,side)
 raise RuntimeError('No site for '+r)
# Legalize manually planned cells before adding lower-priority parts. Record every movement.
manual=dict(placed);fixed={'U1','U17','J1','J2','J3','J4','J5','J7','J8','J9','J10','SW1','SW2','H1','H2','H3','H4','TP23','TP24'}
for r in list(placed):
 if r not in fixed:
  for t in [placed,regions,sides,through]:t.pop(r,None)
legalization=[]
for r,(x,y,a,side) in manual.items():
 if r in fixed:continue
 # Top functional power/crystal components are explicitly allowed just outside the SoC courtyard.
 saved=reserved[side];reserved[side]=[ep,bridge_ep] if side=='B' else [legend_strip]
 options=[(math.hypot(dx,dy),x+dx,y+dy,a,side) for dx in [i*.4 for i in range(-12,13)] for dy in [i*.4 for i in range(-12,13)]]
 choose(r,options)
 if placed[r]!=(x,y,a,side):legalization.append({'ref':r,'requested':[x,y,a,side],'actual':placed[r]})
 reserved[side]=saved
# Bypass caps: explicit SoC pin ownership, mostly opposite the lead ring, NOT under EP.
anchors={28:4,29:24,30:45,31:78,32:109,34:33,35:36,36:57,38:23,39:46,40:79,41:108,42:154,44:35,45:56,47:34,49:55,51:136,53:153,55:156,57:159,58:161,60:157,61:166,63:158,64:160,65:162,67:163,69:155,71:129,73:121}
anchor_report={}
# Shared legal sites prevent greedy assignment from stranding the dense DDR pins.
sites=[];probe='C28'
for x in [30+3.3*i for i in range(12)]:
 for y in [19.3+2.5*j for j in range(12)]:
  if not (51.5<x<65.5 and 26.5<y<40) and free(probe,bounds(setpose(probe,x,y,0,'B')),'B'):sites.append((x,y,'B'))
for x in [53.5,56.8,60.1,63.4]:
 for y in [29.9,32.4,34.9,37.4]:
  if free(probe,bounds(setpose(probe,x,y,0,'B')),'B'):sites.append((x,y,'B'))
saved=reserved['F'];reserved['F']=[legend_strip]
for x in [59.3,62.6,65.9]:
 for y in [36,38.5,41]:
  if free(probe,bounds(setpose(probe,x,y,0,'F')),'F'):sites.append((x,y,'F'))
reserved['F']=saved
items=list(anchors.items());cost=[];choices={}
for ci,pin in items:
 row=[];r='C'+str(ci);px,py=padxy('U1',pin)
 for j,(x,y,side) in enumerate(sites):
  opts=[]
  for a in [0,180]:
   setpose(r,x,y,a,side);distance=math.dist(padxy(r,1),(px,py));opts.append((distance,a))
  distance,a=min(opts);choices[ci,j]=(distance,a)
  row.append(distance**4)
 cost.append(row)
ii,jj=linear_sum_assignment(cost)
assert len(ii)==len(items)
for i,j in zip(ii,jj):
 ci,pin=items[i];r='C'+str(ci);x,y,side=sites[j];distance,a=choices[ci,j];put(r,x,y,a,side)
 anchor_report[r]={'pin':pin,'position':placed[r],'pad1_distance_mm':distance}
# Sources for remaining functional passives. Each bypass is tied to its actual IC, not a shared rail centroid.
extra_anchors={}
for r,c in D.items():
 if r in placed:continue
 if r.startswith('C'):
  n=c['nets']['1'];owners=[]
  for u in ['U5','U6','U12','U13','U14','U16','U17']:
   if n in D[u]['nets'].values():owners.append(u)
  extra_anchors[r]=owners
# Filter bead + bulk groups allocated as pairs just outside their relevant SoC pin bank.
for li,ci in [(7,27),(8,33),(9,37),(10,43),(11,46),(12,48),(13,50),(14,52),(15,54),(16,56),(17,59),(18,62),(19,66),(20,68),(21,70),(22,72)]:
 cr='C'+str(ci);lr='L'+str(li);net=D[cr]['nets']['1'];pts=[padxy('U1',n) for n,v in D['U1']['nets'].items() if v==net];ax=sum(x for x,y in pts)/len(pts);ay=sum(y for x,y in pts)/len(pts)
 sites=[]
 for side in ['B','F']:
  for x in [10+i*2.0 for i in range(36)]:
   for y in [9+i*2.2 for i in range(17)]:
    sites.append((math.hypot(x-ax,y-ay)+(0 if side=='B' else 2),x,y,90,side))
 success=False
 for score,x,y,a,side in sorted(sites):
  if not free(cr,bounds(setpose(cr,x,y,a,side)),side):continue
  put(cr,x,y,a,side)
  opts=[(math.hypot(dx,dy),x+dx,y+dy,aa,side) for aa in [0,90] for dx in [-4,-2.8,0,2.8,4] for dy in [-4.2,-2.8,0,2.8,4.2] if dx or dy]
  try:choose(lr,opts);success=True;break
  except RuntimeError:
   for table in [placed,regions,sides,through]:table.pop(cr,None)
 if not success:raise RuntimeError('No paired bead/bulk site '+cr+'/'+lr)
# Assign remaining passives from connected IC/connector pads (local signal nets get priority over supply rails).
power={'GND','3V3','5V','UART_ADAPTER_3V3','IO_3V3','AO_3V3'}
for r in sorted(set(D)-set(placed),key=lambda r:(r.startswith('TP'),int(''.join(c for c in r if c.isdigit())))):
 c=D[r];nn={n for n in c['nets'].values() if n and n not in power};pts=[]
 for rr in placed:
  if rr.startswith(('U','J','Y','Q')) and rr in D:
   for n,net in D[rr]['nets'].items():
    if net in nn:pts.append((*padxy(rr,n),sides[rr]))
 if not pts:
  pts=[(46,10,'F')] if r.startswith('TP') else [(25,40,'B')]
 if r.startswith('TP'):
  net=c['nets']['1'];pts=[]
  for rr in placed:
   if rr.startswith(('L','C','U')) and rr in D:
    for n,v in D[rr]['nets'].items():
     if v==net:pts.append((*padxy(rr,n),sides[rr]))
  if not pts:pts=[(46,10,'F')]
 # Supply-only caps have explicit per-part ownership when their sheet contains multiple supplies.
 overrides={'C84':('U5',20),'C86':('U6',5),'C88':('U7',1),'C90':('J4','A4'),'C91':('U12',12),'C92':('U13',5),'C93':('U14',24),'C94':('U14',11),'C95':('U14',13),'C96':('U16',1),'C97':('U16',5),'C98':('U17',21),'C99':('Y3',1),'C100':('Y3',3),'C101':('U17',6)}
 if r in overrides:
  u,n=overrides[r];pts=[(*padxy(u,n),sides[u])]
 if r.startswith('TP'):
  ax=sum(x for x,y,s in pts)/len(pts);ay=sum(y for x,y,s in pts)/len(pts);side_options=['F']
 else:
  ax=sum(x for x,y,s in pts)/len(pts);ay=sum(y for x,y,s in pts)/len(pts);side_options=['B','F']
 sites=[]
 for side in side_options:
  for x in [2+i*1.6 for i in range(54)]:
   for y in [8.4+i*1.6 for i in range(25)]:
    for a in ([0] if r.startswith('TP') else [0,90]):
     penalty=(0 if side==pts[0][2] else 2) if r.startswith('C') else (0 if side=='B' else 1)
     sites.append((math.hypot(x-ax,y-ay)+penalty,x,y,a,side))
 choose(r,sites)
assert set(D)<=set(placed)
# Native closed board outline. Candidate labels are not a silk-release claim.
for a,c in [((0,0),(90,0)),((90,0),(90,50)),((90,50),(0,50)),((0,50),(0,0))]:
 s=k.PCB_SHAPE(b);s.SetShape(k.SHAPE_T_SEGMENT);s.SetStart(V(*a));s.SetEnd(V(*c));s.SetLayer(k.Edge_Cuts);s.SetWidth(k.FromMM(.05));b.Add(s)
for r,f in F.items():
 g=regions[r];x0,y0,x1,y1=g.bounds;t=f.Reference();t.SetVisible(True);t.SetPosition(V((x0+x1)/2,y0-.65));t.SetTextAngle(k.EDA_ANGLE(0,k.DEGREES_T));t.SetTextSize(V(.8,.8));t.SetTextThickness(k.FromMM(.13));t.SetLayer(k.F_SilkS if sides[r]=='F' else k.B_SilkS);t.SetMirrored(sides[r]=='B');f.Value().SetVisible(False)
def text(s,x,y,size=1,layer=k.F_SilkS):
 t=k.PCB_TEXT(b);t.SetText(s);t.SetPosition(V(x,y));t.SetTextSize(V(size,size));t.SetTextThickness(k.FromMM(.15));t.SetLayer(layer);t.SetMirrored(layer==k.B_SilkS);b.Add(t)
for s,x,y in [('POWER 5V',12,7.5),('DEBUG+UART',13,43),('USB OTG',66,49),('BPI-F2S GPIO',44,1),('HDMI',85,17),('SD BOOT',6,16),('RESET',74.5,45),('USB BOOT',80.5,45)]:text(s,x,y,.8)
text('SP7021 A4 - UNROUTED',46,34,1.2,k.B_SilkS)
# Pin legends must remain visible after population.
# Only EP keepout is hard; all functional routing corridors remain under engineering review.
def keepout(name,g,layers,via=False,footprints=False):
 z=k.ZONE(b);z.SetIsRuleArea(True);z.SetZoneName(name);ls=k.LSET()
 for la in layers:ls.AddLayer(la)
 z.SetLayerSet(ls);z.SetDoNotAllowVias(via);z.SetDoNotAllowTracks(False);z.SetDoNotAllowPads(False);z.SetDoNotAllowZoneFills(False);z.SetDoNotAllowFootprints(footprints);poly=z.Outline();poly.NewOutline()
 for x,y in list(g.exterior.coords)[:-1]:poly.Append(k.FromMM(x),k.FromMM(y))
 b.Add(z)
keepout('HEADER_LEGEND_NO_FRONT_PARTS',legend_strip,[k.F_Cu],False,True)
keepout('EP177_NO_VIAS',box(41.15,29.15,50.85,38.85),[k.F_Cu,k.In1_Cu,k.In2_Cu,k.B_Cu],True)
keepout('EP177_BOTTOM_ASSEMBLY_ACCESS',ep,[k.B_Cu],False,True)
keepout('CH347F_EP_NO_VIAS',bridge_ep,[k.F_Cu,k.In1_Cu,k.In2_Cu,k.B_Cu],True)
keepout('CH347F_EP_BOTTOM_ASSEMBLY_ACCESS',bridge_ep,[k.B_Cu],False,True)
# Copy matching dependencies before DRC/parity; review files are written from this candidate, never stale old checks.
for name in ['sp7021.kicad_pro','sp7021.kicad_dru','fp-lib-table','sym-lib-table','SP7021.kicad_sym']+[p.name for p in P.glob('*.kicad_sch')]:shutil.copy2(P/name,OUT/name)
for name in ['footprints','3dmodels']:
 target=OUT/name
 if not target.exists():target.symlink_to(P/name,target_is_directory=True)
# Remove the old board-specific coordinates/keepout rules; retain owner dimensions and exact footprint-pad exception.
(OUT/'sp7021.kicad_dru').write_text('''(version 1)
(rule "General owner clearance" (constraint clearance (min 0.2mm)))
(rule "U1 fixed pitch pads" (condition "A.Type == 'Pad' && B.Type == 'Pad' && A.memberOfFootprint('U1') && B.memberOfFootprint('U1')") (constraint clearance (min 0.17mm)))
''')
k.SaveBoard(str(OUT/'sp7021.kicad_pcb'),b)
(OUT/'placement-plan.json').write_text(json.dumps({'size_mm':[90,50],'positions':placed,'decoupling_anchors':anchor_report,'manual_cell_adjustments':legalization,'status':'CANDIDATE - not placement or routing approved'},indent=2)+'\n')
print('Compact candidate',len(F),'footprints; sides',sum(v[3]=='F' for v in placed.values()),sum(v[3]=='B' for v in placed.values()))
