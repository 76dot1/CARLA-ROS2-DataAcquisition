"""Scientific figures: points are recorded samples; command steps are labelled ZOH."""
from pathlib import Path
import json
from reportlab.graphics.shapes import Drawing,String,Line,Rect,Image
from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics.widgets.markers import makeMarker
from reportlab.graphics import renderPDF,renderSVG
from reportlab.lib.colors import HexColor
from PIL import Image as PILImage
import pypdfium2 as pdfium
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];FIG=HERE/'figures';FIG.mkdir(exist_ok=True)
def read(n):return json.loads((HERE/n).read_text('utf-8'))
C=read('candidate-series.json');B=read('baseline-series.json');E=read('initial-13-samples.json');S=read('summary.json');frames=read('candidate-signal-frames.json');intervals=read('cruise-intervals.json')
NAVY=HexColor('#173b65');BLUE=HexColor('#2773ba');TEAL=HexColor('#007c78');ORANGE=HexColor('#cd8218');RED=HexColor('#ba3443');GRAY=HexColor('#727986');PURPLE=HexColor('#7955a3');GREEN=HexColor('#259056')
def text(d,x,y,s,size=11,color=NAVY):d.add(String(x,y,s,fontName='Helvetica',fontSize=size,fillColor=color))
def page(title,subtitle,h):
    d=Drawing(1000,h);d.add(Rect(0,0,1000,h,fillColor=HexColor('#ffffff'),strokeColor=None))
    text(d,42,h-36,title,23);text(d,42,h-59,subtitle,10,GRAY)
    text(d,42,17,'Saved actual evidence only | No new CARLA run | Point samples are not interpolated measurements',10,GRAY)
    return d
def plot(d,series,box,xlim,ylim,xstep,ystep,title,ylabels=None,stops=False):
    x,y,w,h=box
    if stops:
        for g in S['early_groups']:
            lo=g['relative_start_s'];hi=lo+g['command_zoh_s']
            d.add(Rect(x+w*(lo-xlim[0])/(xlim[1]-xlim[0]),y,w*(hi-lo)/(xlim[1]-xlim[0]),h,fillColor=HexColor('#fae5e8'),strokeColor=None))
    p=LinePlot();p.x=x;p.y=y;p.width=w;p.height=h;p.data=[]
    for label,data,color,kind in series:
        values=[(a,b) for a,b in data if xlim[0]<=a<=xlim[1]]
        assert values and all(ylim[0]<=b<=ylim[1] for a,b in values),(title,label)
        p.data.append(values)
    p.joinedLines=1
    for i,(_,_,color,kind) in enumerate(series):
        p.lines[i].strokeColor=color;p.lines[i].strokeWidth=1.2
        if kind=='step':p.lines[i].symbol=None
        else:
            mark=makeMarker('Circle');mark.size=2.5;mark.fillColor=color;mark.strokeColor=color;p.lines[i].symbol=mark;p.lines[i].strokeColor=None
    p.xValueAxis.valueMin=xlim[0];p.xValueAxis.valueMax=xlim[1];p.xValueAxis.valueStep=xstep
    p.yValueAxis.valueMin=ylim[0];p.yValueAxis.valueMax=ylim[1];p.yValueAxis.valueStep=ystep
    if ylabels:p.yValueAxis.labelTextFormat=lambda v:ylabels.get(round(v),'')
    for axis in [p.xValueAxis,p.yValueAxis]:axis.labels.fontSize=9;axis.strokeColor=GRAY;axis.gridStrokeColor=HexColor('#e8ecf0');axis.visibleGrid=1
    d.add(p);text(d,x,y+h+10,title,11);text(d,x+w/2-75,y-30,'Seconds from first throttle',10)
    lx=x
    for label,_,color,_ in series:
        d.add(Line(lx,y+h+36,lx+17,y+h+36,strokeColor=color,strokeWidth=2));text(d,lx+23,y+h+32,label,10,color);lx+=max(175,len(label)*5.4+35)
