"""Offline report only; preserves original run files and original audit FAIL."""
import hashlib
import json
from pathlib import Path
import statistics
import sys

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT / 'src'))
from autonomy.shadow_metrics import distribution

AUDIT = Path(__file__).parent
def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))
def rows(path):
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()]
def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False), encoding='utf-8')
    assert read(path) == value
def describe(values):
    return dict(min=min(values), mean=statistics.mean(values), max=max(values),
                std_population=statistics.pstdev(values))

ids = ['m2c4-20260917-N1-normal-01', 'm2c5-20260917-N1-R2', 'm2c5-20260917-N1-R3']
records = []
for run_id in ids:
    folder = ROOT / 'results/m2' / run_id
    top = read(folder/'result.json'); run = read(folder/'run/result.json')
    loc = read(folder/'localization-metrics.json')
    cycles = rows(folder/'run/control-cycles.jsonl')
    shadow = rows(folder/'sensors/shadow.jsonl'); samples = rows(folder/'run/samples.jsonl')
    ready = [r for r in shadow if r['localization']['status'] == 'READY']
    cruise_frames = {s['frame'] for s in samples if s['elapsed_s'] >= 5 and abs(s['target_speed_mps']-20/3.6) < 1e-6}
    cruise = [r for r in ready if r['simulation_frame'] in cruise_frames]
    changes = {}
    for key in ('throttle','brake'):
        commands = [r['control']['command'][key] for r in cruise]
        changes[key] = distribution([abs(b-a) for a,b in zip(commands,commands[1:])])
    near = [r['localization']['ego']['speed_mps'] for r in ready
            if r['gt']['speed_mps'] <= .001 and r['control']['route']['progress_m'] > 85]
    resets = sum(a['sensor_stop']['consecutive_stop_samples'] > 0 and b['sensor_stop']['consecutive_stop_samples'] == 0
                 for a,b in zip(cycles,cycles[1:]))
    pngs = list((folder/'run/frames').glob('*.png'))
    records.append(dict(run_id=run_id,seed=top['condition']['seed'],runtime_status=top['status'],
        localization=loc,driving=top['evaluation'],initialization_from_arming_s=top['initialization_from_arming_s'],
        termination_cycle=len(cycles),final_progress_m=cycles[-1]['control']['route']['progress_m'],
        final_segment=cycles[-1]['control']['route']['segment'],termination_frame=cycles[-1]['simulation_frame'],
        sensor_stop=top['sensor_stop'],gt_stop=top['gt_stop'],
        throttle_delta=changes['throttle'],brake_delta=changes['brake'],near_stop_speed=distribution(near),
        stop_timer_resets=resets,image_count=len(pngs),inventory_count=len(run['images']),
        evidence_bytes=sum(p.stat().st_size for p in pngs),recorded_capture_bytes=run['capture_bytes'],
        collision_count=len(run['collisions']),cleanup=top['cleanup']['ok'],restoration=top['restoration']['ok'],
        entry_gate=top['localization_gate']['overall'],control_provenance=top['control_provenance_ok'],
        condition=top['condition']))

