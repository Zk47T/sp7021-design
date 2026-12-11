#!/usr/bin/env python3
"""Generate the SP7021-IF minimal board schematic; never writes the PCB."""
from pathlib import Path
import csv,json,re,shutil
from collections import Counter
from draw import Drawing,uid,q,prop,pretty,rect,poly,effects,snap
P=Path(__file__).resolve().parents[1]; PARTS=[];count=Counter()
RFP='Resistor_SMD:R_0603_1608Metric';CFP='Capacitor_SMD:C_0603_1608Metric'
def add(ref,val,pins,nets,fp,mpn='',source='',note='',dnp=False):
 c=dict(ref=ref,value=val,pins=[(str(n),name,t) for n,name,t in pins],nets={str(n):v for n,v in nets.items()},footprint=fp,mpn=mpn,source=source,note=note,dnp=dnp,bare_pad=fp.startswith(('SP7021:ServicePads','SP7021:TestPoint')));PARTS.append(c);return ref
def two(kind,val,a,b,fp=None,mpn='',note='',dnp=False):
 count[kind]+=1;r=kind+str(count[kind]);return add(r,val,[(1,'1','passive'),(2,'2','passive')],{1:a,2:b},fp or (CFP if kind=='C' else RFP),mpn,note=note,dnp=dnp)
def cap(v,n,g='GND',size='0603'):return two('C',v,n,g,'Capacitor_SMD:C_'+size+('_1608Metric' if size=='0603' else '_2012Metric' if size=='0805' else '_3216Metric'))
def res(v,a,b,**kw):return two('R',v,a,b,**kw)
def ind(v,a,b,mpn=''):return two('L',v,a,b,'SP7021:WE_LHMI_7030',mpn)
def bead(a,b):return two('L','60R@100MHz / 3A',a,b,'Inductor_SMD:L_0603_1608Metric','ACMS160808A600',note='Vendor reference bead: DCR <=40mR. Verify current and DC bias.')
def header(ref,nets,names=None):
 return add(ref,'SERVICE '+ref,[(i+1,(names or nets)[i] or 'NC','passive') for i in range(len(nets))],dict(enumerate(nets,1)),f'Connector_PinHeader_2.54mm:PinHeader_1x{len(nets):02}_P2.54mm_Vertical',note='Pin labels are from board viewpoint; no unlabelled power output.')
def usb_c(ref,title,vbus,dm=None,dp=None):
 names=['A1','A4','A5','A6','A7','A8','A9','A12','B1','B4','B5','B6','B7','B8','B9','B12','SH']
 nets={n:None for n in names}
 for n in ['A1','A12','B1','B12','SH']:nets[n]='GND'
 for n in ['A4','A9','B4','B9']:nets[n]=vbus
 for n in ['A6','B6']:nets[n]=dp
 for n in ['A7','B7']:nets[n]=dm
 nets.update(A5=ref+'_CC1',B5=ref+'_CC2')
 return add(ref,title,[(n,n,'passive') for n in names],nets,'SP7021:USB_C_HRO_TYPE-C-31-M-12_Edge','TYPE-C-31-M-12',note='USB2 only; duplicate D contacts must be joined locally, no test stubs. Shell to GND.')
# SoC pin identities from vendor cross-check. Additional EP is explicitly present.
audit=list(csv.DictReader((P.parent/'recovery-2026-12-10/pin-audit.csv').open()))
SOC={int(r['pin']):r['community_name'] for r in audit if r['pin']!='177'};SOC[177]='EP_GND'
N={n:None for n in SOC};T={n:'bidirectional' for n in SOC}
for n in [61,169,170,177]:N[n]='GND';T[n]='power_in'
# Explicit power tree: split every filtered branch from its converter output.
groups=[('IO_3V3','3V3',[4,24,45,78,109]),('CORE_0V9','CORE_RAW',[33,36,57]),('PERIPH_1V25','1V25',[23,46,79,108,154]),('A_1V25','1V25',[35,56]),('STH_1V25','1V25',[34]),('EST_1V25','1V25',[55]),('HDMI_1V25','1V25',[136]),('MIPI_1V25','1V25',[153]),('PLL_1V25','1V25',[156]),('DDR_PHY_1V25','1V25',[159,161]),('DDR_K_1V5','DDR_RAW',[157,166]),('DDR_PHY_1V5','DDR_RAW',[158,160,162]),('DDR_PLL_3V3','3V3',[163]),('PLL_3V3','3V3',[155]),('USB_3V3','3V3',[129]),('AO_3V3','3V3',[121])]
for net,src,ns in groups:
 for n in ns:N[n]=net;T[n]='power_in'
