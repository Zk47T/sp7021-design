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
 title('SP7021-IF A2 | '+side+' assembly view','90 x 50 mm | 204 fitted parts; 24 bare test pads + 2 service-pad groups; 4 holes | 0603 imperial or larger; no 0402')
 c.drawImage(str(R/('placement-'+side+'.png')),32,75,width=1120,height=660,preserveAspectRatio=True,anchor='c')
 line('Top: SD left, HDMI right, GPIO above, power / debug / OTG below. Bottom image is mirrored as viewed from below.',52)
 footer();c.showPage()

title('BPI-F2S physical header and service connectors','Top view: J9 pin 1 is the leftmost pad nearest the SoC; pin 2 is directly above it. USB connectors face downward.')
rows=[['Odd pin','Native net','Even pin','Native net']]
for n in range(1,41,2):rows.append([n,nets['J9',str(n)],n+1,nets['J9',str(n+1)]])
table(32,H-92,[70,150,70,150],rows)
rows=[['J7 pin','Native net']]+[[n,nets['J7',str(n)]] for n in range(1,7)]
table(510,H-92,[85,180],rows)
rows=[['J5 pin','ARM926 / 8051 JTAG']]+[[n,nets['J5',str(n)]] for n in range(1,9)]
table(510,H-275,[85,220],rows,rowheight=20)
y=H-485
for text in ['J7 pin 1 is leftmost in the TOP view. Bare pads, no fitted header.',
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

title('Rail and service test-point map','All listed test points are on the front. Coordinates are millimetres from the upper-left board corner; +X right, +Y down.')
for block in range(2):
 rows=[['Reference','Native net','X mm','Y mm']]
 for i in range(1+block*12,13+block*12):
  ref='TP'+str(i);p=F[ref].GetPosition()
  rows.append([ref,nets[ref,'1'],f'{k.ToMM(p.x):.2f}',f'{k.ToMM(p.y):.2f}'])
 table(32+block*570,H-100,[80,220,85,85],rows)
line('Nominal values in net names are design identifiers, not accepted measurement limits.',300)
line('Resolve the applicable SP7021 electrical table before power-on. Use the first-article plan in README.md.',278)
line('Ground test points are TP23 and TP24. Never probe TMDS or USB differential lanes using added test stubs.',256)
line('Assembly exceptions: U1 EP LQFP, U12 X2QFN and U17 CH347F QFN require paste/hot-air; passives remain 0603 or larger.',214)
line('No via-in-pad, including U1 EP177 and U17 EP29. Thermal spreading and off-pad ground vias remain routing work.',192)
line('Fit and inspect the underside components before installing tall top-side connectors; validate the EP solder process.',170)
line('Full component reference, value, footprint, side and coordinates: placement.csv. This PDF is not a placement machine file.',126)
footer();c.save()
print(R/'assembly-map.pdf')
