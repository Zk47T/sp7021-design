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
design={c['ref']:c for c in json.loads((P/'review/design.json').read_text()) if not c['ref'].startswith('#')}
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
# WCH v1.4 CH347F QFN table, not CH347T TSSOP mapping.
check('U17', {1:'BR_XI',2:'BR_XO',3:'BR_RESET_N',4:None,5:None,6:'UART_ADAPTER_3V3',
              7:None,8:None,9:'BR_SRST',10:None,11:None,12:None,13:None,14:None,
              15:None,16:None,17:'GND',18:None,19:'ADAPTER_TX',20:'GND',21:'UART_ADAPTER_3V3',
              22:'ADAPTER_RX',23:'BR_TCK',24:None,25:None,26:'BR_TMS',27:'DEBUG_DM',28:'DEBUG_DP',29:'GND'})
# TI CB3Q3245: A1..A4 opposite B1..B4; common active-low OE, Ioff with VCC=0.
check('U5', {1:None,2:'ADAPTER_TX',3:'ADAPTER_RX',4:'BR_SWCLK',5:'BR_SWDIO',6:None,7:None,8:None,9:None,
             10:'GND',11:None,12:None,13:None,14:None,15:'SWDIO',16:'SWCLK',17:'UART_TX',18:'UART_RX',
             19:'DEBUG_DISABLE',20:'UART_ADAPTER_3V3'})
check('U6', {1:None,2:'BR_SRST',3:'GND',4:'RESET_N',5:'UART_ADAPTER_3V3'})
check('Q4', {1:'RESET_N',2:'GND',3:'DEBUG_DISABLE'})
check('SW1', {1:'RESET_N',2:'GND'})
check('SW2', {1:'BOOT_MX6_SEL',2:'BOOT_MX6'})
check('J5', {1:'IO_3V3',2:'GND',3:'A926_TCK',4:'A926_TMS',5:'BOOT_MX2',6:'A926_TDO',7:'BOOT_MX6',8:'RESET_N'})
check('J7', {1:'IO_3V3',2:'SWCLK',3:'GND',4:'SWDIO',5:'RESET_N',6:'GND'})
check('R44', {1:'BR_TCK',2:'BR_SWCLK'})
check('R45', {1:'BR_TMS',2:'BR_SWDIO'})
check('R47', {1:'UART_ADAPTER_3V3',2:'DEBUG_DISABLE'})
check('R48', {1:'RESET_N',2:'GND'})
check('R49', {1:'UART_ADAPTER_3V3',2:'BR_SRST'})
check('R50', {1:'SWCLK',2:'GND'})
check('R51', {1:'IO_3V3',2:'SWDIO'})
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

# A3 custom header: reviewed independently of the generator; J9 is still BPI.
check('J10', {1:'IO_3V3',2:'5V',3:'P5_0',4:'P5_1',5:'P5_2',6:'GND',7:'P5_3',8:'P5_4',
 9:'P5_5',10:'P5_6',11:'P5_7',12:'P6_0',13:'P6_1',14:'P6_2',15:'P6_3',16:'GND',17:'P6_4',18:'P6_5',
 19:'3V3',20:'GND',21:'1V25',22:'CORE_0V9',23:'PERIPH_1V25',24:'A_1V25',25:'STH_1V25',26:'EST_1V25',
 27:'HDMI_1V25',28:'MIPI_1V25',29:'PLL_1V25',30:'DDR_PHY_1V25',31:'DDR_K_1V5',32:'DDR_PHY_1V5',
 33:'DDR_PLL_3V3',34:'PLL_3V3',35:'USB_3V3',36:'AO_3V3',37:'PWR_EN',38:'RESET_N',39:'DDR_VREF',40:'GND'})
