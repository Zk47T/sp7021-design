#!/usr/bin/env python3
"""Make placement review models local; Wurth model is a dimensioned envelope."""
from pathlib import Path
import re,shutil,json
P=Path(__file__).resolve().parents[1];M=P/'3dmodels';M.mkdir(exist_ok=True);missing=[]
for f in (P/'footprints').rglob('*.kicad_mod'):
 s=f.read_text()
 def local(m):
  src=Path('/usr/share/kicad/3dmodels')/m[1];dst=M/src.name
  if not src.exists():
   if src.name=='Fuse_1812_4532Metric.step':
    name='Fuse_1812-envelope.wrl';(M/name).write_text('#VRML V2.0 utf8\nTransform { translation 0 0 0.23622 children [ Shape { appearance Appearance { material Material { diffuseColor 0.32 0.25 0.12 } } geometry Box { size 1.77165 1.25984 0.47244 } } ] }\n');return '(model \"${KIPRJMOD}/3dmodels/'+name+'\"'
   if f.stem=='Texas_X2QFN-12_1.6x1.6mm_P0.4mm':
    return '(model \"${KIPRJMOD}/3dmodels/TUSB320-envelope.wrl\"'
   if f.stem=='WQFN-28-1EP_4x4mm_P0.4mm_EP2.7x2.7mm':
    name='CH347F-QFN28-envelope.wrl'
    (M/name).write_text('#VRML V2.0 utf8\nTransform { translation 0 0 0.1476 children [ Shape { appearance Appearance { material Material { diffuseColor 0.10 0.11 0.12 } } geometry Box { size 1.5748 1.5748 0.2953 } } ] }\n')
    return '(model "${KIPRJMOD}/3dmodels/'+name+'"'
   missing.append(str(src));return m[0]
  shutil.copy2(src,dst);return '(model "${KIPRJMOD}/3dmodels/'+src.name+'"'
 s=re.sub(r'\(model "\$\{KICAD\d+_3DMODEL_DIR\}/([^"]+)"',local,s)
 if f.stem=='SP7021_LQFP176_EP' and '(model' not in s:
  name='LQFP-176_20x20mm_P0.4mm.step';shutil.copy2(Path('/usr/share/kicad/3dmodels/Package_QFP.3dshapes')/name,M/name)
  s=s.rstrip()[:-1]+'(model "${KIPRJMOD}/3dmodels/'+name+'" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0))))\n'
 if f.stem=='WE_LHMI_7030' and '(model' not in s:
  # Visible envelope only, 7.3x6.6x3mm; no false claim of supplier mechanical STEP.
  (M/'WE_LHMI_7030-envelope.wrl').write_text('#VRML V2.0 utf8\nTransform { translation 0 0 '+str(1.5/2.54)+' children [ Shape { appearance Appearance { material Material { diffuseColor 0.16 0.17 0.18 } } geometry Box { size '+ ' '.join(str(v/2.54) for v in [7.3,6.6,3])+' } } ] }\n')
  s=s.rstrip()[:-1]+'(model "${KIPRJMOD}/3dmodels/WE_LHMI_7030-envelope.wrl" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0))))\n'
 f.write_text(s)
(P/'review/model-manifest.json').write_text(json.dumps({'missing':missing,'approximations':['F1 conservative 4.5x3.2x1.2mm envelope; supplier model unavailable.','U1 stock KiCad LQFP176 body/lead envelope; exact Sunplus EP height not represented.','L1/L2/L5/L6 dimensioned 7.3x6.6x3mm envelope, not supplier STEP.','U12 TUSB320 dimensioned 1.6x1.6mm envelope; no exposed leads visible.','U17 CH347F 4x4x0.75mm body envelope; pad drawing is the assembly reference.','USB-C supplier STEP reused from the owner CH347 reference, filename preserves LCSC C165948 provenance.']},indent=2)+'\n')
assert not missing,missing
