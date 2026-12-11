"""Native schematic drawing primitives; adapted from existing local KiCad writer."""
from pathlib import Path
from collections import defaultdict,Counter
import json,uuid,math,re
NS=uuid.UUID('80bfa759-c15a-45d6-9a34-43b635326bdf')
PROJECT='sp7021'
def uid(s):return str(uuid.uuid5(NS,str(s)))
def q(s):return json.dumps(str(s),ensure_ascii=False)
def f(v):return f'{v:.4f}'.rstrip('0').rstrip('.') if isinstance(v,float) else str(v)
def snap(x):return round(round(x/1.27)*1.27,4)
def pt(p):return ' '.join(f(x) for x in p)
def effects(size=1.27,align='',hide=False,bold=False):
 return f'(effects (font (size {size} {size})'+(' (bold yes)' if bold else '')+')'+(f' (justify {align})' if align else '')+(' (hide yes)' if hide else '')+')'
def prop(k,v,x,y,hide=False,size=1.27,align=''):
 return f'(property {q(k)} {q(v)} (at {f(x)} {f(y)} 0) '+effects(size,align,hide)+')'
def poly(points,width=.254):
 return '(polyline (pts '+''.join('(xy '+pt((x,-y))+')' for x,y in points)+f') (stroke (width {width}) (type default)) (fill (type none)))'
def rect(x1,y1,x2,y2):
 return f'(rectangle (start {f(x1)} {f(-y1)}) (end {f(x2)} {f(-y2)}) (stroke (width 0.254) (type default)) (fill (type none)))'
def circle(x,y,r):return f'(circle (center {f(x)} {f(-y)}) (radius {r}) (stroke (width 0.254) (type default)) (fill (type none)))'
def pretty(s):
 tokens=re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+',s);i=0
 def node():
  nonlocal i
  assert tokens[i]=='(';i+=1;items=[]
  while tokens[i]!=')':
   if tokens[i]=='(':items.append(node())
   else:items.append(tokens[i]);i+=1
  i+=1;return items
 def out(n,d=0):
  if all(isinstance(a,str) for a in n):return '('+' '.join(n)+')'
  atoms=[];j=0
  while j<len(n) and isinstance(n[j],str):atoms.append(n[j]);j+=1
  return '('+' '.join(atoms)+''.join('\n'+'  '*(d+1)+(out(x,d+1) if isinstance(x,list) else x) for x in n[j:])+')'
 return out(node())+'\n'
POWER={'GND','3V3','VSYS','VBUS','DVDD','ADC_AVDD','VREG_AVDD'}

