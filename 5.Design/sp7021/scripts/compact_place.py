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
 f.SetExcludedFromBOM(False);f.SetReference(ref);f.SetValue(c.findtext('value'));f.SetFPID(k.LIB_ID(lib,name));f.SetPath(k.KIID_PATH(c.find('sheetpath').get('tstamps')+c.findtext('tstamps').split()[0]))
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
# Long board. GPIO north, SD west, HDMI east, USB/clock south.
put('U1',46,25.5,270)
put('J9',20,5.2,90)
put('J2',6.9,25,90)
put('J8',86,28.5,90)
for r,x in [('J1',15),('J3',40),('J4',66)]:put(r,x,46.5)
put('J7',75.5,10,90)
put('J5',5,37,90);put('J6',5,41,90)
put('SW1',76,42,0);put('SW2',81.5,41.3,0)
# Board-only M2.5 mounting holes; allow access independent of plugs.
for i,(x,y) in enumerate([(3.5,3.5),(86.5,3.5),(3.5,46.5),(86.5,46.5)],1):
 f=k.FootprintLoad(str(P/'footprints/MountingHole.pretty'),'MountingHole_2.7mm_M2.5');r='H'+str(i);f.SetReference(r);f.SetValue('M2.5 NPTH');f.SetFPID(k.LIB_ID('MountingHole','MountingHole_2.7mm_M2.5'));f.SetAttributes(f.GetAttributes() | k.FP_BOARD_ONLY);f.SetExcludedFromBOM(True);f.SetExcludedFromPosFiles(True);b.Add(f);F[r]=f;put(r,x,y)
# Functional placement: converter switch pads first, input loops and feedback next.
for r,x,y,a,side in [('L5',29.8,22.9,180,'F'),('L6',62.2,20.1,0,'F'),('C14',32.5,22.5,180,'B'),('C13',32.5,19.2,180,'B'),('L3',25,31.6,90,'F'),('R3',27,18,0,'F'),('C17',24.2,21,90,'F'),('C18',24.2,25,90,'F'),('C19',20.8,21,90,'F'),('C20',20.8,24.5,90,'F'),('C16',59.8,18.9,0,'B'),('C15',64.5,16.5,0,'B'),('L4',65.5,14,90,'F'),('C21',68,18.3,90,'F'),('C22',68,22.5,90,'F'),('C23',71.3,18.3,90,'F'),('C24',71.3,22,90,'F'),('C25',61.5,9.3,90,'F'),('C26',57.7,9.3,90,'F'),('R5',66.3,9.5,90,'F')]:put(r,x,y,a,side)
for u,l,cin,chf,cb,co1,co2,x,y in [('U2','L1','C6','C7','C3','C4','C5',16,13),('U3','L2','C11','C12','C8','C9','C10',16,27)]:
 for r,xx,yy,a in [(u,x,y,0),(l,x+7,y,0),(cin,x,y-5.4,0),(chf,x,y-2.7,0),(cb,x,y+3.3,180),(co1,x+13.1,y-2.4,90),(co2,x+13.1,y+2.4,90)]:put(r,xx,yy,a,'B')
put('R1',12,28.1,0,'B');put('R2',12,30.3,180,'B')
for r,x,y,a in [('F1',15,36,90),('C1',19.3,35.5,90),('C2',19.3,40.3,90),('Y1',45.8,39.5,0),('C74',42,39.5,180),('C75',49.6,39.5,0),('R4',48.5,43.3,0),('R6',59.4,34.4,0),('R10',60,25.2,0),]:put(r,x,y,a)
# USB data protectors immediately behind each receptacle's row.
put('U8',66,39,0);put('U15',38,39,0)
# Clock/reset/debug functional groups, moved below where they do not obstruct top soldering.
for r,x,y,a,side in [('U4',73,39.4,0,'B'),('C79',73,35.5,0,'B'),('R7',76.5,39,90,'B'),('U5',39,34,0,'B'),('U6',50.4,46,0,'B'),('U7',73.5,37.5,0,'F'),('U12',59,42,0,'F'),('U13',64,40,0,'B'),('U14',73.2,28.5,90,'F'),('U16',26,46,0,'B'),('U17',29,37,0,'B'),('Y3',32,42.8,0,'B'),('U18',55,41.8,90,'B'),('U19',21.5,36,0,'B'),('U20',79.5,42,0,'B'),('Q1',77.5,34.5,0,'B'),('Q2',79,27,180,'B'),('Q3',77.5,30,0,'B'),('C89',75.5,15.2,0,'B')]:put(r,x,y,a,side)
for r,x,y,a in [('R19',31,34,0),('U9',17,27,90),('U10',17,22,90),('U11',17,17,90),('C82',10.5,15,90),('C83',7,15,90)]:put(r,x,y,a)
for r,x,y,a in [('Y2',51.2,33.5,0),('C76',48.3,34,90),('C77',54.2,34,90),('C78',58,34,90),('R8',56.4,18.9,0),('R9',64,19,0),('C80',53.5,16.5,0),('C81',53.5,21.7,180)]:put(r,x,y,a,'B')
# Place IC bypasses before secondary rail filters, with real supply-pin ownership.
for r,x,y,a,side in [('C84',39,31,0,'B'),('C85',42.8,33,90,'B'),('C86',46.7,46.8,90,'B'),('C87',54,47.3,90,'B'),('C88',73.5,34,0,'F'),('C90',69.6,38.5,90,'F'),('C91',56.8,44,90,'F'),('C92',64,36.7,0,'B'),('C93',67.3,25.8,90,'F'),('C94',77.8,33.3,0,'F'),('C95',77.6,28,90,'F'),('C96',23.3,46.4,90,'B'),('C97',29.5,46.4,90,'B'),('C98',34.6,35.5,90,'B'),('C99',28.6,42.7,90,'B'),('C100',32,46.5,180,'B'),('C101',55,36.7,0,'B'),('C102',79.5,45.4,0,'B'),('C103',21.5,32.5,0,'B'),('R46',23,42,0,'B')]:put(r,x,y,a,side)
# No parts beneath exposed pad; preserve top fanout space and local oscillator corridors.
ep=box(40.9,20.4,51.1,30.6)
reserved={'F':[box(33.6,13.1,58.4,37.9)],'B':[ep]}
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
manual=dict(placed);fixed={'U1','J1','J2','J3','J4','J5','J6','J7','J8','J9','H1','H2','H3','H4'}
for r in list(placed):
 if r not in fixed:
  for t in [placed,regions,sides,through]:t.pop(r,None)
