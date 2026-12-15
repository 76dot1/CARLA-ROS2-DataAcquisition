import json,hashlib
from pathlib import Path
C=Path(__file__).parent;a=json.loads((C/'assessment.json').read_text());R=C.parent/a['run_id']
r=json.loads((R/'result.json').read_text())
table='\n'.join(f"|{x['frame']}|{x['time']:.9f}|{x['signal_frame']} / {x['signal_age']:.3f}|{x['lead_frame']} / {x['lead_age']:.3f}|{x['lead_exists']}|{x['lead_speed']:.6f}|{x['lead_front']:.6f}|" for x in a['timeline'])
text=f'''# RED + moving lead actual — FAIL / 2026-09-30

Run `{a['run_id']}`. Fresh server/session/runner actual **1회**, 자동 retry0. 시작13:30:30.574 KST, runtime/finalization 종료13:31:20.888, 정상 서버종료13:32:53.740. **Failure layer = CRITICAL_LEAD_OBSERVATION_LOSS**. GREEN 선행 이동 중 fresh sensor-only 선택이 valid absence로 바뀌어 require_observed_lead가 ABORT. RED 기능/제어식/renderer 실패로 확정하지 않는다. **RED 독립제한·moving-lead 동시구간·정상 RED 감속/정지 = NOT_EXERCISED**.

M2 COMPLETE, 앞차 LIMITED FIRST INTEGRATION COMPLETE, 신호단독 LIMITED ACTUAL PASS, 기존 GREEN+정지앞차 보호/재출발 LIMITED ACTUAL PASS 유지. 모든 과거 FAIL 유지. M3 전체완료 아님.

## 실행 전 확인·최소 변경

main/471bf103610304c0f7cc41d445372a1e00e27396 + 로컬 RED 준비본. Windows와 **실제 WSL perception환경 각 고유75/75 PASS**, 두 환경을150개 고유테스트로 합산하지 않는다. 최초 Windows83 집계는 import된 중복집합 포함, 이후 명시적 클래스/ID로75개 실행. 이전 Windows75와 이번75도 새75개라는 뜻이 아니다. 첫 WSL shell quoting 실패는 Python실행 전 오류였으며 actual/테스트 실패가 아니다. 전체suite/새설치/새plant식별 없음.

핵심은 실제 runner startup/normal, 상속 apply_control/변환/writer/failure, GREEN2→RED→16s제동, RED미도착 상태에서도13.25초초과감독, valid absence/stale안전경로. 앞차0.2m/s를 정지로 오인하지 않도록 예정제동 phase 이후에만 최종hold 인정.

Actual 전 evaluator를 고정: **3개 이상 연속sample / ≥0.10s** 동안 strict signalcap<lead/endpoint, 유효fresh 관측, 실제 lead종방향속도>0.05m/s 및 전진변위>0.005m, ego sensor/GT속도와 target의 감소. 이는 단일 잡음표본 배제용 관측근거이지 production성능기준이 아니며 정지hold1초를 감속gate에 적용하지 않는다. 실제결과를 보고 완화하지 않았다. 구간시작/끝frame·시각·각cap 저장구조는 준비됐으나 이번actual 해당구간0.

GREEN2/RED source·consume simulation시각과 lead명령monotonic시각 분리. 실제 MKZ local bbox8corner를 과거성공값과 exact비교하고 초기gap검사 추가; 준비통과. 전체corner road15/lane1/nonjunction 및 margin/제동예산감독 유지. 추가event7장/선택sample10장으로 기존4+13과 **합계bytes동일** 재배정. Event는 trigger와 실제소비image frame을 따로기록하며 다른frame bbox합성 금지.

수정은 RED전용 evaluator/adapter/runner/tests 4개, 기존Controller/Behavior/Localization/estimator/shared운용코드 변경0. Scenario/perceptionroute/기하준비script 해시는 이전manifest와동일. 실행직전 src/scripts/config **138파일SHA256 manifest**, 실행후 차이0. WSLPython3.10.12/CARLA0.9.16/RF-DETR1.10.1/torch2.10.0+cu128, 기존weights d8d6b9ee…7440d, 설치0. Defaultlauncher/spectatorON/no-catch-up/자연주기mutation0/RHI UNVERIFIED RECORD_ONLY 유지.

## 실제 timeline — simulation과 monotonic 분리

- Detector window anchor frame9783, simulation21.605363149s.
- GREEN2 source frame10299/47.405363534s → consume frame10300/47.455363534s.
- Lead FAST 명령: 같은consume frame/time, monotonic112.895555283→112.895640776, 정상반환. 요청1m/s, 실제속도와 구분.
- 마지막완료 frame10419/53.405363623s, ego여전히STARTUP hold.
- **실패 cycle636/frame10420/53.455363624s**: 신호source10419, leadsource10419 둘다53.405363623s, age0.050000001s. 새lead `exists=false,on_route=false,gap=null,relative_speed=null`, stampvalidTrue, coverage_validTrue/invalid_reasonNone.
- GREEN2소비→중단 **6.000000089s**, 다음RED미도달. 12.5–13.25초 시간가정은 이번에 위반되지도 검증되지도 않았다. FAST이후SLOW/STOP명령0. GREEN정지선통과도 아직미도달.
- phase.update에서 require_observed_lead가 예외 발생하여 실패cycle명령시도False; finally ego긴급제동과lead close제동/정리 수행. 마지막636개명령 시도/반환/완료636, **STARTUP636 / NORMAL0**. finally제동을 완료cycle에 합산하지 않는다.

|control frame|sim time|signal source / age(s)|lead source / age(s)|lead exists|lead longitudinal m/s|lead front vs line m|
|---|---:|---|---|---|---:|---:|
{table}
|10420|53.455363624|10419 / 0.050|10419 / 0.050|False|실패cycle 평가 전|실패cycle 평가 전|

직전lead source10417는 gap13.807571m/relative speed0.953502m/s, candidate24/bbox[600.978,387.084,679.390,443.084]. Source10419 detector ready monotonic119.408723599→assembly119.420160559–119.420304812, latency약11.437ms. **freshness 초과가 아니다.** Detector318/318 successful nonempty이지만 차량후보가 있다는 것과 적격lead가선택됐다는것은 다르다. 318개lead관측 중317exists/1absence.

원인확정 한계: 저장lead기록은 최종selection/evidence만보존하고 candidate별support/route탈락diagnostics를 포함하지 않는다. failedframe전체RGB와candidate 원본도 선택저장대상이 아니었다. 따라서 support부족/경로필터/후보bbox변화/가림을 임의확정하지 않는다. 추가추론/replay/수정/실행0. GT로관측을대체하거나absence를실제앞차없음으로해석하지 않았다.

## 실제 수치·범위

- 마지막완료까지lead전진 **{a['lead_displacement_through_last_completed_m']:.6f}m**, 종방향속도0–{a['lead_speed_range_mps'][1]:.6f}m/s. Leadfront는정지선전{abs(a['last_lead_front_m']):.6f}m. 예정0.2m/s구간/16s제동 미실행.
- Ego GT속도0–0, 선여유 **{a['ego_line_margin_range_m'][0]:.6f}m** 일정. 이것은startup정지이며 정상RED정지위치/hold/최종속도로 인정하지 않는다. ABORT제동후최종차속 NOT_RECORDED.
- 최소/마지막완료GTgap **{a['gap_range_m'][0]:.6f}/{a['gap_range_m'][1]:.6f}m**. 전체차체 최소road s {a['min_lead_body_road_s']:.6f}m, 최소횡lane여유{a['min_lead_lane_margin_m']:.6f}m. 마지막완료전geometry위반0.
- 완료cycle 신호age최대{a['signal_age_range_s'][1]:.9f}s, lead최대{a['lead_age_range_s'][1]:.9f}s. criticalabsence1, freshnessINVALID0, collision0, GTdecision0. 일반safe-cycle콜0이나 **finally안전개입있음**을구분한다.
- RGB/Radar callback667/667, detectorprocessed318, failed0/superseded0/skippedbusy0. 실제인지두경로는동작했으나 lead연속유지FAIL.
- 첫raw frame9754/20.155363128s 즉시보존·무결성PASS. `first-image/00009754.bgra`, preview `first-image/first-preview.png`.
- Event FAST trigger/image10300 보존. Detectorstride가해당evenframe을처리하지않아 association-events=[]; 다른frameoverlay를만들지 않았다. 아직발생하지않은crossing/RED/hold/brake/종료successevent를가짜로채우지 않았다. 총원본결과bytes **{a['raw_bytes']:,}** <209,715,200.

## Lifecycle / OS 종료

Collision조회정상0, detector drainPASS(worker_aliveFalse), sensor finalizationPASS, owned actor없음/예상외dynamic actor없음. Settings/weather/spectator복원PASS, 독립post Town02 async/null/rendered actor0. 자연신호 mutation0; 동적색상동일성복원을주장하지 않는다.

전용PID14300, `D:/CARLA/0.9.16/CarlaUE4/Binaries/Win64/CarlaUE4-Win64-Shipping.exe`, createdUTC2026-09-30T04:29:44.6124198Z. 첫종료신원비교는PowerShell JSON날짜자동형변환때문에중단되어메시지0; 원UTC문자열유지로경로/생성시각exact재확인후 WM_CLOSE를해당PID의3개window에한batch전달, 강제종료0. 서버supervisor receipt **exit0**, 현재listener2000–2002없음. OS정리와runtimeFAIL은독립이다.

`detector-shutdown.json`의 inherited `actual_shadow=NOT_RUN`필드는이번actual상태를갱신하지않는scheduler기본metadata다. 원본수정없이 위callback/processed/frames근거로실제실행318건을명시한다.

## 보존과 다음 결정

원본result/statusFAIL및raw불변. 기존성공/실패삭제0, 실제실패후runtime소스수정0. Commit/push/Notion0, staged0. Handoff는로컬만갱신. 테스트·환경·manifest·assessment·종료receipt는 `{C.as_posix()}/`, raw는 `{R.as_posix()}/`.

**다음 행동 하나:** critical lead-loss frame10419의 후보별 탈락근거가 누락된 범위를 확인하고, 진단기록만 최소 보완할지 승인받는다. Support/freshness/route/HSV tuning이나다음actual은자동수행하지 않는다. 이번결과만으로단일순간absence를허용하도록정책을완화하지 않는다.
'''
doc=Path('docs/M3_COMBINED_RED_ACTUAL_2026-09-30.md')
doc.write_text(text,encoding='utf-8')
handoff=Path('CHATGPT_HANDOFF.md')
handoff.write_text(text+'\n\n---\n이하는 과거 관측/준비 기록이며 현재 실행승인이 아니다.\n\n'+handoff.read_text(encoding='utf-8'),encoding='utf-8')
status='''# RED + moving lead actual FAIL 보존 — 2026-09-30

`m3combined-20260930-red-moving-lead-01`, actual1회. GREEN2 후6.000s에 frame10419 fresh lead selection이valid absence, control10420에서require_observed_lead 안전중단. STARTUP636/NORMAL0, RED접근·독립감속·정상정지 NOT_EXERCISED. Freshness/renderer실패아님, 후보탈락세부원인은저장자료부족으로NOT_CONFIRMED. Windows/WSL핵심각고유75PASS. Collision0, cleanup/복원/postactor0/서버exit0/ports0. M2·앞차limited·신호단독·기존GREEN통합PASS유지. Runtime소스재수정/재실행/commit/push없음. [상세](docs/M3_COMBINED_RED_ACTUAL_2026-09-30.md).

---
'''
p=Path('STATUS.md');p.write_text(status+p.read_text(encoding='utf-8'),encoding='utf-8')
p=Path('NEXT_ACTIONS.md');p.write_text('''# 다음 행동 — critical lead-loss 최소 진단 범위 검토

저장된 frame10419의 candidate별 탈락근거가 누락된 범위를 확인하고 **진단기록만 최소 보완할지 승인**한다. 이번RED actual은1회FAIL로종료. Support/경로/freshness튜닝·추가actual 자동진행금지. [상세](docs/M3_COMBINED_RED_ACTUAL_2026-09-30.md).

---
'''+p.read_text(encoding='utf-8'),encoding='utf-8')
for name in ('docs/DECISIONS.md','docs/DEVELOPMENT_LOG.md'):
 p=Path(name)
 with p.open('a',encoding='utf-8') as out:
  out.write('\n\n## 2026-09-30 RED actual 단일 실행 / fresh lead-loss FAIL\n\nWSL/Windows 각고유75 핵심PASS 후 actual1회. Evaluator의3연속/0.10s/lead변위0.005m 및속도0.05m/s/ego sensor+GT와target감소근거를사전고정;0.2요청과종료hold는분리. Event4+sample13을7+10으로재배정,총byte불변. 실제bboxexact/초기gap검사및source/consume/명령시각기록. GREEN2후6.000s,source10419validabsence→control10420ABORT.636STARTUP완료/NORMAL0,RED성과미실행.선택탈락세부원인미확정;실패후runtime코드수정/재시도0.Cleanup/복원/postactor0/exit0/ports0.기존PASS유지.[상세](M3_COMBINED_RED_ACTUAL_2026-09-30.md).\n')
print('report, handoff, status, next-actions and append-only logs updated')
