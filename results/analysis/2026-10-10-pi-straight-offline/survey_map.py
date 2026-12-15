"""Inspect installed OpenDRIVE locally; Client constructor is blocked."""
from pathlib import Path
import hashlib,json,math,xml.etree.ElementTree as ET
import carla
HERE=Path(__file__).resolve().parent
XODR=Path('D:/CARLA/0.9.16/CarlaUE4/Content/Carla/Maps/OpenDrive/Town02.xodr')
def forbidden(*a,**k):raise AssertionError('CLIENT_FORBIDDEN_OFFLINE')
carla.Client=forbidden
text=XODR.read_text();tree=ET.fromstring(text);road_map=carla.Map('Town02-local',text)
rows=[]
for road in tree.findall('road'):
    length=float(road.attrib['length']);ident=int(road.attrib['id'])
    if road.attrib['junction']!='-1' or length<60:continue
    lanes={int(l.attrib['id']) for l in road.findall('.//lane') if l.attrib.get('type')=='driving'}
    for lane in sorted(lanes):
        ws=[road_map.get_waypoint_xodr(ident,lane,s) for s in range(5,int(length)-4)]
        ws=[w for w in ws if w]
        if not ws:continue
        y=[w.transform.rotation.yaw for w in ws];z=[w.transform.location.z for w in ws]
        rows.append(dict(road=ident,lane=lane,length=length,heading_range_deg=max(y)-min(y),z_range_m=max(z)-min(z),
          sections=sorted({w.section_id for w in ws}),junctions=sorted({w.junction_id for w in ws}),
          signals=[s.attrib for s in road.findall('./signals/*')],links=[ET.tostring(x,encoding='unicode') for x in road.findall('link')],
          start=[ws[0].transform.location.x,ws[0].transform.location.y,z[0]],end=[ws[-1].transform.location.x,ws[-1].transform.location.y,z[-1]]))
out=dict(status='COMPLETE_VERIFIED_SURVEY_ONLY',xodr=str(XODR),sha256=hashlib.sha256(XODR.read_bytes()).hexdigest(),client_calls=0,candidates=rows)
with (HERE/'map-survey.json').open('x',encoding='utf-8') as f:json.dump(out,f,indent=2)
print(json.dumps(rows,indent=2))
