# Notion 반영 대기 — 2026-09-17 (일일 페이지 생성됨 / 후속 갱신 차단)

대상 기존 페이지: https://app.notion.com/p/3de5985bbc7d814f91f6cd01483bbbfe
부모: https://www.notion.so/3ce5985bbc7d81969642dac929cfc928

승인 후 할 일: 부모 최신요약을 C5 3/3으로 누적갱신하고 다음작업은checkpoint범위검토로추가하며, 기존 일일페이지의반영상태문구만확정형으로갱신. 과거9/14~9/16기록보존. 새페이지중복생성금지. 현재는Notion쓰기금지요청과충돌한다는자동승인거절때문에보류.

# 2026-09-17 일일 진행상황 — 센서 폐루프 N0·N1 검증과 C5 재감사

## 날짜·cutoff·기록 범위

대상일: 2026-09-17 KST. 읽기 cutoff: **2026-09-17T23:43:16.8480208+09:00**. 실행 ID의 날짜나 수정시각만으로 시험일을 판단하지 않고 started_at/finished_at, 원본 result, 보고서와 Git diff를 함께 확인했다. 이 야간 작업은 읽기와 Markdown/Notion 기록만 수행한다. 새 테스트·WSL 기동·CARLA API/주행/서버조작·기능수정·설치·stage·commit·push는 0회다.

## 오늘의 목표

GNSS+IMU로 구성한 EgoState로 기존 Route/Controller를 실제 폐루프 제어하고, N0 반복·초기 편차 및 N1 서로 다른 seed에서 재현되는지 확인한다. GT는 평가·로그·실패 감독용으로 분리한다. M0/M1의 GT 기반 검증 이력은 그대로 보존한다.

## 실제로 수행한 개발 작업

- M2-B2: 전날 시작된 noise Shadow 작업이 자정을 넘어 완료됐다. N0/N1 holdout과 2D speed 권고, 고정 Entry Gate를 확정했으며 N2 stress 한계는 FAIL로 보존했다.
- M2-C0: 2D 속도 baseline 및 INITIALIZING/READY/INVALID/ABORT 준비를 구현·오프라인 검증했다.
- C1: 최초 실제 센서 제어는 종점까지 갔으나 progress/termination 연결과 evidence 저장에서 FAIL. sensor/GT projection hint 분리·termination/evidence 복구 후 retry01을 실행했고 20샘플=0.95초 문제를 확인했다. 이후 elapsed-time 1초 기준을 연결해 retry02 PASS.
- C2: retry02 포함 N0 정상3회 PASS. C3: 같은 Route에서 spawn만 ±0.5m 이동한 센서 폐루프2/2 PASS.
- C4/C5: 기존 B2 N1 profile을 연결해 seed2042/3042/4042 정상3회가 성립했다. R3 최초 auxiliary audit FAIL을 보존하고 final-drain 집계 의미를 분리한 오프라인 재감사로 C5 3/3 PASS를 확정했다.
- SessionObserver snapshot identifier/frame/시간 관측 보완. identifier를 episode ID로 해석하지 않는다.
- 오늘 Git commit7개가 로컬 history에 존재한다. 이 야간 작업은 새 commit/push하지 않는다.

## 검증된 결과 — A

### 기존 오프라인 테스트 기록

최신 로그는 신규15/15, 관련72/72, Windows357/357(10.446s), WSL Ubuntu22.04.5/Python3.10.12 357/357(47.262s), 모두 PASS/exit0다. 기존 개발 보고서의 268→290→322→326→339→342→357은 서로 다른 코드 시점의 회귀 수다. 야간에 테스트를 재실행하지 않았다.

근거: `results/m2/m2c5-r3-final-capture-reaudit/{new-tests,related-tests,windows-tests,wsl-tests}.log`, `docs/M2_C5_FINAL_CAPTURE_REAUDIT_2026-09-17.md`.

### 실제 CARLA sensor closed-loop

오늘 C1~C5의 실제 주행은 **10회**다. 최초C1 FAIL과 retry01 종합FAIL 2회를 제외하고 정상N0 3회·N0편차2회·N1 3회가 유효 PASS다. preflight BLOCKED와 offline replay/reaudit는 주행 횟수에 넣지 않는다.

모두 CARLA0.9.16/Town02/약90m 거의 직선/목표20km/h/GNSS+IMU/every-frame/sync20Hz/2D/capture=true. 아래 수치는 원본 JSON을 읽어 표시 자리만 반올림했으며 정확한 값은 각 run의 원본에 있다.

