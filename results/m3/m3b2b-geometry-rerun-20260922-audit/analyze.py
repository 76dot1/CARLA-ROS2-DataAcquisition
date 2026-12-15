"""Read immutable actual run; emit independent audit/manifest, no CARLA API."""
from pathlib import Path
from collections import Counter
import hashlib,json,math,sys
ROOT=Path(__file__).resolve().parents[3]
OUT=Path(__file__).parent
RUN=ROOT/'results/m3/m3b2b-20260922-front-empty-geometry-03'
sys.path.insert(0,str(ROOT/'src'))
from autonomy.m3_raw import RadarDetection,radar_detection_error
from autonomy.shadow_metrics import distribution
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def lines(p):return [json.loads(line) for line in p.read_text(encoding='utf-8-sig').splitlines()]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
r=read(RUN/'result.json');s=read(RUN/'front/shutdown.json');cfg=read(RUN/'front/config.json')
packets=lines(RUN/'front/packets.jsonl');callbacks=lines(RUN/'front/callbacks.jsonl')
rows=lines(RUN/'run/control-cycles.jsonl');inv=lines(RUN/'front/images/inventory.jsonl')
radar=[p for p in packets if p['kind']=='radar']; det=[d for p in radar for d in p['detections']]
depth=[d['depth_m'] for d in det]
forward=[d['depth_m']*math.cos(d['altitude_rad'])*math.cos(d['azimuth_rad']) for d in det]
excess=[d for d in det if d['depth_m']>60.]
geometry_errors=[d for d in det if radar_detection_error(RadarDetection(**d),60.) is not None]
ready=[row for row in rows if row['localization']['status']=='READY']
post=read(RUN/'independent-post.json')
server=read(ROOT/'results/m3/m3b2b-geometry-rerun-20260922-server/server-observation.json')
shutdown=read(OUT/'server-shutdown.json')
oldcfg=read(ROOT/'results/m3/m3b2b-20260922-front-empty-diagnostic-02/front/config.json')
actor_configs={v['kind']:v['config'] for v in cfg['sensors']}
files=list((RUN/'front/images').glob('*.bgra'))
byte_total=sum(p.stat().st_size for p in files)
total_bytes=sum(p.stat().st_size for p in RUN.rglob('*') if p.is_file())
checks=dict(runtime=r['status']=='RUNTIME_PASS_PENDING_SERVER_EXIT' and all(r['checks'].values()),
    raw_checks=all(r['front']['checks'].values()),no_errors=not r['errors'] and not r['secondary_failures'] and r['primary_failure'] is None,
    server_exit=server['ExitCode']==0 and shutdown['exited'] and not shutdown['ports'],
    baseline_restored=post['map']=='Town02' and not post['settings']['synchronous_mode'] and
        post['settings']['fixed_delta_seconds'] is None and not post['settings']['no_rendering_mode'] and not any(post['actors'].values()),
    sensor_only=bool(ready) and all(x['control']['input_origin']=='SENSOR' and x['control']['input_ego']==x['localization']['ego'] for x in ready),
    no_unexpected_invalid=set(x['localization']['status'] for x in rows)<={'INITIALIZING','READY'},
    raw_identity=all(p['sensor_id']==actor_configs[p['kind']]['sensor_id'] and p['config_reference']==actor_configs[p['kind']]['reference'] for p in packets),
    stamp_preserved=all(p['stamp']['source']=='sensor' and p['stamp']['frame']==p['timing']['frame'] and p['stamp']['timestamp_s']==p['timing']['measurement_timestamp_s'] for p in packets),
    geometry=bool(det) and not geometry_errors,
    config_same=all(a['requested_attributes']==b['requested_attributes'] and a['mounting']==b['mounting'] for a,b in zip(cfg['sensors'],oldcfg['sensors'])),
    windows_same_relative=[[a-cfg['armed_after_frame'],b-cfg['armed_after_frame']] for a,b in cfg['selected_windows']]==[[a-oldcfg['armed_after_frame'],b-oldcfg['armed_after_frame']] for a,b in oldcfg['selected_windows']],
    actual_files_match=len(inv)==len(files)==22 and {v['file'] for v in inv}=={p.name for p in files} and all(sha(RUN/'front/images'/v['file'])==v['sha256'] and (RUN/'front/images'/v['file']).stat().st_size==v['bytes'] for v in inv),
    final_byte_agreement=byte_total==sum(v['bytes'] for v in inv)==r['front']['raw_audit']['live_final_bytes']==s['final']['evidence']['written_raw_bytes']==81100800,
    final_count_agreement=len(inv)==r['front']['raw_audit']['live_final_count']==s['final']['evidence']['written_image_count'],
    ledger_audit=r['front']['raw_audit']['checks']['inventory_matches_ledger'],
    total_budget=total_bytes<=200*1024**2,
    final_summary=s['final'] is not None and s['partial'] is None and s['summary']['state']=='FINISHED' and s['collector']['closed'],
    drained=s['callback_active']==s['remaining_callback_events']==s['summary']['active_callbacks']==s['summary']['queued_packets']==s['summary']['reserved_payload_bytes']==0,
    all_callbacks_accounted=len(callbacks)==sum(s['callbacks'].values())==s['summary']['counts']['received'],
    all_packets_accounted=len(packets)==s['summary']['counts']['enqueued']==s['summary']['counts']['consumed']==s['collector']['received'],
    no_stray=all(p['stamp']['frame']<=s['summary']['final_clock']['frame'] for p in packets) and all(v['frame']<=s['summary']['final_clock']['frame'] for v in inv))
