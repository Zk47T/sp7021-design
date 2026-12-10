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
 title('SP7021-IF A1 | '+side+' assembly view','90 x 50 mm | 244 schematic parts + 4 mounting holes | 0603 imperial or larger; no 0402')
 c.drawImage(str(R/('placement-'+side+'.png')),32,75,width=1120,height=660,preserveAspectRatio=True,anchor='c')
 line('Top: SD left, HDMI right, GPIO above, power / debug / OTG below. Bottom image is mirrored as viewed from below.',52)
 footer();c.showPage()

title('BPI-F2S physical header and service connectors','Top view: J9 pin 1 is the leftmost pad nearest the SoC; pin 2 is directly above it. USB connectors face downward.')
rows=[['Odd pin','Native net','Even pin','Native net']]
for n in range(1,41,2):rows.append([n,nets['J9',str(n)],n+1,nets['J9',str(n+1)]])
table(32,H-92,[70,150,70,150],rows)
rows=[['J7 pin','Native net']]+[[n,nets['J7',str(n)]] for n in range(1,7)]
table(510,H-92,[85,180],rows)
y=H-285
for text in ['J7 pin 1 is leftmost when viewed from the top.',
             'J7 is A7 SWD; J3 USB JTAG serves ARM926/8051.',
             'J3 USB also carries the dedicated boot UART.',
             'Do not use header UART8/10 as the boot console.',
             'GPIO is 3.3 V. Do not inject external power into J9.',
             'Use the matching BSP pinmux; no Raspberry Pi HAT claim.',
             '', 'SD boot: leave J5 and J6 without shunts.',
             'USB host boot: J6 only; change while unpowered.',
             'Both shunts select unsupported eMMC mode.',
             'After reset, press SW2 to arm JTAG after strap sampling.',
             'Do not hold SW2 through reset. Each reset disarms JTAG.']:
 line(text,y,510);y-=22
line('Examples: I2C0 pins 3/5; SPI0 tutorial pins 22/24/26/28/32; PWM0..3 pins 35/38/37/40.',110)
line('These are physical wiring mappings, not tested firmware demonstrations.',88)
footer();c.showPage()

title('Rail and service test-point map','All listed test points are on the front. Coordinates are millimetres from the upper-left board corner; +X right, +Y down.')
for block in range(2):
 rows=[['Reference','Native net','X mm','Y mm']]
 for i in range(1+block*14,15+block*14):
  ref='TP'+str(i);p=F[ref].GetPosition()
  rows.append([ref,nets[ref,'1'],f'{k.ToMM(p.x):.2f}',f'{k.ToMM(p.y):.2f}'])
 table(32+block*570,H-100,[80,220,85,85],rows)
line('Nominal values in net names are design identifiers, not accepted measurement limits.',300)
line('Resolve the applicable SP7021 electrical table before power-on. Use the first-article plan in README.md.',278)
line('Ground test points are TP23 through TP28. Never probe TMDS or USB differential lanes using added test stubs.',256)
line('Assembly exceptions: U1 exposed-pad LQFP and U12 X2QFN require hot-air/reflow; passives remain 0603 or larger.',214)
line('No via-in-pad, including exposed pad 177. Thermal spreading and off-pad ground vias remain routing work.',192)
line('Fit and inspect the underside components before installing tall top-side connectors; validate the EP solder process.',170)
line('Full component reference, value, footprint, side and coordinates: placement.csv. This PDF is not a placement machine file.',126)
footer();c.save()
print(R/'assembly-map.pdf')
