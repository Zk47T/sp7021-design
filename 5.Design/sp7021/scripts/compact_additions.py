"""Compact-board circuit additions; executed by generate.py with its drawing helpers."""
USB_ESD_SOURCE='https://assets.nexperia.com/documents/data-sheet/PRTR5V0U2X.pdf'
def usb_esd(s,ref,dm,dp,vbus,x,y):
 add(ref,'PRTR5V0U2X',[(1,'GND','power_in'),(2,'IO1','passive'),(3,'IO2','passive'),(4,'VCC','passive')],{1:'GND',2:dm,3:dp,4:vbus},'Package_TO_SOT_SMD:SOT-143','PRTR5V0U2X',USB_ESD_SOURCE,note='1.5pF maximum signal capacitance; pins independently checked against Nexperia pin table.')
 box(s,ref,x,y,left=[2,3],right=[4,1],width=30.48)
def cc_rd(s,ref,x,y):
 for i in range(2):passive(s,res('5.1k / 1%',ref+'_CC'+str(i+1),'GND'),x+i*40.64,y,True)
def component(s,ref,value,pindata,fp,x,y,left,right,source='',mpn=None,width=40.64):
 add(ref,value,[(n,name,t) for n,name,t,net in pindata],{n:net for n,name,t,net in pindata},fp,mpn or value,source)
 box(s,ref,x,y,left=left,right=right,width=width)

su=d.sheet('usb_control','USB-C roles and isolated VBUS paths','J1 powers the board; J3 powers the debug bridge; J4 is USB0 DRP. VBUS rails are never tied together.')
su.section('J4: USB0 TYPE-C DUAL ROLE',20,43)
usb_c('J4','USB-C OTG / RECOVERY','USB_VBUS','USB_DM','USB_DP')
box(su,'J4',83.82,129.54,left=['A4','A9','B4','B9','A5','B5','A6','B6','A7','B7'],right=['A1','A12','B1','B12','SH','A8','B8'],width=40.64)
usb_esd(su,'U8','USB_DM','USB_DP','USB_VBUS',203.2,73.66)
component(su,'U12','TUSB320IRWBR',[(1,'CC1','bidirectional','J4_CC1'),(2,'CC2','bidirectional','J4_CC2'),(3,'PORT: NC=DRP','input',None),(4,'VBUS_DET','input','USB_VBUS_DET'),(5,'ADDR: NC=GPIO','input',None),(6,'OUT3','open_collector',None),(7,'OUT1','open_collector',None),(8,'OUT2','open_collector',None),(9,'ID_N','open_collector','USB_ID'),(10,'GND','power_in','GND'),(11,'EN_N','input','GND'),(12,'VDD','power_in','3V3')], 'Package_DFN_QFN:Texas_X2QFN-12_1.6x1.6mm_P0.4mm',243.84,165.1,[1,2,4,12,10,11],[3,5,6,7,8,9],'https://www.ti.com/lit/ds/symlink/tusb320.pdf',width=50.8)
passive(su,res('900k / 1%','USB_VBUS','USB_VBUS_DET'),170.18,246.38)
passive(su,res('10k','3V3','USB_ID'),322.58,210.82,True)
bank(su,[cap('100n / 16V','3V3')],215.9,246.38,'3V3')
passive(su,res('43.2k / 1%','USB_ILIM','GND'),322.58,246.38,True)
passive(su,res('1k / 1%','USB_VBUS','GND'),373.38,246.38,True)
su.text('PORT and ADDR deliberately NC: DRP in GPIO mode. ID low = source attached.\nID drives SoC pin126 and active-low TPS2552 enable. No USB power into main 5V.\n1k VBUS bleed: 5mA at 5V, discharges receptacle-side capacitance on detach.\nCC IC is a 1.6mm X2QFN exception: hot-air/stencil assembly required.\nConfirm OTG role behavior in the selected BSP; static wiring does not prove ISP.',20,290,1.27)
su.section('HOST BULK: DISCONNECT IN SINK MODE',368,43)
# Two PMOS devices have sources joined: their body diodes oppose between VBUS and bulk.
for ref,drain,x in [('Q1','USB_VBUS',398.78),('Q2','USB_HOST_BULK',495.3)]:
 add(ref,'DMP2035U-7',[(1,'G','input'),(2,'S','passive'),(3,'D','passive')],{1:'BULK_GATE',2:'BULK_COMMON',3:drain},'Package_TO_SOT_SMD:SOT-23','DMP2035U-7','https://www.diodes.com/datasheet/download/DMP2035U.pdf',note='Back-to-back PMOS, common sources. Verify gate transient and host-port bulk at first article.')
 register();d.mos(ref,pmos=True);su.place(ref,x,91.44)
