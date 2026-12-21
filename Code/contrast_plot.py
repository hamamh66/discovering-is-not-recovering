"""H. Hamam. Run after scope.py. Requires reportlab."""
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from pathlib import Path
import csv
root=Path(__file__).resolve().parents[1]
with (root/'Results/Scope/paired.csv').open() as f: rows=list(csv.DictReader(f))
c=Canvas(str(root/'Figures/Contrasts.pdf'),pagesize=(478,181))
def label(x,y,s,b=False,align='left'):
    c.setFillColor(HexColor('#132e41'));c.setFont('Helvetica-Bold' if b else 'Helvetica',9)
    (c.drawString if align=='left' else c.drawCentredString)(x,y,s)
for i,(ds,title) in enumerate([('nb','A    N-BaIoT   /   Mirai'),('cic','B    CICIoT2023   /   Seven categories')]):
    x0=26+239*i
    label(x0-19,167,title,True)
    X=lambda b:x0+195*b/1000
    Y=lambda y:98+2.8*y
    for y in (-20,-10,0,10,20):
        c.setStrokeColor(HexColor('#768694' if y==0 else '#dae2e5'));c.setLineWidth(.55);c.line(x0,Y(y),X(1000),Y(y))
        label(x0-15,Y(y)-3,str(y))
    for b in (0,250,500,750,1000):label(X(b),29,str(b),False,'center')
    for j,(arm,col) in enumerate([('random','#006d77'),('diversity','#b54916')]):
        xy=[(X(int(r['labels'])),Y(float(r['difference_pp']))) for r in rows if r['dataset']==ds and r['comparator']==arm]
        c.setStrokeColor(HexColor(col));c.setLineWidth(1.7);c.setDash([4,2] if j else [])
        for p,q in zip(xy,xy[1:]):c.line(*p,*q)
        c.setDash([])
        for x,y in xy[::5]:
            c.setFillColor(HexColor(col))
            if j:c.rect(x-2,y-2,4,4,fill=1,stroke=0)
            else:c.circle(x,y,2,fill=1,stroke=0)
label(6,7,'Recall difference (pp) by labels spent',True)
for j,(s,col) in enumerate([('Audit minus random','#006d77'),('Audit minus diversity','#b54916')]):
    x=206+137*j;c.setStrokeColor(HexColor(col));c.setDash([4,2] if j else []);c.line(x,10,x+19,10);label(x+24,7,s)
c.save()
