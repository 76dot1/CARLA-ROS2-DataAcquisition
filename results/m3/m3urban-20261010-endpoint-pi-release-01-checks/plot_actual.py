"""Vector scientific plots from saved-log analysis; no generated/interpolated observations."""
from pathlib import Path
import json,math
from reportlab.graphics.shapes import Drawing,String,Line,Rect
from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics import renderPDF,renderSVG
from reportlab.lib.colors import HexColor,Color
import pypdfium2 as pdfium

HERE=Path(__file__).resolve().parent;FIG=HERE/'figures';FIG.mkdir(exist_ok=False)
rows=json.loads((HERE/'candidate-speed-series.json').read_text('utf-8'))
baseline=json.loads((HERE/'baseline-speed-series.json').read_text('utf-8'))
for r in rows+baseline:
    r['t']=r['relative_s'];r['signed']=r['throttle']-r['brake']
NAVY=HexColor('#173b65');TEAL=HexColor('#007c78');ORANGE=HexColor('#d78016');RED=HexColor('#be3c4a');GRAY=HexColor('#7a8190');PURPLE=HexColor('#8057a6')
W=1000
def addtext(d,x,y,t,size=12,color=NAVY):d.add(String(x,y,t,fontName='Helvetica',fontSize=size,fillColor=color))
def page(title,subtitle,height):
    d=Drawing(W,height);d.add(Rect(0,0,W,height,fillColor=HexColor('#ffffff'),strokeColor=None))
    addtext(d,45,height-36,title,23);addtext(d,45,height-60,subtitle,11,GRAY)
    addtext(d,45,18,'Two original actual runs | Baseline archived; Candidate run once | No statistical / isolated causal claim',10,GRAY)
    return d
def chart(d,series,box,xrange,yrange,xstep,ystep,ylabel,xlabel='Seconds from FIRST applied throttle',markers=()):
    x,y,w,h=box;plot=LinePlot();plot.x=x;plot.y=y;plot.width=w;plot.height=h
    plot.data=[[(a,b) for a,b in data if b is not None and xrange[0]<=a<=xrange[1]] for label,data,color,dash in series]
    assert all(yrange[0]-1e-10<=b<=yrange[1]+1e-10 for data in plot.data for a,b in data), ylabel
    plot.joinedLines=1
    for i,(_,_,color,dash) in enumerate(series):
        plot.lines[i].strokeColor=color;plot.lines[i].strokeWidth=1.5;plot.lines[i].symbol=None
        if dash:plot.lines[i].strokeDashArray=dash
    plot.xValueAxis.valueMin=xrange[0];plot.xValueAxis.valueMax=xrange[1];plot.xValueAxis.valueStep=xstep
    plot.yValueAxis.valueMin=yrange[0];plot.yValueAxis.valueMax=yrange[1];plot.yValueAxis.valueStep=ystep
    for axis in [plot.xValueAxis,plot.yValueAxis]:
        axis.labels.fontSize=10;axis.strokeColor=GRAY;axis.gridStrokeColor=HexColor('#e5e8ee');axis.visibleGrid=1
    plot.xValueAxis.labelTextFormat='%.1f';plot.yValueAxis.labelTextFormat='%.1f'
    d.add(plot);addtext(d,x,y+h+12,ylabel,11);addtext(d,x+w/2-72,y-32,xlabel,11)
    lx=x;ly=y+h+35
    for label,data,color,dash in series:
        d.add(Line(lx,ly+3,lx+24,ly+3,strokeColor=color,strokeWidth=2,strokeDashArray=dash));addtext(d,lx+30,ly,label,10,color);lx+=max(140,len(label)*5.5+43)
    for mx,color in markers:
        px=x+(mx-xrange[0])/(xrange[1]-xrange[0])*w
        if x<=px<=x+w:d.add(Line(px,y,px,y+h,strokeColor=color,strokeWidth=.8,strokeDashArray=[3,3]))
def line(field,color,label,dash=None,subset=rows,xfield='t'):
    return (label,[(r[xfield],r[field]) for r in subset],color,dash)
def output(name,d):
    pdf=FIG/(name+'.pdf');renderPDF.drawToFile(d,str(pdf));renderSVG.drawToFile(d,str(FIG/(name+'.svg')))
    doc=pdfium.PdfDocument(str(pdf));page=doc[0];bmp=page.render(scale=1.5);bmp.to_pil().save(FIG/(name+'.png'));bmp.close();page.close();doc.close()
d=page('Actual comparison | Endpoint completed; speed experiment incomplete',
       'Descriptive alignment only: Candidate had 13 early safety-stop samples. Frozen continuous-CRUISE gate was not met.',1040)
markers=[(.450000007,GRAY),(5.950000089,RED)]
chart(d,[line('gt_kmh',NAVY,'Baseline actual GT',subset=baseline),line('gt_kmh',RED,'Candidate actual GT'),line('target_kmh',GRAY,'Candidate target',[3,3])],
      (75,750,880,170),(0,10.5),(0,24),1,4,'Speed (km/h)',markers=markers)
chart(d,[line('i_after',NAVY,'Baseline reconstructed I',subset=baseline),line('i_after',RED,'Candidate reconstructed I')],
      (75,450,880,165),(0,10.5),(-.3,2.1),1,.4,'Stored integral: reconstructed, not directly logged',markers=markers)
chart(d,[line('signed',NAVY,'Baseline throttle - brake',subset=baseline),line('signed',RED,'Candidate throttle - brake')],
      (75,155,880,165),(0,10.5),(-1.05,1.05),1,.5,'Signed command: positive throttle / negative brake',markers=markers)
addtext(d,75,83,'GT peaks: 22.040094 -> 21.668653 km/h. Candidate remains above the 21.0 km/h trial criterion.',12)
addtext(d,75,58,'Early safety stops precede the first integral release at +5.95 s; they confound a policy-only comparison.',11,RED)
output('actual_speed_pi_commands',d)
d=page('Candidate actual | A/B stops, left turn and final Endpoint',
       'Times aligned to first applied throttle. The whole-run trajectory is observed, not a replay prediction.',535)
chart(d,[line('gt_kmh',RED,'Candidate GT'),line('sensor_kmh',ORANGE,'Candidate sensor',[4,2]),line('target_kmh',NAVY,'Final MotionTarget',[6,3])],
      (75,150,880,240),(0,100),(0,24),10,4,'Speed (km/h)')
addtext(d,75,86,'A RED hold 32.2 s -> GREEN2 -> ~90.02 deg left turn -> B RED hold 28.6 s -> GREEN2 -> Endpoint.',11)
addtext(d,75,58,'Endpoint distance ~0.247589 m; sensor / GT speed 0 / 0 m/s held 1.000000 s. Runner / server exit 0.',11)
output('candidate_whole_run',d)
with (HERE/'plot-checks.json').open('x',encoding='utf-8') as f:json.dump(dict(figures=2,formats=['png','pdf','svg'],all_data_within_axes=True,actual_runs=1,source='original logs',pi='reconstruction'),f,indent=2)
print('2 actual charts exported')