check('U1',{47:'P5_0',48:'P5_1',49:'P5_2',50:'P5_3',51:'P5_4',52:'P5_5',53:'P5_6',54:'P5_7',
            62:'P6_0',63:'P6_1',64:'P6_2',65:'P6_3',66:'P6_4',67:'P6_5'})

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
    if ref in design:
        c=design[ref]
        if f.GetValue()!=c['value'] or str(f.GetFPID().GetUniStringLibId())!=c['footprint']:errors.append('Native PCB value/footprint mismatch '+ref)
        fields={field.GetName():field.GetText() for field in f.GetFields()}
        if fields.get('MPN','')!=c['mpn']:errors.append('Native PCB MPN mismatch '+ref)
        if f.IsExcludedFromBOM()!=c.get('bare_pad',False):errors.append('Native PCB assembly flag mismatch '+ref)
    parts.append({'ref':ref,'value':f.GetValue(),'footprint':str(f.GetFPID().GetUniStringLibId()),
                  'side':side,'x_mm':k.ToMM(f.GetPosition().x),'y_mm':k.ToMM(f.GetPosition().y),
                  'rotation_deg':f.GetOrientationDegrees()})

connections = [('U2',3,'C7',1),('U2',4,'C7',2),('U3',3,'C12',1),('U3',4,'C12',2),
               ('U1',60,'L5',1),('U1',168,'L6',1),('U1',59,'C14',1),('U1',167,'C16',1),
               ('U16',1,'C96',1),('U16',5,'C97',1),('U17',21,'C98',1),('U17',6,'C101',1),('U17',1,'Y3',1),('U17',2,'Y3',3),('U5',20,'C84',1),('U6',5,'C86',1)]
distances = [{'from':f'{a}.{n}','to':f'{c}.{m}','straight_mm':distance(a,n,c,m)} for a,n,c,m in connections]
plan_path = B/'placement-plan.json' if B != P else P/'review/placement-plan.json'
plan = json.loads(plan_path.read_text())
# Verify the saved board is the exact placement plan, including every component side.
for ref, (x,y,angle,side) in plan['positions'].items():
    f=F[ref];pos=f.GetPosition()
    if abs(k.ToMM(pos.x)-x)>.001 or abs(k.ToMM(pos.y)-y)>.001 or abs((f.GetOrientationDegrees()-angle+180)%360-180)>.001 or ('B' if f.GetLayer()==k.B_Cu else 'F')!=side:
        errors.append('Saved PCB pose differs from placement plan: '+ref)
decoupling = [{'ref':r,'pin':v['pin'],'straight_mm':distance('U1',v['pin'],r,1),
               'side':'B' if F[r].GetLayer()==k.B_Cu else 'F'} for r,v in plan['decoupling_anchors'].items()]
for ref in ['SW1','SW2']:
    if abs(k.ToMM(F[ref].GetPosition().y)-48.2)>.001 or F[ref].GetOrientationDegrees()!=0:errors.append('Edge actuator moved: '+ref)
if F['U17'].GetLayer()!=k.F_Cu:errors.append('CH347F must remain visible on front')
for ref,y in [('J9',4.4),('J10',10.5)]:
    if distance(ref,1,ref,39)!=48.26:errors.append('Header column span '+ref)
    if abs(k.ToMM(F[ref].GetPosition().x)-20)>.001 or abs(k.ToMM(F[ref].GetPosition().y)-y)>.001 or F[ref].GetOrientationDegrees()!=90:
        errors.append('Aligned header moved '+ref)
if str(F['J7'].GetFPID().GetLibItemName())!='PinHeader_1x06_P2.54mm_Vertical':errors.append('J7 is not fitted 2.54 mm header')
if any('TP'+str(i) in F for i in range(1,23)):errors.append('Removed test-point bank returned')
report = {'result':'FAIL' if errors else 'PASS_STATIC_CHECKS_ONLY','errors':errors,
          'independent_pin_assertions':assertions,'schematic_references':len(F)-4,'soldered_components':len([r for r in F if not r.startswith(('H','TP')) and r not in ['J5']]),'bare_test_pads':len([r for r in F if r.startswith('TP')]),'bare_service_pad_groups':1,'board_only_holes':4,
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