component(su,'U13','SN74LVC1G04DBVR',[(1,'NC','no_connect',None),(2,'A','input','USB_ID'),(3,'GND','power_in','GND'),(4,'Y','output','USB_SOURCE_EN'),(5,'VCC','power_in','3V3')],'Package_TO_SOT_SMD:SOT-23-5',431.8,177.8,[2,5,3],[4,1],'https://www.ti.com/lit/ds/symlink/sn74lvc1g04.pdf')
add('Q3','2N7002',[(1,'G','input'),(2,'S','passive'),(3,'D','passive')],{1:'USB_SOURCE_EN',2:'GND',3:'BULK_GATE'},'Package_TO_SOT_SMD:SOT-23','2N7002','https://assets.nexperia.com/documents/data-sheet/2N7002.pdf');register();d.mos('Q3');su.place('Q3',535.94,172.72)
gatepull=res('10k','BULK_COMMON','BULK_GATE');passive(su,gatepull,469.9,127,True)
# Local source/gate connections make the opposed-diode switch auditable on the page.
su.wire('BULK_COMMON',su.pin('Q1',2),(401.32,110.49),(497.84,110.49),su.pin('Q2',2))
su.wire('BULK_COMMON',su.pin(gatepull,1),(469.9,110.49))
su.wire('BULK_GATE',su.pin('Q1',1),(378.46,91.44),(378.46,144.78),(538.48,144.78),su.pin('Q3',3))
su.wire('BULK_GATE',su.pin('Q2',1),(480.06,91.44),(480.06,144.78))
su.wire('BULK_GATE',su.pin(gatepull,2),(469.9,144.78))
passive(su,res('100k','USB_SOURCE_EN','GND'),520.7,231.14,True)
passive(su,res('100k','USB_HOST_BULK','GND'),520.7,274.32,True)
bank(su,[cap('100n / 16V','3V3')],434.34,231.14,'3V3')
su.section('J1 DEDICATED POWER CC TERMINATIONS',20,345);cc_rd(su,'J1',55.88,375.92)
su.text('5.1k Rd does not guarantee 3A. Power-port current detection, inrush\nand simultaneous USB attach/off sequencing remain electrical review holds.',180,362,1.27)

