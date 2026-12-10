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
for i,net in enumerate(['P1_4','P1_5']):passive(sg,res('4.7k','IO_3V3',net),226.06+i*53.34,312.42,True)
sg.text('BH1750 I2C0: pin3 SDA=G_MX12; pin5 SCL=G_MX13. Fitted 4.7k pulls to IO_3V3.\nMCP2515 SPI0 example: 22 CS,24 MISO,26 MOSI,28 CLK,32 IRQ.\nPWM0..3 example: 35,38,37,40. Header UART8/10 is distinct from boot console98/99.\nGPIO is 3.3V only. Do not inject external 5V/3V3 onto power pins. Header external-load budget is unqualified.\nFirmware must select the matching mux profile; conflicting peripheral examples cannot run together.',20,350,1.52)

sd=d.sheet('debug_usb','USB debug bridge and console','CH347T mode3 gives UART1 + JTAG. Bridge power comes only from J3; no bridge-to-board power tie.')
usb_c('J3','USB-C DEBUG + UART','DEBUG_VBUS','DEBUG_DM','DEBUG_DP')
box(sd,'J3',76.2,106.68,left=['A4','A9','B4','B9','A5','B5','A6','B6','A7','B7'],right=['A1','A12','B1','B12','SH','A8','B8'],width=40.64)
cc_rd(sd,'J3',40.64,203.2);usb_esd(sd,'U15','DEBUG_DM','DEBUG_DP','DEBUG_VBUS',203.2,78.74)
component(sd,'U16','TLV75533PDBVR',[(1,'IN','power_in','DEBUG_VBUS'),(2,'GND','power_in','GND'),(3,'EN','input','DEBUG_VBUS'),(4,'NC','no_connect',None),(5,'OUT','power_out','UART_ADAPTER_3V3')],'Package_TO_SOT_SMD:SOT-23-5',203.2,157.48,[1,3,2],[5,4],'https://www.ti.com/lit/ds/symlink/tlv755p.pdf')
bank(sd,[cap('1u / 10V X7R','DEBUG_VBUS')],154.94,218.44,'DEBUG_VBUS');bank(sd,[cap('1u / 10V X7R','UART_ADAPTER_3V3')],259.08,218.44,'UART_ADAPTER_3V3')
dp={1:('RST_N','input','BR_RESET_N'),2:('CTS1','input','GND'),3:('TXD1','output','ADAPTER_TX'),4:('RXD1','input','ADAPTER_RX'),5:('TMS','output','BR_TMS'),6:('TCK','output','BR_TCK'),7:('TDO','input','BR_TDO'),8:('TDI','output','BR_TDI'),9:('TRST','output','BR_TRST'),10:('DTR1_MODE0','bidirectional','BR_MODE0'),11:('GPIO','bidirectional',None),12:('GPIO','bidirectional',None),13:('RTS1_MODE1','bidirectional','BR_MODE1'),14:('VCC','power_in','UART_ADAPTER_3V3'),15:('ACT','output',None),16:('UD_N','bidirectional','DEBUG_DM'),17:('UD_P','bidirectional','DEBUG_DP'),18:('GND','power_in','GND'),19:('XI','input','BR_XI'),20:('XO','output','BR_XO')}
component(sd,'U17','CH347T',[(n,*v) for n,v in dp.items()],'Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm',424.18,119.38,[14,18,1,16,17,19,20,10,13],[2,3,4,5,6,7,8,9,11,12,15],'https://www.wch-ic.com/downloads/CH347DS1_PDF.html',width=50.8)
for i,net in enumerate(['BR_MODE0','BR_MODE1']):passive(sd,res('4.7k',net,'GND'),365.76+i*50.8,241.3,True)
passive(sd,res('10k','UART_ADAPTER_3V3','BR_RESET_N'),525.78,223.52,True)
bank(sd,[cap('100n / 16V','UART_ADAPTER_3V3')],317.5,287.02,'UART_ADAPTER_3V3')
# Crystal comes from the owner's CH347 reference BOM: KDS CL12pF, 18pF loads provisional with 3pF stray.
add('Y3','8MHz / CL12pF',[(1,'XTAL','passive'),(2,'CASE','passive'),(3,'XTAL','passive'),(4,'CASE','passive')],{1:'BR_XI',2:'GND',3:'BR_XO',4:'GND'},'Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm','1C208000BC0R',note='CH347 reference crystal. 18pF loads with estimated 3pF stray; verify startup/drive.')
register();d.styles['Y3'][1]=dict(pins={'1':(-7.62,0,0),'3':(7.62,0,180),'2':(-2.54,7.62,90),'4':(2.54,7.62,90)},width=10.16,height=7.62,caption='',shape=rect(-2.54,-3.81,2.54,3.81)+poly([(-4.445,-3.81),(-4.445,3.81)])+poly([(4.445,-3.81),(4.445,3.81)]));sd.place('Y3',152.4,292.1)
ca=cap('18p / C0G','BR_XI');cb=cap('18p / C0G','BR_XO');passive(sd,ca,124.46,317.5,True);passive(sd,cb,180.34,317.5,True)
for r,pn in [(ca,1),(cb,3)]:a=sd.pin(r,1);sd.wire(sd.net(r,1),sd.pin('Y3',pn),(a[0],292.1),a)
sd.ground_pins('Y3',[2,4],302.26)
sd.text('Mode3: both DTR1/MODE0 and RTS1/MODE1 pulled LOW at bridge reset.\nUART1 goes through U5/U6 to the dedicated SP7021 boot console.\nCH347T does not provide the CH347F SWD feature: use separate J7 for A7 SWD.\nBridge USB enumerates independently of target power. No extra series resistors on UD+/UD-.',20,365,1.52)