selectors = {
 'position_rmse_m':lambda r:r['localization']['horizontal_position']['rmse'],
 'position_p95_m':lambda r:r['localization']['horizontal_position']['p95'],
 'position_max_m':lambda r:r['localization']['horizontal_position']['max'],
 'speed_mae_mps':lambda r:r['localization']['speed']['2D']['all']['mae'],
 'speed_bias_mps':lambda r:r['localization']['speed']['2D']['all']['bias'],
 'speed_p95_mps':lambda r:r['localization']['speed']['2D']['all']['p95'],
 'speed_max_mps':lambda r:r['localization']['speed']['2D']['all']['max_abs'],
 'heading_mean_rad':lambda r:r['localization']['heading_abs_rad']['mean'],
 'initialization_s':lambda r:r['initialization_from_arming_s'],
 'ready_ratio':lambda r:r['localization']['ready_ratio'],
 'cruise_mae_mps':lambda r:r['driving']['cruise_speed_mae_mps'],
 'lateral_rmse_m':lambda r:r['driving']['cross_track_rmse_m'],
 'lateral_max_m':lambda r:r['driving']['cross_track_max_m'],
 'endpoint_m':lambda r:r['driving']['endpoint_distance_m'],
 'final_speed_mps':lambda r:r['driving']['final_speed_mps'],
 'termination_cycle':lambda r:r['termination_cycle'],
 'sensor_stop_s':lambda r:r['sensor_stop']['duration_s'],
 'gt_stop_s':lambda r:r['gt_stop']['duration_s'],
 'throttle_delta_mean':lambda r:r['throttle_delta']['mean'],
 'throttle_delta_p95':lambda r:r['throttle_delta']['p95'],
 'throttle_delta_max':lambda r:r['throttle_delta']['max'],
 'brake_delta_mean':lambda r:r['brake_delta']['mean'],
 'brake_delta_p95':lambda r:r['brake_delta']['p95'],
 'brake_delta_max':lambda r:r['brake_delta']['max'],
 'near_stop_speed_mean':lambda r:r['near_stop_speed']['mean'],
 'near_stop_speed_p95':lambda r:r['near_stop_speed']['p95'],
 'near_stop_speed_max':lambda r:r['near_stop_speed']['max'],
 'stop_timer_resets':lambda r:r['stop_timer_resets'],
}
statistics_table = {k:describe([fn(r) for r in records]) for k,fn in selectors.items()}
assessment = read(AUDIT/(ids[-1]+'-assessment.json'))
folder = ROOT/'results/m2'/ids[-1]
manifest = {p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(folder.rglob('*')) if p.is_file()}
save(AUDIT/'R3-artifact-manifest.json',manifest)
receipt = read(ROOT/'results/m2/m2c5-20260917-N1-R3-server/server-observation.json')
shutdown = read(AUDIT/'server-shutdown.json')
save(AUDIT/'server-shutdown-confirmation.json',dict(
    pid=29180,normal_close_requested=shutdown['normal_close_requested'],process_exit_observed=shutdown['exited'],
    exit_code=receipt['ExitCode'],exit_observed_at=receipt['ObservedAt'],port_listeners=shutdown['port_listeners'],
    note='CloseMainWindow local Process.ExitTime was unavailable; launcher WaitForExit independently recorded exit code 0. Original shutdown record preserved.'))
summary = dict(status='R3_RUNTIME_PASS_AUXILIARY_AUDIT_FAIL',c5_final='NOT_CONFIRMED_3_OF_3',
    failed_checks=assessment['failed_checks'],records=records,statistics=statistics_table,
    actual_runs_this_task=1,server_starts_this_task=1,map_loads_this_task=1,
    comparison_scope='Three distinct N1 seeds; descriptive only; R3 auxiliary audit FAIL retained. Not three independent server sessions.',
    diagnostic_definition='Throttle/brake absolute consecutive-command differences within evaluator cruise mask; near-stop subset GT speed <=0.001m/s and sensor progress>85m. No new thresholds.',
    final_capture=dict(final_png='00008100.png',frame=8100,bytes=480477,recorded_capture_bytes=106663293,
        final_image_bytes=107143770,post_termination_frames=0,inventory_matches=True,
        finding='Final drain saves a completed image from termination frame; cycle capture_bytes is not updated after final drain. Existing audit requires exact equality and fails. No audit or runtime fix applied.'),
    tests=dict(new=3,windows=342,wsl=342,all_pass=True),
    protection_scope=assessment['protection_scope'],raw_manifest_count=len(manifest),
    server_exit=receipt['ExitCode'],server_exit_at=receipt['ObservedAt'],port_listeners=shutdown['port_listeners'])
save(AUDIT/'R1-R2-R3-comparison.json',summary)
save(ROOT/'docs/M2_C5_R3_ISOLATED_2026-09-17.json',summary)