|실행 ID|KST 시작|종합 판정|cruise MAE m/s|lateral RMSE m|endpoint m|final speed m/s|PNG|
|---|---|---|---:|---:|---:|---:|---:|
|m2c1-20260917-N0-01|01:20:43|FAIL|원래 평가 사용 불가|projection 오류로 사용 불가|재분석 약0.248093|0|450|
|m2c1-20260917-N0-retry01|10:58:19|FAIL: 사후 검증·0.95초|0.394493|0.001290|0.248093|0|223|
|m2c1-20260917-N0-retry02|12:24:16|PASS / C2 R1|0.394493|0.001289|0.248093|0|223|
|m2c2-20260917-N0-R2|12:35:00|PASS|0.394493|0.001289|0.248093|0|223|
|m2c2-20260917-N0-R3|12:38:22|PASS|0.394493|0.001289|0.248093|0|223|
|m2c3-20260917-N0-offset-plus05|12:57:13|PASS|0.395972|0.130581|0.248108|0|223|
|m2c3-20260917-N0-offset-minus05|12:59:52|PASS|0.396063|0.130570|0.248082|0|223|
|m2c4-20260917-N1-normal-01|13:47:20|PASS / seed2042|0.396179|0.001206|0.249077|0.000027428|227|
|m2c5-20260917-N1-R2|20:01:50|PASS / seed3042|0.403658|0.001084|0.249092|0.000028633|227|
|m2c5-20260917-N1-R3|22:23:31|재감사 후 PASS / seed4042|0.395839|0.001151|0.246056|0|225|

모든10회 원본 run에 collision0, actor cleanup PASS가 기록돼 있다. 최초C1은 run/result·raw·PNG는 남았으나 top-level result가 없어 전체 저장 PASS가 아니다. 나머지9회 top-level result/JSON/로그 존재. cleanup와 settings/weather/spectator 및 독립 복원 PASS는 각 보고서/after.json으로 확인했다. 최초C1의 종합 종료시각은 미확인으로 두며 시작시각만 사용한다.

정상 PASS8회는 Sensor와 독립GT 각각 elapsed≥1초 조건을 충족한다. retry01은 원본 runtime FIRST_RUN_PASS지만 실제 첫·마지막 정지샘플 간0.950000014초이므로 새 기준 PASS로 소급 변경하지 않는다. C3 ±편차는 센서/GT 초기값 약±0.500000113m,1.85000003초에 ±0.25m band 진입,19.5000003초 유지했다. 이는 공식 수업 기준이 아닌 내부 비교 기준이다.

N1 R3:22:23:31.807350~22:25:24.967371 KST. Sensor stop1.0000000149011612s,GT stop1.0500000156462193s,invalid0,GT fallback0,Entry Gate PASS. 위치RMSE0.003018025m,속도추정MAE0.061034057m/s. 전용PID29180은 사후Town02/async/null/rendered/actor0 확인 후22:28:08.609865KST exit0로 의도적으로 정상 종료됐다. 이번 야간에는 현재 process/API를 다시 조회하지 않았다.

### 자정 이후 Shadow 기록 — 폐루프 제어와 별도

- `m2b2-20260916-cal-N2-stationary-01`: ID는9/16이나 실제00:00:14~00:00:20 KST, 정지수집1회 COMPLETED. noise 성능 Gate는 FAIL.
- `m2b2-20260916-cal-N2-shadow-01`:00:00:50~00:01:34, GT제어Shadow1회 COMPLETED, N2 성능Gate FAIL.
- `m2b2-20260917-holdout-N0-plus05-01`:00:04:10~00:04:54, GT제어Shadow1회, 2D Entry PASS.
- `m2b2-20260917-holdout-N1-minus05-01`:00:06:04~00:06:48, GT제어Shadow1회, 2D Entry PASS.
- `m2b2-20260917-holdout-N2-zero-01`:00:08:47~00:09:31, GT제어Shadow1회, N2 Gate FAIL.

위5개는 cleanup/독립restoration true를 원본result에서 확인했다. Shadow COMPLETED를 성능Gate PASS나 sensor-derived 실제제어 PASS로 혼동하지 않는다. 정확한 분포는 `docs/M2_B2_MEASUREMENTS_2026-09-17.md`, 각 `results/m2/<ID>/` 원본에 보존돼 있다.

## 발생한 실패와 원인

