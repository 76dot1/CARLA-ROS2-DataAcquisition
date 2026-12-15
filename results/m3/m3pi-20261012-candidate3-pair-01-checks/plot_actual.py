"""ReportLab chart of this actual pair; PNG rendered from an in-memory PDF."""
from pathlib import Path
import json,math
from reportlab.graphics.shapes import Drawing,String,Line,Rect
from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics import renderPDF,renderSVG
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import pypdfium2 as pdfium
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
pdfmetrics.registerFont(TTFont('ChartSans','C:/Windows/Fonts/arial.ttf'))
data={k:json.loads((ROOT/f'results/m3/m3pi-20261012-candidate3-{k}-01-checks/diagnostic-timeline.json').read_text('utf-8')) for k in ['baseline','candidate']}
d=Drawing(1200,1050);d.add(Rect(0,0,1200,1050,fillColor=HexColor('#ffffff'),strokeColor=None))
def text(x,y,t,n=11):d.add(String(x,y,t,fontName='ChartSans',fontSize=n,fillColor=HexColor('#24354a')))
text(55,1010,'Candidate 3 | One fresh actual comparison pair',24)
text(55,983,'Town02 / target 20 km/h / first applied normal throttle = 0 s / no performance retries',12)
blue='#135b9e';orange='#d87415';green='#00806b';red='#b82943';purple='#754ca0';gray='#6b7583'
def chart(kind,fields,x,y,height,limits,title,refs=()):
    rows=[r for r in data[kind] if 0<=r['relative_s']<15]
    p=LinePlot();p.x=x;p.y=y;p.width=480;p.height=height;p.joinedLines=1
    p.data=[[(r['relative_s'],r[key]) for r in rows] for key,label,color in fields]
    for i,(key,label,color) in enumerate(fields):p.lines[i].strokeColor=HexColor(color);p.lines[i].strokeWidth=1.5;p.lines[i].symbol=None
    p.xValueAxis.valueMin=0;p.xValueAxis.valueMax=15;p.xValueAxis.valueStep=3
    p.yValueAxis.valueMin=limits[0];p.yValueAxis.valueMax=limits[1]
    for axis in [p.xValueAxis,p.yValueAxis]:
        axis.labels.fontName='ChartSans';axis.labels.fontSize=10;axis.visibleGrid=1;axis.gridStrokeColor=HexColor('#e8edf2')
    d.add(p);text(x,y+height+39,title,12)
    for i,(key,label,color) in enumerate(fields):
        d.add(Line(x+i*155,y+height+20,x+i*155+18,y+height+20,strokeColor=HexColor(color),strokeWidth=2));text(x+i*155+24,y+height+16,label,10)
    for value,label,color in refs:
        yy=y+(value-limits[0])/(limits[1]-limits[0])*height
        d.add(Line(x,yy,x+480,yy,strokeColor=HexColor(color),strokeWidth=.8,strokeDashArray=[4,4]));text(x+380,yy+3,label,9)
    text(x+165,y-31,'Relative simulation time (s)',10)
    assert all(limits[0]<=value<=limits[1] for seq in p.data for time,value in seq)
maxspeed=max(24,math.ceil(max(r['gt_kmh'] for v in data.values() for r in v if 0<=r['relative_s']<15)))
for kind,x in [('baseline',65),('candidate',655)]:
    text(x,934,'BASELINE' if kind=='baseline' else 'CANDIDATE 3',17)
    chart(kind,[('sensor_kmh','Sensor',orange),('gt_kmh','GT',blue)],x,675,180,(0,maxspeed),'Recorded speed (km/h)',[(20,'Target 20',gray),(21,'Limit 21',red)])
    chart(kind,[('throttle','Throttle',green),('brake','Brake',red)],x,400,170,(0,1.05),'Recorded normalized commands')
    chart(kind,[('integral_after','Stored integral',purple)],x,125,170,(-2,2.1),
          'Reconstructed integral (exact command replay)' if kind=='baseline' else 'Recorded integral (exact replay verified)')
text(65,43,'Lines connect recorded samples. Metrics use unchanged ZOH intervals; one pair does not establish robustness.',11)
svg=HERE/'actual-comparison.svg';png=HERE/'actual-comparison.png'
assert not svg.exists() and not png.exists()
renderSVG.drawToFile(d,str(svg))
doc=pdfium.PdfDocument(renderPDF.drawToString(d));page=doc[0];bitmap=page.render(scale=1.1)
bitmap.to_pil().save(png);bitmap.close();page.close();doc.close()
print('Actual chart rendered; no new vehicle trajectory generated.')