# HDMI and header are split for readable, complete pin maps.
sh=d.sheet('hdmi','HDMI output and protection','TMDS: 100-ohm differential target; no AC coupling or test stubs. Source pin mapping follows BPI-F2S V3.')
sh.section('SOC TRANSMITTER',20,43)
hpins=[134,135,137,138,139,140,141,142,74,76,77]
soc(sh,hpins,91.44,127,width=48.26,right=hpins)
hd={1:'HDMI_D2P',2:'GND',3:'HDMI_D2N',4:'HDMI_D1P',5:'GND',6:'HDMI_D1N',7:'HDMI_D0P',8:'GND',9:'HDMI_D0N',10:'HDMI_CP',11:'GND',12:'HDMI_CN',13:'HDMI_CEC_EXT',14:None,15:'HDMI_SCL_EXT',16:'HDMI_SDA_EXT',17:'GND',18:'HDMI_5V',19:'HDMI_HPD_EXT','SH':'GND'}
add('J8','HDMI-A OUTPUT',[(n,str(n),'passive') for n in hd],hd,'Connector_Video:HDMI_A_Amphenol_10029449-x01xLF_Horizontal','10029449-001RLF',note='Type A 19 contacts plus four SH pads. Footprint manufacturer drawing must be checked against purchased connector.')
box(sh,'J8',508,157.48,left=list(range(1,20)),right=['SH'],width=43.18)
hp={1:('CEC_A',None),2:('SCL_A','HDMI_SCL'),3:('SDA_A','HDMI_SDA'),4:('HPD_A','HDMI_HPD'),5:('LS_OE','3V3'),6:('GND','GND'),7:('CEC_B','HDMI_CEC_EXT'),8:('SCL_B','HDMI_SCL_EXT'),9:('SDA_B','HDMI_SDA_EXT'),10:('HPD_B','HDMI_HPD_EXT'),11:('VCC5V','5V'),12:('CT_HPD','3V3'),13:('5V_OUT','HDMI_5V'),14:('GND','GND'),15:('CLK_N','HDMI_CN'),16:('CLK_P','HDMI_CP'),17:('D0_N','HDMI_D0N'),18:('D0_P','HDMI_D0P'),19:('GND','GND'),20:('D1_N','HDMI_D1N'),21:('D1_P','HDMI_D1P'),22:('D2_N','HDMI_D2N'),23:('D2_P','HDMI_D2P'),24:('VCCA','3V3')}
component(sh,'U14','TPD12S016PWR',[(n,name,'power_in' if n in [6,11,14,19,24] else 'passive',net) for n,(name,net) in hp.items()],'Package_SO:TSSOP-24_4.4x7.8mm_P0.65mm',304.8,139.7,[1,2,3,4,5,6,11,12,24],[7,8,9,10,13,14,15,16,17,18,19,20,21,22,23],'https://www.ti.com/lit/ds/symlink/tpd12s016.pdf',width=55.88)
for net,x in [('3V3',71.12),('5V',162.56),('HDMI_5V',254)]:bank(sh,[cap('100n / 16V',net)],x,287.02,net)
sh.text('DDC at GPIO P7_6/P7_7 (package76/77); HPD at P7_4 (74).\nTPD12S016 provides 3.3/5V translation, DDC pulls, HPD filtering, 55mA HDMI power limit.\nCEC_A is intentionally unused; no software CEC claim. No external 5V pulls on SoC GPIO.\nTPD12S016PWR is currently NRND: availability/approved replacement is a sourcing hold.\nDo not confuse TMDS pin order with HDMI connector contact order; native pin audit checks both.',20,326,1.52)

sg=d.sheet('gpio_header','BPI-F2S compatible 40-pin expansion','Physical assignment follows BPI-F2S V3 J45. Peripheral function is selected by pinmux; this is not Raspberry Pi HAT compatibility.')
gp=[h['sp7021_package_pin'] for h in header_map if h['sp7021_package_pin'] is not None]
soc(sg,gp,99.06,152.4,width=45.72,right=gp[14:])
nets={h['header_pin']:('IO_3V3' if h['signal']=='3V3' else h['signal']) for h in header_map}
add('J9','BPI-F2S 2x20 GPIO',[(n,nets[n],'passive') for n in range(1,41)],nets,'Connector_PinHeader_2.54mm:PinHeader_2x20_P2.54mm_Vertical',note='Verified against local BPI-F2S V3 J45 and tutorial pinmux. Pins1/17 use the SoC IO_3V3 rail; external loads require a power-budget check.')
box(sg,'J9',365.76,152.4,left=list(range(1,41,2)),right=list(range(2,41,2)),width=60.96,step=7.62)
soc(sg,list(extra_gpio),218.44,152.4,width=40.64,right=list(extra_gpio)[7:])
service_nets=['IO_3V3','5V','P5_0','P5_1','P5_2','GND','P5_3','P5_4','P5_5','P5_6',
 'P5_7','P6_0','P6_1','P6_2','P6_3','GND','P6_4','P6_5','3V3','GND',
 '1V25','CORE_0V9','PERIPH_1V25','A_1V25','STH_1V25','EST_1V25','HDMI_1V25','MIPI_1V25',
 'PLL_1V25','DDR_PHY_1V25','DDR_K_1V5','DDR_PHY_1V5','DDR_PLL_3V3','PLL_3V3','USB_3V3','AO_3V3',
 'PWR_EN','RESET_N','DDR_VREF','GND']
