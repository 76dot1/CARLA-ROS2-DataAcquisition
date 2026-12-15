"""Standard reportlab scientific charts from observed data and labelled PI replay."""
from pathlib import Path
import json
from reportlab.graphics.shapes import Drawing,String,Line,Rect
from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics import renderPDF,renderSVG
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import pypdfium2 as pdfium
pdfmetrics.registerFont(TTFont('AnalysisSans','C:/Windows/Fonts/arial.ttf'))
HERE=Path(__file__).resolve().parent
FIG=HERE/'figures-v3';FIG.mkdir(exist_ok=False)
data={k:json.loads((HERE/(k+'-timeline.json')).read_text()) for k in ['baseline','candidate']}
blue='#135b9e';orange='#d87415';green='#00806b';red='#b82943';gray='#6b7583';purple='#754ca0'
W,H=1200,1330
def text(d,x,y,t,size=11,color='#26364a'):
    d.add(String(x,y,t,fontName='AnalysisSans',fontSize=size,fillColor=HexColor(color)))
def frame(title,subtitle):
    d=Drawing(W,H);d.add(Rect(0,0,W,H,fillColor=HexColor('#ffffff'),strokeColor=None))
    text(d,55,H-38,title,23);text(d,55,H-64,subtitle,12,gray)
    return d
def chart(d,kind,fields,box,xrange,yrange,step,title,markers=True):
    x,y,w,h=box;rr=[r for r in data[kind] if xrange[0]-1e-6<=r['relative_s']<=xrange[1]+1e-6]
    p=LinePlot();p.x=x;p.y=y;p.width=w;p.height=h
    p.data=[[(r['relative_s']-xrange[0],r[key]) for r in rr if r[key] is not None] for key,label,color,dash in fields]
    p.joinedLines=1
    for i,(_,label,color,dash) in enumerate(fields):
        p.lines[i].strokeColor=HexColor(color);p.lines[i].strokeWidth=1.6;p.lines[i].symbol=None
        if dash:p.lines[i].strokeDashArray=dash
    p.xValueAxis.valueMin=0.;p.xValueAxis.valueMax=xrange[1]-xrange[0];p.xValueAxis.valueStep=step
    p.xValueAxis.labelTextFormat=lambda v:f'{v+xrange[0]:.2f}'.rstrip('0').rstrip('.')
    p.yValueAxis.valueMin=yrange[0];p.yValueAxis.valueMax=yrange[1]
    for a in [p.xValueAxis,p.yValueAxis]:
        a.labels.fontName='AnalysisSans';a.labels.fontSize=10;a.visibleGrid=1;a.gridStrokeColor=HexColor('#e8edf2');a.strokeColor=HexColor(gray)
    d.add(p);text(d,x,y+h+37,title,12)
    xx=x
    for key,label,color,dash in fields:
        d.add(Line(xx,y+h+19,xx+20,y+h+19,strokeColor=HexColor(color),strokeWidth=2,strokeDashArray=dash))
        text(d,xx+25,y+h+15,label,10,color);xx+=max(115,len(label)*5+32)
    text(d,x+w/2-65,y-32,'Relative simulation time (s)',10,gray)
    if kind=='candidate' and markers:
        for index,t in enumerate([4.5,8.65,9.1,12.6,13.1],1):
            if not xrange[0]<=t<=xrange[1]:continue
            xx=x+(t-xrange[0])/(xrange[1]-xrange[0])*w
            d.add(Line(xx,y,xx,y+h,strokeColor=HexColor(red),strokeWidth=.7,strokeDashArray=[3,4]))
            text(d,xx+2,y+h-13-(index%2)*13,'E'+str(index),9,red)
    for seq in p.data:
        assert all(yrange[0]<=v<=yrange[1] for t,v in seq),(title,min(v for t,v in seq),max(v for t,v in seq))
def save(name,d):
    renderPDF.drawToFile(d,str(FIG/(name+'.pdf')));renderSVG.drawToFile(d,str(FIG/(name+'.svg')))
    doc=pdfium.PdfDocument(str(FIG/(name+'.pdf')));page=doc[0];bmp=page.render(scale=1.1)
    bmp.to_pil().save(FIG/(name+'.png'));bmp.close();page.close();doc.close()

d=frame('Straight PI | Two actual runs, aligned at first positive throttle',
        'Town02, target 20 km/h | Measured speeds/commands; P and I are reconstructed, not directly logged')
for k,x in [('baseline',65),('candidate',655)]:
    text(d,x,1228,'BASELINE' if k=='baseline' else 'CANDIDATE 1',17)
    chart(d,k,[('target_kmh','MotionTarget',gray,[4,3]),('sensor_kmh','Sensor',orange,None),('gt_kmh','GT',blue,None)],(x,980,480,200),(0,15),(0,24),3,'Observed speed (km/h)')
    chart(d,k,[('throttle','Throttle',green,None),('brake','Brake',red,None)],(x,710,480,175),(0,15),(0,1.05),3,'Observed normalized commands')
    chart(d,k,[('p_term','P',blue,None),('i_term','I used',purple,None),('effort','P + I',gray,[4,3])],(x,430,480,175),(0,15),(-.5,3.3),3,'Reconstructed PI terms (normalized effort)')
    chart(d,k,[('error_mps','Target - sensor',orange,None)],(x,150,480,175),(0,15),(-.8,5.7),3,'Observed speed error (m/s)')
text(d,65,68,'E1/E2/E4 = positive I reset; E3/E5 = brake to throttle. All five meaningful direct transitions are marked.',12)
text(d,65,42,'At 4.95 s throttle = 0.002003: sixth strict transition, excluded by unchanged 0.01 meaningful threshold.',11,gray)
save('actual-comparison',d)

d=frame('First crossing | Reset is triggered after GT already exceeds 21 km/h',
        '4.50 s: both GT 21.278 km/h | Counterfactual command without reset is not a new vehicle trajectory')
for k,x in [('baseline',65),('candidate',655)]:
    text(d,x,1228,'BASELINE' if k=='baseline' else 'CANDIDATE 1',17)
    chart(d,k,[('target_kmh','MotionTarget',gray,[4,3]),('sensor_kmh','Sensor',orange,None),('gt_kmh','GT',blue,None)],(x,980,480,200),(4.2,5.5),(14,23),.25,'Observed speed (km/h)')
    chart(d,k,[('throttle','Throttle',green,None),('brake','Brake',red,None)],(x,710,480,175),(4.2,5.5),(0,.9),.25,'Observed commands')
    chart(d,k,[('p_term','P',blue,None),('i_term','I used',purple,None),('effort','P + I',gray,[4,3])],(x,430,480,175),(4.2,5.5),(-.4,.9),.25,'Reconstructed PI terms')
    chart(d,k,[('gt_accel_after_mps2','Next-interval GT delta-v / dt',blue,None)],(x,150,480,175),(4.2,5.5),(-10,11),.25,'Derived GT acceleration (m/s2), not actuator telemetry')
text(d,65,68,'Candidate at 4.50 s: P = -0.126314; I = -0.002067; brake = 0.128381.',12)
text(d,65,42,'The same input without this reset yields throttle 0.195756. GT response begins in subsequent observations.',11,gray)
save('first-crossing',d)
with (HERE/'figure-checks-v3.json').open('x',encoding='utf-8') as f:
    json.dump(dict(status='RENDERED',figures=2,formats=['png','svg','pdf'],range_assertions='PASS',direct=['speed','commands'],reconstructed=['P','I','effort'],derived=['GT acceleration'],new_trajectory=False),f,indent=2)
print('Rendered 2 scientific figures as PNG, SVG, PDF.')