for n,net,typ in [(59,'DCDC09_VIN','power_in'),(60,'SW_CORE','power_out'),(58,'CORE_FB','input'),(167,'DCDC15_VIN','power_in'),(168,'SW_DDR','power_out'),(172,'DCDC12_DISABLED','power_in'),(171,None,'no_connect'),(173,'OTP_GND','input'),(122,'RTC_VBAT','passive'),(164,'DDR_VREF','input'),(165,'DDR_ZQ','passive'),(110,'XTAL_IN','input'),(111,'XTAL_OUT','output'),(123,'RTC_IN','input'),(124,'RTC_OUT','output'),(119,'RESET_N','input'),(120,'PWR_EN','output'),(114,None,'bidirectional'),(115,'WAKE_IN','input'),(112,'BOOT_MX2','bidirectional'),(113,'BOOT_MX6','bidirectional'),(116,'BOOT_MX3','bidirectional'),(117,'BOOT_MX4','bidirectional'),(118,'BOOT_MX5','bidirectional'),(98,'UART_TX','output'),(99,'UART_RX','input'),(102,'SWCLK','input'),(103,'SWDIO','bidirectional'),(125,'USB_VBUS','input'),(126,'USB_ID','input'),(127,'USB_DM','bidirectional'),(128,'USB_DP','bidirectional'),(130,None,'bidirectional'),(131,None,'bidirectional'),(132,'USB1_ID','input'),(133,'GND','input'),(174,'USB_OC_N','input')]:N[n]=net;T[n]=typ
for n,s in [(81,'D1'),(82,'D0'),(83,'CLK'),(84,'CMD'),(85,'D3'),(86,'D2'),(87,'SEN')]:N[n]='SD_'+s;T[n]='output' if s=='CLK' else 'input' if s=='SEN' else 'bidirectional'
for n in [81,82,83,84,85,86,87,112,113,115,116,117,118,174]:SOC[n]=N[n]+' / '+SOC[n]
header_map=json.loads((P/'review/compact-redesign/bpi-f2s-header.json').read_text())['pins']
for h in header_map:
 if h['sp7021_package_pin'] is not None:N[h['sp7021_package_pin']]=h['signal']
# J10 adds only previously unused, freely muxable port-5/port-6 GPIOs.
extra_gpio={**{47+i:'P5_'+str(i) for i in range(8)},**{62+i:'P6_'+str(i) for i in range(6)}}
for n,net in extra_gpio.items():
 assert N[n] is None
 N[n]=net
for n,net,typ in [(74,'HDMI_HPD','input'),(76,'HDMI_SDA','bidirectional'),(77,'HDMI_SCL','bidirectional'),(104,'A926_TDO','output'),(105,None,'output'),(106,'A926_TCK','input'),(107,'A926_TMS','input')]:N[n]=net;T[n]=typ
for n,net in [(134,'HDMI_CN'),(135,'HDMI_CP'),(137,'HDMI_D0N'),(138,'HDMI_D0P'),(139,'HDMI_D1N'),(140,'HDMI_D1P'),(141,'HDMI_D2N'),(142,'HDMI_D2P')]:N[n]=net;T[n]='output'
add('U1','SP7021-IF / 512 MB',[(n,SOC[n],T[n]) for n in SOC],N,'SP7021:SP7021_LQFP176_EP','SP7021-IF','https://sunplus.atlassian.net/wiki/spaces/doc/pages/453181579','One physical SoC; includes exposed ground pad 177. Peripheral rail follows V3 reference at 1.25V.')
d=Drawing(P,PARTS)
# Add functions register into Drawing as parts are constructed.
def register():d.parts={c['ref']:c for c in PARTS}
def passive(s,r,x,y,v=False):register();d.passive(r,v);s.place(r,snap(x),snap(y));return r
def box(s,r,x,y,left=(),right=(),width=35.56,unit=1,step=5.08,caption=''):
 register();d.box(r,left=left,right=right,width=width,step=step,unit=unit,caption=caption);s.place(r,snap(x),snap(y),unit);return r
def tagpin(s,r,n):s.port(r,n)
def connect(s,r,n,r2,n2):
 a=s.pin(r,n);b=s.pin(r2,n2);s.join(r,n,r2,n2,via=[] if a[0]==b[0] or a[1]==b[1] else [(b[0],a[1])])
def bank(s,refs,x,y,net,spacing=16.51):
 register()
 for r in refs:d.passive(r,True)
 s.capbank(refs,snap(x),snap(y),net,spacing=spacing)
def test(s,net,x,y):
 if net!='GND':return None # A3: all former TP1..22 nets are exposed on J10.
 count['TP']+=1;r='TP'+str(count['TP']);add(r,net,[(1,'~','passive')],{1:net},'SP7021:TestPoint_D1.5_Bare',note='Top-side probe access, no via in test land.');register();d.box(r,left=[1],width=2.54,height=2.54);s.place(r,snap(x),snap(y),fields=(snap(x+4),snap(y-2.54)));return r