json_files=list(RUN.rglob('*.json'))
for p in json_files:read(p)
checks['json_parse']=bool(json_files)
protected=[]
for run,manifest in (
 ('m3b2b-20260922-front-empty-01','m3b2b-20260922-audit/run-original-manifest.json'),
 ('m3b2b-20260922-front-empty-diagnostic-02','m3b2b-diagnostic-rerun-20260922-audit/run-manifest.json')):
    entries=read(ROOT/'results/m3'/manifest)
    bad=[v['path'] for v in entries if sha(ROOT/'results/m3'/run/v['path']).lower()!=v['sha256'].lower()]
    protected.append(dict(run_id=run,count=len(entries),mismatch=bad))
checks['historical_hashes']=not any(v['mismatch'] for v in protected)
tested=read(ROOT/'results/m3/m3b2bv-offline-20260922/verification.json')['files']
source_bad=[v['path'] for v in tested if sha(ROOT/v['path']).lower()!=v['sha256'].lower()]
checks['tested_source_unchanged']=not source_bad
first=radar[0]
first_vel=[d['velocity_mps'] for d in first['detections']]
later_vel=[d['velocity_mps'] for p in radar[1:] for d in p['detections']]
large=[dict(frame=p['stamp']['frame'],count=sum(abs(d['velocity_mps'])>100 for d in p['detections'])) for p in radar if any(abs(d['velocity_mps'])>100 for d in p['detections'])]
summary=dict(run_id=RUN.name,verdict='PASS' if all(checks.values()) else 'FAIL',checks=checks,
    original_runtime_status=r['status'],actual_raw_collection_verified=all(checks.values()),
    checkpoints=dict(code='7c9e76faa6cd350c0677f6fa9add6124373bc76c',docs='e445899367b7bfcbbf70b809bdb7e4ac455a4e3e'),
    actual_attempts=1,control_cycles=len(ready),state_counts=dict(Counter(x['localization']['status'] for x in rows)),
    gt_fallback_count=sum(x['control']['input_origin']!='SENSOR' for x in ready),
    final_progress_m=ready[-1]['control']['route']['progress_m'],final_segment=ready[-1]['control']['route']['segment'],
    driving=r['driving'],sensor_stop=r['sensor_stop'],gt_stop=r['gt_stop'],collisions=r['collisions'],
    callbacks=s['callbacks'],accepted=r['front']['accepted'],pairs=r['front']['pairs'],streams=r['front']['streams'],
    radar_detection_count=len(det),raw_depth_m=distribution(depth),forward_depth_m=distribution(forward),
    raw_depth_above_range_count=len(excess),above_range_geometry_pass_count=sum(radar_detection_error(RadarDetection(**d),60.) is None for d in excess),radar_geometry_reject_count=len(geometry_errors),
    static_packets_per_sensor=30,armed_frame=cfg['armed_after_frame'],final_frame=s['summary']['final_clock']['frame'],
    ingress_peak_packets=s['summary']['peak_packets'],ingress_peak_bytes=s['summary']['peak_bytes'],in_flight_peak=s['in_flight_peak'],
    timing_samples_discarded=s['collector']['timing_samples_discarded'],pair_samples_discarded=s['collector']['pair_samples_discarded'],
    camera_count=len(files),camera_bytes=byte_total,total_run_bytes=total_bytes,json_file_count=len(json_files),
    startup_radial_velocity_diagnostic=dict(first_frame=first['stamp']['frame'],first_packet_mps=distribution(first_vel),subsequent_mps=distribution(later_vel),packets_with_abs_velocity_above_100_mps=large,threshold_is_diagnostic_only=True,cause='UNCONFIRMED; not a longitudinal-speed estimate'),
    historical_hashes=protected,tested_source_mismatch=source_bad,server_exit=server['ExitCode'],server_pid=server['ServerPid'],
    note='Normal FINAL core actual_file_integrity label remains NOT_VERIFIED; actual writer audit and independent file audit above verify persistence. Not Perception verification.')
with (OUT/'final-assessment.json').open('x',encoding='utf8') as f:json.dump(summary,f,indent=2,allow_nan=False)
manifest=[dict(path=str(p.relative_to(RUN)),bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(RUN.rglob('*')) if p.is_file()]
with (OUT/'run-manifest.json').open('x',encoding='utf8') as f:json.dump(manifest,f,indent=2)
print(json.dumps({k:v for k,v in summary.items() if k not in ('driving','streams','sensor_stop','gt_stop','checkpoints')},indent=2))
