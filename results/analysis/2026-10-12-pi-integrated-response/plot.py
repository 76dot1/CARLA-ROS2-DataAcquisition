"""Scientific plots of stored samples; no simulated trajectories."""
from pathlib import Path
import json
from reportlab.graphics.shapes import Drawing,String,Line,Rect
from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics import renderPDF,renderSVG
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import pypdfium2 as pdfium
HERE=Path(__file__).resolve().parent
data=json.loads((HERE/'timelines.json').read_text('utf-8'))
pdfmetrics.registerFont(TTFont('Arial','C:/Windows/Fonts/arial.ttf'))
d=Drawing(1200,1070);d.add(Rect(0,0,1200,1070,fillColor=HexColor('#ffffff'),strokeColor=None))
def text(x,y,t,size=11):d.add(String(x,y,t,fontName='Arial',fontSize=size,fillColor=HexColor('#24354a')))
text(55,1035,'Stored actual response | PI effort is not vehicle acceleration',23)
text(55,1009,'C3: first 20 km/h crossing (left) and maximum speed (right). No new run or dynamics model.',12)
colors=['#1765a3','#d47817','#7f48a4','#007c69']
def chart(x,y,lo,hi,fields,limits,title,refs=()):
    rows=[r for r in data['C3'] if lo-1e-6<=r['t']<=hi+1e-6]
    p=LinePlot();p.x=x;p.y=y;p.width=480;p.height=150;p.joinedLines=1
    p.data=[[(r['t'],r[key]) for r in rows] for key,label in fields]
    for i,_ in enumerate(fields):p.lines[i].strokeColor=HexColor(colors[i]);p.lines[i].strokeWidth=1.6;p.lines[i].symbol=None
    p.xValueAxis.valueMin=lo;p.xValueAxis.valueMax=hi;p.xValueAxis.valueStep=.25
    p.yValueAxis.valueMin=limits[0];p.yValueAxis.valueMax=limits[1]
    for axis in [p.xValueAxis,p.yValueAxis]:axis.labels.fontName='Arial';axis.labels.fontSize=9;axis.visibleGrid=1;axis.gridStrokeColor=HexColor('#e5eaf0')
    d.add(p);text(x,y+187,title,12)
    for i,(_,label) in enumerate(fields):
        d.add(Line(x+145*i,y+166,x+145*i+15,y+166,strokeColor=HexColor(colors[i]),strokeWidth=2));text(x+145*i+20,y+162,label,10)
    for value in refs:
        yy=y+(value-limits[0])/(limits[1]-limits[0])*150
        d.add(Line(x,yy,x+480,yy,strokeColor=HexColor('#8993a0'),strokeDashArray=[4,4]))
    assert all(limits[0]<=v<=limits[1] for seq in p.data for _,v in seq)
for x,lo,hi in [(65,4.25,5.5),(655,8.0,9.25)]:
    chart(x,770,lo,hi,[('gt_kmh','GT'),('sensor_kmh','Sensor')],(15,23),'Recorded speed (km/h)',[20,21])
    chart(x,540,lo,hi,[('p','P term'),('i','I term'),('u_raw','P + I')],(-.4,.9),'Reconstructed normalized effort (not m/s2)',[0])
    chart(x,310,lo,hi,[('throttle','Throttle'),('brake','Brake')],(0,.85),'Recorded applied-command request',[0])
    chart(x,80,lo,hi,[('a_before','Previous 50 ms'),('a_after','Next 50 ms')],(-8,15),'GT speed difference / dt (m/s2)',[0])
    text(x+130,48,'Time since first normal throttle (s)',11)
text(65,17,'Next-interval response is observational: hidden vehicle state and subsequent commands prevent pure causal delay identification.',10)
png=HERE/'response.png';svg=HERE/'response.svg';assert not png.exists() and not svg.exists()
renderSVG.drawToFile(d,str(svg))
doc=pdfium.PdfDocument(renderPDF.drawToString(d));page=doc[0];bitmap=page.render(scale=1.15)
bitmap.to_pil().save(png);bitmap.close();page.close();doc.close()
print('Stored response figure saved.')
