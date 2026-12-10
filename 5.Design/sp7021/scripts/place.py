#!/usr/bin/env python3
raise SystemExit("Historical A0 script disabled for A1. Use compact_place.py in a separate output directory.")
"""Rebuild a placement candidate in /tmp; never overwrites the reviewed project board."""
from pathlib import Path
import pcbnew as k, json, math, re, shutil, xml.etree.ElementTree as ET
from shapely.geometry import box
P=Path(__file__).resolve().parents[1];OUT=Path('/tmp/sp7021-placement');OUT.mkdir(exist_ok=True)
D={c['ref']:c for c in json.loads((P/'review/design.json').read_text()) if not c['ref'].startswith('#')}
xml=ET.parse(P/'review/sp7021.net.xml').getroot(); b=k.BOARD();b.SetCopperLayerCount(4)
def V(x,y):return k.VECTOR2I(k.FromMM(x),k.FromMM(y))
def xy(v):return (k.ToMM(v.x),k.ToMM(v.y))
ns={};pn={}
for n in xml.findall('./nets/net'):
 name=n.get('name');net=k.NETINFO_ITEM(b,name,len(ns)+1);b.Add(net);ns[name]=net
 for nd in n.findall('node'):pn[nd.get('ref'),nd.get('pin')]=net
F={};placed={};regions={}
for c in xml.findall('./components/comp'):
 ref=c.get('ref');fid=c.findtext('footprint');lib,name=fid.split(':')
 f=k.FootprintLoad(str(P/'footprints'/f'{lib}.pretty'),name);assert f,ref
 f.SetExcludedFromBOM(False);f.SetReference(ref);f.SetValue(c.findtext('value'));f.SetFPID(k.LIB_ID(lib,name))
 path=c.find('sheetpath').get('tstamps')+c.findtext('tstamps').split()[0]
 f.SetPath(k.KIID_PATH(path));f.SetSheetfile(c.find('property[@name="Sheetfile"]').get('value'));f.SetSheetname(c.find('property[@name="Sheetname"]').get('value'))
 for field in c.findall('./fields/field'):
  if field.get('name') not in ['Footprint']:f.SetField(field.get('name'),field.text or '')
 for pad in f.Pads():
  if pad.GetNumber():pad.SetNet(pn[ref,pad.GetNumber()])
 for field in f.GetFields():field.SetVisible(False)
 f.Reference().SetVisible(True);f.Reference().SetTextSize(V(.85,.85));f.Reference().SetTextThickness(k.FromMM(.13))
 f.Value().SetVisible(False)
 b.Add(f);F[ref]=f
# Compute courtyard bounding rectangles, excluding text; all selected footprints have rectangular courtyards.
def bounds(f):
 pts=[]
 for g in f.GraphicalItems():
  if g.GetLayer()==k.F_CrtYd:
   bb=g.GetBoundingBox();pts += [xy(bb.GetOrigin()),xy(bb.GetEnd())]
 if not pts:
  bb=f.GetBoundingBox(False,False);pts=[xy(bb.GetOrigin()),xy(bb.GetEnd())]
 return box(min(x for x,y in pts),min(y for x,y in pts),max(x for x,y in pts),max(y for x,y in pts))
def put(ref,x,y,a=0):
 f=F[ref];f.SetOrientationDegrees(a);f.SetPosition(V(x,y));placed[ref]=(x,y,a);regions[ref]=bounds(f)
 return f
def pad(ref,n):return next(p for p in F[ref].Pads() if p.GetNumber()==str(n))
def padxy(ref,n):return xy(pad(ref,n).GetPosition())
put('U1',100,100)
# Connectors at edges; no component side switching or inherited mechanical form factor.
for r,x,y,a in [('J1',54,78,0),('J2',110,137.9,180),('J3',130,141,90),('J4',136.5,92,90),('J5',123,62,90),('J6',132,62,90),('J7',146,104,0),('SW1',136,56.8,180)]:put(r,x,y,a)
# Internal converters: switch-to-inductor connection reserved before other supply parts.
for r,x,y,a in [('L5',103,120,270),('L6',89,83.5,180),('C13',96,120,90),('C14',99,113.5,0),('L3',92.5,122,90),('R3',97,124,90),('C17',108.7,118,90),('C18',108.7,122.3,90),('C19',112,121,90),('C20',115,121,90),('C15',89,77.3,90),('C16',94.5,85,90),('L4',82,91,0),('C21',82,81.5,90),('C22',82,85.5,90),('C23',78.5,82,90),('C24',78.5,85.5,90),('C25',85,75,90),('C26',88,73.5,90),('R5',94.4,75,90)]:put(r,x,y,a)
# Tight external buck cells; FB is on the quiet side, CIN at VIN/GND, BST at SW.
for u,l,cin,chf,cb,co1,co2,x,y in [('U2','L1','C6','C7','C3','C4','C5',65,91),('U3','L2','C11','C12','C8','C9','C10',65,112)]:
 for r,xx,yy,a in [(u,x,y,0),(l,x+7,y,0),(cin,x,y+3.8,0),(chf,x,y+6.5,0),(cb,x+.6,y-3.5,0),(co1,x+13.7,y-1.5,90),(co2,x+13.7,y+3.2,90)]:put(r,xx,yy,a)
