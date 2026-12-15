"""Inventory only explicitly documented installation/weight/crash paths."""
import hashlib
import json
import os
from pathlib import Path
import sys

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[2]


def file_digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(4*1024**2),b''):h.update(b)
    return {'path':str(p),'bytes':p.stat().st_size,'sha256':h.hexdigest()}


def directory(path,representatives):
    p=Path(path);result={'path':path,'exists':p.is_dir(),'files':0,'bytes':0,
        'classification':'EXTERNAL_DEPENDENCY','github_included':False,'offsite_backup':'NOT_VERIFIED',
        'hash_scope':'REPRESENTATIVE_ONLY','representatives':[],'errors':[]}
    if not p.is_dir():return result
    for base,dirs,files in os.walk(p,followlinks=False):
        dirs[:]=[d for d in dirs if not Path(base,d).is_symlink()]
        for name in files:
            f=Path(base,name)
            try:
                if f.is_symlink():continue
                result['files']+=1;result['bytes']+=f.stat().st_size
            except OSError as exc:result['errors'].append(str(exc))
    for name in representatives:
        f=p/name
        if f.is_file():result['representatives'].append(file_digest(f))
        else:result['errors'].append('Missing representative:'+name)
    return result


if '--wsl' in sys.argv:
    rows=[directory('/home/taeho/.venvs/m4-scenario-runner-0916',['pyvenv.cfg']),
          directory('/home/taeho/.venvs/m3-perception-rfdetr',['pyvenv.cfg']),
          directory('/opt/ros/humble',['setup.bash','share/ros_base/package.xml','share/rclpy/package.xml'])]
    p=Path('/home/taeho/.cache/m3-perception-rfdetr/rf-detr-nano.pth')
    rows.append(dict(file_digest(p),classification='EXTERNAL_DEPENDENCY',github_included=False,offsite_backup='NOT_VERIFIED'))
    assert rows[-1]['sha256']=='d8d6b9ee57d4d0ed2b1f305163624712a0532cb7bce0c747317984fc5457440d'
    destination=OUT/'external-wsl.json'
else:
    rows=[directory('D:/CARLA/0.9.16',['CarlaUE4/Binaries/Win64/CarlaUE4-Win64-Shipping.exe','CarlaUE4/Config/DefaultEngine.ini']),
          directory('D:/CARLA/client-check',['pyvenv.cfg'])]
    for resume in ('06','08'):
        folder=ROOT/f'results/analysis/2026-10-12-m4-system-integration/resume-{resume}/unreal-crash'
        items=json.loads((folder/'inventory.json').read_text())
        for r in items:
            source=Path(r.get('Source',r.get('source')));local=folder/source.name
            a=file_digest(source);b=file_digest(local)
            expected=r.get('SHA256',r.get('sha256')).lower()
            assert a['sha256']==b['sha256']==expected
            rows.append({'classification':'LOCAL_ONLY_EVIDENCE','original':a,'project_copy':b,
                         'reference':'M4 resume'+resume,'original_and_copy_match':True,'offsite_backup':'NOT_VERIFIED'})
    destination=OUT/'external-windows.json'
destination.write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps({'inventory':str(destination),'entries':len(rows),'files':sum(r.get('files',1) for r in rows),
    'bytes':sum(r.get('bytes',0) for r in rows),'error_count':sum(len(r.get('errors',[])) for r in rows)},ensure_ascii=False))
