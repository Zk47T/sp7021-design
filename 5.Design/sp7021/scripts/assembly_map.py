#!/usr/bin/env python3
"""Generate a review/assembly document from the saved board and current netlist."""
from pathlib import Path
import json, hashlib, xml.etree.ElementTree as ET
import pcbnew as k
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A3, landscape
from reportlab.lib.colors import HexColor, black

P=Path(__file__).resolve().parents[1]
R=P/'review'
b=k.LoadBoard(str(P/'sp7021.kicad_pcb'))
F={f.GetReference():f for f in b.GetFootprints()}
root=ET.parse(R/'sp7021.net.xml').getroot()
nets={(n.get('ref'),n.get('pin')):net.get('name').split('/')[-1]
      for net in root.findall('./nets/net') for n in net.findall('node')}
digest=hashlib.sha256((P/'sp7021.kicad_pcb').read_bytes()).hexdigest()
c=canvas.Canvas(str(R/'assembly-map.pdf'),pagesize=landscape(A3))
W,H=landscape(A3)
def title(text,subtitle):
 c.setFillColor(HexColor('#12394a'));c.setFont('Helvetica-Bold',20);c.drawString(32,H-40,text)
 c.setFillColor(black);c.setFont('Helvetica',11);c.drawString(32,H-62,subtitle)
def footer():
 c.setFillColor(black);c.setFont('Helvetica',8)
 c.drawString(32,26,'UNROUTED ENGINEERING CANDIDATE - NOT FOR PRODUCTION | PCB SHA256 '+digest)
def table(x,y,widths,rows,font=10,rowheight=23):
 for i,row in enumerate(rows):
  c.setFillColor(HexColor('#e8f0f4') if i%2==0 else HexColor('#ffffff'))
  c.rect(x,y-rowheight,sum(widths),rowheight,fill=1,stroke=0)
  c.setFillColor(black);c.setFont('Helvetica-Bold' if i==0 else 'Helvetica',font)
  xx=x
  for text,w in zip(row,widths):c.drawString(xx+7,y-rowheight+7,str(text));xx+=w
  y-=rowheight
 return y
def line(text,y,x=32,font=11):
 c.setFont('Helvetica',font);c.drawString(x,y,text)

for side in ['top','bottom']:
 title('SP7021-IF A4 | '+side+' assembly view','90 x 50 mm | 206 fitted parts; 2 ground lands + 1 service-pad group; 4 holes | 0603 imperial or larger; no 0402')
 c.drawImage(str(R/('placement-'+side+'.png')),32,75,width=1120,height=660,preserveAspectRatio=True,anchor='c')
 line('Top: power / SD / debug on left; HDMI right; GPIO above; OTG and buttons below. Bottom image is mirrored as viewed from below.',52)
 footer();c.showPage()

title('BPI-F2S physical header and service connectors','Top view: J9 pin 1 is the leftmost pad nearest the SoC; pin 2 is directly above it. Power and debug USB-C face left; OTG faces downward.')
rows=[['Odd pin','Native net','Even pin','Native net']]
for n in range(1,41,2):rows.append([n,nets['J9',str(n)],n+1,nets['J9',str(n+1)]])
table(32,H-92,[70,150,70,150],rows)
rows=[['J7 pin','Native net']]+[[n,nets['J7',str(n)]] for n in range(1,7)]
table(510,H-92,[85,180],rows)
rows=[['J5 pin','ARM926 / 8051 JTAG']]+[[n,nets['J5',str(n)]] for n in range(1,9)]
table(510,H-275,[85,220],rows,rowheight=20)
y=H-485
for text in ['J7 pin 1 is leftmost in the TOP view. Fitted 1x6, 2.54 mm through-hole header.',
             'J3 CH347F: A7 SWD + UART0 dedicated boot console.',
             'Remove R44/R45 before connecting an external A7 SWD probe.',
             'J5 on BOTTOM: square pad is pin1; odd/even columns as pad map.',
             'J5 is the target TAP, not CH347 JTAG output. VTref is sense only.',
             'J5 TDI/TRST share MX2/MX6: probe high-Z during reset/off.',
             'Enable external JTAG only after boot straps have been sampled.',
             'Onboard SWD connects after reset release; no connect-under-reset.',
             'SD boot is default. Hold BOOT while pressing/releasing RESET.',
             'USB boot means vendor mass-storage recovery, not proven PC flashing.',
             'GPIO is 3.3 V. Do not inject power into header or service pads.']:
 line(text,y,510,font=10);y-=18
