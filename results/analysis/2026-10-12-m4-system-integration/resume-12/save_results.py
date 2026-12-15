from pathlib import Path
import json,hashlib,subprocess,difflib
ROOT=Path(__file__).resolve().parents[4];OUT=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
a=read(OUT/'actual-assessment.json');assert a['overall']=='NOT_PASSED'
title='## 2026-10-13 — M4 재개12: 종료코드 수정·동일 Town02 World 복원 PASS / 센서 준비·전체 Actor 정리 미완료'
brief='''**PowerShell 반환 오류는 실제 경로에서 해결됐다. 초기 Town02와 A~E 동일 World, 차량 안정화, settings/weather/view 복원, 서버 정상 종료 및 Windows 원복은 PASS. 실제 센서 준비와 전체 신규 Actor 정리는 미완료여서 전체 NOT_PASSED다.** 정상 FOLLOW NOT_RUN/M4 미완료 유지.

새 `m4sr-20261013-town02-brake-only-12`, Apply1/Restore1 각각exit0·독립readback PASS, 서버1회 PID24488/exit0·supervisor0·프로세스/포트0. Runtime1/상위1은 실제 `DETECTOR:BACKEND_TIMEOUT` 실패 전달이며 이전 미정의 `$LASTEXITCODE` 오류가 아니다. 재시도·양의throttle·정상주행0. 실제map `Carla/Maps/Town02`, A~E 모두 World ID `10247883297819353136`, 프로젝트/SR Client map API 시도·전달0/복원load0.

ActorPreparation1.30s/안정연속1.00s PASS·수평변위0. GNSS/IMU/RGB/Radar 각각2 callback(frame118850/118851), Radar60/67점. 첫 실제RGB 추론이 기존2s 응답제한을 초과해 센서readiness FAIL/4-origin 최종readiness 미확인, 저장RGB warmup0. 워커420은 종료-9/forced_kill, alive=false로 종료됐지만 정상정리FAIL. 센서·명시소유 차량/충돌센서8개는 제거, vehicle/walker/sensor 최종0. 다만 초기없던 **Actor116이 최종목록에 남아 전체 신규Actor잔존0 FAIL**. 타입·소유권 실측 미기록이며 공식 ChangeRoadFriction이 static.trigger.friction을 직접 spawn하는 코드와 관련 가능성만 있다(가설).

중간목록 차량2/센서6은 PENDING으로 보존하고 뒤 최종범주0과 구분했다. settings/weather 일치·view 위치/각오차0·같은World RPC readback은 PASS지만 모든 환경Actor 복원 완료로 확대하지 않는다. 이번 서버 충돌 관측없음·WER덤프0, 재개06/08 NOT_PASSED 및 Unreal 근본원인OPEN 유지.

실제 `resume-12/invoke-admin.ps1` 성공시exit0/실패자식code보존, `run-once.ps1`은 별도 PowerShell 자식의code를 직접수집. 실제helper/parent 대역8PASS 및 새승인분기PASS; 전체회귀·저장RGB재추론0. runtime/supervisor는 새승인·Run/예산 바인딩만 추가, 코어·PI·센서·Launcher기본/공식SR/XOSC/렌더/수치 불변. V1·과거V2·actual/덤프·미커밋 보존, commit/push/Notion0.

다음 하나: **저장 근거로 첫 실제RGB 응답 timeout과 추가Actor116의 생성·정리 소유권을 오프라인 점검**. 한 번 더 실행하거나 timeout/센서기준을 완화하지 않는다. 정상FOLLOW 재개는 아직 보류. raw `results/m4/m4sr-20261013-town02-brake-only-12/` 및 `-checks/`, `-server/`; 파생판정/검사/Windows영수증/보존대조 `results/analysis/2026-10-12-m4-system-integration/resume-12/`. 상세는 기존 M4 시스템통합 보고서 상단.
'''
report='''**PowerShell 종료코드 오류는 해결했고 실제 Town02의 동일 World와 차량 안정화·설정 복원·서버 정상 종료를 확인했다. 그러나 센서 준비 실패와 추가 Actor 잔존 때문에 전체 진단은 NOT_PASSED다.** 정상 FOLLOW는 실행하지 않았다.

### 1. 수정·검사 및 실제 준비

실제 실행한 `results/analysis/2026-10-12-m4-system-integration/resume-12/invoke-admin.ps1`의 성공 반환에 명시적 `exit 0`을 추가했다. `EXIT_OBSERVED`가 아니거나 자식 code가 없으면1, 실제 자식 비영 code는 그대로 반환한다. `run-once.ps1`은 이 helper를 별도 `pwsh -NoProfile -File` 프로세스로 실행하고 즉시 `$LASTEXITCODE`를 수집한다. 성공을 임의0으로 바꾸지 않는다. Apply/Restore 결과를 별도 파일에 저장한다.

실제 helper 바이트 복사본에 Start-Process 대역을 주입한 성공Apply/성공Restore/실패7/실패9/승인거부1 검사와, 실제 parent 바이트에 비활성 자식 대역을 연결한 정상/Apply실패차단/Restore실패 전달 검사의 **8사례 PASS**. 실제 UAC·서버·설정 변경 없는 검사다. 새로운 승인 분기 검사도 PASS. 전체 회귀·기존5검사·저장RGB warmup은 반복하지 않았다. `test-exit-contract.ps1`, `exit-contract-tests.json/log`, `check-dispatch.ps1`, `check_dispatch.py` 참조. 과거11 호출 원본은 수정하지 않았다.

`scenario_runtime.py` 및 `scripts/invoke_m4_scenario_session.ps1`은 새 `m4-resume12`·Run `m4sr-20261013-town02-brake-only-12`·독립 예산 선택만 추가했다. 기존 M4Town02 프로필, World 기록/차단, ActorPreparation, 센서, 최종BRAKE_ONLY, Baseline, 공식SR/XOSC, Launcher 기본값, 렌더링과 임계값은 변경하지 않았다.

UAC는 정식 RunAs로 Apply1회/Restore1회, 각각 exit0. 실제 준비·원복 모두 독립 readback PASS. 상위 execution-closed의 ApplyExit0/RestoreExit0이 확인돼 반환 오류가 실제 경로에서도 해소됐다. RuntimeExit1/SessionExit1은 아래 센서 준비 실패의 정상 전달이며 숨기지 않았다.

### 2. 실제 World 동일성

서버PID24488, 생성 UTC12:04:39.0821813, client/server0.9.16. 새 run별 `M4-Engine.ini`를 명시 전달했다. 실제 최초 RPC 지도는 **Carla/Maps/Town02**다. 설치 DefaultEngine.ini는 수정하지 않았다.

| 단계 | World ID | frame | simulation time(s) |
|---|---|---:|---:|
| A 최초RPC | 10247883297819353136 | 113907 | 256.421257306 |
| B 공식SR초기화 | 동일 | 118818 | 269.547660906 |
| C Ego·lead 생성 | 동일 | 118822 | 269.747660909 |
| D 정리 후 | 동일 | 118870 | 271.347587533 |
| E 설정복원 후 | 동일 | 118930 | 271.509422630 |

**동일 World PASS.** 공급한 SR/프로젝트 Client의 load_world/reload_world/generate_opendrive_world 시도0·전달0, 복원map_load_calls0. 엔진 내부 호출 전체 감청은 아니며 A~E 실제 서버World ID와 함께 판단한다. 초기와 최종map은 Town02, Legacy fallback0. 공식SR의 초기 batch/tick과 manager의 단일tick 경계를 유지했고 추가tick/sleep/teleport로 성공을 만들지 않았다. 초기 비동기 World라 A~B의 많은frame을 dt0.05 구간으로 해석하지 않는다.

### 3. 무가속 준비·센서 결과

- Ego112/lead113. ActorPreparation frame118823→118849, **1.300000019s**, stable118829→118849 **1.000000015s**. 마지막 3D속도 Ego0.00225317/lead0.00408615m/s, 두 차량 수평변위0. 기존 제한2s·0.2m/s·1s 기준 PASS.
- 실제 GNSS117/IMU118/RGB119/Radar120 각각 **2 callback**, frame118850/118851 및 simulation timestamp/source SENSOR 기록. GNSS/IMU collector missing/duplicate/out_of_order/callback_error0. Radar 실제 반사점60/67개, 실제RGB2장 원본 압축보존. callback수신 PASS는 인지·센서계약 전체PASS와 다르다.
- 첫 실제RGB 추론에서 **DETECTOR:BACKEND_TIMEOUT**, 기존 응답제한2.0s. 성공 RESULT0, sensor-readiness 최종영수증 없음/4-origin 최종gate NOT_VERIFIED. 워커READY는 모델생성 완료이며 실제추론 완료가 아니다. 저장RGB warmup0. 반환된 성공 지연값이 없으므로 실제 추론 완료시간은 미측정이다. 워밍업 생략/첫실행 초기화 영향은 가설이며, 이를 확정 원인으로 삼거나 timeout을 늘리지 않았다.
- 2번째 raw IMU에는 큰 가속도값도 기록돼 있으므로 수신 사실만으로 수치의 물리적 정상성을 주장하지 않는다. 원본은 보존하고 이번에는 센서 기준 변경·추가분석시험을 하지 않았다.
- 최종 경계 fullbrake31회 API반환 + 생성시fullbrake1회, 실제제어 readback28회 모두 throttle0/brake1. 정상센서코어 호출0/양의throttle0. 이것은 정상 FOLLOW 성공이 아니다.

### 4. 정리·복원·서버 종료의 독립 판정

**프로젝트 소유 4센서 및 충돌센서2개 정리 오류0**, 공식SR 차량112/113도 최종없음. 즉시 SR cleanup readback에서 차량2/센서6 및 Ego is_alive=true가 있어 PENDING_FINAL_READBACK으로 보존했다. 이후 frame118880–118885 최종조회에서 vehicle/walker/sensor는 각각0이다. 명시적으로 소유한8개 Actor는 모두 제거됐다. 추가destroy/tick 또는 중복 정리로 결과를 바꾸지 않았다(기록된 START 단계 중복0).

그러나 초기 ActorID 목록과 최종 전체ID를 비교하면 **새 ID116 하나가 남았다. 전체 신규Actor잔존0은 FAIL**이다. 최종목록에는 type_id가 없어 타입·소유권은 NOT_RECORDED. 공식 `srunner/scenariomanager/scenarioatomics/atomic_behaviors.py:ChangeRoadFriction.update`는 static.trigger.friction을 World.spawn_actor로 직접 생성하며 이 시나리오 환경 초기화에 연결돼 있으나, 이번 ID116과의 직접 대응은 아직 가설이다. raw result의 remaining_actors[]는 세 범주만 확인한 값이며 전체Actor0으로 해석하지 않는다.

인지 워커PID420은 timeout 이후 기존 종료경로로 **forced_kill=true/exit-9/alive=false**. 프로세스가 남지는 않았지만 정상 워커 정리는 FAIL이다. 서버 프로세스의 정상 종료와 구분한다.

**World settings/weather/view readback PASS**: synchronous_mode=false, fixed_delta_seconds=null 등 기존 비교값 일치, weather 일치, spectator 위치오차0m/각도오차0도, 같은World/지도 및 RPC 응답 유지. 서버 종료 전 확인했다. raw `world-restoration.json`은 기존 비교 기준에서 RESTORE_VERIFIED이며 그대로 보존한다. 추가ID116 때문에 전체 환경Actor 상태까지 완전히 복원됐다는 주장은 NOT_VERIFIED로 별도 제한한다.

서버 **exit0**, supervisor exit0, WM_CLOSE 정상 경로, 프로세스·포트0. 이번 서버충돌 관측없음/관련Windows오류 이벤트0/WERdump0. 워커-9를 서버충돌로 해석하지 않는다. 한 번의 정상종료는 재개06/08의 Unreal 근본원인 해결을 입증하지 않는다.

Windows Apply UTC12:03:57.868→12:04:32.024, Restore12:09:20.345→12:10:08.560, 모두0. 독립 readback에서 두규칙의 PersistentStore/ActiveStore 원래 Any/DeferToUser 및 전체필드 일치, 앱별WER키제거 PASS. 새 덤프폴더·쓰기확인 파일 보존. 새설치/전역보안우회/자동재시도0.

### 5. 결과와 다음 하나

전체 **NOT_PASSED**: 센서readiness FAIL, 워커 정상정리FAIL, 전체신규Actor0 FAIL. 초기Town02/동일World/Actor안정화/명시소유차량·센서제거/settings-weather-view복원/서버정상종료/Windows원복은 각각 제한된PASS. 정상FOLLOW NOT_RUN/M4미완료, 재개06/08 NOT_PASSED/Unreal 원인OPEN, 속도제어PAUSED/C1~C3FAIL/C4actual미검증·환경B차단·기존DDSPASS 유지.

다음 하나는 **저장로그를 이용한 첫 실제RGB timeout 및 추가Actor116 생성·정리 소유권의 오프라인 점검**이다. 모델 변경·센서timeout 완화·자동워밍업 추가·서버재시작은 이번에 하지 않는다. 이번 실행예산은 종료됐다.

raw `results/m4/m4sr-20261013-town02-brake-only-12/` 및 -checks/-server. 파생 `results/analysis/2026-10-12-m4-system-integration/resume-12/actual-assessment.json`(원본판정을 덮어쓰지 않음), `actual-source-evidence-hashes.json` 124파일, 종료코드검사·실제invocation·Windows영수증·독립readback·보존대조. V1 519340bytes/SHA256 fc18118726a656bd3100cb5d3694be8b72ca5ba8fceceba1870f64bc0a0fde94, HEAD1a41596742b8e3f911b3768eb3d0894581fc3fce, 기존미커밋·과거V2·actual/덤프 보존. commit/push/Notion0.
'''
for n,s in {'CHATGPT_HANDOFF_V2.md':brief,'STATUS.md':brief,'NEXT_ACTIONS.md':'다음 하나: **첫 실제RGB timeout과 추가Actor116 소유권을 저장근거로 오프라인 점검**. 새서버/정상FOLLOW 재개는 이번범위 밖이며 자동추가실행 없음.\n\n'+brief,'docs/M4_SYSTEM_INTEGRATION_2026-10-12.md':report}.items():
    p=ROOT/n;b=p.read_bytes();assert title.encode() not in b;p.write_bytes((title+'\n\n'+s+'\n---\n\n').encode()+b)
