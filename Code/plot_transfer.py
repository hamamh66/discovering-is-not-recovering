from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
import pandas as pd
from pathlib import Path
base=Path(__file__).resolve().parents[1]
d=pd.read_csv(base/'Results/policy_transfer.csv')
p=d.groupby(['target','policy','seen','device']).macro_f1.mean()*100
c=canvas.Canvas(str(base/'Figures'/'Transfer.pdf'),pagesize=(344,228))
blue='#145E77';red='#B35023';grey='#405568'
def txt(x,y,s,z=9,col=grey,b=False):
 c.setFont('Helvetica-Bold' if b else 'Helvetica',z);c.setFillColor(HexColor(col));c.drawString(x,y,s)
def xp(n):return 89+2.4*n
for i in range(0,101,20):
 c.setStrokeColor(HexColor('#D3DCE2'));c.setLineWidth(.6);c.line(xp(i),25,xp(i),202)
 txt(xp(i)-5,12,str(i))
txt(3,12,'Macro-F1 (%)',9,b=True)
txt(87,213,'Family excluded',9,red,True);txt(217,213,'Family seen',9,blue,True)
for k,(fam,lab) in enumerate([('mirai','Mirai'),('gafgyt','Gafgyt')]):
 top=190-93*k
 txt(3,top,lab,10,grey,True)
 for j,(pol,label) in enumerate([('proposed','Proposed'),('entropy_only','Entropy'),('diversity_only','Diversity')]):
  y=top-19-23*j;txt(7,y-3,label)
  a,b=[p.loc[fam,pol,seen] for seen in [False,True]]
  c.setStrokeColor(HexColor('#9EAFBD'));c.setLineWidth(1.5);c.line(xp(a.mean()),y,xp(b.mean()),y)
  for group,color in [(a,red),(b,blue)]:
   c.setFillColor(HexColor(color))
   for index,value in enumerate(group):c.circle(xp(value),y+2*(index-3),1.55,fill=1,stroke=0)
   c.rect(xp(group.mean())-1.4,y-7,2.8,14,fill=1,stroke=0)
c.save()
