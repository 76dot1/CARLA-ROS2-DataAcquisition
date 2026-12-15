"""Read-only run analysis; writes only separate audit/visual artifacts."""
import csv
import hashlib
import json
import math
from pathlib import Path
import sys
sys.path.insert(0, 'src')
from autonomy.final_capture import audit_final_capture

out = Path('results/curve/curve-20260921-canonical-preflight-audit')
run = Path('results/curve/curve-20260921-Town04-N0-02')
def read(p): return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(name, value): (out/name).write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')
r = read(run/'result.json'); raw = read(run/'run/result.json')
rows = [json.loads(s) for s in (run/'sensors/shadow.jsonl').read_text().splitlines()]
samples = [json.loads(s) for s in (run/'run/samples.jsonl').read_text().splitlines()]
cycles = [json.loads(s) for s in (run/'run/control-cycles.jsonl').read_text().splitlines()]
ready = [x for x in rows if x['localization']['status']=='READY']
checks = dict(runtime=r['status']=='CURVE SMOKE PASS' and raw['status']=='COMPLETED',
              sensor_control=all(x['control']['applied'] and x['control']['input_origin']=='SENSOR'
                  and x['control']['input_ego']==x['localization']['ego'] for x in ready),
              gt_fallback_zero=all(x['control']['input_origin'] in (None, 'SENSOR') for x in rows),
              cycles_match=all(a['control']==b['control'] for a,b in zip(cycles, rows)) and len(cycles)==len(rows),
              no_invalid=all(x['localization']['status'] in ('READY','INITIALIZING') for x in rows),
              sensor_finish=raw['sensor_finish'], no_supervisor=not raw['supervisor_intervention'],
              stop=all(raw[k]['stop_hold_duration_s']>=1 for k in ('sensor_stop','gt_stop')),
              collision_zero=raw['collisions']==[], cleanup=r['cleanup']['ok'], restoration=r['restoration']['ok'],
              independent_post=read(out/'independent-restoration.json')['ok'],
              server_exit=read('results/curve/curve-20260921-Town04-N0-02-server/server-observation.json')['ExitCode']==0,
              ports_released=read(out/'process-after.json')['ports']==[])
capture = audit_final_capture(run/'run/frames', raw['images'], raw['capture_ledger'], last_frame=rows[-1]['simulation_frame'])
checks['final_counter'] = raw['final_capture_bytes']==capture['actual_png_bytes']==r['final_capture']['final_capture_bytes']
checks['final_count'] = raw['final_capture_file_count']==len(raw['images'])==capture['final_capture_file_count']
frames = [x['frame'] for x in raw['images']]
capture['frame_step_counts'] = {str(d):sum(b-a==d for a,b in zip(frames,frames[1:])) for d in set(b-a for a,b in zip(frames,frames[1:]))}
capture.update(first_image_frame=frames[0],last_image_frame=frames[-1],terminal_control_frame=rows[-1]['simulation_frame'],
               camera_sensor_tick_s=.1,simulation_dt_s=.05)
before = read(out/'before.json')
old_ok = {p:sha(p)==h for p,h in before['original_curve'].items()}
source_changes = [p for p,h in before['source_hashes'].items() if sha(p)!=h]
execution = read(out/'execution-source-hashes.json')
unchanged_execution = all(sha(x['path']).lower()==x['sha256'].lower() for x in execution)
checks.update(original_curve_preserved=all(old_ok.values()),
              source_scope=source_changes==['src/autonomy/adapters/m1_adapter.py'],
              execution_source_unchanged=unchanged_execution)
representatives = {}
for label, progress in [('entry', 20.), ('middle', 65.), ('finish', 127.33)]:
    sample = min(samples, key=lambda s:abs(s['progress_m']-progress))
    image = min(raw['images'], key=lambda i:abs(i['frame']-sample['frame']))
    representatives[label] = dict(file=str(run/'run/frames'/image['file']), image_frame=image['frame'],
        sample_frame=sample['frame'], progress_m=sample['progress_m'],elapsed_s=sample['elapsed_s'])
summary = dict(status='PASS' if all(checks.values()) else 'FAIL', checks=checks, run_id=run.name,
    original_curve_files_verified=len(old_ok), source_changes_since_start=source_changes,
    execution_source_count=len(execution), metrics=r['metrics'],localization=r['localization'],
    sensor_stop=r['sensor_stop'],gt_stop=r['gt_stop'],capture=capture,representatives=representatives,
    final_sensor_route=rows[-1]['control']['route'],termination_step=rows[-1]['step'],
    termination_frame=rows[-1]['simulation_frame'],initialization_from_arming_s=raw['initialization_from_arming_s'])
write('analysis.json', summary)
write('artifact-manifest.json', {str(p):dict(bytes=p.stat().st_size, sha256=sha(p)) for p in sorted(run.rglob('*')) if p.is_file()})
write('preservation.json', dict(original_curve=old_ok, source_changes=source_changes,
                              execution_source_unchanged=unchanged_execution))
with (out/'drive-timeline.csv').open('w', newline='', encoding='utf-8') as f:
    writer = csv.DictWriter(f, fieldnames=list(samples[0])); writer.writeheader(); writer.writerows(samples)

# Equal-scale planar plot of original lane centre and actual independent GT trace.
route = read('results/curve/curve-20260921-Town04-survey/selected-route.json')['route']
x0,x1 = min(p['x_m'] for p in route),max(p['x_m'] for p in route)
y0,y1 = min(p['y_m'] for p in route),max(p['y_m'] for p in route)
scale=850/(x1-x0)
def xy(p): return 65+(p['x_m']-x0)*scale,310-(p['y_m']-y0)*scale
def poly(points): return ' '.join(f'{xy(p)[0]:.3f},{xy(p)[1]:.3f}' for p in points)
parts=['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="420" viewBox="0 0 1000 420">',
       '<rect width="1000" height="420" fill="#f7fafc"/>',
       '<g font-family="sans-serif" fill="#183041"><text x="40" y="36" font-size="22">Town04 curve: original route and actual GT trace</text>',
       '<text x="40" y="61" font-size="14">N0 / 20 km/h / road 45, lane -4 / one sensor-controlled run / equal x-y scale</text>',
       f'<polyline points="{poly(route)}" fill="none" stroke="#9cc9e4" stroke-width="9"/>',
       f'<polyline points="{poly(samples)}" fill="none" stroke="#163d74" stroke-width="2"/>']
for label, progress in [('entry',20),('middle',65),('finish',127.33)]:
    s=min(samples,key=lambda s:abs(s['progress_m']-progress));x,y=xy(s)
    parts.append(f'<circle cx="{x}" cy="{y}" r="5" fill="#e67e22"/><text x="{x-22}" y="{y-16}" font-size="15">{label}</text>')
parts += ['<text x="40" y="362" font-size="15">Light blue: stored lane centre | Dark blue: measured GT (evaluation only)</text>',
          '<text x="40" y="390" font-size="14">127.578 m / 27.568 degrees | lateral RMSE 0.01742 m, max 0.02577 m | M2 COMPLETE unchanged</text></g></svg>']
(out/'route-actual-overview.svg').write_text('\n'.join(parts), encoding='utf-8')
print(json.dumps({k:v for k,v in summary.items() if k not in ('metrics','localization','sensor_stop','gt_stop','final_sensor_route')},indent=2))
if not all(checks.values()): raise SystemExit(1)