# Units allocated once; every package pin must occur exactly once.
used=set();unit=0
def soc(s,ns,x,y,width=40.64,right=None):
 global unit
 assert not used.intersection(ns),used.intersection(ns)
 unit+=1;used.update(ns);left=ns if right is None else [n for n in ns if n not in right]
 box(s,'U1',x,y,left=left,right=right or [],width=width,unit=unit);return unit
s=d.sheet('sp7021','Power entry and conversion','A4 | 5 V regulated input | 512 MB target | Supply and thermal qualification required before fabrication')
s.section('1. INPUT: REGULATED 5 V / 3 A SUPPLY',20,42)
usb_c('J1','USB-C POWER / 5V 3A','5V_IN');box(s,'J1',60.96,78.74,left=['A5','B5','A6','B6','A7','B7','A8','B8'],right=['A4','A9','B4','B9','A1','A12','B1','B12','SH'],width=30.48,step=2.54)
fuse=two('F','3A / 6V resettable','5V_IN','5V','Fuse:Fuse_1812_4532Metric','1812L300MR');passive(s,fuse,150,55.88)
# J1 VBUS uses named nets; CC terminations on the USB control sheet.
bank(s,[cap('22u / 10V X7R','5V',size='1206'),cap('100n / 16V X7R','5V')],128,85,'5V');test(s,'5V',185,70)
s.text('J1: dedicated 5 V input. Use a qualified 5 V / 3 A Type-C supply.\nCC resistors advertise a sink; no PD voltage request. Inrush/current policy is a release hold.',20,117,1.27)
# Fully drawn external regulators.
def buck(ref,x,y,out,fixed,mpn,Lval,Lmpn):
 pins=[(1,'FB','input'),(2,'EN','input'),(3,'VIN','power_in'),(4,'GND','power_in'),(5,'SW','power_out'),(6,'BST','passive')]
 en='5V' if fixed else '3V3';fb=out if fixed else 'FB_1V25';sw='SW_'+ref;bs='BST_'+ref
 add(ref,mpn,pins,{1:fb,2:en,3:'5V',4:'GND',5:sw,6:bs},'Package_TO_SOT_SMD:TSOT-23-6',mpn,'https://www.diodes.com/datasheet/download/AP63200-AP63201-AP63203-AP63205.pdf')
 box(s,ref,x,y,left={3:-10.16,2:0,4:10.16},right={6:-10.16,5:0,1:10.16},width=30.48)
 cb=cap('100n / 16V',bs,sw);passive(s,cb,x+40.64,y-5.08,True)
 connect(s,ref,6,cb,1);connect(s,ref,5,cb,2)
 l=ind(Lval,sw,out,Lmpn);passive(s,l,x+60.96,y);connect(s,cb,2,l,1)
 bank(s,[cap('22u / 10V X7R',out,size='1206'),cap('22u / 10V X7R',out,size='1206')],x+91.44,y+10.16,out,20.32)
 a=s.pin(l,2);s.wire(out,a,(x+111.76,a[1]))
 bank(s,[cap('10u / 10V X7R','5V',size='0805'),cap('100n / 16V','5V')],x-60.96,y+27.94,'5V')
 if fixed:
  a=s.pin(ref,1);b=(x+111.76,y);s.wire(out,a,(x+30.48,a[1]),(x+30.48,y+38.1),(b[0]+12.7,y+38.1),(b[0]+12.7,y),b)
 else:
  # 0.8*(1+34.8k/62k)=1.2490V. 0.1% resistors.
  rt=res('34.8k / 0.1%',out,fb);rb=res('62k / 0.1%',fb,'GND')
  passive(s,rt,x+71.12,y+20.32,True);passive(s,rb,x+71.12,y+40.64,True)
  a=s.pin(rt,1);s.wire(out,a,(a[0],y));connect(s,rt,2,rb,1)
  a=s.pin(ref,1);b=s.pin(rt,2);s.wire(fb,a,(x+40.64,a[1]),(x+40.64,y+30.48),(b[0],y+30.48),b)
  # Optional feed-forward capacitor omitted; internal compensation remains active.
 test(s,out,x+145,y)
s.section('2. ALWAYS-ON 3.3 V',250,42);buck('U2',320.04,86.36,'3V3',True,'AP63203WU-7','4.7u / Isat>=3.5A','74437346047')
s.section('3. EXTERNAL PERIPHERAL RAIL',20,160);buck('U3',88.9,208.28,'1V25',False,'AP63201WU-7','2.2u / Isat>=3.5A','74437346022')
s.text('Forced PWM; 2 A rated output vs vendor 1.7 A worst-case rail estimate.\nEN follows 3V3. 1.249 V setpoint; validate thermal margin and startup.\nDo not fit an internal 1.2 V inductor or feed its VIN.',20,284,1.27)
s.section('4. SOC INTERNAL CONVERTERS',300,160)
soc(s,[59,60,58,61],330.2,205.74,right=[60,58])
for src,net,x,y in [('3V3','DCDC09_VIN',294.64,180.34),('3V3','DCDC15_VIN',294.64,294.64)]:
 r=bead(src,net);passive(s,r,x,y);bank(s,[cap('10u / 10V',net,size='0805'),cap('100n / 16V',net)],270.51,y+35.56 if net=='DCDC09_VIN' else y-25.4,net)
