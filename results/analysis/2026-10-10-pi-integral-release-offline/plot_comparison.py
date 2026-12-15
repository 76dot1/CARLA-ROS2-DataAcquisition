"""Vector scientific plots from saved-log analysis; no generated/interpolated observations."""
from pathlib import Path
import json,math
from reportlab.graphics.shapes import Drawing,String,Line,Rect
from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics import renderPDF,renderSVG
from reportlab.lib.colors import HexColor,Color
import pypdfium2 as pdfium

HERE=Path(__file__).resolve().parent;FIG=HERE/'figures-v2';FIG.mkdir(exist_ok=False)
rows=json.loads((HERE/'m3urban-20261010-endpoint-01-commands.json').read_text('utf-8'))
NAVY=HexColor('#173b65');TEAL=HexColor('#007c78');ORANGE=HexColor('#d78016');RED=HexColor('#be3c4a');GRAY=HexColor('#7a8190');PURPLE=HexColor('#8057a6')
W=1000
def addtext(d,x,y,t,size=12,color=NAVY):d.add(String(x,y,t,fontName='Helvetica',fontSize=size,fillColor=color))
def page(title,subtitle,height):
    d=Drawing(W,height);d.add(Rect(0,0,W,height,fillColor=HexColor('#ffffff'),strokeColor=None))
    addtext(d,45,height-36,title,23);addtext(d,45,height-60,subtitle,11,GRAY)
    addtext(d,45,18,'Frozen historical speed input | Offline command comparison | NO new vehicle trajectory',10,GRAY)
    return d
def chart(d,series,box,xrange,yrange,xstep,ystep,ylabel,xlabel='Simulation timestamp (s)',markers=()):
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
markers=[(r['t'],GRAY) for r in rows if r['c_released']]
d=page('Candidate 1 | Commands on the SAME recorded speed trajectory',
       '10 Oct Endpoint input | Dashed vertical lines: positive integral release | Values are replay reconstructions',1140)
chart(d,[line('sensor_kmh',ORANGE,'Recorded sensor'),line('gt_kmh',GRAY,'Recorded GT',[4,3]),line('target_kmh',NAVY,'Recorded target')],
      (75,870,880,145),(49.5,54.5),(0,24),.5,4,'Recorded input (km/h)',markers=markers)
chart(d,[line('error_mps',NAVY,'Target minus sensor')],(75,650,880,125),(49.5,54.5),(-.7,1),.5,.2,'Speed error (m/s)',markers=markers)
chart(d,[line('b_i_after',TEAL,'Baseline stored integral'),line('c_i_after',RED,'Candidate stored integral')],
      (75,410,880,135),(49.5,54.5),(-.3,2.1),.5,.4,'Stored integral (m)',markers=markers)
for r in rows:
    r['b_signed']=r['b_throttle']-r['b_brake'];r['c_signed']=r['c_throttle']-r['c_brake']
chart(d,[line('b_signed',TEAL,'Baseline throttle - brake'),line('c_signed',RED,'Candidate throttle - brake')],
      (75,165,880,140),(49.5,54.5),(-.4,.9),.5,.2,'Signed command: positive = throttle, negative = brake',markers=markers)
addtext(d,75,84,'Peak frame 59014: baseline throttle 0.033736 / brake 0; candidate throttle 0 / brake 0.326264.',12)
addtext(d,75,60,'The displayed speed is NOT a Candidate driving result. Actual peak speed and settling remain NOT_VERIFIED.',11,RED)
output('frozen_input_comparison',d)
with (HERE/'plot-checks.json').open('x',encoding='utf-8') as f:
    json.dump(dict(figures=1,formats=['png','pdf','svg'],all_data_within_axes=True,actual_runs=0),f,indent=2)
print('Exported frozen-input comparison (PNG/PDF/SVG)')