def data(rows,key):return [(r['relative_s'],r[key]) for r in rows]
def step(rows,key):
    return [(t,v) for r in rows for t,v in [(r['relative_s'],r[key]),(r['relative_s']+r['next_dt'],r[key])]]
def output(n,d):
    renderPDF.drawToFile(d,str(FIG/(n+'.pdf')));renderSVG.drawToFile(d,str(FIG/(n+'.svg')))
    doc=pdfium.PdfDocument(str(FIG/(n+'.pdf')));page=doc[0];bmp=page.render(scale=1.4);bmp.to_pil().save(FIG/(n+'.png'));bmp.close();page.close();doc.close()
start=next(r['time'] for r in C if r['relative_s']==0)
colorcode={'unknown':0,'red':1,'yellow':2,'green':3}
d=page('Figure A | Raw RGB, consumed GREEN count and safety stops',
       'Source timestamps and control timestamps are distinct. Red shading: applied safety-command intervals (ZOH).',980)
plot(d,[('RGB at SOURCE time',[(r['time']-start,colorcode[r['observation']['state']]) for r in frames if r['signal_id']=='467'],BLUE,'points'),
        ('Final control observation',[(r['relative_s'],colorcode[r['signal']]) for r in C],ORANGE,'points')],(85,695,865,165),(-.15,3),(-.2,3.2),.25,1,'Recorded color states', {0:'UNKNOWN',1:'RED',2:'YELLOW',3:'GREEN'},True)
plot(d,[('Consumed distinct GREEN count',data(C,'green_count'),TEAL,'points')],(85,405,865,165),(-.15,3),(0,20),.25,5,'GREEN2 policy state',stops=True)
plot(d,[('UNKNOWN stop',[(r['relative_s'],1) for r in E if r['classification']=='RGB_VALID_UNKNOWN'],RED,'points'),
        ('GREEN1 waiting stop',[(r['relative_s'],2) for r in E if r['classification']=='GREEN1_CONFIRMATION_WAIT'],GREEN,'points')],(85,155,865,120),(-.15,3),(.5,2.5),.25,1,'13 control samples, 12 RGB source frames',{1:'RGB UNKNOWN',2:'GREEN1 wait'},True)
text(d,85,80,'35279 reuses UNKNOWN source35277 (age 0.10 s). Source35278 is GREEN but was not consumed by control.',11)
text(d,85,55,'Raw UNKNOWN: 10 controls / 9 unique sources. GREEN1 waits: 3 controls. No invalid/stale input among these 13.',11)
output('figure_A_signal_timeline',d)
d=page('Figure B | First throttle to first positive-integral release',
       'Speed dots: actual recorded values. Commands: explicit zero-order-hold representation. Integral: reconstructed.',1050)
plot(d,[('Target',step(C,'target_kmh'),GRAY,'step'),('Sensor speed',data(C,'sensor_kmh'),ORANGE,'points'),('Evaluation GT speed',data(C,'gt_kmh'),BLUE,'points')],
     (85,765,865,155),(0,6.0),(0,24),.5,4,'Speed (km/h)',stops=True)
plot(d,[('Applied throttle',step(C,'throttle'),TEAL,'step'),('Applied brake',step(C,'brake'),RED,'step')],(85,455,865,160),(0,6.0),(-.05,1.05),.5,.25,'Recorded commands shown with ZOH',stops=True)
plot(d,[('Reconstructed stored integral',data(C,'i_after'),PURPLE,'points')],(85,160,865,150),(0,6.0),(-.15,2.1),.5,.5,'PI integral: reconstruction verified against actual commands',stops=True)
text(d,85,84,'First release: frame35355 / +5.95 s. Earlier 13 safety commands were identical under both policies on these inputs.',11)
text(d,85,59,'Safety-stop ZOH totals 0.65 s; the observed 1.45 s reach-time difference is not an attributed causal delay.',11)
output('figure_B_speed_command_integral',d)
d=page('Figure C | Initial conditions and comparison eligibility',
       'Alignment is each run\'s first applied throttle; different natural signal histories remain visible.',1000)