l=ind('4.7u / Isat>=3A','SW_CORE','CORE_RAW','74437346047');passive(s,l,391.16,203.2);connect(s,'U1',60,l,1)
r=res('0R','CORE_RAW','CORE_FB');passive(s,r,414.02,220.98);s.wire('CORE_FB',s.pin(r,2),(436.88,220.98),(436.88,238.76),(365.76,238.76),(365.76,s.pin('U1',58)[1]),s.pin('U1',58))
s.wire('CORE_RAW',s.pin(l,2),(449.58,203.2));s.wire('CORE_RAW',s.pin(r,1),(408.94,203.2))
bank(s,[cap('22u / 6.3V X7R','CORE_RAW',size='0805'),cap('22u / 6.3V X7R','CORE_RAW',size='0805'),cap('1u / 10V','CORE_RAW'),cap('100n / 16V','CORE_RAW')],449.58,213.36,'CORE_RAW')
soc(s,[167,168,169,170,171,172,177],330.2,322.58,right=[168,171])
l=ind('4.7u / Isat>=3A','SW_DDR','DDR_RAW','74437346047');passive(s,l,391.16,s.pin('U1',168)[1]);connect(s,'U1',168,l,1)
bank(s,[cap('22u / 6.3V X7R','DDR_RAW',size='0805'),cap('10u / 6.3V','DDR_RAW',size='0805'),cap('1u / 10V','DDR_RAW'),cap('100n / 16V','DDR_RAW')],449.58,s.pin('U1',168)[1]+10.16,'DDR_RAW');s.wire('DDR_RAW',s.pin(l,2),(499.11,s.pin(l,2)[1]))
bank(s,[cap('10u / 10V','DCDC12_DISABLED',size='0805'),cap('100n / 16V','DCDC12_DISABLED')],281.94,375.92,'DCDC12_DISABLED')
s.text('U1: switch nodes are distinct from filtered outputs.\nEP 177: continuous top GND connection to OFF-PAD vias.\nNo vias in EP or solder lands. Thermal verification required.',345,365,1.27)
# Page 2: functional power-domain units beside their beads and bypass banks.
s2=d.sheet('power_domains','SoC supply domains and decoupling','Every supply is connected even when its peripheral is unused. J10 measurements use filtered rails, not switch nodes.')
for i,(net,src,ns) in enumerate(groups):
 col=i%4;row=i//4;x=20.32+col*142.24;y=48.26+row*82.55
 s2.section(net,x,y)
 b=bead(src,net);passive(s2,b,x+43.18,y+19.05)
 soc(s2,ns,x+46.99,y+48.26,width=38.1)
 caps=[cap('10u / 6.3V X7R',net,size='0805')]+[cap('100n / 16V',net) for n in ns]
 bank(s2,caps,x+76.2,y+43.18,net,10.16)
 test(s2,net,x+111.76,y+68.58)