line('Examples: I2C0 pins 3/5; SPI0 tutorial pins 22/24/26/28/32; PWM0..3 pins 35/38/37/40.',110)
line('These are physical wiring mappings, not tested firmware demonstrations.',88)
footer();c.showPage()

title('J10: additional GPIO and rail measurements','Custom pinout. J9 above remains BPI-F2S; J10 below replaces TP1..22. Both headers have pin 1 at lower left in TOP view.')
rows=[['Odd pin','Native net','Even pin','Native net']]
for n in range(1,41,2):rows.append([n,nets['J10',str(n)],n+1,nets['J10',str(n+1)]])
table(32,H-92,[70,170,70,170],rows)
y=H-110
for text in ['J10: 14 added GPIOs + 22 measurement signals + 4 grounds.',
             'GPIO_P5_0..7 and GPIO_P6_0..5 were previously unconnected.',
             'These are GPIO indices G_MX40..53; select functions in firmware.',
             'Mux-register encoding is NOT the same number: see source guide.',
             'Internal supplies and DDR_VREF: high-impedance measurement only.',
             'Do not connect loads, shunts, or external voltage to sense pins.',
             'Ground pins: 6, 16, 20, 40; edge ground lands: TP23 and TP24.',
             'Pins 1/2 are IO_3V3 / 5V; external-load budget remains unqualified.',
             'Nominal rail names are identifiers, not accepted voltage limits.',
             'Resolve the applicable silicon supply table before power-on.',
             'This connector is NOT another BPI or Raspberry Pi GPIO pinout.',
             'Use individual leads; a standard 40-pin cable will not span both.',
             'Assemble underside parts and SoC before fitting tall headers.',
             'J9/J10 centres differ by 6.10 mm; body gap is 1.02 mm nominal.',
             'On-board map: J9 upper band; J10 lower band. Each pair is ODD / EVEN.',
             'GPIO P1.4 means P1_4; compact rail aliases are listed on page 5.',
             'No via-in-pad, including either exposed pad. Board is UNROUTED.']:
 line(text,y,550,font=10);y-=24
line('Header pin tables are extracted from the native schematic netlist and checked against native PCB pad nets.',180)
line('Exact front-side pin coordinates: supplemental-header.csv. Component sides and coordinates: placement.csv.',158)
line('High-speed USB and HDMI have no added measurement stubs. No successful hardware operation is claimed.',136)
footer();c.showPage()
title('On-board pin legend key','All 80 J9/J10 pins and all six J7 pins are labelled in front silkscreen, clear of populated header bodies.')
labels=json.loads((R/'label-review.json').read_text())['pin_labels']
rows=[['Connector pin','Silkscreen','Native net']]
seen=set()
for row in labels:
 if row['silk']!=row['native_net'] and row['silk'] not in seen:
  if row['native_net'].startswith(('P1_','P2_','P3_','P4_','P5_','P6_')):continue
  seen.add(row['silk']);rows.append([row['ref']+'.'+str(row['pin']),row['silk'],row['native_net']])
table(32,H-92,[120,140,210],rows,font=10,rowheight=23)
y=H-112
for text in ['The printed J9 map is the upper band; J10 is the lower band.',
 'Twenty columns align with the twenty header pin columns.',
 'Within a column the left legend is ODD and the right is EVEN.',
 'Example: J9 first column reads 3V3 / 5V = pins 1 / 2.',
 'Pins 1, 2, 39 and 40 are marked beside both large headers.',
 'P1.4 means GPIO_P1_4; use the BPI mapping for peripheral functions.',
 'J7 labels correspond directly to the six physical SWD pins.',
 'J7 VTREF is IO_3V3 sensing only. Remove R44/R45 before probing.',
 'J10 internal rails remain high-impedance measurement connections.',
 'The 0.8 mm header map uses 0.15 mm strokes; confirm fab silk process.',
 'Nominal rail names do not resolve the silicon-voltage qualification gate.']:
 line(text,y,545,font=10);y-=25
footer();c.save()
print(R/'assembly-map.pdf')
