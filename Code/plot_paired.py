"""Make the paired device figure after summarise.py."""
from pathlib import Path
import pandas as pd
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
base=Path(__file__).resolve().parents[1]
d=pd.read_csv(base/'Results'/'paired_scores.csv').sort_values(['device','seed'])
labels=['Danmini','Ecobee','Ennio','Philips','Provision 737E','Provision 838','Samsung','SimpleHome 1002','SimpleHome 1003']
colors=['#225D86','#DF7135','#137E70']
c=canvas.Canvas(str(base/'Figures'/'Devices.pdf'),pagesize=(504,260))
def text(x,y,s,sz=9,bold=False,anchor='left',col='#233952'):
 c.setFillColor(HexColor(col));c.setFont('Helvetica-Bold' if bold else 'Helvetica',sz)
 (c.drawCentredString if anchor=='c' else c.drawString)(x,y,s)
for i,l in enumerate(labels):
 y=209-i*21
 if i%2==0:
  c.setFillColor(HexColor('#F1F5F7'));c.rect(2,y-10,497,21,fill=1,stroke=0)
 text(6,y-3,l,9)
for j,(ref,name,lo,hi,ticks) in enumerate([('entropy_only','vs entropy',-1,12,[0,4,8,12]),('reserve_direct','vs direct labels',-1,12,[0,4,8,12]),('audit_labels_only','vs inspected only',-.06,.02,[-.06,-.04,-.02,0,.02])]):
 x=101+135*j
 text(x+57,231,name,10,True,'c')
 def pos(z):return x+113*(z-lo)/(hi-lo)
 for t in ticks:
  c.setStrokeColor(HexColor('#47617A' if t==0 else '#D2DFE6'));c.setLineWidth(.8 if t==0 else .45);c.line(pos(t),31,pos(t),220)
  text(pos(t),20,f'{t:g}',8,False,'c')
 for i,(_,g) in enumerate(d.groupby('device')):
  for k,row in enumerate(g.itertuples()):
   value=100*(row.proposed-getattr(row,ref))
   assert lo<=value<=hi,(ref,value)
   c.setFillColor(HexColor(colors[k]));c.circle(pos(value),209-i*21+(1-k)*5,2,fill=1,stroke=0)
text(6,232,'Gateway',10,True)
for i,color in enumerate(colors):text(149+84*i,247,'Seed '+str(i),9,True,'left',color)
text(252,5,'Proposed minus comparator, macro-F1 percentage points',9,True,'c')
c.save()