# Page 3: oscillator, reset, straps, DDR references; genuine connected local loops.
s3=d.sheet('boot_clock','Clock, reset, straps and DDR references','SD boot is the fitted default. UART ISP is unsupported. One reset domain; no battery or suspend mode.')
soc(s3,[110,111,123,124,119,120,122,173,164,165],88.9,104.14,right=[110,111,123,124],width=48.26)
# Crystals have conventional resonator graphics, grounded case pins for ABM8.
def crystal(ref,n1,n2,x,y,rtc=False):
 pins=[(1,'XTAL','passive'),(2,'XTAL','passive')] if rtc else [(1,'XTAL','passive'),(2,'CASE','passive'),(3,'XTAL','passive'),(4,'CASE','passive')]
 nets={1:n1,2:n2} if rtc else {1:n1,2:'GND',3:n2,4:'GND'}
 fp='Crystal:Crystal_SMD_3215-2Pin_3.2x1.5mm' if rtc else 'Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm'
 add(ref,'32.768kHz / CL12.5pF' if rtc else '27MHz / CL20pF',pins,nets,fp,'ABS07-32.768KHZ-T' if rtc else 'ABM8-27.000MHZ-20-D4Y-T','https://abracon.com/Resonators/'+('ABS07' if rtc else 'ABM8')+'.pdf',note='Load capacitors include estimated PCB/pin parasitics; measure startup/drive before release.')
 register();ps={'1':(-7.62,0,0),('2' if rtc else '3'):(7.62,0,180)}
 if not rtc:ps.update({'2':(-2.54,7.62,90),'4':(2.54,7.62,90)})
 shape=rect(-2.54,-3.81,2.54,3.81)+poly([(-4.445,-3.81),(-4.445,3.81)])+poly([(4.445,-3.81),(4.445,3.81)])
 d.styles[ref][1]=dict(pins=ps,width=10.16,height=7.62,caption='',shape=shape)
 s3.place(ref,x,y)
 c1=cap('18p / C0G' if rtc else '33p / C0G',n1);c2=cap('18p / C0G' if rtc else '33p / C0G',n2)
 passive(s3,c1,x-20.32,y+20.32,True);passive(s3,c2,x+20.32,y+20.32,True)
 a=s3.pin(c1,1);s3.wire(n1,s3.pin(ref,1),(a[0],y),a)
 a=s3.pin(c2,1);s3.wire(n2,s3.pin(ref,2 if rtc else 3),(a[0],y),a)
 s3.rail('GND',x-20.32,x+20.32,y+30.48,[s3.pin(c1,2),s3.pin(c2,2)],True)
 if not rtc:
  r=res('4.7k',n1,n2);passive(s3,r,x,y-15.24);s3.wire(n1,s3.pin(r,1),(x-20.32,y-15.24),(x-20.32,y));s3.wire(n2,s3.pin(r,2),(x+20.32,y-15.24),(x+20.32,y))
  s3.ground_pins(ref,[2,4],y+10.16)
crystal('Y1','XTAL_IN','XTAL_OUT',190.5,81.28)
crystal('Y2','RTC_IN','RTC_OUT',190.5,160.02,True)
bank(s3,[cap('10u / 6.3V','RTC_VBAT',size='0805')],40.64,187.96,'RTC_VBAT')
passive(s3,res('0R','OTP_GND','GND'),86.36,182.88,True)
passive(s3,res('10k','AO_3V3','PWR_EN'),132.08,187.96,True)
s3.text('RTC_VBAT: decouple only, as V3; no external battery fitted.\nPWR_EN has a pull-up and J10 sense pin; no shutdown switching.\nOTP pin 173 held at GND. No OTP programming voltage.',20,229,1.27)
test(s3,'PWR_EN',132.08,215.9)
s3.section('RESET SUPERVISION',284,43)
add('U4','TLV803EA30DBZR',[(1,'GND','power_in'),(2,'RESET_N','open_collector'),(3,'VDD','power_in')],{1:'GND',2:'RESET_N',3:'AO_3V3'},'Package_TO_SOT_SMD:SOT-23','TLV803EA30DBZR','https://www.ti.com/lit/ds/symlink/tlv803e.pdf',note='3.08V threshold; 200ms typical delay, 130ms minimum. Pin 1 is GND: no R/V suffix.')
box(s3,'U4',330.2,88.9,left=[3,1],right=[2],width=35.56)
bank(s3,[cap('100n / 16V','AO_3V3')],279.4,114.3,'AO_3V3')
r=res('10k','AO_3V3','RESET_N');passive(s3,r,391.16,78.74,True)
sw=two('SW','RESET','RESET_N','GND','Button_Switch_SMD:SW_SPST_EVQP7A','EVQP7A01P');passive(s3,sw,424.18,111.76,True)
s3.wire('RESET_N',s3.pin('U4',2),(424.18,88.9),s3.pin(sw,1));s3.wire('RESET_N',s3.pin(r,2),(391.16,88.9))
test(s3,'RESET_N',466.09,88.9)
s3.text('RESET_N release follows stable AO supply with >=130 ms delay.\nInternal SoC LVD remains responsible for core/DDR faults.\n3.08 V nominal supervisor is not a precision 3.13 V rail monitor.',284,145,1.27)
s3.section('DDR REFERENCES: KEEP AT PINS 164 / 165',284,188)
r1=res('2k / 1%','DDR_PHY_1V5','DDR_VREF');r2=res('2k / 1%','DDR_VREF','GND');c1=cap('100n / 16V','DDR_PHY_1V5','DDR_VREF');c2=cap('100n / 16V','DDR_VREF')
for r,x,y in [(r1,310,220),(r2,310,245),(c1,345,220),(c2,345,245)]:passive(s3,r,x,y,True)
s3.rail('DDR_PHY_1V5',s3.pin(r1,1)[0],s3.pin(c1,1)[0],snap(210),[s3.pin(r1,1),s3.pin(c1,1)])
s3.rail('DDR_VREF',s3.pin(r1,1)[0],s3.pin(c1,1)[0],snap(232.41),[s3.pin(r1,2),s3.pin(c1,2),s3.pin(r2,1),s3.pin(c2,1)])
s3.rail('GND',s3.pin(r2,1)[0],s3.pin(c2,1)[0],snap(258),[s3.pin(r2,2),s3.pin(c2,2)],True)
passive(s3,res('240R / 1%','DDR_ZQ','GND'),410,230,True);test(s3,'DDR_VREF',390,268)
s3.section('FITTED BOOT STRAPS: MX6..2 = 0 0 1 1 1 (SD)',20,278)
soc(s3,[112,113,114,115,116,117,118],91.44,337.82,right=[112,113,115,116,117,118],width=43.18)
for i,(n,net) in enumerate([(115,'WAKE_IN'),(112,'BOOT_MX2'),(116,'BOOT_MX3'),(117,'BOOT_MX4')]):
 r=res('10k','AO_3V3',net);passive(s3,r,160.02+i*38.1,312.42,True)