|목표·사건|마지막 성공/실패 단계|직접 원인과 확정 수준|후속과 최종 상태|
|---|---|---|---|
|최초C1 종점 종료|실제 종점정지·cleanup 성공, termination→budget→top저장 실패|sensor/GT 평가 projection hint 미유지로 progress약18m 정체 확인. 촬영계속·213,713,842bytes 초과, 사후 interrupt 포착누락|원본472개 보존 후 승인된 recovery·retry. 최초FAIL 유지|
|retry01 엄밀검증|물리주행·결과저장 성공, numeric exact 비교와 stop 의미 실패|약2.8e-16 재계산차이 및20샘플 first-last0.95초 확인|tolerance/elapsed기준 오프라인 보완 뒤 별도retry02 PASS. retry01FAIL 유지|
|C4 보조audit|N1주행 PASS, hash감사 FAIL|변경허용 source/config까지 과거raw 보호목록에 포함한 audit scope 문제 확인|증거보호와개발코드추적 분리 후checkpoint. evidence손상으로 분류하지 않음|
|C5 준비차단|독립상태조회 성공, preflight/recovery BLOCKED|unexpected sync/0.05, in-place복구반환 후 관측불일치. 변경주체 미확정|해당 BLOCKED에서 R2/R3주행0. PID11004 UI hang 뒤 사용자가21:07수동종료. crash/성능FAIL로 단정하지 않음|
|fresh server map|서버시작·조회 성공, Town10HD_Opt라BLOCKED|launcher인수만으로Town02보장안됨 확인|별도승인 기존explicitload로Town02확인 후R2 PASS. R3는새전용세션 사용|
|R3 보조audit|runtime·evidence·cleanup·복원PASS, final byte일치audit FAIL|cycle106,663,293와final107,143,770 차이480,477=종료framePNG1장 확인|원본runtimePASS/auditFAIL 유지. 최종집계분리 후 기존원본 offline re-audit48/48 PASS. 재주행0|

R3 재감사 counter는 원본PNG로 재구성한 값이고 당시live최종counter는 NOT_RECORDED다. PNG/inventory225/225·107,143,770bytes·200MiB이내·stray frame0,보호267개hash불변이 검증됐다. 별도기록 `results/m2/m2c5-r3-final-capture-reaudit/corrected-reaudit.json`에 original runtime/initial audit/corrected re-audit를 분리했다.

## 구현됐으나 실제 통합 미검증 — B

- 새 capture commit 장부와 final_capture_bytes/file_count 최종finalizer는 오프라인357개까지 검증. 이 최신변경상태로 실제CARLA NOT_RUN.
- N0/N1 완료된 actual run을 새finalizer로 실행했다고 소급 주장하지 않는다.
- 센서 이상 발생시 실제 물리ABORT/제동, 실제sensor-loop Ctrl+C, N1 ±편차는 미검증.

## 계획·미확정 — C

- session-state incident root cause unresolved. CARLA 자체버그로 확정하지 않음.
- 다음N1편차/fault/중단시험 승인범위, 최종M2 completion 범위는 후속결정.
- 곡선·RGB/LiDAR 주변인지·신호·앞차·Behavior 연결·ROS2·OpenSCENARIO 미검증. ODD/Takeover/Fallback은 Stretch.
- N0는no-noise통합조건,N1은synthetic profile이며 현실GNSS나compass heading-noise강건성으로 일반화하지 않음. 세독립서버세션이라고 주장하지 않음.

## 오늘 변경한 주요 파일 / 이번 야간 기록의 구분

개발 변경: localization.py의2Dbaseline/C0 readiness, C1 closed-loop 및 entrypoint의projection/elapsed/evidence 복구, profile/seed/offset 연결, SessionObserver snapshot관측, final_capture.py/reaudit_m2_final_capture.py 및 관련tests, C1~C5 보고서와GitHub팀온보딩자료. 어느 시점의 코드가 실제 검증됐는지는 각checkpoint/run hash로 구분한다.

HEAD 이후 최신 미커밋 실행/테스트 후보: `src/autonomy/adapters/m1_session_adapter.py`, `src/autonomy/adapters/m1_adapter.py`, `src/autonomy/final_capture.py`, `scripts/run_m2_closed_loop.py`, `scripts/assess_m2_n1.py`, `scripts/reaudit_m2_final_capture.py`, `tests/test_m1_session.py`, `tests/test_m2_recovery.py`, `tests/test_final_capture.py`.

이번 야간 자동화는 이 일일Markdown과Notion만기록한다. STATUS/NEXT_ACTIONS는 이미 C5 재감사PASS 및 checkpoint범위검토로 최신화돼 있어 중복수정하지 않는다. 원본run/report/PNG/기존코드는수정하지 않는다.

## Git·안전 검사·commit 검토

