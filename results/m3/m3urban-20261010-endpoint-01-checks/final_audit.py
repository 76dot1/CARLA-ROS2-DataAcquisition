from pathlib import Path
import hashlib,json,subprocess
from datetime import datetime,timezone

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];RUN=HERE.with_name('m3urban-20261010-endpoint-01')
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text('utf-8-sig'))
def save(name,value):
    with (HERE/name).open('x',encoding='utf-8') as f:json.dump(value,f,indent=2,ensure_ascii=False,allow_nan=False)
def git(*args):
    p=subprocess.run(['git',*args],cwd=ROOT,capture_output=True,text=True,encoding='utf-8');assert p.returncode==0,p.stderr
    return p.stdout
before=read(HERE/'before.json');edits=read(HERE/'documentation-edits.json');allowed={x['path'] for x in edits}
same=[];changed=[];missing=[];old_preserved=[]
for name,oldhash in before['files'].items():
    path=ROOT/name
    if not path.exists():missing.append(name)
    elif digest(path)==oldhash:same.append(name)
    else:
        changed.append(name)
        if name in allowed:
            backup=HERE/'documents-before'/name
            assert digest(backup)==oldhash
            assert backup.read_bytes() in path.read_bytes()
            old_preserved.append(name)
assert set(changed)==allowed and not missing
source=read(HERE/'source-manifest-before.json');assert all(digest(ROOT/n)==v for n,v in source.items())
raw={str(p.relative_to(RUN)).replace('\\','/'):dict(bytes=p.stat().st_size,sha256=digest(p)) for p in sorted(RUN.rglob('*')) if p.is_file()}
save('raw-evidence-manifest.json',raw)
image_checks=[]
for inventory in RUN.rglob('inventory.jsonl'):
    for line in inventory.read_text('utf-8').splitlines():
        item=json.loads(line)
        if 'sha256' not in item or 'file' not in item:continue
        image=inventory.parent/item['file']
        assert image.exists() and digest(image)==item['sha256']
        assert image.stat().st_size==item['bytes']
        image_checks.append(dict(inventory=str(inventory.relative_to(RUN)),frame=item.get('frame'),file=item['file']))
rows=[json.loads(x) for x in (RUN/'control.jsonl').read_text('utf-8').splitlines()]
assert len(rows)==1691 and all(x['frame']==rows[0]['frame']+i for i,x in enumerate(rows))
assert all(abs((rows[i]['time']-rows[i-1]['time'])-.05)<1e-6 for i in range(1,len(rows)))
assert all(x['attempted'] and x['returned'] and x['cycle_completed'] for x in rows)
assert all(x['lead'] is None and x['lead_mode']=='DISABLED_BY_SCENARIO' for x in rows)
assert all(x['command']['throttle']==0 and x['command']['brake']>0 for x in rows if x['mode']=='SAFETY_STOP')
assert len({x['frame'] for x in rows if x['endpoint_evaluation']['hold']['samples']>0})==21
assert digest(RUN/'result.json')==read(HERE/'assessment.json')['raw_result_sha256']
status=git('status','--porcelain=v1','--untracked-files=all');head=git('rev-parse','HEAD').strip();staged=git('diff','--cached','--name-only')
assert head==before['HEAD'] and staged==before['staged']==''
added=sorted(set(status.splitlines())-set(before['status'].splitlines()));removed=sorted(set(before['status'].splitlines())-set(status.splitlines()))
assert added==['?? docs/M3_URBAN_ENDPOINT_ACTUAL_2026-10-10.md'] and not removed,(added,removed)
locks=[str(p.relative_to(ROOT)) for p in (ROOT/'.git').rglob('*.lock')]
assert not locks
receipt=dict(status='PASS',observed_utc=datetime.now(timezone.utc).isoformat(),HEAD=head,remote_main='NOT_VERIFIED',
    start_files=len(before['files']),unchanged=len(same),expected_changed=changed,original_document_bytes_preserved=old_preserved,missing=missing,
    source_count=len(source),source_changes=[],status_before=before['status'],status_after=status,new_status_entries=added,removed_status_entries=removed,staged=staged,locks=locks,
    original_modified_count=sum(not x.startswith('??') for x in before['status'].splitlines()),original_untracked_count=sum(x.startswith('??') for x in before['status'].splitlines()),
    final_modified_count=sum(not x.startswith('??') for x in status.splitlines()),final_untracked_count=sum(x.startswith('??') for x in status.splitlines()),
    raw_result_unchanged=True,raw_files=len(raw),raw_bytes=sum(v['bytes'] for v in raw.values()),raw_inventory_hash_checks=image_checks,
    max_cached_source_age_s=max(x['signal_age_s'] for x in rows if x['signal_age_s'] is not None),control_rows=1691,continuous_frames=True,continuous_dt=True,
    report='docs/M3_URBAN_ENDPOINT_ACTUAL_2026-10-10.md',actual_runs=1,reruns=0)
save('preservation-after.json',receipt)
save('diagnostics.json',dict(
    ordinary_environment_query='Access denied for process/port query; no false PASS inferred. Authorized elevated read confirmed no prior CARLA/ports/clients.',
    first_server_map_check=dict(exit_code=1,error='ValueError: Session version/map mismatch',actual_map='Town10HD_Opt',resolution='Verified empty owned new server; existing SessionObserver prepare_town02 once; read-only check passed before runner'),
    first_analysis=dict(exit_code=1,error='TypeError: list indices must be integers or slices, not str',cause='Analysis script assumed body_assumption was a mapping; it is a list',resolution='Analysis only used actual stored bounding_box_corners; rerun analysis exit0. Existing derived events verified identical; no raw overwrite, no actual rerun'),
    functional_changes=0,actual_runs=1))
print(json.dumps({k:v for k,v in receipt.items() if k not in ('status_before','status_after','raw_inventory_hash_checks')},indent=2,ensure_ascii=False))