sj=d.sheet('debug_target','Debug isolation and boot-strap protection','Default: JTAG outputs disabled. Reset clears DEBUG ARM. Press ARM only after reset has released and the boot straps have been sampled.')
sj.section('ARM926 / 8051 TAP; NOT THE A7 SWD PORT',20,43)
soc(sj,[104,105,106,107],500.38,119.38,width=53.34,right=[104,105,106,107])
# Four unidirectional target outputs with Ioff. All enables follow target-powered latch /Q.
bp={1:('OE1_N','input','JTAG_DISABLE'),2:('A1','input','BR_TCK'),3:('Y1','tri_state','A926_TCK'),4:('OE2_N','input','JTAG_DISABLE'),5:('A2','input','BR_TMS'),6:('Y2','tri_state','A926_TMS'),7:('GND','power_in','GND'),8:('Y3','tri_state','BOOT_MX2'),9:('A3','input','BR_TDI'),10:('OE3_N','input','JTAG_DISABLE'),11:('Y4','tri_state','BOOT_MX6'),12:('A4','input','BR_TRST'),13:('OE4_N','input','JTAG_DISABLE'),14:('VCC','power_in','3V3')}
component(sj,'U18','74LVC125APW,118',[(n,*v) for n,v in bp.items()],'Package_SO:TSSOP-14_4.4x5mm_P0.65mm',261.62,114.3,[2,5,9,12,1,4,10,13],[3,6,8,11,14,7],'https://assets.nexperia.com/documents/data-sheet/74LVC125A.pdf',width=53.34)
component(sj,'U19','SN74LVC1G125DBVR',[(1,'OE_N','input','GND'),(2,'A','input','A926_TDO'),(3,'GND','power_in','GND'),(4,'Y','tri_state','BR_TDO'),(5,'VCC','power_in','UART_ADAPTER_3V3')],'Package_TO_SOT_SMD:SOT-23-5',93.98,116.84,[2,5,3],[4,1],'https://www.ti.com/lit/ds/symlink/sn74lvc1g125.pdf')
component(sj,'U20','SN74LVC1G74DCTR',[(1,'CLK','input','DEBUG_ARM'),(2,'D','input','3V3'),(3,'Q_N','output','JTAG_DISABLE'),(4,'GND','power_in','GND'),(5,'Q','output',None),(6,'CLR_N','input','RESET_N'),(7,'PRE_N','input','3V3'),(8,'VCC','power_in','3V3')],'SP7021:SSOP8_TI_DCT0008A',251.46,281.94,[1,2,6,7],[3,4,5,8],'https://www.ti.com/lit/ds/symlink/sn74lvc1g74.pdf')
arm=two('SW','DEBUG ARM','3V3','DEBUG_ARM','Button_Switch_SMD:SW_SPST_EVQP7A','EVQP7A01P');passive(sj,arm,109.22,264.16)
passive(sj,res('10k','DEBUG_ARM','GND'),149.86,292.1,True)
for i,net in enumerate(['BR_TCK','BR_TMS','BR_TDI','BR_TRST','A926_TDO']):passive(sj,res('100k',net,'GND'),50.8+i*66.04,208.28,True)
for net,x in [('3V3',355.6),('3V3',416.56),('UART_ADAPTER_3V3',477.52)]:bank(sj,[cap('100n / 16V',net)],x,302.26,net)
passive(sj,res('10k','3V3','JTAG_DISABLE'),477.52,251.46,True)
sj.text('U18 Ioff prevents debugger outputs from powering an off target. U19 protects an off bridge.\nRESET_N clears U20, so TDI/TRST cannot override MX2/MX6 during a target reset.\nPress ARM after boot sampling. Each target reset requires rearming. Do not hold ARM during reset.\nUse fixed, initially slow JTAG clock; RTCK is intentionally NC. TRST is distinct from system reset.\nNo claim of a working OpenOCD target configuration or successful debug session until tested.\nTarget TAP selection and A7 SWD access must be verified against applicable Sunplus debug documentation.',20,352,1.27)