add('J10','GPIO + RAIL SENSE 2x20',[(n,str(n),'passive') for n in range(1,41)],dict(enumerate(service_nets,1)),
 'Connector_PinHeader_2.54mm:PinHeader_2x20_P2.54mm_Vertical',
 note='Custom expansion, NOT BPI/RPi pinout: 14 free GPIOs, 22 former measurement signals, four grounds. Internal rails/VREF are sense only; no loads, shunts or external voltage. GPIO requires BSP pinmux configuration.')
box(sg,'J10',510.54,152.4,left=list(range(1,41,2)),right=list(range(2,41,2)),width=50.8,step=7.62)
sg.text('J10: CUSTOM GPIO + RAIL SENSE\n14 GPIOs: G_MX40..53, port5/6.\nInternal rails / VREF: measure only.\nNo shunts or external supply.\nNot a second BPI pinout.',434.34,266.7,1.27)
for i,net in enumerate(['P1_4','P1_5']):passive(sg,res('4.7k','IO_3V3',net),226.06+i*53.34,312.42,True)
sg.text('BH1750 I2C0: pin3 SDA=G_MX12; pin5 SCL=G_MX13. Fitted 4.7k pulls to IO_3V3.\nMCP2515 SPI0 example: 22 CS,24 MISO,26 MOSI,28 CLK,32 IRQ.\nPWM0..3 example: 35,38,37,40. Header UART8/10 is distinct from boot console98/99.\nGPIO is 3.3V only. Do not inject external 5V/3V3 onto power pins. Header external-load budget is unqualified.\nFirmware must select the matching mux profile; conflicting peripheral examples cannot run together.',20,350,1.52)

sd=d.sheet('debug_usb','CH347F USB debug and UART0','Normal use: A7 SWD + UART0. ARM926/8051 JTAG on separate target service pads; no onboard switching.')
usb_c('J3','USB-C DEBUG + UART','DEBUG_VBUS','DEBUG_DM','DEBUG_DP')
box(sd,'J3',76.2,106.68,left=['A4','A9','B4','B9','A5','B5','A6','B6','A7','B7'],right=['A1','A12','B1','B12','SH','A8','B8'],width=40.64)
cc_rd(sd,'J3',40.64,203.2);usb_esd(sd,'U15','DEBUG_DM','DEBUG_DP','DEBUG_VBUS',203.2,78.74)
component(sd,'U16','TLV75533PDBVR',[(1,'IN','power_in','DEBUG_VBUS'),(2,'GND','power_in','GND'),(3,'EN','input','DEBUG_VBUS'),(4,'NC','no_connect',None),(5,'OUT','power_out','UART_ADAPTER_3V3')],'Package_TO_SOT_SMD:SOT-23-5',203.2,157.48,[1,3,2],[5,4],'https://www.ti.com/lit/ds/symlink/tlv755p.pdf')
bank(sd,[cap('1u / 10V X7R','DEBUG_VBUS')],154.94,187.96,'DEBUG_VBUS');bank(sd,[cap('4.7u / 16V X7R','UART_ADAPTER_3V3')],259.08,187.96,'UART_ADAPTER_3V3')
# WCH CH347DS1 v1.4: exposed GND called pad0 in the drawing, library pad29 here.
# GPIO3 (pin9) is software SRST; ACT (pin8) is TRST in the owner's OpenOCD mapping.
dp={1:('XI','input','BR_XI'),2:('XO','output','BR_XO'),3:('RST_N','input','BR_RESET_N'),4:('TXD1','output',None),5:('RXD1','input',None),6:('VIO','power_in','UART_ADAPTER_3V3'),7:('DTR1_CS1','bidirectional',None),8:('ACT_TRST','output',None),9:('GPIO3_SRST','bidirectional','BR_SRST'),10:('DTR0_STRAP','bidirectional',None),11:('CTS1_SCL','bidirectional',None),12:('RTS1_SDA','bidirectional',None),13:('CS0','output',None),14:('SCK','output',None),15:('MISO','input',None),16:('MOSI','output',None),17:('CTS0','input','GND'),18:('RTS0_STRAP','bidirectional',None),19:('TXD0','output','ADAPTER_TX'),20:('GND','power_in','GND'),21:('VCC','power_in','UART_ADAPTER_3V3'),22:('RXD0_FT','input','ADAPTER_RX'),23:('TCK_SWCLK','output','BR_TCK'),24:('TDO','input',None),25:('TDI','output',None),26:('TMS_SWDIO','bidirectional','BR_TMS'),27:('UD_N','bidirectional','DEBUG_DM'),28:('UD_P','bidirectional','DEBUG_DP'),29:('EP_GND','power_in','GND')}
component(sd,'U17','CH347F',[(n,*v) for n,v in dp.items()],'Package_DFN_QFN:WQFN-28-1EP_4x4mm_P0.4mm_EP2.7x2.7mm',424.18,137.16,[21,6,20,29,3,27,28,1,2,17,10,18],[19,22,23,26,25,24,8,9,4,5,7,11,12,13,14,15,16],'https://www.wch-ic.com/downloads/CH347DS1_PDF.html',width=60.96)
# Removable series links isolate the bridge for an external A7 SWD probe.
for i,(net,dest) in enumerate([('BR_TCK','BR_SWCLK'),('BR_TMS','BR_SWDIO')]):
 r=res('33R',net,dest);register();d.passive(r);sd.place(r,525.78,106.68+i*5.08,fields=(523.24,100.33 if i==0 else 116.84))
