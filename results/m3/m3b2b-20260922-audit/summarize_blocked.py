"""Read immutable failed-run artifacts; write a separate diagnostic, never rerun."""
from pathlib import Path
import json,hashlib,statistics,sys
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'src'))
from autonomy.m3_raw_writer import png_from_bgra
folder=Path(__file__).parent
run=ROOT/'results/m3/m3b2b-20260922-front-empty-01'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def lines(p):return [json.loads(s) for s in p.read_text().splitlines()]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
s=read(run/'front/shutdown.json');r=read(run/'result.json');cfg=read(run/'front/config.json')
packets=lines(run/'front/packets.jsonl');inv=lines(run/'front/images/inventory.jsonl')
def dist(values):
    v=sorted(values)
    return dict(count=len(v),min=min(v),mean=statistics.mean(v),max=max(v)) if v else None
checks=read(ROOT/'results/m3/m3b2b-offline-20260922/verification.json')
protected=read(ROOT/'results/m3/m3b2a-offline-20260922/protected-before.json')
summary=dict(verdict='BLOCKED',actual_control_cycles=0,actual_driving='NOT_RUN',
    actual_front_actors_created=True,actual_raw_reception='PARTIAL',perception='NOT_IMPLEMENTED',
    first_failure=dict(frame=17892,reason='INVALID_RADAR_DETECTION',invalid_field='NOT_RECORDED',invalid_raw_values='NOT_RECORDED'),
    shutdown=s['summary'],collector_streams=s['collector']['streams'],callbacks=s['callbacks'],
    callback_log_rows=len(lines(run/'front/callbacks.jsonl')),remaining_callback_events=s['remaining_callback_events'],
    accepted_packets=len(packets),pairs=s['collector']['paired_frames'],
    pair_ratio_accepted=1.0,in_flight_peak=s['in_flight_peak'],
    ticks_recorded=len(s['ticks']),front_not_armed_ticks=sum(t['phase']=='FRONT_NOT_ARMED' for t in s['ticks']),
    front_armed_intervals=s['summary']['final_clock']['frame']-cfg['armed_after_frame'],
    last_tick_not_appended_due_to_failure=True,history_eviction_events=sum(len(p['evicted']) for p in packets),
    original_stamp_preserved=all(p['stamp']['frame']==p['timing']['frame'] and p['stamp']['timestamp_s']==p['timing']['measurement_timestamp_s'] for p in packets),
    source_sensor_only=all(p['stamp']['source']=='sensor' for p in packets),
    queue_wait_s=dist((p['consumed_monotonic_ns']-p['enqueue_monotonic_ns'])/1e9 for p in packets),
    radar_detections=sum(len(p.get('detections',[])) for p in packets),
    selected_raw_count=len(inv),selected_raw_bytes=sum(i['bytes'] for i in inv),
    selected_inventory_matches=all((run/'front/images'/i['file']).stat().st_size==i['bytes'] and sha(run/'front/images'/i['file'])==i['sha256'] for i in inv),
    live_final_accounting='NOT_COMPLETED',static_mount_review='NOT_REACHED',
    total_run_bytes=sum(p.stat().st_size for p in run.rglob('*') if p.is_file()),
    cleanup=r['cleanup'],restoration=r['restoration'],
    post=read(run/'independent-post.json'),server=read(ROOT/'results/m3/m3b2b-20260922-server/server-observation.json'),
    protected_hash_mismatches=[v['path'] for v in protected if sha(ROOT/v['path']).lower()!=v['hash'].lower()],
    tested_hash_mismatches=[v['path'] for v in checks['files'] if sha(ROOT/v['path']).lower()!=v['sha256'].lower()])
summary['raw_packet_intervals_s']={k:dist(b['stamp']['timestamp_s']-a['stamp']['timestamp_s'] for a,b in zip([p for p in packets if p['kind']==k],[p for p in packets if p['kind']==k][1:])) for k in ('rgb','radar')}
summary['frame_lag']={k:dist(p['timing']['frame_lag'] for p in packets if p['kind']==k) for k in ('rgb','radar')}
with (folder/'blocked-analysis.json').open('x',encoding='utf-8') as f:json.dump(summary,f,indent=2,allow_nan=False)
manifest=[dict(path=str(p.relative_to(run)),bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(run.rglob('*')) if p.is_file()]
with (folder/'run-original-manifest.json').open('x',encoding='utf-8') as f:json.dump(manifest,f,indent=2)
# Retrospective preview, explicitly not an in-run mount approval.
raw=run/'front/images'/inv[-1]['file']
(folder/'posthoc-static-preview.png').write_bytes(png_from_bgra(raw.read_bytes(),1280,720))
print(json.dumps({k:v for k,v in summary.items() if k not in ('shutdown','post','server','cleanup','collector_streams')},indent=2))