fmt=lambda x:format(x,'.9g')
table=['|지표|R1 2042|R2 3042|R3 4042|','|---|---:|---:|---:|']
for name,fn in selectors.items():table.append('|'+name+'|'+'|'.join(fmt(fn(r)) for r in records)+'|')
stats=['|지표|min|mean|max|std (population)|','|---|---:|---:|---:|---:|']
for k,v in statistics_table.items():stats.append('|'+k+'|'+'|'.join(fmt(v[n]) for n in ('min','mean','max','std_population'))+'|')
report='''# M2-C5 R3 fresh-session isolated N1 validation — 2026-09-17

## 최종 판정

R3 실제 주행과 runtime 고정 Gate는 PASS (`FIRST_RUN_PASS`, exit 0).
추가 offline audit는 39개 중 38개 PASS / `final_drain_no_extra_bytes` 1개 FAIL (exit 1).
**C5 전체 3/3 최종 PASS 확정은 보류한다.** 원본 runtime PASS와 audit FAIL을 모두 보존한다.
추가 주행/자동 수정/재감사로 판정을 바꾸지 않았다. M2 전체 완료가 아니다.

## 변경·오프라인 검증

SessionObserver에 `world.get_snapshot()` id/frame 및 elapsed_seconds/delta_seconds/platform_timestamp만 추가.
`WorldSnapshot.id`는 snapshot identifier이며 episode ID로 해석하지 않는다.
관련 fake와 새 관측 테스트 3개 추가. 신규 3/3, Windows 342/342, WSL Ubuntu22.04.5 Python3.10.12 342/342 PASS, 모두 exit0.
Controller/Localization/Route/센서/gain/Gate/termination/evidence 알고리즘은 변경하지 않았다.
R1/R2 대비 제어 알고리즘은 같고 이번 관측 로깅만 보완됐으므로 소스 전체가 byte-identical하다는 주장은 하지 않는다.
실행 직전 freeze한 코드 해시는 실제 R3 전후 불변이며 과거 immutable evidence도 보존됐다.

## 실행 및 lifecycle

- 전용 PID29180, 생성22:22:05.453335 KST. 기존 launcher 1회, 실제 run 1회.
- fresh snapshot 22:23:24.765522: Town10HD_Opt / async / null / rendered / actor0.
- 기존 SessionObserver explicit Town02 load 1회(22:23:24.920629~22:23:30.965306).
- Town02 독립 조회 및 즉시 preflight: async / null / rendered / actor0 PASS.
- `m2c5-20260917-N1-R3`, seed4042. CARLA0.9.16, Town02 약90m,20km/h,offset0,N1,every-frame,sync20Hz,2D,capturetrue,elapsed stop>=1s.
- prepare의 실제 settings: sync=true / delta=.05 / rendered. raw `run/result.json.environment.settings`에 기록.
- sensor controller 429회, INITIALIZING1→READY429, invalid0,GT fallback0,collision0.
- progress89.763862829m,segment44,cycle430/frame8100에서 sensor 종료.
- close 자체 settings/weather/spectator 복원 PASS; independent after22:25:21.877421 Town02/async/null/rendered/actor0.
- 정상 창 닫기22:28:07.3827764, launcher가22:28:08.6098650 종료코드0 확인,포트2000~2002 listener0. 이후 CARLA접속0.
- shutdown 보조 PowerShell의 Process.ExitTime 접근값이 null이어서 오류가 있었지만 정상 종료 요청과 WaitForExit는 완료됐다. 별도 launcher receipt로 종료코드0 확인. 최초 shutdown기록도 보존.

Snapshot provenance(episode ID가 아님): fresh id14706427895696882123/frame7313/elapsed65.916581996;
Town02 prepared id9599100367381963930/frame7345/elapsed6.077594697;
preflight 같은snapshot id값/frame7377/elapsed6.259987596;
independent post frame8164/elapsed30.688397434. delta/platform timestamp는 원본 snapshot JSON에 보존.
prepare/close에 snapshot을 추가로 끼워넣지는 않았다. 해당 단계의 settings 기록과 run simulation frame/time으로 연결한다.
settings/get_snapshot은 개별 API 조회이므로 하나의 원자적 snapshot이라고 주장하지 않는다.

## 보조 감사 FAIL 원인

마지막 주행 cycle의 capture_bytes=106,663,293; 최종 PNG225장 합계=107,143,770(약102.18MiB,200MiB 이내).
차이480,477바이트는 마지막 `00008100.png` 1장의 크기와 정확히 일치한다.
이 이미지의 frame8100은 termination frame과 같고 simulation time도30.236827433109283으로 일치한다.
PNG225 / inventory225, 중복·손상 없음, 종료 frame 이후 이미지0, top-level JSON 정상.

확인된 코드 경로:
1. `m2_closed_loop.py:169-170` 주행 cycle에서 save_images 후 capture_bytes 저장.
2. 같은 loop에서 sensor stop 달성 시 break.
3. `run_m2_closed_loop.py:106-111` close 후 save_images로 남은 큐를 비움.
4. 마지막 drain 뒤 capture_bytes 재계산이 없으며, `assess_m2_n1.py`는 최종 PNG합과 그 값의 exact equality를 요구.

따라서 실제 evidence 손상이나 종료 후 새 simulation frame 생성의 증거는 없다.
완료 frame의 이미지가 final drain에서 저장된 것으로 값과 코드 경로가 일치한다. 정확한 callback 도착 wall-clock은 NOT_RECORDED다.
이번 단계에서는 감사 검사를 완화하거나 production을 수정하지 않았다.
다음 검토는 cycle bytes/final bytes 및 final-drain semantics를 구분하는 최소 후처리 설계이며 재주행부터 하지 않는다.

## 개별 측정값

'''+ '\n'.join(table)+'''

R1/R2 PNG227/227, R3 PNG225. R3 sensor stop1.0000000149011612s(21samples),GT stop1.0500000156462193s(22samples).
R3 Entry Gate, 주행 평가, evidence validator, cleanup/restoration 각각 PASS. auxiliary audit 실패와 구분한다.
세 run의 주행 완료는 관측됐지만 전체 C5 확정 표현은 보류한다.

## 세 seed에서 관측한 변동

'''+ '\n'.join(stats)+'''

표준편차는 관측된 3개 값의 population std다. 표본3개로 통계적 일반화하지 않는다.
N1은 synthetic profile이며 현실 GNSS 정확도 또는 compass heading-noise robustness가 아니다.
accel/gyro noise는 기존 확인대로 compass에 직접 noise를 주지 않는다.

## 세션 incident (성능 실패와 분리)

pre-R2/pre-R3 unexpected sync baseline 반복, in-place recovery 반환 후 관측 불일치가 있었다.
PID11004는 사용자 진술상21:07KST UI hang 후 수동 종료된 세션이며 R3 BLOCKED 이후 actual drive0 상태였다.
원인 주체는 미확정(C/D 구분 불가); CARLA 자체 버그라고 확정하지 않는다.
이번에는 fresh-session-per-run 정책으로 전용 서버를 만들고 사용 뒤 종료했다.
R1/R2/R3가 3 independent server sessions라는 주장은 하지 않는다.

## 보존·다음 작업

raw: `results/m2/m2c5-20260917-N1-R3/`
audit: `results/m2/m2c5-20260917-N1-R3-isolated-audit/`
launcher: `results/m2/m2c5-20260917-N1-R3-server/`
별도 raw manifest/비교JSON/감사FAIL/정상종료receipt 보존. 기존 FAIL/BLOCKED 원본 덮어쓰기 없음.
main 8fa8e16386cee97e45bb53fe7e31e215806c4328 유지. stage/commit/push/Notion 없음.
다음 행동1개: R3 final drain의 완료-frame PNG와 capture_bytes 감사 의미를 검토한다. 실제 재주행하지 않는다.
'''
(ROOT/'docs/M2_C5_R3_ISOLATED_2026-09-17.md').write_text(report,encoding='utf-8')
print(json.dumps(dict(status=summary['status'],failed_checks=summary['failed_checks'],manifest_count=len(manifest),r3=records[-1],statistics=statistics_table),ensure_ascii=False,indent=2))
