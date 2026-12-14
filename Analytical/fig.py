from reportlab.pdfgen.canvas import Canvas
import csv
data=list(csv.DictReader(open('operating.csv')))
c=Canvas('Audit.pdf',pagesize=(360,244))
for row,(key,maximum,lab) in enumerate([('release',1,'Probability of release'),('targets',320,'Expected released targets')]):
 y=147-108*row
 c.setFont('Helvetica-Bold',11);c.setFillColorRGB(.1,.18,.25);c.drawString(37,y+80,lab)
 for j in range(5):
  c.setFont('Helvetica',9);c.drawRightString(31,y+18*j-3,'%g'%(maximum*j/4));c.setStrokeColorRGB(.84,.88,.91);c.setLineWidth(.5);c.line(37,y+j*18,342,y+j*18)
 for l,col in [(1,(.79,.32,.09)),(3,(.02,.39,.47))]:
  c.setStrokeColorRGB(*col);c.setLineWidth(1.7);c.setDash([4,2] if l==1 else [])
  pts=[(37+305*int(a['E'])/40,y+72*float(a[key])/maximum) for a in data if int(a['looks'])==l]
  path=c.beginPath();path.moveTo(*pts[0])
  for pt in pts[1:]:path.lineTo(*pt)
  c.drawPath(path)
  x=211 if l==3 else 286;c.line(x,231,x+16,231);c.setDash([]);c.drawString(x+19,228,'Staged' if l==3 else 'Single')
for i in range(0,41,5):c.drawCentredString(37+305*i/40,25,str(i))
c.drawCentredString(190,8,'Initial number of errors in the frozen list');c.save()