class Drawing:
 def __init__(self,folder,parts):
  self.folder=folder;self.parts={c['ref']:c for c in parts};self.styles=defaultdict(dict);self.sheets=[];self.placed=defaultdict(list);self.pinpage={};self.graph=[];self.notes=[];self.pwrnum=0
 def box(self,ref,left=(),right=(),top=(),bottom=(),width=35.56,height=None,step=5.08,unit=1,caption='',special=None):
  def seq(a):return list(a.items()) if isinstance(a,dict) else [(str(n),None) for n in a]
  left,right,top,bottom=map(seq,[left,right,top,bottom]);h=height or max(15.24,math.ceil((max(len(left),len(right))-1)*step/2.54+6)*2.54)
  pins={}
  for side,rows in [('L',left),('R',right),('T',top),('B',bottom)]:
   for i,(num,pos) in enumerate(rows):
    offset=pos if pos is not None else (i-(len(rows)-1)/2)*step
    if side=='L':a=(-width/2-5.08,offset,0)
    elif side=='R':a=(width/2+5.08,offset,180)
    elif side=='T':a=(offset,-h/2-5.08,270)
    else:a=(offset,h/2+5.08,90)
    pins[str(num)]=a
  self.styles[ref][unit]={'pins':pins,'width':width,'height':h,'caption':caption,'special':special,'shape':rect(-width/2,-h/2,width/2,h/2)}
 def passive(self,ref,vertical=False,flip=False):
  kind='SW' if ref.startswith('SW') else ref[0];shape=''
  if kind=='R':shape=rect(-2.54,-1.016,2.54,1.016)
  elif kind=='C':shape=poly([(-2.54,0),(-1.016,0)])+poly([(1.016,0),(2.54,0)])+poly([(-1.016,-2.54),(-1.016,2.54)])+poly([(1.016,-2.54),(1.016,2.54)])
  elif kind=='L':
   for i in range(4):
    x=-2.54+i*1.27
    shape+=f'(arc (start {f(x)} 0) (mid {f(x+.635)} 0.889) (end {f(x+1.27)} 0) (stroke (width 0.254) (type default)) (fill (type none)))'
  elif kind=='D':shape=poly([(-1.27,-1.905),(-1.27,1.905)])+poly([(1.27,-1.905),(-1.27,0),(1.27,1.905),(1.27,-1.905)])+poly([(-2.54,0),(-1.27,0)])+poly([(1.27,0),(2.54,0)])
  elif kind=='SW':shape=circle(-1.905,0,.635)+circle(1.905,0,.635)+poly([(-2.54,0),(-1.905,0)])+poly([(1.905,0),(2.54,0)])+poly([(-1.905,-1.905),(1.905,-1.905)])+poly([(0,-1.905),(0,-3.175)])
  elif kind=='J':shape=circle(-1.905,0,.635)+circle(1.905,0,.635)+poly([(-2.54,0),(-1.905,0)])+poly([(1.905,0),(2.54,0)])+poly([(-1.905,-1.27),(1.905,-1.27)])
  elif kind=='F':shape=rect(-2.54,-1.27,2.54,1.27)+poly([(-2.54,0),(2.54,0)])
  else:raise ValueError(ref)
  # Rotate whole library primitive and terminals for vertical parts; instance stays at 0 degrees.
  if vertical:
   def rot(m):
    x,y=float(m[2]),float(m[3]);return '('+m[1]+' '+f(y)+' '+f(-x)+')'
   shape=re.sub(r'\((start|end|mid|xy|center) (-?[\d.]+) (-?[\d.]+)\)',rot,shape)
  pins={'1':(0,-5.08,270),'2':(0,5.08,90)} if vertical else {'1':(-5.08,0,0),'2':(5.08,0,180)}
  if flip:
   pins={'1':pins['2'],'2':pins['1']}
   # SP7021 2350: turn the graphic with the pins, so a flipped diode/LED still points from pad 2 (A) to pad 1 (K).
   shape=re.sub(r'\((start|end|mid|xy|center) (-?[\d.]+) (-?[\d.]+)\)',lambda m:'('+m[1]+' '+f(-float(m[2]))+' '+f(-float(m[3]))+')',shape)
  self.styles[ref][1]={'pins':pins,'width':5.08,'height':5.08,'caption':'','shape':shape,'passive':True,'vertical':vertical}
 def mos(self,ref,pmos=False):
  self.styles[ref][1]={'pins':{'1':(-7.62,0,0),'2':(2.54,7.62,90),'3':(2.54,-7.62,270)},'width':7.62,'height':10.16,'caption':'','mos':True,'shape':poly([(-2.54,0),(-1.27,0)])+poly([(-1.27,-2.54),(-1.27,2.54)])+poly([(0,-2.54),(0,-1.27)])+poly([(0,-.635),(0,.635)])+poly([(0,1.27),(0,2.54)])+poly([(0,-2.54),(2.54,-2.54),(2.54,-5.08)])+poly([(0,2.54),(2.54,2.54),(2.54,5.08)])+poly([(0,0),(2.54,0),(2.54,2.54)])+poly([(1.27,0),(0,-.635),(0,.635),(1.27,0)] if pmos else [(0,0),(1.27,-.635),(1.27,.635),(0,0)])}
 def sheet(self,name,title,subtitle):
  s=Sheet(self,name,title,subtitle,len(self.sheets)+1);self.sheets.append(s);return s
 def symbol(self,ref):
  c=self.parts[ref];name=ref.replace('#','');power=ref.startswith('#')
  t=f'(symbol {q("SP7021:"+name)} (pin_names (offset 1.016)) (in_bom yes) (on_board yes) '+prop('Reference',re.sub('[0-9]','',ref),0,0)+prop('Value',c['value'],0,0)
  if all(st.get('passive') for st in self.styles[ref].values()) or power:t+='(pin_numbers (hide yes))'
  for un,st in sorted(self.styles[ref].items()):
   t+=f'(symbol {q(name+"_"+str(un)+"_0")} '+st['shape']+')'
   t+=f'(symbol {q(name+"_"+str(un)+"_1")}'
   for num,(x,y,angle) in st['pins'].items():
    _,pname,typ=next(p for p in c['pins'] if p[0]==num)
    plen=2.54 if st.get('passive') or st.get('mos') else 5.08
    if power:plen=0
    if st.get('passive') or ref.startswith('Y'):pname='~'
    t+=f'(pin {typ} line (at {f(x)} {f(-y)} {angle}) (length {plen}) (name {q(pname)} {effects(1.27)}) (number {q(num)} {effects(1.016)}))'
   if st['caption']:t+=f'(text {q(st["caption"])} (at 0 0 0) {effects(1.27)})'
   t+=')'
  return t+')'
 def finish(self):
  for ref,c in self.parts.items():
   expected={p[0] for p in c['pins']};got=[]
   for unit in self.styles[ref].values():got+=list(unit['pins'])
   assert set(got)==expected and len(got)==len(expected),(ref,'missing/repeated physical pins',expected-set(got),Counter(got))
   assert len(self.placed[ref])==len(self.styles[ref]),(ref,'missing/duplicate units',self.placed[ref])
  for ref,units in self.styles.items():
   for un,st in units.items():
    loc=next(a for a in self.placed[ref] if a['unit']==un);x,y=loc['x'],loc['y']
    st['pins']={num:(round(snap(x+dx)-snap(x),4),round(snap(y+dy)-snap(y),4),a) for num,(dx,dy,a) in st['pins'].items()}
  for s in self.sheets:s.finish()
  definitions={ref:self.symbol(ref) for ref in self.parts}
  definitions['GND']=ground_definition()
  for s in self.sheets:s.save(definitions)
  library='(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor") '+''.join(v.replace('"SP7021:','"',1) for v in definitions.values())+')'
  (self.folder/'SP7021.kicad_sym').write_text(pretty(library))
  (self.folder/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "SP7021") (type "KiCad") (uri "${KIPRJMOD}/SP7021.kicad_sym") (options "") (descr "SP7021 functional symbols and conventional passives")))\n')
  (self.folder/'review/layout.json').write_text(json.dumps({'sheets':[s.report() for s in self.sheets],'placed_units':dict(self.placed)},indent=2)+'\n')
  # Root sheet contains power circuitry.

