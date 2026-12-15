"""Offline sidecar only. Original run files remain immutable."""
from pathlib import Path
import json,hashlib,math
ROOT=Path(__file__).resolve().parents[3]
folder=Path(__file__).parent
run=ROOT/'results/m3/m3b2b-20260922-front-empty-diagnostic-02'
old=ROOT/'results/m3/m3b2b-20260922-front-empty-01'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def lines(p):return [json.loads(x) for x in p.read_text().splitlines()]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
r=read(run/'result.json');s=read(run/'front/shutdown.json');cfg=read(run/'front/config.json')
ps=lines(run/'front/packets.jsonl');inv=lines(run/'front/images/inventory.jsonl')
raw=r['primary_failure']['diagnostic']['raw_detection']; limit=r['primary_failure']['diagnostic']['configured_range_m']
def one(root):
    st=read(root/'front/shutdown.json'); p=lines(root/'front/packets.jsonl')
    return dict(failure_frame=st['summary']['final_clock']['frame'],callbacks=st['callbacks'],
        accepted={k:v['accepted'] for k,v in st['collector']['streams'].items()},pairs=st['collector']['paired_frames'],
        streams=st['collector']['streams'],radar_detections=sum(len(v.get('detections',[])) for v in p),
        callback_log_rows=len(lines(root/'front/callbacks.jsonl')),remaining_callback_events=st['remaining_callback_events'],
        final_summary=st['final'] is not None,partial_summary=st.get('partial') is not None,
        evidence_bytes=sum(p.stat().st_size for p in root.rglob('*') if p.is_file()))
summary=dict(verdict='BLOCKED',run_id=run.name,primary_failure=r['primary_failure'],secondary_failures=r['secondary_failures'],
    depth_analysis=dict(configured_range_m=limit,raw_depth_m=raw['depth'],excess_m=raw['depth']-limit,
        azimuth_rad=raw['azimuth'],altitude_rad=raw['altitude'],velocity_mps=raw['velocity'],
        radial_projection_on_forward_axis_m=raw['depth']*math.cos(raw['azimuth'])*math.cos(raw['altitude']),
        offending_packet_depth_max='NOT_RECORDED',offending_packet_depth_p95='NOT_RECORDED'),
    comparison=dict(first=one(old),diagnostic_rerun=one(run)),
    config_unchanged=all(a['requested_attributes']==b['requested_attributes'] and a['mounting']==b['mounting'] for a,b in zip(cfg['sensors'],read(old/'front/config.json')['sensors'])),
    raw_inventory_match=len(inv)==len(list((run/'front/images').glob('*.bgra'))) and all((run/'front/images'/v['file']).stat().st_size==v['bytes'] and sha(run/'front/images'/v['file'])==v['sha256'] for v in inv),
    live_partial_written_bytes=r['front']['evidence_written_so_far']['bytes'],inventory_bytes=sum(v['bytes'] for v in inv),
    source_stamp_preserved=all(v['stamp']['source']=='sensor' and v['stamp']['frame']==v['timing']['frame'] and v['stamp']['timestamp_s']==v['timing']['measurement_timestamp_s'] for v in ps),
    callback_accounting=len(lines(run/'front/callbacks.jsonl'))==sum(s['callbacks'].values())==s['summary']['counts']['received'],
    quiescent=s['callback_active']==s['summary']['active_callbacks']==0,
    pending_zero=s['summary']['queued_packets']==s['summary']['reserved_payload_bytes']==s['remaining_callback_events']==0,
    cleanup=r['cleanup'],restoration=r['restoration'],server=read(ROOT/'results/m3/m3b2b-diagnostic-rerun-20260922-server/server-observation.json'),
    original_hash_mismatch=[v['path'] for v in read(ROOT/'results/m3/m3b2b-20260922-audit/run-original-manifest.json') if sha(old/v['path'])!=v['sha256']],
    tested_hash_mismatch=[v['path'] for v in read(ROOT/'results/m3/m3b2br-offline-20260922/verification.json')['files'] if sha(ROOT/v['path']).lower()!=v['sha256'].lower()])
for p in run.rglob('*.json'):read(p)
with (folder/'analysis.json').open('x',encoding='utf-8') as f:json.dump(summary,f,indent=2,allow_nan=False)
manifest=[dict(path=str(p.relative_to(run)),bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(run.rglob('*')) if p.is_file()]
with (folder/'run-manifest.json').open('x') as f:json.dump(manifest,f,indent=2)
print(json.dumps({k:v for k,v in summary.items() if k not in ('comparison','server','cleanup','primary_failure')},indent=2))
print(json.dumps({k:{key:val for key,val in v.items() if key!='streams'} for k,v in summary['comparison'].items()},indent=2))