passive(sd,res('10k','UART_ADAPTER_3V3','BR_RESET_N'),355.6,99.06,True)
bank(sd,[cap('100n / 16V','UART_ADAPTER_3V3')],401.32,60.96,'UART_ADAPTER_3V3')
add('Y3','8MHz / CL12pF',[(1,'XTAL','passive'),(2,'CASE','passive'),(3,'XTAL','passive'),(4,'CASE','passive')],{1:'BR_XI',2:'GND',3:'BR_XO',4:'GND'},'Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm','1C208000BC0R',note='Owner CH347 reference crystal. 18pF loads with estimated 3pF stray; verify startup/drive.')
register();d.styles['Y3'][1]=dict(pins={'1':(-7.62,0,0),'3':(7.62,0,180),'2':(-2.54,7.62,90),'4':(2.54,7.62,90)},width=10.16,height=7.62,caption='',shape=rect(-2.54,-3.81,2.54,3.81)+poly([(-4.445,-3.81),(-4.445,3.81)])+poly([(4.445,-3.81),(4.445,3.81)]));sd.place('Y3',330.2,175.26)
ca=cap('18p / C0G','BR_XI');cb=cap('18p / C0G','BR_XO');passive(sd,ca,302.26,200.66,True);passive(sd,cb,358.14,200.66,True)
for r,pn in [(ca,1),(cb,3)]:a=sd.pin(r,1);sd.wire(sd.net(r,1),sd.pin('Y3',pn),(a[0],175.26),a)
sd.ground_pins('Y3',[2,4],185.42)
bank(sd,[cap('100n / 16V','UART_ADAPTER_3V3')],452.12,60.96,'UART_ADAPTER_3V3')
# Local regulator, oscillator, reset and bypass connections are actual wires.
sd.wire('DEBUG_VBUS',sd.pin('U16',1),(144.78,sd.pin('U16',1)[1]),(144.78,177.8),(154.94,177.8))
sd.wire('DEBUG_VBUS',sd.pin('U16',3),(162.56,sd.pin('U16',3)[1]),(162.56,sd.pin('U16',1)[1]))
sd.wire('UART_ADAPTER_3V3',sd.pin('U16',5),(259.08,sd.pin('U16',5)[1]),(259.08,177.8))
sd.wire('BR_XI',sd.pin('U17',1),(294.64,sd.pin('U17',1)[1]),(294.64,175.26),sd.pin('Y3',1))
sd.wire('BR_XO',sd.pin('U17',2),(373.38,sd.pin('U17',2)[1]),(373.38,175.26),sd.pin('Y3',3))
sd.wire('BR_RESET_N',sd.pin('R46',2),(355.6,sd.pin('U17',3)[1]),sd.pin('U17',3))
sd.wire('UART_ADAPTER_3V3',(452.12,50.8),(381,50.8),(381,sd.pin('U17',6)[1]),sd.pin('U17',6))
sd.wire('UART_ADAPTER_3V3',sd.pin('U17',21),(381,sd.pin('U17',21)[1]))
for pin,ref in [(23,'R44'),(26,'R45')]:connect(sd,'U17',pin,ref,1)
sd.text('UART0 chosen: RXD0 pin22 is the FT input; UART1 RXD1 is not FT. No RTS/CTS flow control.\nNo CH347T mode straps. Leave DTR0/RTS0 startup straps open. VCC and VIO both local 3.3V.\nC98 at VCC21; C101 at VIO6; EP29 = WCH exposed GND0. No vias in EP or any solder pad.\nQFN28 requires paste/hot air; passives remain 0603 or larger. USB has no added series resistors.\nA7 SWD uses R44/R45 links. Remove BOTH before connecting an external SWD probe at J7.',20,352,1.27)

