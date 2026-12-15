import json,hashlib,sys,statistics,math,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'src'))
from autonomy.m3_single_lead import iou
from autonomy.m3_gap import estimate_gap,percentile
from autonomy.m3_raw import SensorMount
OUT=Path(__file__).parent
RUN=ROOT/'results/m3/m3b4g-20260923-sensor-only-lead-01'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def rows(p):return [json.loads(l) for l in p.read_text().splitlines()]
def write(name,v):(OUT/name).write_text(json.dumps(v,indent=2,ensure_ascii=False),encoding='utf-8')
r=read(RUN/'result.json');summary=r['sensor_lead']
selected=rows(RUN/'sensor-lead-evaluation.jsonl')
assoc={a['camera_frame']:a for a in rows(RUN/'radar-camera-association.jsonl')}
oracle={a['camera_frame']:a for a in rows(RUN/'gap-relative-speed.jsonl')}
gt={g['frame']:g for g in read(RUN/'gt-projection.json')}
worst=max(selected,key=lambda a:abs(a['gap_estimate_m']-a['gt_gap_m']))
frame=worst['camera_frame'];a=assoc[frame];g=gt[frame]
config=read(RUN/'front/config.json');mount=r['association']['radar_config']['mounting']
mount=SensorMount(tuple(mount['translation_m']),tuple(mount['rotation_deg']))
ranked=[]
for c in a['candidates']:
    ps=[p for p in a['points'] if c['raw_detection_index'] in p['candidate_indices']]
    if not ps:continue
    est=estimate_gap([p['radar_local_xyz_m'] for p in ps],mount,config['bounding_box_corners'],
        estimator='P10',camera_frame=frame,radar_frame=frame,ambiguity_present=True)
    clear=[p['radar_local_xyz_m'][0]+mount.translation_m[0]-max(v[0] for v in config['bounding_box_corners']) for p in ps]
    ranked.append(dict(**c,gt_iou=iou(c['bbox_xyxy_px'],g['bbox']),gap_m=est.gap_m,
        count=len(ps),clearance_points_m=clear,radial_velocities=[p['raw']['velocity_mps'] for p in ps]))
ranked.sort(key=lambda x:x['gap_m'])
idx=next(i for i,x in enumerate(selected) if x['camera_frame']==frame)
diagnosis=dict(worst=worst,gt_bbox=g['bbox'],oracle=oracle[frame],
    neighboring_frames=selected[max(0,idx-1):idx+2],candidates=ranked,
    interpretation='Nearest positive P10 admits a lower-IoU overlapping box with a short-range hit; same-frame GT-best box remains accurate. No post-run tuning.')
write('selection-outlier.json',diagnosis)
hashes=read(OUT/'source-before-run.json')
changed=[p for p,h in hashes.items() if hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=h]
protected=[]
for name,manifest,run in (
    ('B4F','docs/evidence/m3b4f-20260923/run-original-manifest.json','results/m3/m3b4f-20260923-single-lead-gap-velocity-01'),
    ('B4D_original_FAIL','docs/evidence/m3b4d-20260923/original-fail-manifest.json','results/m3/m3b4d-20260923-single-lead-gap-01'),
    ('B4D_corrected_PASS','docs/evidence/m3b4d-20260923/corrected-pass-manifest.json','results/m3/m3b4d-20260923-single-lead-gap-02')):
    m=read(ROOT/manifest);bad=[]
    for f in m:
        p=ROOT/run/f['path']
        if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=f['sha256']:bad.append(f['path'])
    protected.append(dict(name=name,count=len(m),changed=bad))
before=read(OUT/'before.json');allowed={'STATUS.md','NEXT_ACTIONS.md','docs/DECISIONS.md','docs/DEVELOPMENT_LOG.md','scripts/run_m3_detector_shadow.py','src/autonomy/adapters/m3_detector_adapter.py'}
unrelated=[p for p,h in before['protected'].items() if p not in allowed and hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=h]
manifest=[dict(path=str(p.relative_to(RUN)).replace('\\','/'),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in sorted(RUN.rglob('*')) if p.is_file()]
write('run-original-manifest.json',manifest)
server=read(ROOT/'results/m3/m3b4g-20260923-sensor-only-lead-01-server/server-observation.json')
post=read(RUN/'independent-post.json')
final=dict(run_id=RUN.name,checkpoint=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
    verdict='M3-B4G SENSOR-ONLY LEAD OBSERVATION SHADOW FAIL',
    runtime_original_status=r['status'],infrastructure_checks_passed=sum(r['checks'].values()),
    infrastructure_checks_total=len(r['checks']),server_exit=server['ExitCode'],actual_runs=1,
    reason='Sensor-only nearest-gap selection produced a 3.832207527m gap outlier / 3.951513034m adjacent jump; stable B4F-level gap not established.',
    sensor_lead=summary,oracle_same_run=r['gap_relative_speed'],
    source_hash_count=len(hashes),source_changes_after_testing=changed,protected_evidence=protected,
    unrelated_changes=unrelated,original_files=len(manifest),original_bytes=sum(p['bytes'] for p in manifest),
    states=r['states'],run=r['run'],post=post,cleanup_pass=r['cleanup']['ok'],restoration=r['restoration'],
    follow_readiness='NOT_READY',next_action='Review worst frame sensor-only candidate relevance/selection before any FOLLOW implementation; no automatic rerun')
write('final-assessment.json',final)
print(json.dumps(dict(worst=worst,oracle=oracle[frame],ranked=ranked[:4],protected=protected,source_changes=changed,unrelated_changes=unrelated,files=len(manifest)),indent=2))
