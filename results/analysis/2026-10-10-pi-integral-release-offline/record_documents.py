"""Append current evidence while retaining every previous document byte."""
from pathlib import Path
import json,hashlib,math,statistics
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
report='docs/M3_URBAN_PI_INTEGRAL_RELEASE_OFFLINE_2026-10-10.md'
summary='''# 2026-10-10 최신 — 후보 1 PI 적분 해제 오프라인 검증 완료 / actual 승인 대기

**A — OFFLINE CANDIDATE VERIFIED.** Controller 기본은 기존 Baseline이며 명시적 `release_positive_on_target`에서만 error≤0/양의 저장적분을 현재 PI 계산 전에0으로 해제한다. Kp/Ki·±2·포화저장·조향·센서·신호·속도프로파일·경로·Endpoint·cleanup은 유지했다. 새 Endpoint 설정은 정책 한 키만 다르고 기존 성공 설정/기존 테스트 원문은 변경하지 않았다. runner는 선택 정책을 config 보조 기록/result/control row에 남긴다.

기본 Controller가 과거 세 실행의3341명령과 stamp를 **차이0으로 정확히 재현**한 뒤 후보 명령을 비교했다. 각 실행의 센서 목표초과36표본에서 throttle36→0, 원본 peak4673/29855/59014의 throttle0.033736361/brake0 → 후보0/0.326263639. 최초 목표 도달 전 명령 동일. 각87명령 변화(초기80/첫 신호 감속7); 목표미달50표본의 throttle 최대0.36 감소, 목표미달 후보brake0. 10/10 곡률176/Endpoint128/SAFETY_STOP24표본의 명령 차이0, 정지요구 해제15회 명령 동일. 과거 속도 궤적은 고정입력이므로 새 최고속도·overshoot 개선·후보 Endpoint actual은 **NOT_VERIFIED**다.

최종 관련28모듈 **465PASS/0FAIL/0ERROR/0SKIP, exit0**(신규27/기존438). 최초검사는462메서드/461PASS/1SKIP와 로컬Map setUpClass ERROR1,exit1이었다. 분석용 carla import 전면차단이 원인으로, 기존 테스트를 제외하지 않고 로컬Map만 허용·Client생성차단한 새 검사에서 모두 통과했다. Client생성시도0/실제연결0. 프로젝트내 프로세스 전용TEMP 사용, 시스템/전역환경 변경0. 첫FAIL기록 보존.

초기 가속↔제동 직접전환0→5(1초최대2), 합성 target±0.01m/s 교대20입력에서19전환(작은출력≤0.00559). 보상제거 후 가속저하·경계진동·음의적분 잔류는 actual에서 확인할 위험이며 추가 gain/필터/히스테리시스 변경은 하지 않았다.

10/10 Endpoint **수정 전 Baseline actual PASS**,10/2제한PASS,10/3DEMO,과거FAIL을 보존한다. 실제22.040094km/h overshoot OPEN,curve lead RESEARCH/PAUSED,M3전체/M4/M5미완료 유지. 이번 CARLA서버/Client연결/tick/주행·추론·설치·튜닝·commit/push·Notion0. 기존 로컬지도 API 검사와 actual을 구분한다.

시작HEAD8f9914a86d1f831563b457260b7f434609dbcb03,modified10/untracked94/staged0/lock0,실제GitHub main NOT_VERIFIED. 시작890파일SHA256·Controller/기존수정runner/문서원문 사본을 새 `results/analysis/2026-10-10-pi-integral-release-offline/`에 보존했다. 기능2파일과문서6파일의의도한누적외기존자료보존은 preservation-after.json에 기록한다. 이전 실제/분석 산출물은 덮어쓰지 않는다.

**다음 행동 하나:** 동일Town02/20km/h/ego-only/자연신호/기존Endpoint에 후보1만 켠 actual1회 승인 여부 검토. 과거10/10을보존Baseline으로비교하며 별도Baseline재실행/자동재시도는 제안하지 않는다. GT/센서peak≤21.0,GT>20 ZOH≤1s,도달≤5s,기존tracking악화없음,불필요제동0/진동기준,신호·차체·Endpoint·cleanup기준을 실행 전에 고정하는 상세계획을 작성했다. 이것은 최종성능요구 변경이나 actual 승인 획득이 아니다.

'''
edits=[]
for name in ['STATUS.md','NEXT_ACTIONS.md','PROJECT.md','CHATGPT_HANDOFF.md','docs/DEVELOPMENT_LOG.md','docs/DECISIONS.md']:
    p=ROOT/name;old=p.read_bytes();saved=(HERE/'originals'/name).read_bytes();assert old==saved,name
    link=report if '/' not in name else Path(report).name
    block=(summary+f'[구현·검사·명령 비교·위험·단일 actual 제안]({link})\n\n---\n\n').encode('utf-8')
    new=old+b'\n\n'+block if name in ('docs/DEVELOPMENT_LOG.md','docs/DECISIONS.md') else block+old
    p.write_bytes(new);assert old in new
    edits.append(dict(path=name,old_sha256=hashlib.sha256(old).hexdigest(),new_sha256=hashlib.sha256(new).hexdigest(),original_bytes_preserved=True))
with (HERE/'documentation-edits.json').open('x',encoding='utf-8') as f:json.dump(edits,f,indent=2)
# Recalculate the archived comparison boundary, without changing any input.
rows=json.loads((HERE/'m3urban-20261010-endpoint-01-commands.json').read_text())
xs=[r for r in rows if r['s']<=40.1 and r['target_kmh']==20 and r['relative_s']>=0]
first=next(r for r in xs if r['gt_kmh']>=20);post=[r for r in xs if r['t']>=first['t']]
errors=[r['gt_kmh']-20 for r in post]
metrics=dict(first_frame=first['frame'],last_frame=post[-1]['frame'],samples=len(post),mae_kmh=statistics.fmean(abs(e) for e in errors),
             rmse_kmh=math.sqrt(statistics.fmean(e*e for e in errors)),proposed_comparison_decimals=6,
             proposed_mae_limit=1.396892,proposed_rmse_limit=1.514676,source='ARCHIVED BASELINE; NOT CANDIDATE DYNAMICS')
assert round(metrics['mae_kmh'],6)==metrics['proposed_mae_limit']
assert round(metrics['rmse_kmh'],6)==metrics['proposed_rmse_limit']
with (HERE/'baseline-tracking-boundary.json').open('x',encoding='utf-8') as f:json.dump(metrics,f,indent=2)
print(json.dumps(metrics,indent=2));print('6 documents accumulated; previous bytes preserved')