sj=d.sheet('debug_target','A7 SWD and UART isolation','Independent target/bridge supplies. J5 is the ARM926/8051 target TAP for an external probe; no CH347 switching.')
sj.section('BIDIRECTIONAL SWD + UART SWITCH',20,43)
bp={1:('NC','no_connect',None),2:('A1','passive','ADAPTER_TX'),3:('A2','passive','ADAPTER_RX'),4:('A3','passive','BR_SWCLK'),5:('A4','passive','BR_SWDIO'),6:('A5','passive',None),7:('A6','passive',None),8:('A7','passive',None),9:('A8','passive',None),10:('GND','power_in','GND'),11:('B8','passive',None),12:('B7','passive',None),13:('B6','passive',None),14:('B5','passive',None),15:('B4','passive','SWDIO'),16:('B3','passive','SWCLK'),17:('B2','passive','UART_TX'),18:('B1','passive','UART_RX'),19:('OE_N','input','DEBUG_DISABLE'),20:('VCC','power_in','UART_ADAPTER_3V3')}
component(sj,'U5','SN74CB3Q3245PWR',[(n,*v) for n,v in bp.items()],'Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm',134.62,129.54,[2,3,4,5,6,7,8,9,19,20],[18,17,16,15,14,13,12,11,10,1],'https://www.ti.com/lit/ds/symlink/sn74cb3q3245.pdf',width=55.88)
add('Q4','BSS138P',[(1,'G','input'),(2,'S','passive'),(3,'D','passive')],{1:'RESET_N',2:'GND',3:'DEBUG_DISABLE'},'Package_TO_SOT_SMD:SOT-23','BSS138P,215','https://assets.nexperia.com/documents/data-sheet/BSS138P.pdf');register();d.mos('Q4');sj.place('Q4',287.02,106.68)
passive(sj,res('47k','UART_ADAPTER_3V3','DEBUG_DISABLE'),259.08,71.12,True)
passive(sj,res('1M','RESET_N','GND'),238.76,139.7,True)
def fixed_passive(s,ref,value,a,b,x,y):
 add(ref,value,[(1,'1','passive'),(2,'2','passive')],{1:a,2:b},CFP if ref.startswith('C') else RFP);passive(s,ref,x,y,True)
