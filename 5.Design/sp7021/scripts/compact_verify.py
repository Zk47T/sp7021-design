#!/usr/bin/env python3
"""Independent compact-board pin assertions and actual native footprint measurements.

PASS here means the enumerated static checks passed, not routing/boot qualification.
Manufacturer pin tables and BPI-F2S J45 are recorded in compact-review.md.
"""
from pathlib import Path
import argparse, collections, csv, hashlib, json, math, xml.etree.ElementTree as ET
import pcbnew as k

P = Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser()
ap.add_argument('--board-dir', type=Path, default=P)
args = ap.parse_args()
B = args.board_dir.resolve()
out = B / 'review' if B == P else B
out.mkdir(exist_ok=True)
root = ET.parse(P/'review/sp7021.net.xml').getroot()
nets = {(n.get('ref'), n.get('pin')): net.get('name').split('/')[-1]
        for net in root.findall('./nets/net') for n in net.findall('node')}
errors = []
assertions = 0
def check(ref, pins):
    global assertions
    for pin, want in pins.items():
        assertions += 1
        got = nets.get((ref, str(pin)))
        good = got == want if want is not None else bool(got and got.startswith('unconnected-'))
        if not good:
            errors.append(f'{ref}.{pin}: {got!r}, expected {want!r}')

# These are independently transcribed checks, not read back from generate.py.
check('U1', {74:'HDMI_HPD',76:'HDMI_SDA',77:'HDMI_SCL',98:'UART_TX',99:'UART_RX',
             102:'SWCLK',103:'SWDIO',104:'A926_TDO',105:None,106:'A926_TCK',107:'A926_TMS',
             112:'BOOT_MX2',113:'BOOT_MX6',119:'RESET_N',125:'USB_VBUS',126:'USB_ID',
             127:'USB_DM',128:'USB_DP',134:'HDMI_CN',135:'HDMI_CP',137:'HDMI_D0N',
             138:'HDMI_D0P',139:'HDMI_D1N',140:'HDMI_D1P',141:'HDMI_D2N',142:'HDMI_D2P'})
check('U7', {1:'5V',2:'GND',3:'USB_ID',4:'USB_OC_N',5:'USB_ILIM',6:'USB_VBUS'})
check('U12', {1:'J4_CC1',2:'J4_CC2',3:None,4:'USB_VBUS_DET',5:None,6:None,
              7:None,8:None,9:'USB_ID',10:'GND',11:'GND',12:'3V3'})
check('U13', {1:None,2:'USB_ID',3:'GND',4:'USB_SOURCE_EN',5:'3V3'})
check('Q1', {1:'BULK_GATE',2:'BULK_COMMON',3:'USB_VBUS'})
check('Q2', {1:'BULK_GATE',2:'BULK_COMMON',3:'USB_HOST_BULK'})
check('Q3', {1:'USB_SOURCE_EN',2:'GND',3:'BULK_GATE'})
check('U14', {1:None,2:'HDMI_SCL',3:'HDMI_SDA',4:'HDMI_HPD',5:'3V3',6:'GND',
              7:'HDMI_CEC_EXT',8:'HDMI_SCL_EXT',9:'HDMI_SDA_EXT',10:'HDMI_HPD_EXT',
              11:'5V',12:'3V3',13:'HDMI_5V',14:'GND',15:'HDMI_CN',16:'HDMI_CP',
              17:'HDMI_D0N',18:'HDMI_D0P',19:'GND',20:'HDMI_D1N',21:'HDMI_D1P',
              22:'HDMI_D2N',23:'HDMI_D2P',24:'3V3'})
check('J8', {1:'HDMI_D2P',2:'GND',3:'HDMI_D2N',4:'HDMI_D1P',5:'GND',6:'HDMI_D1N',
             7:'HDMI_D0P',8:'GND',9:'HDMI_D0N',10:'HDMI_CP',11:'GND',12:'HDMI_CN',
             13:'HDMI_CEC_EXT',14:None,15:'HDMI_SCL_EXT',16:'HDMI_SDA_EXT',17:'GND',
             18:'HDMI_5V',19:'HDMI_HPD_EXT','SH':'GND'})
check('U16', {1:'DEBUG_VBUS',2:'GND',3:'DEBUG_VBUS',4:None,5:'UART_ADAPTER_3V3'})
check('U17', {1:'BR_RESET_N',2:'GND',3:'ADAPTER_TX',4:'ADAPTER_RX',5:'BR_TMS',6:'BR_TCK',
              7:'BR_TDO',8:'BR_TDI',9:'BR_TRST',10:'BR_MODE0',11:None,12:None,13:'BR_MODE1',
              14:'UART_ADAPTER_3V3',15:None,16:'DEBUG_DM',17:'DEBUG_DP',18:'GND',19:'BR_XI',20:'BR_XO'})
check('U18', {1:'JTAG_DISABLE',2:'BR_TCK',3:'A926_TCK',4:'JTAG_DISABLE',5:'BR_TMS',6:'A926_TMS',
              7:'GND',8:'BOOT_MX2',9:'BR_TDI',10:'JTAG_DISABLE',11:'BOOT_MX6',12:'BR_TRST',
              13:'JTAG_DISABLE',14:'3V3'})