plot(d,[('Baseline actual GT',data(B,'gt_kmh'),BLUE,'points'),('Candidate actual GT',data(C,'gt_kmh'),RED,'points')],
    (85,710,865,160),(0,9.5),(0,24),1,4,'GT speed (km/h)')
plot(d,[('Baseline actual progress',data(B,'progress_m'),BLUE,'points'),('Candidate actual progress',data(C,'progress_m'),RED,'points')],
    (85,420,865,160),(0,9.5),(0,48),1,8,'Recorded route progress (m)')
x,y,w=85,235,865
for name,color,yy in [('Baseline',BLUE,y),('Candidate',RED,y-52)]:
    text(d,x,yy+17,name,11,color)
    for idx,r in enumerate(intervals[name]):
        lo=r['start'];hi=r['next_boundary']
        d.add(Rect(x+lo/9.5*w,yy,w*(hi-lo)/9.5,12,fillColor=color,strokeColor=None))
        text(d,x+lo/9.5*w,yy-15,f'{lo:.2f}-{hi:.2f}s',8,color)
text(d,85,125,'Bars: uninterrupted normal-target20 CRUISE fragments up to route40.1 m; fragments are never concatenated.',11)
text(d,85,97,'Baseline covers 0-40.1 m. Candidate first fragment ends at +0.45 s near s=0; later fragments start elsewhere.',11)
text(d,85,69,'First-throttle RGB: Baseline YELLOW, Candidate RED. Whole GT peaks remain 22.040094 / 21.668653 km/h.',11)
output('figure_C_comparison_eligibility',d)

# Same-source spatial evidence, explicitly annotated derivative, never original raw.
ctx=read('same-frame-spatial-context.json');select=[35272,35273,35274,35275,35276,35277,35278,35279]
d=page('Figure D | Same-source pixels around the logged ROI',
       'Annotated evidence derivative: exact BGRA pixels, nearest-neighbor enlargement, no color or threshold changes.',655)
run=ROOT/'results/m3/m3urban-20261010-endpoint-pi-release-01'
for i,f in enumerate(select):
    r=next(x for x in ctx if x['source_frame']==f);col=i%4;row=i//4;x=50+col*240;y=335-row*230
    box=[654,338,682,374];pil=PILImage.frombytes('RGBA',(1280,720),(run/'front/images'/f'{f:08}.bgra').read_bytes(),'raw','BGRA').convert('RGB')
    crop=pil.crop(tuple(box)).resize((140,180),PILImage.Resampling.NEAREST);path=FIG/f'context_{f}.png';crop.save(path)
    d.add(Image(x,y,140,180,str(path)))
    x0,y0,x1,y1=r['roi'];d.add(Rect(x+(x0-box[0])*5,y+(box[3]-y1)*5,(x1-x0)*5,(y1-y0)*5,strokeColor=RED,strokeWidth=1.2,fillColor=None))
    text(d,x,y+193,f'Source {f}',12);text(d,x,y-16,f'GREEN in/out: {r["green_support_inside"]}/{r["green_support_outside"]}',10)
text(d,50,55,'Red rectangle = logged ROI (upper bounds exclusive); nearby green pixels are diagnostic context, not new control input.',10)
text(d,50,36,'At source35275-35277, the green patch lies at y=362..364 while the ROI stops before y=362.',10)
output('figure_D_same_source_roi',d)
(HERE/'plot-checks.json').write_text(json.dumps(dict(figures=4,formats=['PNG','PDF','SVG'],actual_sample_interpolation=False,commands='ZOH explicitly labelled',integral='reconstructed',raw_pixels='same-frame annotated derivative',axes_checked=True),indent=2),encoding='utf-8')
print('4 scientific figures and same-source context crops exported')