for n,s in {'docs/DEVELOPMENT_LOG.md':brief,'docs/DECISIONS.md':'성공한 관리자 작업은 명시exit0, 실제실패는자식code를보존하고 parent는별도PowerShell의code를수집한다. 실제Apply0/Restore0과Runtime1을구분한다. vehicle/walker/sensor0 및 settings/weather/view일치만으로 전체신규Actor0/전체환경복원을주장하지않는다. 추가ID116과워커timeout을새원본에따라미완료로기록하며 기존raw RESTORE_VERIFIED는조건범위를명시해보존한다.\n'}.items():
    with (ROOT/n).open('ab') as f:f.write(('\n\n'+title+'\n\n'+s).encode())
b=read(OUT/'before.json');changed=[p for p,h in b['files'].items() if (ROOT/p).exists() and sha(ROOT/p)!=h];missing=[p for p in b['files'] if not (ROOT/p).exists()]
allowed={'src/autonomy/adapters/scenario_runtime.py','scripts/invoke_m4_scenario_session.ps1','CHATGPT_HANDOFF_V2.md','STATUS.md','NEXT_ACTIONS.md','docs/M4_SYSTEM_INTEGRATION_2026-10-12.md','docs/DEVELOPMENT_LOG.md','docs/DECISIONS.md'}
unexpected=sorted(set(changed)-allowed);assert not missing and not unexpected
prior=read(OUT.parent/'resume-10/before.json')['raw'];raw_changed=[p for p,h in prior.items() if not (ROOT/p).exists() or sha(ROOT/p)!=h];assert not raw_changed
preserved={str(p.relative_to(OUT/'before-files')):p.read_bytes() in (ROOT/p.relative_to(OUT/'before-files')).read_bytes() for p in (OUT/'before-files').rglob('*.md')};assert all(preserved.values())
sources=read(OUT/'preflight-sources.json');assert all(sha(ROOT/p)==h for p,h in sources.items())
rawhashes=read(OUT/'actual-source-evidence-hashes.json');assert all(sha(ROOT/p)==h for p,h in rawhashes.items())
receipt=read(ROOT/'results/m4/m4sr-20261013-town02-brake-only-12-server/server-started.json')
installed=receipt['Plan']['EngineConfig'];assert sha(Path(installed['Source'])).lower()==installed['SourceSha256'].lower()
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip();assert head==b['head']
v1=ROOT/'CHATGPT_HANDOFF.md';assert sha(v1)=='fc18118726a656bd3100cb5d3694be8b72ca5ba8fceceba1870f64bc0a0fde94'
check={'head':head,'changed':sorted(changed),'missing':missing,'unexpected_changes':unexpected,'prior_raw_compared':len(prior),'prior_raw_changes':raw_changed,'new_actual_hashes_unchanged':len(rawhashes),'past_document_bytes_preserved':preserved,'v1_bytes':v1.stat().st_size,'v1_sha256':sha(v1),'installed_DefaultEngine_ini_unchanged':True,'preflight_sources_unchanged':True,'git_status_after':subprocess.check_output(['git','status','--short'],cwd=ROOT,text=True,encoding='utf8'),'commit_push_notion':'NOT_RUN'}
with (OUT/'preservation-check.json').open('x',encoding='utf8') as f:json.dump(check,f,ensure_ascii=False,indent=2)
print('Results saved; actual evidence and old documents preserved; unexpected change0. Overall NOT_PASSED.')