check('U19', {1:'GND',2:'A926_TDO',3:'GND',4:'BR_TDO',5:'UART_ADAPTER_3V3'})
check('U20', {1:'DEBUG_ARM',2:'3V3',3:'JTAG_DISABLE',4:'GND',5:None,6:'RESET_N',7:'3V3',8:'3V3'})
for ref, prefix, vbus in [('U8','USB','USB_VBUS'),('U15','DEBUG','DEBUG_VBUS')]:
    check(ref, {1:'GND',2:prefix+'_DM',3:prefix+'_DP',4:vbus})
for ref, vbus, dm, dp in [('J1','5V_IN',None,None),('J3','DEBUG_VBUS','DEBUG_DM','DEBUG_DP'),
                          ('J4','USB_VBUS','USB_DM','USB_DP')]:
    check(ref, {**{p:vbus for p in ['A4','A9','B4','B9']},
                **{p:'GND' for p in ['A1','A12','B1','B12','SH']},
                'A5':ref+'_CC1','B5':ref+'_CC2','A6':dp,'B6':dp,'A7':dm,'B7':dm,'A8':None,'B8':None})
header = json.loads((P/'review/compact-redesign/bpi-f2s-header.json').read_text())['pins']
for row in header:
    net = 'IO_3V3' if row['signal'] == '3V3' else row['signal']
    check('J9', {row['header_pin']:net})
    if row['sp7021_package_pin'] is not None:
        check('U1', {row['sp7021_package_pin']:net})

b = k.LoadBoard(str(B/'sp7021.kicad_pcb'))
b.BuildConnectivity()
F = {f.GetReference():f for f in b.GetFootprints()}
def pad(ref, num):
    return next(p for p in F[ref].Pads() if p.GetNumber() == str(num))
def distance(a, n, c, m):
    p,q = pad(a,n).GetPosition(),pad(c,m).GetPosition()
    return round(math.hypot(p.x-q.x,p.y-q.y)/1e6,3)
counts = collections.Counter()
side_counts = collections.Counter()
parts = []
for ref,f in sorted(F.items()):
    footprint = str(f.GetFPID().GetLibItemName())
    side = 'B' if f.GetLayer()==k.B_Cu else 'F'
    side_counts[side] += 1
    if ref.startswith(('R','C','L')):
        size = next((s for s in ['0402','0603','0805','1206'] if '_'+s+'_' in footprint), 'larger/special')
        counts[size] += 1
        if size == '0402': errors.append('Forbidden 0402: '+ref)
    for p in f.Pads():
        if not p.GetNumber() or ref.startswith('H'): continue
        want = nets.get((ref,p.GetNumber()))
        if p.GetNetname().split('/')[-1] != want:
            errors.append(f'Native PCB net mismatch {ref}.{p.GetNumber()}')
    parts.append({'ref':ref,'value':f.GetValue(),'footprint':str(f.GetFPID().GetUniStringLibId()),
                  'side':side,'x_mm':k.ToMM(f.GetPosition().x),'y_mm':k.ToMM(f.GetPosition().y),
                  'rotation_deg':f.GetOrientationDegrees()})

connections = [('U2',3,'C7',1),('U2',4,'C7',2),('U3',3,'C12',1),('U3',4,'C12',2),
               ('U1',60,'L5',1),('U1',168,'L6',1),('U1',59,'C14',1),('U1',167,'C16',1),
               ('U16',1,'C96',1),('U16',5,'C97',1)]
distances = [{'from':f'{a}.{n}','to':f'{c}.{m}','straight_mm':distance(a,n,c,m)} for a,n,c,m in connections]
plan_path = B/'placement-plan.json' if B != P else P/'review/placement-plan.json'
plan = json.loads(plan_path.read_text())
decoupling = [{'ref':r,'pin':v['pin'],'straight_mm':distance('U1',v['pin'],r,1),
               'side':'B' if F[r].GetLayer()==k.B_Cu else 'F'} for r,v in plan['decoupling_anchors'].items()]
report = {'result':'FAIL' if errors else 'PASS_STATIC_CHECKS_ONLY','errors':errors,
          'independent_pin_assertions':assertions,'physical_parts':len(F)-4,'board_only_holes':4,
          'footprints_by_side':dict(side_counts),'RCL_package_counts':dict(counts),
          'tracks':sum(not isinstance(t,k.PCB_VIA) for t in b.GetTracks()),
          'vias':sum(isinstance(t,k.PCB_VIA) for t in b.GetTracks()),
          'native_unconnected_count':b.GetConnectivity().GetUnconnectedCount(False),
          'critical_pad_distances':distances,'soc_decoupling':decoupling,
          'usb_host_current_limit_mA':{'min':25230/(43.2*1.01)**1.016,
                                       'nom':23950/43.2**.977,'max':22980/(43.2*.99)**.94},
          'board_sha256':hashlib.sha256((B/'sp7021.kicad_pcb').read_bytes()).hexdigest(),
          'limitations':['Unrouted candidate; no routed-loop, impedance or boot signoff.',
                         'Straight-line pad distances do not establish routed decoupling quality.',
                         '512 MB IF is the owner-reported target, not inspected chip marking.']}
(out/'compact-verification.json').write_text(json.dumps(report,indent=2)+'\n')
with (out/'placement.csv').open('w') as h:
    w=csv.DictWriter(h,fieldnames=list(parts[0]),lineterminator="\n");w.writeheader();w.writerows(parts)
print(json.dumps({key:report[key] for key in ['result','errors','independent_pin_assertions',
      'RCL_package_counts','native_unconnected_count','critical_pad_distances']},indent=2))
raise SystemExit(bool(errors))