legalization=[]
for r,(x,y,a,side) in manual.items():
 if r in fixed:continue
 # Top functional power/crystal components are explicitly allowed just outside the SoC courtyard.
 saved=reserved[side];reserved[side]=[ep] if side=='B' else []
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
 for y in [10.8+2.5*j for j in range(12)]:
  if not (51.5<x<65.5 and 18<y<31.5) and free(probe,bounds(setpose(probe,x,y,0,'B')),'B'):sites.append((x,y,'B'))
for x in [53.5,56.8,60.1,63.4]:
 for y in [21.4,23.9,26.4,28.9]:
  if free(probe,bounds(setpose(probe,x,y,0,'B')),'B'):sites.append((x,y,'B'))
saved=reserved['F'];reserved['F']=[]
for x in [59.3,62.6,65.9]:
 for y in [27.5,30,32.5]:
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
  for u in ['U12','U13','U14','U16','U17','U18','U19','U20']:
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
for r,x,y in [('TP2',78,15),('TP10',82,15),('TP12',86,15),('TP11',8,11),('TP17',13,11),('TP19',18,11),('TP26',25.5,45),('TP15',3,11),('TP23',18,8.5),('TP22',8,7.5),('TP24',23,8.5)]:put(r,x,y)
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
 overrides={'C84':('U5',1),'C85':('U5',6),'C86':('U6',1),'C87':('U6',6),'C88':('U7',1),'C90':('J4','A4'),'C91':('U12',12),'C92':('U13',5),'C93':('U14',24),'C94':('U14',11),'C95':('U14',13),'C96':('U16',1),'C97':('U16',5),'C98':('U17',14),'C99':('Y3',1),'C100':('Y3',3),'C101':('U18',14),'C102':('U20',8),'C103':('U19',5)}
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
for s,x,y in [('POWER 5V',15,49),('DEBUG+UART',40,49),('USB OTG',66,49),('BPI-F2S GPIO',44,1),('HDMI',85,17),('SD BOOT',6,16),('RESET',76,39),('DBG ARM',83,39)]:text(s,x,y,.8)
text('SP7021 A1 - UNROUTED',46,25.5,1.2,k.B_SilkS)
# Only EP keepout is hard; all functional routing corridors remain under engineering review.
def keepout(name,g,layers,via=False,footprints=False):
 z=k.ZONE(b);z.SetIsRuleArea(True);z.SetZoneName(name);ls=k.LSET()
 for la in layers:ls.AddLayer(la)
 z.SetLayerSet(ls);z.SetDoNotAllowVias(via);z.SetDoNotAllowTracks(False);z.SetDoNotAllowPads(False);z.SetDoNotAllowZoneFills(False);z.SetDoNotAllowFootprints(footprints);poly=z.Outline();poly.NewOutline()
 for x,y in list(g.exterior.coords)[:-1]:poly.Append(k.FromMM(x),k.FromMM(y))
 b.Add(z)
keepout('EP177_NO_VIAS',box(41.15,20.65,50.85,30.35),[k.F_Cu,k.In1_Cu,k.In2_Cu,k.B_Cu],True)
keepout('EP177_BOTTOM_ASSEMBLY_ACCESS',ep,[k.B_Cu],False,True)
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
