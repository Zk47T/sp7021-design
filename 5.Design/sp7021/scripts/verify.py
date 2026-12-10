#!/usr/bin/env python3
"""Check native KiCad output, including independent critical-pin assertions."""
from pathlib import Path
import json,xml.etree.ElementTree as ET,hashlib
P=Path(__file__).resolve().parents[1]
parts=json.loads((P/'review/design.json').read_text())
root=ET.parse(P/'review/sp7021.net.xml').getroot(); actual={}; errors=[]
# Distinct hierarchical nets must not be hidden by basename normalization.
named_domains={}
for net in root.findall('./nets/net'):
 name=net.attrib['name'];base=name.split('/')[-1]
 if not base.startswith('unconnected-'):named_domains.setdefault(base,set()).add(name)
for base,domains in named_domains.items():
 if len(domains)>1:errors.append(f'Split same-name net {base}: {sorted(domains)}')
for net in root.findall('./nets/net'):
 name=net.attrib['name'].split('/')[-1]
 for node in net.findall('node'):
  k=(node.attrib['ref'],node.attrib['pin'])
  if k in actual:errors.append(f'Duplicate native pin {k}')
  actual[k]=name
for c in parts:
 if c['ref'].startswith('#'):continue
 for pin,name,typ in c['pins']:
  k=(c['ref'],pin);want=c['nets'][pin];got=actual.get(k)
  if want is None:
   if got is None or not got.startswith('unconnected-'):errors.append(f'NC mismatch {k}: {got}')
  elif got!=want:errors.append(f'Net mismatch {k}: {got} != {want}')
# Native instance fields can become stale if edited after a symbol is placed.
comps={c.get('ref'):c for c in root.findall('./components/comp')}
for c in parts:
 if c['ref'].startswith('#'):continue
 nc=comps[c['ref']]
 for key,want in [('footprint',c['footprint']),('value',c['value'])]:
  if nc.findtext(key)!=want:errors.append(f"Native {key} mismatch {c['ref']}: {nc.findtext(key)} != {want}")
 mpn=nc.find("./fields/field[@name='MPN']")
 if (mpn.text or '')!=c['mpn']:errors.append(f"Native MPN mismatch {c['ref']}")
# Independently transcribed from Sunplus V3 schematic and package pin table.
critical={59:'DCDC09_VIN',60:'SW_CORE',58:'CORE_FB',61:'GND',167:'DCDC15_VIN',168:'SW_DDR',169:'GND',170:'GND',172:'DCDC12_DISABLED',177:'GND',159:'DDR_PHY_1V25',161:'DDR_PHY_1V25',163:'DDR_PLL_3V3',164:'DDR_VREF',165:'DDR_ZQ',173:'OTP_GND',98:'UART_TX',99:'UART_RX',102:'SWCLK',103:'SWDIO',112:'BOOT_MX2',113:'BOOT_MX6',116:'BOOT_MX3',117:'BOOT_MX4',118:'BOOT_MX5',119:'RESET_N',81:'SD_D1',82:'SD_D0',83:'SD_CLK',84:'SD_CMD',85:'SD_D3',86:'SD_D2',87:'SD_SEN',125:'USB_VBUS',126:'USB_ID',127:'USB_DM',128:'USB_DP'}
for pin,want in critical.items():
 if actual.get(('U1',str(pin)))!=want:errors.append(f'Critical SoC pin {pin}')
if {p for r,p in actual if r=='U1'}!={str(i) for i in range(1,178)}:errors.append('SoC does not have exactly 177 distinct pins')
# These paths must remain separate even if a net-label typo passes ERC.
for a,b in [('SW_CORE','CORE_RAW'),('SW_DDR','DDR_RAW'),('UART_ADAPTER_3V3','3V3'),('DDR_PHY_1V25','DDR_PHY_1V5')]:
 if not all(x in actual.values() for x in (a,b)):errors.append(f'Missing separate domains {a}, {b}')
# Passive connectivity sanity checks in the native graph.
byref={c['ref']:c for c in parts}
def joins(kind,a,b):
 return [r for r in byref if r.startswith(kind) and {n for (ref,p),n in actual.items() if ref==r}=={a,b}]
for kind,a,b in [('R','OTP_GND','GND'),('L','SW_CORE','CORE_RAW'),('L','SW_DDR','DDR_RAW'),('L','1V25','DDR_PHY_1V25'),('R','SD_CLK','SD_CLK_CARD')]:
 if not joins(kind,a,b):errors.append(f'Missing {kind} path: {a}/{b}')
for net,rail in [('BOOT_MX2','AO_3V3'),('BOOT_MX3','AO_3V3'),('BOOT_MX4','AO_3V3'),('BOOT_MX5','GND'),('BOOT_MX6','GND')]:
 rs=joins('R',net,rail)
 if len(rs)!=1 or byref[rs[0]]['value']!='10k':errors.append(f'Default boot pull {net}')
fp=json.loads((P/'review/footprint-audit.json').read_text())
errors+=fp['errors']
if fp['physical_parts'] != len([p for p in parts if not p['ref'].startswith('#')]):errors.append('Stale footprint audit part count')
erc=(P/'review/erc.rpt').read_text()
if 'ERC messages: 0  Errors 0  Warnings 0' not in erc:errors.append('ERC not clean')
# Feedback extremes: regulator reference +/-1%, each resistor +/-0.1%.
vmin=.8*.99*(1+34800*.999/(62000*1.001));vmax=.8*1.01*(1+34800*1.001/(62000*.999))
report={'result':'FAIL' if errors else 'PASS','errors':errors,'physical_parts':fp['physical_parts'],'soc_package_pins':177,'critical_pins_independently_asserted':len(critical),'erc_errors':0,'erc_warnings':0,'peripheral_setpoint_V':.8*(1+34800/62000),'peripheral_reference_and_resistor_extremes_V':[vmin,vmax],'usb_boot_high_V_nominal':3.3*10000/11000,'limitations':['Static connectivity and pin coverage only; no operating hardware test.','Voltage-limit conflict requires applicable silicon documentation.','Placement reviewed separately; no routed signal-integrity or thermal signoff.','Native pcbnew footprint loading succeeded with three KiCad enum initialization assertions on stderr.']}
(P/'review/verification.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
files=list(P.glob('*.kicad_sch'))+[P/'SP7021.kicad_sym',P/'sp7021.kicad_pcb',P/'review/sp7021-schematic.pdf',P/'review/erc.rpt',P/'review/sp7021.net.xml']
# Bind only current artifacts; historical milestone reports have their own provenance.
files+=list((P/'3dmodels').glob('*'))+list((P/'scripts').glob('*.py'))
files+=list(P.glob('*.kicad_pro'))+list(P.glob('*.kicad_dru'))+list((P/'footprints').rglob('*.kicad_mod'))
files += [p for p in (P/'review').glob('*') if p.is_file() and p.name!='artifact-sha256.json']
manifest_path=P/'review/artifact-sha256.json'
manifest_path.write_text(json.dumps({str(f.relative_to(P)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(set(files)) if f.exists()},indent=2)+'\n')
raise SystemExit(bool(errors))