# No unsupported eMMC selector. Preserve established downstream reference numbers.
passive(s3,res('10k','BOOT_MX5','GND'),350.52,322.58,True)
count['R']=16
passive(s3,res('10k','BOOT_MX6','GND'),434.34,322.58,True)
passive(s3,res('1k','AO_3V3','BOOT_MX6_SEL'),434.34,292.1)
sw=two('SW','USB BOOT','BOOT_MX6_SEL','BOOT_MX6','Button_Switch_SMD:SW_SPST_EVQP7A','EVQP7A01P');passive(s3,sw,495.3,307.34,True)
s3.wire('BOOT_MX6_SEL',s3.pin('R18',2),(495.3,s3.pin('R18',2)[1]),s3.pin('SW2',1))
s3.wire('BOOT_MX6',s3.pin('SW2',2),(434.34,s3.pin('SW2',2)[1]),s3.pin('R17',1))
s3.text('SD boot by default: MX6..2 = 00111. Hold USB BOOT while pressing/releasing RESET\nfor USB ISP (10111); release BOOT after strap sampling. No eMMC selection fitted.\nBOOT raises MX6 through 1k against its 10k pulldown. No onboard CH347 output connects to boot straps; J5 external JTAG requires care.\nUART ISP is unsupported; qualify USB ISP with the selected BSP and physical first article.',270,365,1.27)
# Page 4: storage, UART, USB host and SWD.
s4=d.sheet('interfaces','SD boot, console isolation and A7 SWD','J3 USB debug has its own 3.3 V rail. USB0 Type-C role control is on its own sheet. SD remains the default boot source.')
s4.section('MICROSD: REMOVABLE BOOT AND RECOVERY',20,43)
soc(s4,[81,82,83,84,85,86,87],58.42,111.76,width=38.1,right=[81,82,83,84,85,86,87])
# 22R CLK source termination; other signals direct and pulled high at 47k.
r=res('22R','SD_CLK','SD_CLK_CARD');passive(s4,r,124.46,s4.pin('U1',83)[1]);connect(s4,'U1',83,r,1)
add('J2','microSD DM3D-SF',[(i,n,'passive') for i,n in [(1,'DAT2'),(2,'DAT3'),(3,'CMD'),(4,'VDD'),(5,'CLK'),(6,'VSS'),(7,'DAT0'),(8,'DAT1'),(9,'DETECT'),(10,'DETECT_GND'),('SH','SHIELD')]],{1:'SD_D2',2:'SD_D3',3:'SD_CMD',4:'3V3',5:'SD_CLK_CARD',6:'GND',7:'SD_D0',8:'SD_D1',9:'SD_SEN',10:'GND','SH':'GND'},'Connector_Card:microSD_HC_Hirose_DM3D-SF','DM3D-SF','https://media.digikey.com/PDF/Data%20Sheets/Hirose%20PDFs/DM3D-SF.pdf',note='Hirose EDC3-156814: switch A/B closes on insertion. KiCad assigns 9/10 to these interchangeable switch contacts.')
box(s4,'J2',215.9,109.22,left=[1,2,3,5,7,8],right=[4,6,9,10,'SH'],width=38.1)
for i,net in enumerate(['SD_D0','SD_D1','SD_D2','SD_D3','SD_CMD','SD_SEN']):passive(s4,res('47k','3V3',net),35.56+i*38.1,187.96,True)
bank(s4,[cap('10u / 6.3V','3V3',size='0805'),cap('100n / 16V','3V3')],259.08,187.96,'3V3')
s4.text('4-bit SD, 3.3 V signalling only. CLK resistor at SoC.\nPin 87 is the card-sense signal; card switch is not in the power path.\nNo SD 1.8 V mode. ESD arrays at socket; check timing with their capacitance.',20,205,1.27)
s4.section('DEDICATED BOOT CONSOLE',330,43)
soc(s4,[98,99],396.24,91.44,width=45.72,right=[98,99])
s4.text('UART_TX (98) -> CH347F UART0 RXD0.\nCH347F TXD0 -> UART_RX (99).\nFour-channel bidirectional isolation is on the debug-target sheet.\nJ3 powers the bridge separately; no target/bridge supply tie.\nStart at 921600 baud and retain complete cold-boot logs.',330,132,1.52)
# C84/C86 and R26..28 are used on the debug isolation sheet. Other former translator caps omitted.
count['C']=87;count['R']=28
s4.section('USB0 DUAL ROLE / SEE USB CONTROL SHEET',20,280)
soc(s4,[125,126,127,128,130,131,132,133,174],76.2,335.28,width=45.72,right=[125,126,127,128,174])
passive(s4,res('100k','3V3','USB1_ID'),22.86,382.27,True)
add('U7','TPS2552DBVR',[(1,'IN','power_in'),(2,'GND','power_in'),(3,'EN_N','input'),(4,'FAULT_N','open_collector'),(5,'ILIM','passive'),(6,'OUT','power_out')],{1:'5V',2:'GND',3:'USB_ID',4:'USB_OC_N',5:'USB_ILIM',6:'USB_VBUS'},'Package_TO_SOT_SMD:SOT-23-6','TPS2552DBVR','https://www.ti.com/lit/ds/symlink/tps2552.pdf',note='Active LOW enable from CC role detection; reverse-voltage protection. Separate source bulk switch on USB control sheet.')
box(s4,'U7',223.52,327.66,left=[1,3,2],right=[6,4,5],width=35.56)
bank(s4,[cap('100n / 16V','5V')],157.48,375.92,'5V')
bulk=cap('150u / 16V','USB_HOST_BULK',size='1206');PARTS[-1].update(footprint='Capacitor_SMD:CP_Elec_6.3x5.8',mpn='EEEFT1C151AP',source='https://industrial.panasonic.com/cdbs/www-data/pdf/RDE0000/ABA0000C1241.pdf',note='Disconnected from receptacle in sink mode by back-to-back PMOS. Validate attach/detach transients.')
bank(s4,[bulk,cap('100n / 16V','USB_VBUS')],299.72,375.92,'USB_HOST_BULK') if False else None
passive(s4,bulk,299.72,365.76,True);passive(s4,cap('2.2u / 16V X7R','USB_VBUS'),340.36,365.76,True)
PARTS[-1]['note']='UFP effective capacitance must be 1..10uF including DC bias at 5V; 2.2uF nominal is provisional pending qualified MPN. TUSB320 Rev F Table8-2.'
passive(s4,res('10k','3V3','USB_OC_N'),279.4,287.02,True)
# USB protection and Type-C receptacle are on the control sheet.
s4.section('SWD: NO NOR CONFLICT',448,285)
soc(s4,[102,103],480.06,320.04,width=35.56,right=[102,103])
header('J7',['IO_3V3','SWCLK','GND','SWDIO','RESET_N','GND'],['VTREF_ONLY','SWCLK','GND','SWDIO','RESET_N','GND']);PARTS[-1].update(value='A7 SWD 1x6 2.54mm',bare_pad=False,note='Fitted 1x6 2.54 mm through-hole header. Remove R44/R45 before using external SWD probe. IO_3V3 sense only; probe must tri-state when target is off.');box(s4,'J7',543.56,345.44,left=[1,2,3,4,5,6],width=35.56)
s4.text('VTREF is sense only. External probe: remove R44/R45 first.\nJ7 is a fitted 1x6 A7 SWD header; ARM926/8051 JTAG is separate J5 pads.',310,385,1.27)