for r,x,y,a in [('R1',59.5,109.2,90),('R2',59.5,113.2,90),('F1',60,78,0),('C1',65,79,90),('C2',68,79,90)]:put(r,x,y,a)
# Crystal signals exit right side. USB corridor stays above the 32kHz cell.
for r,x,y,a in [('Y1',118.5,100.8,90),('C74',116.5,106.5,90),('C75',122.7,100,90),('R4',119.3,104.4,0),('Y2',116.5,94.8,90),('C76',119.2,95.8,0),('C77',119.2,92.8,0),('C78',122.7,96,90),('R6',124.8,96,90)]:put(r,x,y,a)
# Reset and straps are serviceable, away from the clock traces.
for r,x,y,a in [('U4',124,76,0),('C79',124,80,0),('R7',128,76,90),('R11',123,103,90),('R12',123,106.8,90),('R13',126.2,103,90),('R14',126.2,106.8,90),('R15',129.4,103,90),('R17',129.4,106.8,90),('R16',123,67,90),('R18',132,67,90)]:put(r,x,y,a)
# DDR references at north-west pins; kept away from the inductor switch-side pad.
for r,x,y,a in [('R10',96.8,85.1,0),('R8',98,75,90),('R9',98,71.2,90),('C80',101,75,90),('C81',97.5,80.2,90)]:put(r,x,y,a)
# Source termination before the SD bus; ESD sits at connector entry.
for r,x,y,a in [('R19',109,114.5,90),('U9',115.3,129.4,90),('U10',104.3,129.4,90),('U11',109.8,129.4,90),('C82',119.3,133.8,90),('C83',121.7,133.8,90)]:put(r,x,y,a)
for i,r in enumerate(['R22','R23','R24']):put(r,100,125.5+i*2.5,0)
for i,r in enumerate(['R20','R21','R25']):put(r,112.3+i*3.1,124.5,90)
# Independent UART side at right/bottom edge; decoupling adjacent to each supply pin.
for r,x,y,a in [('U5',134,117,0),('U6',134,125,0),('C84',130,115.8,90),('C85',138,115.8,90),('C86',130,123.8,90),('C87',138,123.8,90),('R26',141.6,121,90),('R27',141.6,125,90),('R28',130,128,90)]:put(r,x,y,a)
# USB0 host: flow-through protection beside rear contacts; bulk at load switch output.
for r,x,y,a in [('U8',130.5,89,180),('U7',126,83.8,0),('C88',120.7,84.5,90),('C89',134.5,76.3,0),('C90',132,82.5,0),('R30',126,88,0),('R29',114.8,89,0)]:put(r,x,y,a)
# Per-pin 100nF: explicit mapping, not a nearest-same-rail guess.
anchors={28:4,29:24,30:45,31:78,32:109,34:33,35:36,36:57,38:23,39:46,40:79,41:108,42:154,44:35,45:56,47:34,49:55,51:136,53:153,55:156,57:159,58:161,60:157,61:166,63:158,64:160,65:162,67:163,69:155,71:129,73:121}
# Fine-pitch solder-access band is held clear on all sides; dense north edge uses two rows.
reserved=[box(111.6,88,130,92),box(58,57,118.5,69)] # USB / SD escape lanes (R19 intentionally inside)
anchors_out={}
def free(r,g):
 return g.bounds[0]>51 and g.bounds[1]>56 and g.bounds[2]<149 and g.bounds[3]<144 and not any(g.intersects(v.buffer(.2)) for rr,v in regions.items() if rr!=r) and not any(g.intersects(v) for v in reserved)
def choose(ref,candidates):
 f=F[ref];valid=[]
 for score,x,y,a in candidates:
  f.SetOrientationDegrees(a);f.SetPosition(V(x,y));g=bounds(f)
  if free(ref,g):valid.append((score,x,y,a))
 if not valid:raise RuntimeError('No room '+ref)
 _,x,y,a=min(valid);put(ref,x,y,a)