- 시작 main/HEAD `8fa8e16386cee97e45bb53fe7e31e215806c4328`, 로컬 origin/main도동일. 원격서버는야간에재조회하지않았다.
- 시작 modified11/untracked58/staged0, Git lock·merge/rebase/cherry-pick 흔적0. 이새일일문서가추가되면untracked59가된다.
- 오늘history:00:28 B2 `67cf6a7`→01:11 C0 `c783acb`→12:19 C1 recovery `77c3523`→12:49 C2 `1940813`→13:13 C3 `aeed1e0`→13:24 onboarding `da880c5`→15:03 C4 `8fa8e16`. 원격push는각개발기록근거이며오늘야간새push없음.
- `c9ca5d5`는9/14 과거known-good이며현재HEAD가아니다.
- tracked195개와untracked58개를제한검사:5MiB초과후보0,설치물/가상디스크/venv/비밀키형식파일후보0,고신뢰토큰/개인키패턴검출0. 제한된패턴검사이며모든비밀정보부재를보증하지않는다.
- `.gitignore`는results전체·설치물·venv·.env·키·영상등을제외한다. `*.swap`와프로젝트밖/임의폴더PNG전역패턴은없으므로유입가능성만보고한다. 현재후보해당파일0,ignore수정0.
- **Commit 권장: 선별 범위에 한해 권장.** 테스트/증거근거가충족됐다. 사용자검토뒤 C5관측/final-capture 코드·tests·상태문서·작은결과JSON/manifest만선별한다. 추천메시지 `M2-C5 validate N1 seeds and final capture accounting`.
- 제외:기존9/15일일문서변경·과거진단untracked·환경별서버기록·전체PNG/raw로그·설치물. 최초FAIL/재감사PASS는작은설명자료로함께보존하고대용량원본은로컬유지한다. 자동stage/commit/push하지않음.

## 문서 시점 불일치

PROJECT.md 최상단은 C0 당시 actual closed-loop NOT_RUN 문구이고, STATUS.md와오늘원본은C5 3/3까지진행한상태다. 이는문서시점불일치로기록하며PROJECT의과거문구를임의로덮어쓰지않는다. 기존C1 retry01 raw FIRST_RUN_PASS와종합FAIL, R3초기auditFAIL과correctedPASS도각판정범위/시점차이로명시하고원본유지한다.

## 현재 프로젝트 위치 / 다음 작업 1개

M0/M1보존,센서폐루프N0정상3/3·N0편차2/2·N1서로다른seed3/3PASS. **M2전체완료아님.**

**C5 최종 재감사와3/3결과를검토한뒤 checkpoint에포함할코드·테스트·경량증거범위를결정한다.** 추가주행을제안된다음작업으로자동실행하지않는다.

## 근거 경로

- `docs/M2_B2_ROBUSTNESS_2026-09-17.md`, `docs/M2_B2_MEASUREMENTS_2026-09-17.md`
- `docs/M2_C1_FIRST_RUN_2026-09-17.md`, `docs/M2_C1_RETRY01_2026-09-17.md`, `docs/M2_C1_STOP_DURATION_INTEGRATION_2026-09-17.md`
- `docs/M2_C2_N0_REPEATED_VALIDATION_2026-09-17.md`, `docs/M2_C3_N0_OFFSET_VALIDATION_2026-09-17.md`
- `docs/M2_C4_N1_FIRST_RUN_2026-09-17.md`, `docs/M2_C5_R3_ISOLATED_2026-09-17.md`, `docs/M2_C5_FINAL_CAPTURE_REAUDIT_2026-09-17.md`
- `results/m2/<위실행ID>/result.json`, `run/result.json`, `after.json`; 최초C1은top-levelresult없음.
- `results/m2/m2c5-r3-final-capture-reaudit/` 기존로그·corrected-reaudit·c5-final-summary·final-preservation-git.
- `results/m2/m2c5-20260917-N1-R3-server/server-observation.json` 정상종료기록.

## Notion 반영

현재수강과목프로그래밍프로젝트아래같은날로그를확인한뒤신규일일기록을작성하고부모최신요약만누적갱신한다. 기존9/14~9/16기록은보존한다. 반영후page재조회결과와URL을후속기록한다.


### 2026-09-17T23:50:20.359105+09:00 Notion 반영 후 확인 — 부분 완료 / 승인 대기

새 일일 페이지 생성은 성공했고 fetch로 제목·본문·357/357 및C5기록을확인했다: https://app.notion.com/p/3de5985bbc7d814f91f6cd01483bbbfe

그러나 부모프로젝트최신요약/다음작업/개발로그 삽입과새일일페이지의반영상태문구갱신은자동승인검토에서거절됐다. 이유는최근개발요청의Notion수정금지와야간자동화의Notion기록지시충돌이다. 추가쓰기·우회·삭제는하지않았다. 부모는여전히9/16요약이며9/17상태로갱신성공했다고보고하지않는다. 새일일페이지의반영절문장은계획형태로남아있다. 사용자에게이번야간Notion갱신허용여부를질문했다.

미반영분은 docs/NOTION_DAILY_UPDATE_PENDING_2026-09-17.md 에동일내용으로보존한다. 이미생성된9/17페이지를다음승인후갱신하고중복페이지를만들지않는다. 이자동화의다른허용범위(로컬읽기/Markdown기록)는완료했다.
