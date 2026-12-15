"""Accumulate results without replacing any previous document bytes."""
from pathlib import Path
import hashlib,json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
head='''# 2026-10-10 최신 — 직선 PI 비교시험 오프라인 구현·검증 완료 / actual NOT_RUN

Town02 road12/lane-1/section0/junction-1, 정규 s25→145의 241점·120.005856088m 경로를 로컬 carla.Map으로 검사했다. 해당 road 신호 항목0, dense 0.25m 연결·전체 차체 계획 검사 최소여유1.075906274m, 지도경사0, 기존 곡률 cap20km/h 유지. 40.1m 측정 종료 뒤79.905856088m가 남고 기존 endpoint cap 시작은109.467790245m다. 실제 actor·stop waypoint·차량 물리·센서 준비는 LIVE_PRECHECK_REQUIRED다.

기존 Controller/Behavior/Localization/ROI/HSV/GREEN2/freshness/Urban runner/성공설정 수정0. 시험 전용 source5·script2·config4·test/support5를 추가했다. 같은 runner/공용 Controller에서 controller_integral_policy의 baseline 또는 release_positive_on_target만 선택한다. GT는 평가·중단 감독에만 쓴다. source/route/criteria/실제 물리/초기 상태의 쌍 조건을 검사하며 Controller를 독립 초기화한다.

측정 원점은 첫 정상 양의 throttle 적용 cycle의 센서 진행량/시뮬레이션 timestamp다. 상대0~40.1m 공간창, 고정0~15초 보조창/10~15초 후기창을 분리했다. ZOH 시간 가중 오차·초과시간·도달·명령 전환, 새 Baseline 대비8개 추종 비교를 구현했다. 21km/h는 후보 성능 기준이며 Baseline 중단/clamp가 아니다. 미도달은 성능 FAIL, 교란/누락은 조건 미성립으로 구분한다. 종점 정상정지와 finally 안전제동·cleanup을 분리하고 partial/pending을 보존한다.

관련 회귀527개 고유ID PASS/FAIL0/ERROR0/SKIP0/exit0, 중복8 ID는 한 번만 실행. 마지막 시험 전용 기록 보강 후 신규35PASS/exit0. 최종 범위는 기존493+신규35=528개 고유ID이며 재검사를 중복 합산하지 않는다. Baseline 기존 첫171행 중167명령/stamp 회귀 일치, 실제 SensorEgoProvider→Controller와 GT 분리 검사. 합성2개462행씩의 저장→평가기 연결에서 미도달을 의도대로 FAIL 처리. 이 합성 결과는 실제 주행/성능 PASS가 아니다. 프로세스 전용 내부 TEMP 사용, Client 생성 시도0/실제연결0/actual0/추론0/설치0/튜닝0/stage·commit·push0/Notion0.

기존 A 분석B·초기13=GREEN1 3+UNKNOWN10·35355 이전119명령 동일, Baseline Endpoint actual PASS, 후보 Urban 기능PASS/공식 성능NOT_EVALUATED/종합D 유지. 후보 기본값 미채택, overshoot와 ROI 관측 OPEN ISSUE, curve lead RESEARCH/PAUSED, M3전체/M4/M5 미완료. 35km/h와 IN_ODD90%는 미달성 최종목표, 대표환경 A/B2개, 본 반복 횟수는 파일럿 이후 확정이다.

시작HEAD main/8f9914a86d1f831563b457260b7f434609dbcb03, modified11/untracked99/staged0/lock0. 재사용300파일 사본·SHA와 이전 복구manifest를 이용하고 대용량raw 전체를 재복사/재해시하지 않았다. 원격main NOT_VERIFIED, OneDrive OUT_OF_SCOPE. 이번 폴더의 단계별 완료·최종 보존receipt와 각 테스트 ID/소스 해시를 보존한다.

**다음 승인 한 가지:** 새 기준(15초 보조창·시간 가중 오차·0.01 유의 명령)을 검토한 뒤 **새 직선 Baseline1→후보1의 최대 한 쌍 actual 파일럿**. 각 독립 세션/초기화/출력경로/종료증거, Baseline 안전·자료 실패면 후보NOT_RUN, 자동 보충0/튜닝0/Urban 자동실행0. 지금은 미승인이므로 실제 실행하지 않는다.

[파일별 구현·계산식·지도·회귀·파일럿 계획](docs/M3_PI_STRAIGHT_OFFLINE_2026-10-10.md)

---

'''
records=[]
for name in ('CHATGPT_HANDOFF.md','STATUS.md','NEXT_ACTIONS.md','docs/DEVELOPMENT_LOG.md','docs/DECISIONS.md'):
    path=ROOT/name;old=path.read_bytes();backup=(HERE/'before-files'/name).read_bytes()
    if old!=backup:raise RuntimeError('CONCURRENT_DOCUMENT_EDIT '+name)
    content=head if not name.startswith('docs/') else head.replace('(docs/M3_PI_STRAIGHT_OFFLINE_2026-10-10.md)','(M3_PI_STRAIGHT_OFFLINE_2026-10-10.md)')
    new=content.encode('utf-8')+old if not name.startswith('docs/') else old+b'\n\n'+content.rstrip().encode('utf-8')+b'\n'
    pending=path.with_name(path.name+'.pi-straight.pending')
    with pending.open('xb') as f:f.write(new)
    assert pending.read_bytes()==new
    pending.replace(path)
    records.append(dict(path=name,old_sha256=hashlib.sha256(old).hexdigest(),new_sha256=hashlib.sha256(new).hexdigest(),old_bytes_preserved=True))
with (HERE/'document-edits.json').open('x',encoding='utf-8') as f:json.dump(records,f,indent=2)
print('Accumulated five documents; all previous bytes preserved')