# Global assignment within each side preserves scarce near-pin sites for the whole group.
from scipy.optimize import linear_sum_assignment
for ci,pin,x,y in [(30,45,89,114),(39,46,91.5,114),(49,55,94,114),(45,56,96.5,114),(36,57,94,118),(31,78,103.5,113.8),(40,79,106,113.8)]:
 put('C'+str(ci),x,y,270);anchors_out['C'+str(ci)]={'soc_pin':pin,'side':'B'}
for ci,pin,x,y,a in [(32,109,114.6,98.5,0),(41,108,114.6,102,0),(71,129,113.4,94.2,90),(73,121,113.8,96.8,0)]:
 put('C'+str(ci),x,y,a);anchors_out['C'+str(ci)]={'soc_pin':pin,'side':'R'}
for side in ['T','L']:
 items=[(ci,pin) for ci,pin in anchors.items() if ('L' if pin<=44 else 'B' if pin<=88 else 'R' if pin<=132 else 'T')==side]
 sites=[]
 for depth in [14.6,18.4,22.2]:
  for j in range(15):
   along=83.9+j*2.3
   x,y,a={'L':(100-depth,along,180),'R':(100+depth,along,0),'T':(along,100-depth,90),'B':(along,100+depth,270)}[side]
   f=F['C'+str(items[0][0])];f.SetOrientationDegrees(a);f.SetPosition(V(x,y))
   if free('C'+str(items[0][0]),bounds(f)):sites.append((x,y,a))
 costs=[]
 for ci,pin in items:
  px,py=padxy('U1',pin);costs.append([math.hypot(x-px,y-py)**3 for x,y,a in sites])
 ii,jj=linear_sum_assignment(costs)
 assert len(ii)==len(items)
 for i,j in zip(ii,jj):
  ci,pin=items[i];ref='C'+str(ci);put(ref,*sites[j]);anchors_out[ref]={'soc_pin':pin,'side':side}
put('C61',94.5,81.6,90)
put('C55',96.8,82.8,0)
# Remaining filtered rail bead/bulk pairs occupy the next ring, with no unrelated signal anchors.
for li,ci in [(7,27),(8,33),(9,37),(10,43),(11,46),(12,48),(13,50),(14,52),(15,54),(16,56),(17,59),(18,62),(19,66),(20,68),(21,70),(22,72)]:
 cr='C'+str(ci);lr='L'+str(li);net=D[cr]['nets']['1'];pts=[padxy('U1',n) for n,s in D['U1']['nets'].items() if s==net];ax=sum(p[0] for p in pts)/len(pts);ay=sum(p[1] for p in pts)/len(pts)
 candidates=[]
 for x in [76+i*4.0 for i in range(15)]:
  for y in [71.5+i*4.3 for i in range(15)]:
   if 87<x<113 and 87<y<113:continue
   # Favor beyond associated pin group, penalize far locations; no interior parts.
   if math.hypot(x-100,y-100)<16:continue
   candidates.append((math.hypot(x-ax,y-ay),x,y,90))
 choose(cr,candidates)
 cx,cy,_=placed[cr];cands=[]
 for dx,dy in [(0,-4.2),(0,4.2),(-3.6,0),(3.6,0),(-3.6,-4.2),(3.6,-4.2),(-3.6,4.2),(3.6,4.2)]:cands.append((math.hypot(dx,dy),cx+dx,cy+dy,90))
 try:choose(lr,cands)
 except RuntimeError:choose(lr,[(math.hypot(x-cx,y-cy),x,y,a) for _,x,y,a in candidates])
# Probe rail strip along top; all test-point lands unobstructed, with room for a probe tip.
for i in range(1,23):
 row=(i-1)//11;col=(i-1)%11;put('TP'+str(i),60+col*5.5,60+row*6,0)
for i,(x,y) in enumerate([(58,84),(58,120),(85,136),(126,137),(141,99.8),(117,68.8)],23):put('TP'+str(i),x,y)
assert set(placed)==set(D),set(D)-set(placed)
# Mechanical holes stay outside the functional circuitry and include washer clearance.
for i,(x,y) in enumerate([(54,59),(146,59),(54,141),(146,141)],1):
 f=k.FootprintLoad('/usr/share/kicad/footprints/MountingHole.pretty','MountingHole_3.2mm_M3');f.SetReference('H'+str(i));f.SetValue('M3 NPTH');f.SetFPID(k.LIB_ID('MountingHole','MountingHole_3.2mm_M3'));f.SetExcludedFromBOM(True);f.SetExcludedFromPosFiles(True);f.SetAttributes(f.GetAttributes() | k.FP_BOARD_ONLY);b.Add(f);F[f.GetReference()]=f;put(f.GetReference(),x,y);f.Value().SetVisible(False)
