#!/usr/bin/env python3
"""Vendor checked package pad coverage and project-local footprint dependencies."""
from pathlib import Path
import json,re,shutil
P=Path(__file__).resolve().parents[1];f=P/'footprints/SP7021.pretty';f.mkdir(parents=True,exist_ok=True)
def start(name,desc):return f'(footprint "{name}" (version 20241229) (generator "pcbnew") (layer "F.Cu") (attr smd) (descr "{desc}") (fp_text reference "REF**" (at 0 -13) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15)))) (fp_text value "{name}" (at 0 13) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))'
def rect(x1,y1,x2,y2,layer,width=.1):return f'(fp_rect (start {x1} {y1}) (end {x2} {y2}) (stroke (width {width}) (type default)) (fill none) (layer "{layer}"))'
def pad(n,x,y,w,h,layers='"F.Cu" "F.Paste" "F.Mask"'):return f'(pad "{n}" smd rect (at {x:.4f} {y:.4f}) (size {w} {h}) (layers {layers}))'
s=start('SP7021_LQFP176_EP','Sunplus 20x20mm LQFP176-EP; 0.4mm pitch; 9.3mm exposed GND pad 177. No via-in-pad. EP paste 60 percent nominal.')
s+=rect(-10,-10,10,10,'F.Fab')+rect(-11.5,-11.5,11.5,11.5,'F.CrtYd',.05)
for i in range(44):
 pos=round(-8.6+.4*i,4)
 s+=pad(i+1,-10.7,pos,1,.23)+pad(i+45,pos,10.7,.23,1)+pad(i+89,10.7,-pos,1,.23)+pad(i+133,-pos,-10.7,.23,1)
s+=pad(177,0,0,9.3,9.3,'"F.Cu" "F.Mask"')
for x in [-3.3,-1.1,1.1,3.3]:
 for y in [-3.3,-1.1,1.1,3.3]:s+=pad('',x,y,1.8,1.8,'"F.Paste"')
s+='(fp_poly (pts (xy -10.1 -9.8) (xy -9.5 -9.8) (xy -9.8 -9.2)) (stroke (width 0.1) (type default)) (fill solid) (layer "F.SilkS"))'
s+=')';(f/'SP7021_LQFP176_EP.kicad_mod').write_text(s+'\n')
s=start('WE_LHMI_7030','Wurth 74437346047 and 74437346022 rev003; recommended 2.95x3.5 lands, 8.4mm outer span; no vias/traces between lands.')
s+=rect(-3.65,-3.3,3.65,3.3,'F.Fab')+rect(-4.45,-3.8,4.45,3.8,'F.CrtYd',.05)
s+=pad(1,-2.725,0,2.95,3.5)+pad(2,2.725,0,2.95,3.5)
s+='(zone (net 0) (net_name "") (layers "F.Cu") (hatch edge 0.5) (connect_pads (clearance 0)) (min_thickness 0.25) (keepout (tracks not_allowed) (vias not_allowed) (pads allowed) (copperpour allowed) (footprints allowed)) (polygon (pts (xy -1.25 -3.3) (xy 1.25 -3.3) (xy 1.25 3.3) (xy -1.25 3.3))))'
s+=')';(f/'WE_LHMI_7030.kicad_mod').write_text(s+'\n')
# Package all standard footprint dependencies locally, preserving library nicknames.
parts=json.loads((P/'review/design.json').read_text());libs={'SP7021'}
for part in parts:
 fp=part['footprint']
 if not fp or fp.startswith('SP7021:'):continue
 lib,name=fp.split(':');libs.add(lib);src=Path('/usr/share/kicad/footprints')/(lib+'.pretty')/(name+'.kicad_mod');assert src.exists(),src
 dest=P/'footprints'/(lib+'.pretty');dest.mkdir(exist_ok=True);shutil.copyfile(src,dest/src.name)
# Board-only mounting holes are portable dependencies too.
lib='MountingHole';libs.add(lib);dest=P/'footprints'/(lib+'.pretty');dest.mkdir(exist_ok=True)
shutil.copyfile('/usr/share/kicad/footprints/MountingHole.pretty/MountingHole_2.7mm_M2.5.kicad_mod',dest/'MountingHole_2.7mm_M2.5.kicad_mod')
(P/'fp-lib-table').write_text('(fp_lib_table (version 7)\n'+''.join(f'(lib (name "{lib}") (type "KiCad") (uri "${{KIPRJMOD}}/footprints/{lib}.pretty") (options "") (descr "Project-local dependency"))\n' for lib in sorted(libs))+')\n')
errors=[]
for part in parts:
 if part['ref'].startswith('#'):continue
 lib,name=part['footprint'].split(':');path=P/'footprints'/(lib+'.pretty')/(name+'.kicad_mod')
 if not path.exists():errors.append((part['ref'],'missing footprint',str(path)));continue
 pads=set(re.findall(r'\(pad\s+"([^"]+)"',path.read_text()));pins={n for n,name,t in part['pins']}
 if pins!=pads:errors.append((part['ref'],'pin/pad coverage',sorted(pins-pads),sorted(pads-pins)))
(P/'review/footprint-audit.json').write_text(json.dumps({'errors':errors,'physical_parts':len([p for p in parts if not p['ref'].startswith('#')])},indent=2)+'\n')
print('Footprint audit:',errors or 'PASS')