fixed_passive(sj,'C84','100n / 16V','UART_ADAPTER_3V3','GND',50.8,177.8)
fixed_passive(sj,'R26','10k','UART_ADAPTER_3V3','GND',35.56,231.14)
fixed_passive(sj,'R27','100k','UART_ADAPTER_3V3','ADAPTER_TX',111.76,231.14)
fixed_passive(sj,'R28','100k','IO_3V3','UART_RX',187.96,231.14)
sj.text('U5 Ioff isolates an unpowered bridge. Q4 enables only after supervised RESET_N rises.\nUART/SWD disconnect during reset; onboard SWD connect-under-reset is unavailable.\nSWDIO is bidirectional. OE pulls high with 47k; reset gate has a 1M discharge path.\nFirst article: measure leakage and edges in all plug/unplug orders and during rail ramps.',20,270,1.27)
sj.section('OPEN-DRAIN SYSTEM RESET',360,43)
component(sj,'U6','SN74LVC1G07DBVR',[(1,'NC','no_connect',None),(2,'A','input','BR_SRST'),(3,'GND','power_in','GND'),(4,'Y','open_collector','RESET_N'),(5,'VCC','power_in','UART_ADAPTER_3V3')],'Package_TO_SOT_SMD:SOT-23-5',436.88,99.06,[2,5,3],[4,1],'https://www.ti.com/lit/ds/symlink/sn74lvc1g07.pdf')
passive(sj,res('10k','UART_ADAPTER_3V3','BR_SRST'),386.08,68.58,True)
fixed_passive(sj,'C86','100n / 16V','UART_ADAPTER_3V3','GND',381,129.54)
sj.section('ARM926 / 8051: EXTERNAL PROBE SERVICE PADS',350,203)
jp={1:'IO_3V3',2:'GND',3:'A926_TCK',4:'A926_TMS',5:'BOOT_MX2',6:'A926_TDO',7:'BOOT_MX6',8:'RESET_N'}
jn={1:'VTREF_ONLY',2:'GND',3:'TCK',4:'TMS',5:'TDI / MX2',6:'TDO',7:'TRST / MX6',8:'SYS_RESET_N'}
add('J5','ARM926 JTAG SERVICE',[(n,jn[n],'passive') for n in jp],jp,'SP7021:ServicePads_2x04_P1.27mm',note='Bare target pads for external probe, NOT wired to CH347. TDI/TRST share boot straps: probe must remain high-Z through every reset and power-off; connect/enable after sampling. VTref sense only. Fixed TCK, no RTCK.')
box(sj,'J5',495.3,256.54,left=[3,4,6,5,7,8,1,2],right=[],width=55.88)
soc(sj,[104,106,107],363.22,248.92,width=38.1,right={106:-10.16,107:-5.08,104:0})
for sp,jp in [(106,3),(107,4),(104,6)]:connect(sj,'U1',sp,'J5',jp)
# SWD passive defaults when the bridge is absent; normal SWD turnaround remains bidirectional.
passive(sj,res('100k','SWCLK','GND'),73.66,335.28,True)
passive(sj,res('100k','IO_3V3','SWDIO'),177.8,335.28,True)
sj.text('GPIO3 pin9 drives open-drain RESET through U6; Ioff releases it with bridge off.\nCH347 pin8/TDI/TDO are unused. J5 is target JTAG, independent of CH347 SWD.\nJ5 TDI/TRST share MX2/MX6: external probe must be high-Z during every reset.\nNo automatic strap isolation; enable J5 probe only after boot sampling. No tested attach claim.',318,332,1.27)

# Keep the enable transistor and reset input pull-up readable as connected circuits.
sj.wire('UART_ADAPTER_3V3',sj.pin('U5',20),(50.8,sj.pin('U5',20)[1]),sj.pin('C84',1))
sj.wire('DEBUG_DISABLE',sj.pin('U5',19),(91.44,sj.pin('U5',19)[1]),(91.44,193.04),(320.04,193.04),(320.04,86.36),(289.56,86.36),sj.pin('Q4',3))
sj.wire('DEBUG_DISABLE',sj.pin('R47',2),(259.08,86.36),(289.56,86.36))
sj.wire('RESET_N',sj.pin('Q4',1),(238.76,106.68),sj.pin('R48',1))
sj.wire('BR_SRST',sj.pin('R49',2),(386.08,sj.pin('U6',2)[1]),sj.pin('U6',2))
sj.wire('UART_ADAPTER_3V3',sj.pin('U6',5),(396.24,sj.pin('U6',5)[1]),(396.24,114.3),(381,114.3),sj.pin('C86',1))
