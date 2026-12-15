"""Vector scientific plots from saved-log analysis; no generated/interpolated observations."""
from pathlib import Path
import json,math
from reportlab.graphics.shapes import Drawing,String,Line,Rect
from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics import renderPDF,renderSVG
from reportlab.lib.colors import HexColor,Color
import pypdfium2 as pdfium

HERE=Path(__file__).resolve().parent;FIG=HERE/'figures-v2';FIG.mkdir(exist_ok=False)
rows=json.loads((HERE/'m3urban-20261010-endpoint-01-timeseries.json').read_text('utf-8'))
NAVY=HexColor('#173b65');TEAL=HexColor('#007c78');ORANGE=HexColor('#d78016');RED=HexColor('#be3c4a');GRAY=HexColor('#7a8190');PURPLE=HexColor('#8057a6')
W=1000
def addtext(d,x,y,t,size=12,color=NAVY):d.add(String(x,y,t,fontName='Helvetica',fontSize=size,fillColor=color))
def page(title,subtitle,height):
    d=Drawing(W,height);d.add(Rect(0,0,W,height,fillColor=HexColor('#ffffff'),strokeColor=None))
    addtext(d,45,height-36,title,23);addtext(d,45,height-60,subtitle,11,GRAY)
    addtext(d,45,18,'Saved CARLA logs | 2026-10-10 analysis | No new driving / no controller changes',10,GRAY)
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
markers=[(49.95390706881881,ORANGE),(53.603907123208046,RED),(54.00390712916851,TEAL)]
speeds=[line('gt_kmh',TEAL,'GT (recorded)'),line('sensor_kmh',ORANGE,'GNSS speed (recorded)',[4,2]),line('target_kmh',NAVY,'Final target'),line('request_kmh',GRAY,'Request 20 km/h',[7,4])]
d=page('A | Speed through the complete Endpoint run','Target and measured speeds are distinct. Stops and lower limits remain in the original data.',480)
chart(d,speeds,(75,85,880,280),(45,130),(0,24),10,4,'Speed (km/h)')
output('A_full_run',d)
d=page('A | Three overshoot episodes during initial CRUISE','m3urban-20261010-endpoint-01 | Peak 22.040094 km/h at frame 59014',505)
chart(d,speeds,(75,112,880,275),(45.4,54.5),(0,24),1,4,'Speed (km/h)',markers=markers)
addtext(d,75,59,'Orange: first >20 at 49.953907 s   Red: maximum at 53.603907 s   Teal: <=20 at 54.003907 s',11)
addtext(d,75,39,'At 54.003907 s, Signal lowers the final target to 19.775809 km/h. No stable 20 km/h cruise is established.',10,GRAY)
output('A_acceleration',d)
d=page('B | Applied command records around acceleration','Positive throttle remains at all 37 GT samples above 20 km/h. Steering uses a separate axis.',685)
chart(d,[line('throttle',TEAL,'Throttle'),line('brake',RED,'Brake')],(75,355,880,210),(45.4,54.5),(-.02,1.05),1,.2,'Normalized command',markers=markers)
for r in rows:r['steer_milli']=r['steer']*1000
steer_range=math.ceil(max(abs(r['steer_milli']) for r in rows if 45.4<=r['t']<=54.5)*2)/2
chart(d,[line('steer_milli',PURPLE,'Steering (internal sign)')],(75,105,880,125),(45.4,54.5),(-steer_range,steer_range),1,steer_range/2,'Normalized steering x 1000',markers=markers)
addtext(d,75,54,'State at frame n is observed BEFORE command n. Its response can first appear at frame n+1.',11)
output('B_commands',d)
d=page('C | PI reconstruction: retained integral outweighs negative P','Reconstructed from unchanged code + saved inputs; these internal values were NOT logged in the actual run.',870)
chart(d,[line('error_mps',NAVY,'Target minus sensor')],(75,610,880,135),(49.5,54.2),(-.8,1.2),.5,.4,'Speed error (m/s)',markers=markers)
chart(d,[line('i_candidate',PURPLE,'Integral used (candidate)'),line('i_after',GRAY,'Stored integral',[5,3])],(75,375,880,135),(49.5,54.2),(-.05,2.1),.5,.5,'Integral (m)',markers=markers)
chart(d,[line('p',NAVY,'P contribution'),line('i_term',ORANGE,'I contribution'),line('effort',TEAL,'P + I (before clipping)')],(75,140,880,135),(49.5,54.2),(-.5,.9),.5,.2,'Normalized effort',markers=markers)
addtext(d,75,78,'Peak frame 59014: P = -0.308512, I contribution = +0.342248, throttle = +0.033736, brake = 0.',12)
addtext(d,75,52,'Initial integral = 0; startup bypass preserved; target-drop and stop resets replayed. Command mismatches: 0 / 3341.',10,GRAY)
output('C_PI_reconstruction',d)
d=page('D | Original runs aligned at first acceleration','Three stored runs share the same initial dynamic sequence; this is not a statistical repeatability claim.',510)
series=[]
for run,col,label,dash in [('m3urban-20261010-endpoint-01',NAVY,'10 Oct Endpoint',None),('m3urban-20261003-ego-only-video-01',ORANGE,'03 Oct demo',[8,4]),('m3urban-20261002-ego-only-02',TEAL,'02 Oct official',[2,5])]:
    rr=json.loads((HERE/(run+'-timeseries.json')).read_text('utf-8'));series.append(line('gt_kmh',col,label,dash,rr,'relative_s'))
chart(d,series,(75,112,880,275),(0,9),(0,24),1,4,'GT speed (km/h)','Simulation seconds from first throttle')
addtext(d,75,58,'All peaks: +8.150000 s, route s = 38.003513 m, GT 22.040094 km/h. Curves overlap.',12)
addtext(d,75,37,'Different file hashes, absolute frames/timestamps and later signal-response sequences were verified.',10,GRAY)
output('D_aligned_runs',d)
with (HERE/'plot-checks-v2.json').open('x',encoding='utf-8') as f:json.dump(dict(status='PASS',figures=5,formats=['pdf','svg','png'],renderer='ReportLab LinePlot + pypdfium2',no_installs=True,all_values_within_y_axes=True,revision='B steering axis corrected after visual QA; initial drafts retained'),f,indent=2)
print('5 plots exported to PDF / SVG / PNG')