for a,c in [((50,55),(150,55)),((150,55),(150,145)),((150,145),(50,145)),((50,145),(50,55))]:
 s=k.PCB_SHAPE(b);s.SetShape(k.SHAPE_T_SEGMENT);s.SetStart(V(*a));s.SetEnd(V(*c));s.SetLayer(k.Edge_Cuts);s.SetWidth(k.FromMM(.05));b.Add(s)
# Reference labels are near their part, all horizontal; later clearance pass chooses a clear side.
for ref,f in F.items():
 g=regions[ref];x0,y0,x1,y1=g.bounds;r=f.Reference();r.SetTextAngle(k.EDA_ANGLE(0,k.DEGREES_T));r.SetTextSize(V(.85,.85));r.SetTextThickness(k.FromMM(.13));r.SetPosition(V((x0+x1)/2,y0-.65));r.SetLayer(k.F_SilkS)
 f.Value().SetVisible(False)
def text(s,x,y,size=1,layer=k.F_SilkS):
 t=k.PCB_TEXT(b);t.SetText(s);t.SetPosition(V(x,y));t.SetTextSize(V(size,size));t.SetTextThickness(k.FromMM(.15));t.SetLayer(layer);b.Add(t)
text('SP7021-IF  A0',70,132,1.4);text('PLACEMENT - UNROUTED',72,135,1)
text('5V IN',55,74);text('+',51.7,78);text('GND',54,84)
text('USB HOST',139,73);text('RESET',136,60)
text('J6 ONLY = USB',127,71);text('NO SHUNTS = SD',127,73)
text('SD BOOT',110,142)
# Candidate uses a copied project and exact schematic for native parity; local libs symlinked for rendering.
for name in ['sp7021.kicad_pro','fp-lib-table','sym-lib-table']+ [p.name for p in P.glob('*.kicad_sch')]:shutil.copy2(P/name,OUT/name)
for name in ['footprints','SP7021.kicad_sym','3dmodels']:
 target=OUT/name
 if not target.exists():target.symlink_to(P/name,target_is_directory=(P/name).is_dir())
pr=json.loads((OUT/'sp7021.kicad_pro').read_text());ds=pr['board']['design_settings'];ds['rules'].update(min_clearance=.17,min_silk_clearance=.15,min_via_diameter=.6,min_through_hole_diameter=.3,min_text_thickness=.12)
for td in ds['teardrop_parameters']:td['td_curve_segcount']=5
for nc in pr['net_settings']['classes']:nc.update(clearance=.2,track_width=.2,via_diameter=.6,via_drill=.3)
(OUT/'sp7021.kicad_pro').write_text(json.dumps(pr,indent=2)+'\n')
(OUT/'sp7021.kicad_dru').write_text('''(version 1)
(rule "General 0.20mm owner clearance" (constraint clearance (min 0.2mm)))
(rule "U1 fixed 0.4mm pitch lands only" (condition "A.Type == 'Pad' && B.Type == 'Pad' && A.memberOfFootprint('U1') && B.memberOfFootprint('U1')") (constraint clearance (min 0.17mm)))
''')
# Placement reservations remain visible/editable as native rule areas.
def keepout(name,coords,layers,via=False,footprints=False):
 z=k.ZONE(b);z.SetIsRuleArea(True);z.SetZoneName(name);ls=k.LSET()
 for layer in layers:ls.AddLayer(layer)
 z.SetLayerSet(ls);z.SetDoNotAllowVias(via);z.SetDoNotAllowTracks(False);z.SetDoNotAllowPads(False);z.SetDoNotAllowZoneFills(False);z.SetDoNotAllowFootprints(footprints)
 poly=z.Outline();poly.NewOutline()
 for x,y in coords:poly.Append(int(k.FromMM(x)),int(k.FromMM(y)))
 b.Add(z)
keepout('EP177_NO_VIAS',[(95.15,95.15),(104.85,95.15),(104.85,104.85),(95.15,104.85)],[k.F_Cu,k.In1_Cu,k.In2_Cu,k.B_Cu],via=True)
keepout('USB_ESCAPE_NO_COMPONENTS',[(111.8,89.8),(127.8,89.8),(127.8,91.6),(111.8,91.6)],[k.F_Cu],footprints=True)
k.SaveBoard(str(OUT/'sp7021.kicad_pcb'),b)
(OUT/'placement-plan.json').write_text(json.dumps({'positions':placed,'decoupling_anchors':anchors_out},indent=2)+'\n')
print('Candidate',OUT,'parts',len(F))