for idx,pair in enumerate([('SD_D0','SD_D1'),('SD_D2','SD_D3'),('SD_CLK_CARD','SD_CMD')]):
 ref='U'+str(9+idx)
 add(ref,'USBLC6-2SC6',[(1,'IO1','passive'),(2,'GND','power_in'),(3,'IO2','passive'),(4,'IO2','passive'),(5,'VDD','passive'),(6,'IO1','passive')],{1:pair[0],2:'GND',3:pair[1],4:pair[1],5:'3V3',6:pair[0]},'Package_TO_SOT_SMD:SOT-23-6','USBLC6-2SC6','https://www.st.com/resource/en/datasheet/usblc6-2.pdf',note='Socket-side ESD; 3.5pF max per signal. Check SD edge/timing margin.')
 box(s4,ref,60.96+idx*96.52,243.84,left=[1,3,2],right=[6,4,5],width=27.94)

exec((P/'scripts/compact_additions.py').read_text())

# Page 5 records every intentionally unused lead, instead of silently omitting pins.
s5=d.sheet('unused_pins','Unused SoC pins and placement requirements','All units marked U1 belong to ONE SP7021-IF. No peripheral connector or hidden power pin is implied.')
remaining=sorted(set(SOC)-used)
for k in range(0,len(remaining),24):
 ns=remaining[k:k+24];x=71.12+(k//24)*139.7
 soc(s5,ns,x,139.7,width=63.5,right=ns[12:])
s5.section('PLACEMENT BRIEF FOR THE NEXT STEP',20,255)
s5.text('1. Choose SoC rotation from SD / UART / USB destination groups before fixing the outline.\n2. Put L(core), L(DDR) and their input/output capacitors at the relevant package corners.\n3. Place one 100 nF capacitor at each listed supply pin; filtered domains must not be accidentally shorted.\n4. Keep DDR VREF/PZQ at pins 164/165; keep both crystals away from switch nodes.\n5. Reserve a continuous GND reference and off-pad EP ground access. No via-in-pad anywhere.\n6. Edge connectors, reset and rail-sense header must remain accessible after assembly.\n7. General copper spacing >=0.2 mm; 0.17 mm gaps inside QFP footprint need a documented local exception.\n8. Route USB as a 90-ohm pair using the actual stackup, without test stubs; ESD at the connector.\n9. Two-sided 0603 assembly; aligned BPI + GPIO/rail 2x20 headers, HDMI/SD opposite ends, power/debug USB-C beside SD; OTG on the bottom edge.\n10. Compact candidate is UNROUTED; geometry checks do not establish successful hardware operation.',20,270,1.7)
s5.text('Release holds: exact chip marking/revision and conflicting published voltage limits; EP heat removal without vias;\npassive derating / effective capacitance; crystal startup; native board DRC/parity and first article.',20,365,1.4)
count['TP']=22 # Keep existing ground-land reference identities.
for i in range(2):test(s5,'GND',250.19+i*45.72,228.6)
# PWR_FLAG assertions only on actual source or passive-filtered power branches.
register();power_nets=sorted({c['nets'][n] for c in PARTS for n,name,t in c['pins'] if t=='power_in' and c['nets'][n] and c['nets'][n]!='DCDC12_DISABLED'})
for i,net in enumerate(power_nets):
 if any(c['nets'][n]==net and t=='power_out' for c in PARTS for n,name,t in c['pins']):continue
 r='#FLG'+str(i+1);add(r,'PWR_FLAG',[(1,'pwr','power_out')],{1:net},'',note='Source assertion at connector / regulator / passive filter; see power tree.')
 register();d.styles[r][1]={'pins':{'1':(0,0,90)},'width':2.54,'height':2.54,'caption':'','shape':poly([(0,0),(0,-1.27),(-1.27,-2.54),(0,-3.81),(1.27,-2.54),(0,-1.27)])}
 # Place a flag directly at a real rail pin, on its existing wire anchor, with fields hidden.
 found=next((sh,ref,n,info['point']) for sh in d.sheets for (ref,n),info in sh.pins.items() if info['net']==net and ref.startswith(('C','J','L')))
 sh,_,_,xy=found;sh.place(r,*xy)
# Disabled converter VIN is intentionally unpowered, and is not falsely asserted to be driven.
next(c for c in PARTS if c['ref']=='U1')['pins']=[(n,name,'passive' if n=='172' else t) for n,name,t in next(c for c in PARTS if c['ref']=='U1')['pins']]
register();d.finish()
# Hierarchy lives on the power sheet, with compact navigation in its unused bottom-left region.
f=P/'sp7021.kicad_sch';text=f.read_text().rstrip();assert text.endswith(')');text=text[:-1]
for i,sh in enumerate(d.sheets[1:]):
 x=20.32+(i%2)*116.84;y=304.8+(i//2)*20.32
 text+=f'(sheet (at {x} {y}) (size 106.68 17.78) (stroke (width 0.254) (type default)) (fill (color 0 0 0 0)) (uuid {uid(sh.name)}) '+prop('Sheetname',sh.title,x+2.54,y+5.08,size=1.27,align='left')+prop('Sheetfile',sh.name+'.kicad_sch',x+2.54,y+11.43,size=1.016,align='left')+f'(instances (project "sp7021" (path "/{uid("root")}" (page "{sh.number}")))))'
text+='(sheet_instances (path "/" (page "1"))))';f.write_text(pretty(text))
# Save source truth and BOM for independent native-netlist comparison.
(P/'review/design.json').write_text(json.dumps(PARTS,indent=2)+'\n')
with (P/'review/bom.csv').open('w') as f:
 w=csv.writer(f,lineterminator="\n");w.writerow(['Reference','Value','MPN','Footprint','DNP','Datasheet','Note','Population'])
 for c in PARTS:
  if not c['ref'].startswith('#'):w.writerow([c[k] for k in ['ref','value','mpn','footprint','dnp','source','note']]+['BARE PCB PADS' if c['bare_pad'] else 'FIT'])
print('Generated',len(d.sheets),'sheets;',len([c for c in PARTS if not c['ref'].startswith('#')]),'physical parts;',unit,'SoC units.')