def header(title,u):return f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {u}) (paper "A2") (title_block (title {q(title)}) (date "2026-12-11") (rev "A3") (company "SP7021-IF minimal boot board | engineering review"))'
def drawtext(t,x,y,size=1.27,bold=False):return f'(text {q(t)} (at {f(x)} {f(y)} 0) '+effects(size,'left top',bold=bold)+f' (uuid {uid((t,x,y))}))'

class Sheet:
 def __init__(self,d,name,title,subtitle,number):
  self.d=d;self.name=name;self.title=title;self.number=number;self.elements=[];self.refs=[];self.pins={};self.segments=[];self.labels=[];self.boxes=[];self.nc=[];self.grounds=[];self.texts=[]
  self.text(title.upper(),15.24,12.7,3.3,True);self.text(subtitle,15.24,22.86,1.27)
 def text(self,t,x,y,size=1.27,bold=False):
  self.elements.append(drawtext(t,x,y,size,bold));self.texts.append({'text':t,'x':x,'y':y,'size':size})
 def section(self,t,x,y):self.text(t,x,y,2.0,True)
 def place(self,ref,x,y,unit=1,vertical=None,value=None,flip=False,compact=False,fields=None):
  c=self.d.parts[ref]
  if value is None and (ref.startswith(('C','L'))):value=c['value'].split(' / ')[0].replace('60R@100MHz','60R')
  if vertical is not None:self.d.passive(ref,vertical,flip=flip)
  st=self.d.styles[ref][unit];self.refs.append(ref);self.d.placed[ref].append({'sheet':self.name,'unit':unit,'x':x,'y':y});key=f'{ref}:{unit}'
  t=f'(symbol (lib_id {q("SP7021:"+ref.replace("#",""))}) (at {f(snap(x))} {f(snap(y))} 0) (unit {unit}) (in_bom {"no" if ref.startswith("#") or c.get("bare_pad",False) else "yes"}) (on_board {"no" if ref.startswith("#") else "yes"}) (dnp {"yes" if c["dnp"] else "no"}) (uuid {uid(key)})'
  if st.get('passive') and st.get('vertical'):
   rx,ry=x+3.81,y-2.54;vx,vy=x+3.81,y;align='left'
  elif st.get('mos'):
   rx,ry=x+7.62,y-2.54;vx,vy=x+7.62,y;align='left'
  else:rx,ry=x-st['width']/2,y-st['height']/2-6.35;vx,vy=rx,ry+2.54;align='left'
  if not st.get('passive') and any(a==270 for _,_,a in st['pins'].values()):
   rx,ry=x-st['width']/2,y-st['height']/2-17.78;vx,vy=rx,ry+2.54;align='left'
  if fields:rx,ry=fields;vx,vy=rx,ry+2.54;align='left'
  valign=align
  if compact:rx,ry=x-3.81,y-2.54;vx,vy=x+3.81,y-2.54;align='right';valign='left'
  hide=ref.startswith('#')
  t+=prop('Reference',ref,rx,ry,hide,1.27,align)+prop('Value',value or c['value'],vx,vy,hide,1.016,valign)
  # Display shortening must never change the BOM value.
  if value:
   t=t.replace(prop('Value',value,vx,vy,hide,1.016,align),prop('Value',c['value'],vx,vy,True,1.016,align))
   self.text(value,vx,vy-0.5,1.016)
  t+=prop('MPN',c.get('mpn',''),x,y,True)+prop('Footprint',c['footprint'],x,y,True)+prop('Datasheet',c['source'],x,y,True)+prop('Review',c['note'],x,y,True)
  for num,(dx,dy,a) in st['pins'].items():
   p=(round(x+dx,4),round(y+dy,4));self.pins[(ref,num)]={'point':p,'angle':a,'net':c['nets'][num]};self.d.pinpage[(ref,num)]=self.name
   t+=f'(pin {q(num)} (uuid {uid(ref+"pin"+num)}))'
  t+=f'(instances (project "{PROJECT}" (path "/{uid("root")}{"" if self.name==PROJECT else "/"+uid(self.name)}" (reference {q(ref)}) (unit {unit})))))'
  self.elements.append(t)
  self.boxes.append({'ref':ref,'unit':unit,'bounds':[snap(x)-st['width']/2,snap(y)-st['height']/2,snap(x)+st['width']/2,snap(y)+st['height']/2]})
  if c['dnp']:self.text('DNP',x+4 if st.get('vertical') else x-2,y+4,1.1,True)
  return ref
 def pin(self,ref,num):return self.pins[(ref,str(num))]['point']
 def net(self,ref,num):return self.pins[(ref,str(num))]['net']
 def wire(self,net,*points):
  assert net is not None
  for a,b in zip(points,points[1:]):
   a,b=tuple(round(float(x),4) for x in a),tuple(round(float(x),4) for x in b)
   if getattr(self,'snapped',False):a,b=tuple(map(snap,a)),tuple(map(snap,b))
   if a==b:continue
   assert a[0]==b[0] or a[1]==b[1],('diagonal',net,a,b)
   self.segments.append((net,a,b))
 def join(self,ref,pin,ref2,pin2,via=()):
  assert self.net(ref,pin)==self.net(ref2,pin2),(ref,pin,ref2,pin2,self.net(ref,pin),self.net(ref2,pin2))
  self.wire(self.net(ref,pin),self.pin(ref,pin),*via,self.pin(ref2,pin2))
 def tag(self,net,x,y,side='left',global_=False):
  self.labels.append({'net':net,'point':(snap(x),snap(y)) if getattr(self,'snapped',False) else (round(x,4),round(y,4)),'side':side,'global':global_})
 def port(self,ref,pin,side=None,length=12.7):
  pin=str(pin);p=self.pins[(ref,pin)];x,y=p['point'];net=p['net'];a=p['angle']
  if net is None:return
  if net=='GND':
   # SP7021 2350: side pins get a short stub and a ground symbol turned outwards, clear of the neighbouring pins.
   if a in [0,180]:xx=x+(-2.54 if a==0 else 2.54);self.wire(net,(x,y),(xx,y));self.gnd(xx,y,'ground_left' if a==0 else 'ground_right')
   else:self.wire(net,(x,y),(x,y+3.81));self.gnd(x,y+3.81)
   return
  dx,dy={0:(-length,0),180:(length,0),270:(0,-7.62),90:(0,7.62)}[a];e=(x+dx,y+dy)
  self.wire(net,(x,y),e);self.tag(net,*e,side or ('left' if a in [0,270] else 'right'),True)
 def gnd(self,x,y,side='ground'):
  self.tag('GND',x,y,side,True);self.grounds.append((x,y))
 def rail(self,net,x1,x2,y,points=(),ground=False):
  self.wire(net,(x1,y),(x2,y))
  for p in points:self.wire(net,p,(p[0],y))
  if ground:self.gnd(x1,y)
  else:self.tag(net,x1,y,'left',True)
 def capbank(self,refs,x,y,net,spacing=17.78,owners=()):
  for i,ref in enumerate(refs):
   xx=x+i*spacing;self.place(ref,xx,y,vertical=True)
   if owners:self.text(owners[i],xx-3.81,y+17.78,1.016)
  self.rail(net,x-5.08,x+(len(refs)-1)*spacing,y-10.16,[self.pin(r,1) for r in refs])
  self.rail('GND',x,x+(len(refs)-1)*spacing,y+8.89,[self.pin(r,2) for r in refs],True)
 def pull(self,ref,x,y,signal,rail='MCU_3V3',up=True):
  c=self.d.parts[ref];other=next(v for v in c['nets'].values() if v!=signal)
  top=other if other!='GND' else signal
  self.d.passive(ref,True,flip=c['nets']['1']!=top);self.place(ref,x,y)
  for num,n in c['nets'].items():
   if n==signal:continue
   xx,yy=self.pin(ref,num);e=(xx,yy+3.81 if n=='GND' else yy-5.08)
   self.wire(n,(xx,yy),e)
   if n=='GND':self.gnd(*e)
   else:self.tag(n,*e,'left',True)
  return self.pin(ref,next(k for k,v in c['nets'].items() if v==signal))
 def attach(self,ref,num,point):
  p=self.pin(ref,num);n=self.net(ref,num)
  mid=round((p[0]+point[0])/2,4)
  self.wire(n,p,(mid,p[1]),(mid,point[1]),point)
 def bias(self,ref,x,y,signal=None):
  c=self.d.parts[ref];signal=signal or next(v for v in c['nets'].values() if v not in POWER)
  p=self.pull(ref,x,y,signal);self.wire(signal,p,(p[0]-5.08,p[1]));self.tag(signal,p[0]-5.08,p[1],'left',True)
 def ground_pins(self,ref,nums,y=None):
  ps=[self.pin(ref,n) for n in nums];y=y if y is not None else max(p[1] for p in ps)+3.81
  self.rail('GND',min(p[0] for p in ps),max(p[0] for p in ps),y,ps,True)
 def finish(self):
  # Snap electrical geometry onto the conventional 50mil connection grid.
  self.segments=[(n,tuple(map(snap,a)),tuple(map(snap,b))) for n,a,b in self.segments if tuple(map(snap,a))!=tuple(map(snap,b))]
  for p in self.pins.values():p['point']=tuple(map(snap,p['point']))
  for l in self.labels:l['point']=tuple(map(snap,l['point']))
  # Merge overlapping collinear runs, eliminating duplicate wire fragments.
  runs=defaultdict(list)
  for n,a,b in self.segments:
   horizontal=a[1]==b[1];runs[n,horizontal,a[1] if horizontal else a[0]].append(sorted([a[0] if horizontal else a[1],b[0] if horizontal else b[1]]))
  self.segments=[]
  for (n,h,k),intervals in runs.items():
   merged=[]
   for a,b in sorted(intervals):
    if merged and a<=merged[-1][1]:merged[-1][1]=max(b,merged[-1][1])
    else:merged.append([a,b])
   for a,b in merged:self.segments.append((n,(a,k) if h else (k,a),(b,k) if h else (k,b)))
  self.snapped=True
  # Add explicit NC markers and only boundary stubs to otherwise unconnected IC pins.
  def on(p,a,b):return (a[0]==b[0]==p[0] and min(a[1],b[1])<=p[1]<=max(a[1],b[1])) or (a[1]==b[1]==p[1] and min(a[0],b[0])<=p[0]<=max(a[0],b[0]))
  bundles=defaultdict(list)
  for (ref,num),p in self.pins.items():
   if (p['net']=='GND' and p['angle']==90) or (p['net'] in POWER and p['net']!='GND' and p['angle']==270):
    if not any(n==p['net'] and on(p['point'],a,b) for n,a,b in self.segments):bundles[(ref,p['net'],p['angle'],p['point'][1])].append(p['point'])
  for (ref,net,angle,y),ps in bundles.items():
   if len(ps)>1:self.rail(net,min(p[0] for p in ps),max(p[0] for p in ps),y+(3.81 if angle==90 else -7.62),ps,net=='GND')
  for (ref,num),p in list(self.pins.items()):
   if p['net'] is None:
    self.elements.append(f'(no_connect (at {pt(p["point"])}) (uuid {uid((self.name,ref,num,"nc"))}))');self.nc.append((ref,num));continue
   if any(l['net']==p['net'] and l['point']==p['point'] for l in self.labels):continue
   if not any(n==p['net'] and on(p['point'],a,b) for n,a,b in self.segments):self.port(ref,num)
  # A point-to-segment contact of different nets is always an error; crossings are allowed without a dot.
  conflicts=[]
  for i,(n,a,b) in enumerate(self.segments):
   for m,c,e in self.segments[:i]:
    if n!=m and (any(on(p,c,e) for p in [a,b]) or any(on(p,a,b) for p in [c,e])):conflicts.append((n,m,a,b,c,e))
  if conflicts:raise ValueError(('wire contact of different nets',self.name,conflicts[:12]))
  # Label each electrically separate wire island once. External connections use explicit ports.
  for net in sorted({n for n,_,_ in self.segments}):
   seg=[(a,b) for n,a,b in self.segments if n==net];groups=[]
   for a,b in seg:
    hits=[g for g in groups if any(on(a,c,e) or on(b,c,e) or on(c,a,b) or on(e,a,b) for c,e in g)]
    merged=[(a,b)]
    for g in hits:merged+=g;groups.remove(g)
    groups.append(merged)
   for group in groups:
    if any(l['net']==net and any(on(l['point'],a,b) for a,b in group) for l in self.labels):continue
    horizontal=[(a,b) for a,b in group if a[1]==b[1]]
    a,b=max(horizontal or group,key=lambda v:abs(v[0][0]-v[1][0])+abs(v[0][1]-v[1][1]))
    x,y=(min(a[0],b[0])+1.27,a[1]) if horizontal else a
    cross=len({self.d.pinpage[(r,p)] for r,c in self.d.parts.items() for p,n in c['nets'].items() if n==net})>1
    self.tag(net,x,y,'right' if cross else 'local',cross)
  # KiCad requires a wire endpoint at a symbol pin (including ground-symbol anchors).
  anchors=[p['point'] for p in self.pins.values()]+[l['point'] for l in self.labels]
  split=[]
  for n,a,b in self.segments:
   ps=sorted(set([a,b]+[p for p in anchors if on(p,a,b)]))
   split.extend((n,c,e) for c,e in zip(ps,ps[1:]))
  self.segments=split
  # Wires and junctions. Same-net endpoints on a run receive an explicit dot.
  junctions=set();seen=set()
  for n,a,b in self.segments:
   edge=(n,*sorted([a,b]))
   if edge in seen:continue
   seen.add(edge);self.elements.append(f'(wire (pts (xy {pt(a)}) (xy {pt(b)})) (stroke (width 0) (type default)) (uuid {uid((self.name,edge))}))')
   for m,c,e in self.segments:
    if n!=m or (a,b)==(c,e):continue
    for p in [a,b]:
     if p not in [c,e] and on(p,c,e):junctions.add(p)
  degrees=Counter(p for _,a,b in self.segments for p in [a,b])
  for info in self.pins.values():
   if info['net'] is not None and info['point'] in degrees:degrees[info['point']]+=1
  junctions.update(p for p,count in degrees.items() if count>=3)
  for p in junctions:self.elements.append(f'(junction (at {pt(p)}) (diameter 0) (color 0 0 0 0) (uuid {uid((self.name,p,"junction"))}))')
  # A compact global GND symbol made of geometry + invisible label keeps the real net explicit.
  for i,l in enumerate(self.labels):
   net=l['net'];x,y=l['point'];side=l['side']
   cross=len({self.d.pinpage[(r,p)] for r,c in self.d.parts.items() for p,n in c['nets'].items() if n==net})>1
   l['global']=cross
   if net=='GND':
    ref=f'#PWR{self.number:02d}{i:03d}'
    self.elements.append(f'(symbol (lib_id "SP7021:GND") (at {x} {y} {dict(ground=0,ground_left=270,ground_right=90).get(side,0)}) (unit 1) (in_bom no) (on_board no) (dnp no) (uuid {uid(ref)}) '+prop('Reference',ref,x,y,True)+prop('Value','GND',x,y+5.08,True)+f'(pin "1" (uuid {uid(ref+"pin")})) (instances (project "{PROJECT}" (path "/{uid("root")}{"" if self.name==PROJECT else "/"+uid(self.name)}" (reference "{ref}") (unit 1)))))')
   elif l['global']:
    angle=180 if side=='left' else 0
    self.elements.append(f'(global_label {q(net)} (shape bidirectional) (at {x} {y} {angle}) '+effects(1.016,'right' if side=='left' else 'left')+f' (uuid {uid((self.name,"label",i))}) '+prop('Intersheetrefs','${INTERSHEET_REFS}',x,y,True)+')')
   else:self.elements.append(f'(label {q(net)} (at {x} {y} 0) '+effects(1.016,'left bottom')+f' (uuid {uid((self.name,"label",i))}))')
 def save(self,defs):
  s=header(self.title,(uid("root") if self.name==PROJECT else uid(self.name)))+'(lib_symbols '+''.join(defs[r] for r in dict.fromkeys(self.refs))+defs['GND']+')'+''.join(self.elements)+')'
  self.d.folder.joinpath(self.name+'.kicad_sch').write_text(pretty(s))
 def report(self):return {'name':self.name,'title':self.title,'number':self.number,'component_units':len(self.refs),'wire_segments':len(self.segments),'global_labels':sum(l['global'] for l in self.labels),'local_labels':sum(not l['global'] for l in self.labels),'bodies':self.boxes,'notes':self.texts,'wire_segments_geometry':self.segments}

def ground_definition():
 return '(symbol "SP7021:GND" (power) (pin_numbers (hide yes)) (pin_names (offset 0) (hide yes)) (in_bom no) (on_board no) '+prop('Reference','#PWR',0,0,True)+prop('Value','GND',0,5.08,True)+'(symbol "GND_0_1" '+poly([(0,0),(0,1.27)])+poly([(-2.54,1.27),(2.54,1.27)])+poly([(-1.778,2.54),(1.778,2.54)])+poly([(-.762,3.81),(.762,3.81)])+') (symbol "GND_1_1" (pin power_in line (at 0 0 90) (length 0) (name "GND" '+effects(1.27)+') (number "1" '+effects(1.27)+'))))'
