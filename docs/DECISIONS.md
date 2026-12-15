## 2026-11-03 — R80까지 GitHub 동기화 기준 / M4 전체 INCOMPLETE

현재 구현은 CARLA 센서→ROS2 DDS→원격 ScenarioCoreBridge/Controller→ScenarioRunner 단일 차량명령 적용·다음 frame 확인까지 연결한다. 교차차량·보행자 판단/관측 계약 및 M5 분류·집계 코드도 포함하지만 실제 미검증 기능을 완료로 세지 않는다.

| 기준점 | 실제 검증 결과 | 한계 |
|---|---|---|
| R74 continuation-03 | 센서→DDS→원격 Controller→무가속 apply/readback **3/3 PASS** | 기능진단v2, 정상 FOLLOW 주행과 구분 |
| R75 | 원격 FOLLOW **167/167**, 이동 **6.886383m**, 최고 **8.513208km/h** | Town02 정지선행차 제한 PASS; wall-clock 20Hz 지속주행 입증 아님 |
| R78 | 신규 RISK **3**, 원격 정지 apply/readback **6**, 목표 **2.778→0m/s**, 제한 actual PASS | 정지 표적 진단 |
| R79 | 정지명령 **5**, 교차표적 이동 **0m**, tentative 연결 **0**, 전체 **NOT_PASSED** | 당시 실패와 사후 정수형 수정은 별도 기록 |
| R80 | 신규 RISK **3**, 원격 tentative 연결 **3**, step/consume/apply/readback **각6**, absent/off-route lead에서도 위험정지 | 표적 이동 **0m**이므로 이동 교차차량 actual **NOT_PASSED** |

R80 남은 문제는 SR 이동 Action/표적 제어명령의 실제 실행 근거 부족과 이동 확인 전에 끝날 수 있는 시험 종료경계다. 이동하지 않은 직접 원인은 **UNKNOWN**. 정지표적 연속성·원격 정지를 이동표적 성공으로 확대하지 않는다. M4 전체, 이동 교차차량 양보/재출발, 보행자 actual, 자유공간 안전성, 범용 자율주행, M5 반복평가는 **미완료**다.

이번 작업은 Git 동기화만 수행한다. 기존 main/origin 이력과 미커밋 원문을 보존하며 CARLA·WSL·ROS2·UAC·실제시험·새 추론·R81 구현0회. 소스·테스트·설정·진행 문서를 반영하고 실행 ZIP·raw·승인영수증·대용량 설치물·개인정보/자격증명은 제외한다. 개인 계정 경로가 있는 게시용 파일은 `WINDOWS_USER`/`WSL_USER` 등으로 익명화하며 **로컬 운영 원문은 그대로 유지**한다. 따라서 Git 사본의 개인경로 placeholder는 실행환경 설정값이 아니고, 실제 검증의 소스 판본은 로컬 R80 manifest/snapshot이다. 알고리즘 변경·시험 재실행 없이 개인정보 표기와 문서 끝 공백만 게시용 사본에서 정리했다. 과거 Git 이력은 재작성하지 않는다.

전체 포함/제외 기준·게시 사본 차이·로컬 자료 의존성은 [Git 인계 검토](GIT_HANDOFF_REVIEW.md)를 따른다. 로컬 상세 결과는 `results/analysis/2026-11-03-r80-github-sync/`에 별도 보존한다. 동기화 완료는 최종 원격 HEAD 대조 기록으로 확인하며 이 사전 요약을 push 성공 영수증으로 사용하지 않는다.

아래는 각 작성 시점의 과거 기록이며 소급 수정하지 않는다.

---

## 2026-11-03 — 재개80: 실제 원격 정지 6주기·신규 RISK3/연결3, 표적 이동0m로 전체 NOT_PASSED

**MOVING_CROSSING_LIMITED_ACTUAL_NOT_PASSED / ACTUAL_PARTIAL_NOT_PASSED**. 새 Run `m4sr-live3-0b317a7bb45648abace761132d928625` 단1회. 교차표적 수평 이동 **0m**(필수≥0.1m), 신규 원격 RISK **3개**(115774/115776/115778), 원격에서 이전 센서 원본과 재검증한 tentative 표면 연결 **3개**, Controller.step/consume/동일 정지 proposal CARLA apply/다음frame readback **각6회**, 정상 ACK **18회**. 최초 기능 실패는 최종 이동량 평가이며 runtime 예외는 없었다. 정지표적 범위의 센서 연속성·원격 정지는 실측했지만 **실제 움직이는 표적의 위험/연속성 검증은 미완료**다. 모든 정리·원복 PASS. GT는 독립 배치·안전·이동평가 전용이고 원격 판단/표면 연결에 주입하지 않았다.

실제 요청115773~115778, 확인115774~115779. base2.777777778m/s→RISK 제약 target0, 원격 throttle0/brake1/steer0와 실제 적용/readback 동일. 마지막115778은 실제 LeadSelection exists=false/on_route=false인데도 v3 `VALID_CONFLICT_STOP`에서 crossing RISK를 검증하여 원격 정지 완료: R79의 FOLLOW 선행차 전제 결합 해소를 실제 확인했다. v1/v2 선행차 전제는 유지. 준비캐시115772는 별도 seed이고 신규3개로 세지 않으며 캐시115774/115776 재사용도 신규로 세지 않았다. 연결은 객체ID·이동·이탈증명이 아닌 보수적 센서 표면 대응이며 거리0.273163/0.215123/0.289563m, 기존0.75m 문턱 유지. 정지표적임에도 연결 가능하므로 연결수로 표적 이동을 주장하지 않는다.

이동해제는 frame115772에서 정수1과 공식 `ParameterRef` 숫자 비교 true를 기록했다. 이것은 **현지 비교 probe**이며 실제 SR `CheckParameter` 노드/SpeedAction/target controller 실행을 증명하지 않는다. 관측 GT9표본115771~115780의 x/y는 동일, 최대3D속도0.003038m/s는 수직안착이다. 센서 종료조건 RISK3·연결2가 충족되어 이동해제 후0.35simulation초에 `CONFLICT_STOP_COMPLETE`, 최종GT0.4초에 종료했다. 현재 종료조건에 표적이동 필수조건이 없는 사실은 CONFIRMED; 관측창이 짧아 출발 전 종료됐는지, SR Action/controller 전달이 미진입했는지는 **UNKNOWN**. 실제 target command/gear 및 tree상태가 저장되지 않아 추측 수정하지 않았다. 공식 SR/원본XOSC 수정·actual재시도0.

정상 BEGIN→END ACK 평균84.470375ms/최대89.993369ms, .2초 위반0·CYCLE_DEADLINE0. 요청생성→consume최대37.313867ms, publish→reply최대16.355178ms, core계산최대14.544593ms. 요청간격 평균282.831226/최대354.619797ms, 5간격 중.2초초과3은 별도 기록: wall-clock20Hz PASS가 아니다. 정상 종료제동 API·SR tick·readback37.042140ms. fault Abort actual은 NOT_RUN(정상 종료제동과 구분). 최종 양의 throttle0·충돌0. 표적 종방향제어·Ego FOLLOW주행·회피주행·보행자actual·CLEAR/자동재출발은 이번 검증 범위 밖이다.

WSL/서버/SR/peer/core/인지worker/Apply/Restore 각1, 자동재시도0. runtime/core/인지worker/서버/holder/Apply/Restore **exit0**, Context/IO 정리PASS·강제종료0. Town02 World5013176480648288955 동일, map load/reload0, settings/weather/view 복원PASS, 신규Actor0·기존111개 보존. Windows 두 규칙 Persistent/Active Store4/4·WER 초기부재 복원PASS. holder직후Running→독립목록조회Stopped, 관련프로세스·2000~2002연결0. 준비 중 enum/null 포트 관측이 불완전했지만 기존 제한 안에서 RPC 준비를 통과해 실제 시나리오 진입. 별도 사용자 준비 질문0, 실제 OS UAC 승인 수행. 종료 후 첫 제한환경 WSL목록조회 access-denied는 보존하고 읽기전용 권한 조회 exit0으로 확인했으며 신규기동 없음.

최소 변경 운영7파일: scenario_continuity.py의 구역내 유일한 측정표면군집(≥3점)·선택점 provenance·v3 stop-only 검증, ros2_contract.py의 v3 nullable/absent/off-route 보존, m3_follow.py/ScenarioCoreBridge의 route base→위험제약→Controller.step1, ScenarioSession/ScenarioActuation의 stop-only readiness 및 응답검증, scenario_runtime.py의 정수해제 readback. 기존 Controller/인지모델/PI·기한·phase·공식SR·원본XOSC 유지. 오프라인Python 고유18 PASS(24실행, 중복6, 최초fixture오류4/후속fixture오류2 보존), R75저장첫6·R78전체6 명령/target/직렬화/direct상태동일, R79저장4신규표면 링크0→3 및 실패frame113829 정지연결. 저장재생의113829 Ego는 이전Ego에 시계정합을 맞춘 대역이며 과거실측으로 표현하지 않음. 실제 추가추론은 이번 승인된worker만, 저장재추론0.

실행소스295·테스트17·helper6 스냅샷/해시, actual원본436파일 보존. 실행 중 및 종료 후 운영소스 변경0(READY전·정리후 검증; 순간변경 탐지 보장 아님). V1·과거V2본문·R75/R78성공·R76/R77/R79실패·기존미커밋/HEAD 보존. Git commit/push·Notion·설치0. **M4 INCOMPLETE**.

다음 작업 하나: SR의 교차표적 SpeedAction→target controller 실제명령·이동 연결을 확인하고, 이동조건 충족 전 정지센서 기준만으로 시험이 끝나는 경계를 보완한다. Ego 제어입력에 GT를 넣지 않고 독립 시험완료/평가 조건으로만 구분해야 한다. 추가 actual은 새 승인 필요. 근거 `results/analysis/2026-10-12-m4-system-integration/resume-80/`의 FINAL_ASSESSMENT.json, FIRST_ERROR.json, actual-feature-provenance.json, analysis-01/cycle-timing.json, preservation.json, package/INTEGRITY.json.

---

## 2026-11-02 — 재개79: 실제 단일시험 NOT_PASSED, 정지명령 5주기·표적 이동 0m

**MOVING_CROSSING_LIMITED_ACTUAL_NOT_PASSED / ACTUAL_FAILED**. 새 Run `m4sr-live3-2d90fa5cc7434a65a74010e9ff8a3ef5`. 실제 센서→DDS→원격 Controller.step→consume→동일 정지 proposal CARLA apply/readback **각5회**(입력113824~113828, 확인113825~113829), 정상 완료 ACK15. 제6주기 PARK/BEGIN ACK2 이후 codec에서 차단되어 총 ACK17이며, 제6요청 publish/step/consume/apply는 없다. 최종 양의 throttle0. 원격 base2.777777778→target0, throttle0/brake1 유지.

독립 GT의 교차표적 수평 이동량 **0m**. 작은 3D 속도최대0.003038m/s는 수직 안착이며 교차이동이 아니다. 따라서 **A 이동표적RISK 실패 / B 신규측정 연속성0연결 실패 / C 정지표적 위험→원격정지 5주기 PARTIAL / D CLEAR·자동재출발 NOT_RUN / E 보행자actual NOT_RUN**. 원본 신규 RISK 측정113823/113825/113827/113829 중113823은 준비캐시,113829는 DDS 전 차단; 원격에서 신규로 소비된 것은113825/113827 **2개**다. R78 저장자료 오프라인 2연결을 이번 actual로 세지 않았다.

확인된 결함 세 가지: ① 새 이동해제값 문자열 `'1'`이 공식 SR `CheckParameter`의 숫자 비교를 통과하지 않아 실제 표적이 출발하지 않음. **actual 종료 후에만** `scenario_runtime.py`의 해당 값 한 줄을 정수 `1`로 수정, 공식 클래스 실제 AST 본문으로 수정전 RUNNING/수정후 SUCCESS 확인2 PASS. 재실행0. ② bbox에 연결된 전체 Radar 표면 평균이 배경 반사점 영향으로0.964/1.154/2.041m 변동하여0.75m 연속성 문턱을 초과. 점은 객체중심·실제 이동으로 해석하지 않았고 문턱완화 없음. ③ frame113829는 crossing RISK가 있지만 기존 LeadSelection route rejection 후 `_scenario_selection`의 `scenario request requires a valid on-route sensed lead`에서 안전중단. 이 FOLLOW 선행차 전제와 교차위험 정지전용 입력의 결합은 아직 수정하지 않음.

정상 BEGIN→END ACK 최대87.778192ms/평균80.078957ms, .2초 위반0·CYCLE_DEADLINE0. 원격계산최대13.421580ms, 요청생성→consume최대36.600397ms, publish→reply최대16.344733ms. 요청간격은 평균263.245499/최대353.539608ms(4간격중.2초초과2)로 별도 기록; wall-clock20Hz PASS 아님. Abort 제동 API·SR 소유 tick·다음frame readback **8.536784ms**. 초기ActorPreparation·실제GNSS/IMU/RGB/Radar 준비PASS, 최초RGB1.428943s.

WSL/서버/SR/peer/core/인지worker/Apply/Restore 각1회, 재시도0. **runtime/SR exit1은 실패 그대로**, core/인지worker/서버/holder/Apply/Restore exit0, Context/IO·소유프로세스 정리PASS, 강제종료0. Town02 World5587789022267152253 유지·map load/reload0·settings/weather/view 복원PASS, 신규Actor0/기존111개 보존. Windows Persistent/Active Store4/4·WER 초기상태 복원PASS. holder직후Running→독립조회Stopped; 관련프로세스·포트0. 안전 종료·원복 성공을 기능성공으로 세지 않는다.

구현: opt-in `moving_crossing_stop_v1`/`autonomy.scenario.crossing.v3`, 측정frame/time·범주·bbox·표면점의 tentative 연속성 근거와 원격 독립 확인, SR 소유 이동Action/독립 기하·안전평가 연결. 확정객체ID·GT 제어입력·CLEAR·출발허가 생성 없음. 기존v1/v2·R75 FOLLOW·R78 producer·Controller·.2초/.05초 계약 유지. 집중Python 고유19 PASS(20실행, 최초fixture오류1 및 재검사1 원본보존), PS진입3 PASS, R78 저장3프레임/5요청 원본command·target/v2wire 동일 및 direct Controller상태 동일. 공식XSD·설치지도 기하검사PASS. 사후 숫자형 수정2검사는 별도이며 actual 검증이 아니다.

실행당시295운영소스·16테스트·helper6는 `pre-execution-snapshot-final/`, `pre-execution-helpers-final/`에 보존; READY전/정리후/사후수정직전 해시동일. 현재운영소스는 사후한줄수정으로 실제판본과 다르며 `post-actual-repair/` 및 `source-manifest-after.json`으로 구분. 순간 파일변경 검출을 보장한다는 뜻은 아님. R75/R78 성공·R76/R77 실패·V1·이전문서본문·미커밋 보존, 승인소진. Git commit/push·Notion·설치0. **M4 INCOMPLETE**.

다음 작업: 교차위험 정지전용 v3 입력에서 FOLLOW 선행차 전제와 분리할 최소 경계 및 배경반사점에 흔들리지 않는 센서 표면 연결을 저장원본으로 보완한다. 사후 이동신호 수정의 actual 효과는 미검증이며 다음 actual은 새 승인 필요. 이번 시도는 종료, 사용자 필수 원복작업 없음. 근거: `results/analysis/2026-10-12-m4-system-integration/resume-79/`의 FINAL_ASSESSMENT.json, FIRST_ERROR.json, actual-feature-provenance.json, analysis-01/cycle-timing.json, preservation.json, package/INTEGRITY.json.

---

## 2026-11-02 — 재개78: 중복 bbox 위험 근거 보완 및 실제 원격 정지 PASS

**CONFLICT_REMOTE_STOP_LIMITED_ACTUAL_PASS**. 새 Run `m4sr-live3-78e4a307865b44cfbc5818e6fb0583bb`. 실제 신규 RISK3프레임(118411/118413/118415), UNKNOWN0, 요청·Controller.step·consume·CARLA apply/readback **각6회**, ACK18, 양의 최종 throttle0. 최초 캐시118409와 stride 재사용3요청은 새 측정3개에 포함하지 않았다. 기존 정지표적의 차량범주 표면 점105개(38/28/39)가 FEATURE_LEVEL_MULTI_BBOX 출처로 고정 구역 안에 확인됐다. 전체 raw index/label/confidence·대표 선택·RGB해시→v2 packet reason→원격 CONFLICT_RISK_STOP 연결 PASS. base2.777777778m/s→target0 및 원격 정지proposal(throttle0/brake1) 그대로6회 적용·다음frame 확인; SR 강제덮어쓰기 없음.

BEGIN→END ACK 최대86.649280ms/평균85.431262ms, .2초 위반0·CYCLE_DEADLINE0. 원격 계산최대14.418609ms, 요청생성→consume최대38.516883ms. 요청간격은 별도 평균293.513260/최대370.685829ms(5간격중.2초초과3)로 wall-clock20Hz PASS가 아니다. 정상terminal 제동38.004469ms 확인; fault Abort는 이번 actual NOT_EXERCISED(.2초 계약 유지).

운영변경은 `conflict_observations.py`의 `_measure/collect` 한 파일: 모든 매칭이 같은 crossing/person 범주일 때 최고confidence→최소rawindex 대표에 점1회 기록. 혼합범주·미지원라벨은 계속제외, 검증객체ID/footprint/Cartesian속도/자유공간을 생성하지 않는다. v2코덱·Controller·R75 FOLLOW·Launcher/WSL/UAC·안전기한 불변. 고유Python16+PS진입3 PASS. 첫 검사수집오류3(경로·메서드명)와 사후 정상종료시각집계오류는 원본 보존/해당 도구만 수정. R77 저장자료 실제producer 재생10신규RISK/360점·codec/core19회(step1), 모델추론0; 과거R77 actual FAIL을 대체하지 않음.

WSL/서버/SR/peer/core/인지worker/Apply/Restore 각1회·재시도0. runtime/core/worker/서버/holder/UAC exit0, Context/IO 정상. Town02 World17561654677967149408 유지·map load/reload0·settings/weather/view 복원PASS, 신규Actor0/기존111개 보존. Windows Store4/4·WER 초기부재 복원PASS; holder직후Running→독립조회Stopped, 관련프로세스/포트0. 운영292소스·테스트15·helper6 실행전후동일. 승인소진, Git/Notion/설치0.

R75 성공·R76/R77 실패/V1·과거문서본문 보존. 이번은 정지표적의 표면RISK→원격정지 기능 검증이다. 실제 이동교차차량 양보·보행자 횡단·제동거리·tracking/CLEAR/자동재출발 NOT_RUN/미완성, **M4 INCOMPLETE**. 다음 단일기능은 기존 정지제약을 유지한 교차차량/보행자 실제관측 연속성·이탈근거 producer 연결이며 실제 실행은 별도승인. 현재 사용자 필수 복구작업 없음.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-78/` FINAL_ASSESSMENT.json, actual-feature-provenance.json, analysis-01/cycle-timing.json, FIRST_ERROR.json, preservation.json. 통합ZIP과 CRC/멤버SHA256 검증은 package/INTEGRITY.json 참조.

---

## 2026-11-02 — 재개77: 정지표적 위험→원격정지 ACTUAL_FAILED

Run `m4sr-live3-2a35ad833bd14f33a572e0c957cc4379`. R76 운영소스292개·테스트14·helper6 유지, 재구현/과거61검사·R75재주행0. 명시적 사용자 승인으로 공식 단일흐름만 수행했고 준비/실행 중 병행분석Python0. 실제 계수: {"new_risk_count": 0, "actual_cycles": 20, "controller_step": 20, "consume": 20, "normal_apply": 20, "normal_readback": 20, "phase_ack": 60, "positive_final_throttle": 0}.

실제 .2초 주기최대104.462972ms/위반0, UNKNOWN 이유로 양의base2.777777778→0 제약20회. RISK0의 원인은 중복 bbox의 모호성 제외로 구역내 지지점이 없었기 때문(CONFIRMED); 정책변경 없이20요청 상한에서 Abort제동37.563748ms 확인. 정상RISK완료는 FAIL. 첫 파생분석의 Abort시작키 오류와 지지점전체0 과도한 assertion은 원본 보존 후 analysis-02에서 수정, 운영변경/actual재시도 없음. 자세한 최초오류는 ROOT_CAUSE/FIRST_ERROR 참조. 다음은 저장근거로 중복 가설과 실제객체 중첩을 구분하는 producer 연결의 최소 보완이다.

Windows=RESTORED_READBACK_PASS, Apply/Restore exit=0/0, 서버exit=0, holderexit=0, 최종WSL=Stopped. 실제 World/Actor/제동·시간 판단과 최초오류는 아래 R77 FINAL_ASSESSMENT·원본 참조. 실행하지 못한 단계는 NOT_RUN이며 프로세스 종료를 World복원으로 간주하지 않는다. 실제재시도0, 소스동결 전후동일, Git/Notion/설치0.

R75 실제FOLLOW 성공·R76 실패 원본 유지. 이번 범위는 기존 정지표적의 센서표면 RISK→원격 정지에 한정한다. 실제 교차차량/보행자 이동회피·CLEAR/이탈·자동재출발 NOT_RUN, M4 INCOMPLETE. 근거: `results/analysis/2026-10-12-m4-system-integration/resume-77/` FINAL_ASSESSMENT.json·cycle-timing.json·preservation.json 및 package/CARLA_M4_R77_CONFLICT_REMOTE_STOP_EVIDENCE.zip.

---

## 2026-11-02 — R76 위험 관측의 원격 정지 제약 구현

`CONFLICT_REMOTE_OFFLINE_READY_ACTUAL_PREFLIGHT_BLOCKED`. v2 위험 packet→기존 base target 정지제약→단일 Controller→동일 proposal 적용을 좁은 정지진단 profile로 연결했다. 고유61 오프라인 PASS, R75 저장167개 기능OFF 동일. 실제는 서버준비 UNEXPECTED_RELATED_PROCESS로 RPC/SR/DDS 이전 차단, 새기능 step/consume/apply/readback0. 준비 중 병행한 분석Python의 간섭 LIKELY; 포트 관측불완전 원인 UNKNOWN. 서버exit0·Windows원복/holder/후속Stopped 확인, World RPC복원 NOT_VERIFIED. 재시도0.

R75 remote FOLLOW ACTUAL_PASS 유지, M4 INCOMPLETE; 일반 actual_ready=false와 CLEAR/재출발 차단 유지. 다음은 새승인 하 같은 RISK→원격정지 단일진단. 분석준비를 먼저 마치고 서버준비 중 별도WindowsPython을 실행하지 않는다. 상세·원본·실행소스·통합ZIP: `results/analysis/2026-10-12-m4-system-integration/resume-76/`. Git/Notion/설치0.

---

## 2026-11-02 — 재개75: 실제 원격 Controller 정지선행차 FOLLOW PASS

**REMOTE_FOLLOW_LIMITED_ACTUAL_PASS**. Run `m4sr-live3-5e473b51dedf4c3d8830c7b4f473a6d5`. 새 명시 scope에서 센서→DDS→원격 ScenarioCoreBridge/Controller→consume→CARLA 정상 명령→다음frame readback **각167회**, ACK501, 양의 throttle167회. CRUISE39/FOLLOW128 모두 포함, local fallback0. 입력117520~117686, readback117521~117687.

전진6.886383m, 주행GT최고8.513208km/h(센서8.483643), 최소/최종gap3.109620m, 충돌0. 정상 센서·GT≤.2m/s hold1.000000015초 후 terminal fullbrake 확인37.187578ms/GT .001216717m/s. 정상 감속은 throttle감소(정상brake0)였으며 8.35초에 정상종료; 18초만료/Abort actual은 NOT_EXERCISED.

새 remote profile 정상CYCLE.2초 실제167/167 준수, 최대70.288349ms·CYCLE_DEADLINE0. 요청생성→consume최대17.759526ms. 요청발행 간격은 평균214.273230/최대324.996356ms로 별도이며 wall-clock20Hz PASS가 아니다. simulation dt.05 유지. R67 READY전/정리후 해시검증 PASS. 센서callback각171/저장RGB169, 기존 유효 전방관측 재사용 유지.

RPC0.9.16/Town02/World3040864637875519956 A~E동일·load/reload0·ClearNoon·settings/weather/view복원 PASS. 신규Actor0/기존111개 보존. runtime/core/worker/서버/holder exit0·강제종료0·Context/IO PASS. Apply1/Restore1 exit0·독립Store4/4·WER부재 PASS, 최종UbuntuStopped·프로세스/포트0.

운영10파일 최소수정, 집중고유16PASS; Controller/PI/센서/모델/direct/R74 brake-only/공식SR/원본XOSC 보존. 실행290소스·4테스트·6helper 동결. 최초 도구검토 거부 후 새 직접승인으로 실제1회만 실행; 승인소진·재시도0. 분석01 중복메타행 assertion과 분석02수정은 사후 파생작업이며 실제재실행 아님. 과거실패/V1/V2/R74원본 보존.

**M4 INCOMPLETE**. 한 정지선행차 조건의 원격 FOLLOW 성공을 M3/전체안전·20/35km/h 완료로 확대하지 않는다. 다음 단일기능은 기존 M3 교차차량·보행자 관측을 원격 코어 계약에 연결(근거없는CLEAR 차단), actual 별도승인. Git/Notion/설치0.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-75/` README.md, assessment.json, cycle-timing.json, preservation.json, 통합 package/CARLA_M4_R75_REMOTE_FOLLOW_EVIDENCE.zip 및 INTEGRITY.json.

---

## 2026-11-02 — 재개74 continuation-03: Windows 복구 및 실제 CARLA–ROS2 무가속3/3 PASS

**LIVE3_FUNCTIONAL_V2_3_OF_3_PASS**. Run `m4sr-live3-4ed30fa37b8645f4a4ffda05ecc0c9a7`. R73 복구 전 새 조회 미복구 확인 후 신규 복구 UAC1회(PID15036 exit0), 독립 Store4/4·WER 부재 PASS. 이어 미사용 R74 단일시험을 공식 경로로 수행했다. 실제 센서→DDS→원격 Controller.step→consume→CARLA full-brake apply→다음 frame readback 각3, phase ACK9. 양의 최종 throttle0. 입력114260~114262→readback114261~114263.

BEGIN→END ACK 65.968554/64.686513/57.987422ms, 요청생성→consume 약13.05~13.28ms. CYCLE_DEADLINE 재발0. 실행 프로필은 functional_v2(10초); strict.2초는 측정상3/3 충족일 뿐 별도 strict 실행 PASS가 아니다. Abort NOT_EXERCISED; 정상terminal 제동35.909986ms 별도 확인. 기존 유효 전방 관측 재사용(age.05/0/.05초)을 유지했으며 새 RGB 추론3회로 표현하지 않는다.

RPC0.9.16/Town02, World8593303002402161950 A~E 동일·load/reload0·ClearNoon·settings/weather/view 복원 PASS, 신규Actor0. runtime/core/인지worker/서버/holder exit0·Context/IO PASS·강제종료0·관련프로세스/포트0. 시험 Apply/Restore 각1회 exit0·독립원복4/4 PASS. Ubuntu 최초Stopped→holder직후Running→후속독립Stopped. 기존290 운영소스/3테스트·6helper 동결 확인, 새 운영수정·재검사0.

관찰 NOT_CONFIRMED/명시적 면제 유지. 과거 실패·PARTIAL 원본/V1/V2/미커밋 보존. R74 실제예산 소진·재시도0, 원격 가속/FOLLOW 이번NOT_RUN, M4 INCOMPLETE. 다음은 별도 지시·승인 하 원격 출력의 제한된 FOLLOW 연결/시험. 사용자 수동복구 불필요.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-74/continuation-03/`의 README.md, assessment.json, cycle-timing.json, preservation.json. 통합ZIP은 같은 경로 package/CARLA_M4_R74_RECOVERY_AND_LIVE3_CONTINUATION03.zip, 최종크기/해시/CRC/누락은 package/INTEGRITY.json. 추가 실제 실행 없음.

---

## 2026-11-02 17:48 KST — 재개74 continuation-02: 현재 Windows 미복구 확인

**PARTIAL_WINDOWS_RESTORE_PENDING; 실제 정상0/3, step/consume/apply/readback/ACK 각0.**
17:48:23 KST 새 읽기 전용 조회(exit0)에서 R73 정확한 두 방화벽 규칙의 Persistent/ActiveStore 초기값 일치0/4, 앱 WER 잔존을 확인했다. 과거 조회/영수증 부재를 현재 증거로 대체하지 않았다. 자동 UAC/Restore·새 WSL/CARLA/SR/DDS/추론0. 기존 R74 단일시험 예산 미사용, 실제 Run/영수증 미발급.

운영 소스290개·최종 테스트3개 해시 동일; continuation-01 국소4+연결2+관찰면제2 결과 재사용, 재검사/운영 수정0. 기능진단v2/strict.2초 NOT_RUN·Abort NOT_EXERCISED, M4 INCOMPLETE. 사용자 대화형 관리자 PowerShell의 기존 백업 원복 명령을 안내했다. 현재 복구가 확인되기 전 실행 금지. 기존 V1/V2 본문·R73 실패·이전 ZIP 보존.

근거/복구 명령/새 PARTIAL ZIP: `results/analysis/2026-10-12-m4-system-integration/resume-74/continuation-02/`의 README.md, windows-readback-current.json, RECOVERY_ACTION.md, package/INTEGRITY.json. 이전 결과를 덮어쓰지 않고 누적했다.

---

## 2026-11-02 — 재개74 이어가기: 문맥 결함 수정·연결 리허설 통과 / Windows 원복 대기

**PARTIAL_WINDOWS_RESTORE_PENDING, 실제 정상0/3·Controller.step/consume/apply/readback/ACK0.** 현재 운영소스는 R73 종료후 manifest290개와 동일하다. 테스트 Render-OfflineText의 전체명령 치환 시 원본 PSScriptRoot/PSCommandPath 누락을 최소수정했고 PowerShell7.6.5 국소4+저장R71/R73 연결2+관찰미확인 면제 연결2=이번8사례 PASS. 실제 helper/session writer·consumer·RPC→창→SR argv→Python 준비검사를 연결했고 외부 OS·native 동작은 대역이다. native Linux/ROS/CARLA 및 기능진단10초·strict.2초·Abort 실측은 NOT_RUN/NOT_EXERCISED. 전체회귀·새설계0.

17:20:14 KST 독립 조회에서 재개73 정확한 TCP/UDP 두 규칙(Persistent/Active)과 앱WER 원복 미완료. 사용자가 기존 관리자 PowerShell 명령을 실행해야 하며 readback 결과는 prepare-attempt-01/restored-readback.json이다. 코드기준/백업을 대조한 명령은 채팅에 안내했고 자동UAC0. 원복 전 WSL/Apply/CARLA/DDS 금지. 재개74 조건부 실제1회 예산은 미사용이며 새 actual Run/사용영수증0; 과거 소진 승인은 재사용하지 않는다.

추가지시에 따라 이미 승인된 범위의 관찰 준비 재질문을 하지 않고 기존 명시적 면제 경로를 사용하며 observation_ready=false/NOT_CONFIRMED를 유지한다. 정식 OS/도구 권한·제동·소유권·원복 조건은 유지한다. 각 시도 후 원본/실행판본/해시/누락을 포함한 진단ZIP을 제공하고 원복 대기는 PARTIAL로 표시한다. 이 규칙을 AGENTS.md에 반영했다.

기존 R74 rehearsal01~06 오류/중간PASS, R73 실패·V1·과거본문·미커밋 보존. 원래06 빈Path 직접인과는 full stack 부재로 LIKELY, 정적누락/현지동일식 재현은 CONFIRMED. 원복 후 기존 승인 범위의 실제폴더 고정·v2 단일시험으로 이어간다. 새 M3/M5·설치·Git/Notion0, M4 INCOMPLETE.

근거: results/analysis/2026-10-12-m4-system-integration/resume-74/continuation-01/README.md, assessment.json, context-01/, rehearsal-07/, rehearsal-08-waiver/, implementation.diff, windows-readback-before.json. 로컬 PARTIAL ZIP: 같은 폴더 package/CARLA_M4_R74_PARTIAL_CONTINUATION01.zip (최종 해시는 외부 INTEGRITY.json). 기존 ZIP을 덮어쓰지 않는다.

---

## 2026-11-02 — 재개73 종료: 실제0/3·RPC World ID 전달 수정 / Windows 원복 미완료

**LIVE3_PREFLIGHT_BLOCKED, 정상0/3·원격 Controller.step/consume/apply/readback/ACK0. 기능진단10초·strict.2초 NOT_RUN, CYCLE_DEADLINE/R67효과 NOT_VERIFIED. M4 INCOMPLETE.** 새 직접승인 Run `m4sr-live3-459060134e8440b1b9df1ec3a20f19f8`에서 공식 알림 writer→동일consumer의 WSL전/UAC직전검사 PASS, WSL1·UAC Apply1(exit0)·CARLA1 실행. 실제 읽기전용RPC는0.9.16/Town02/World17857865849068118606,0.044266911초·변이호출0으로 성공했지만 PowerShell `[long]` 전용검사가 BigInteger를 거부하여 `RPC_RESPONSE_BINDING_INVALID`, SR진입전 차단. DDS/인지/센서/차량명령0. 새 actual 성공으로 확대하지 않는다.

**우선조치: Windows 설정 원복 필요.** 최초 Restore와 별도 직접승인 추가Restore가 각1회 OS취소반환, 관리자자식PID/exitcode 없음. 창 표시/사용자조작 UNKNOWN. 15:22:08 KST 독립조회에서 Persistent/ActiveStore의 CARLA TCP/UDP 두 규칙 제한과 앱별WER Type1/Count2 잔존. 추가자동요청0. 정확한 대화형 관리자 PowerShell 원복명령은 `results/analysis/2026-10-12-m4-system-integration/resume-73/WINDOWS_RESTORE_REQUIRED.md`. 기존 before.json을 사용하며 복구·독립readback 전 새 실제시험 금지. 실패 원본/영수증을 성공으로 덮어쓰지 않는다.

서버/감독기 exit0·강제종료0, import2/readonlyRPCchild/holder exit0, holder STOP LF. 초기Ubuntu Stopped→종료직후Running→독립Stopped, 소유PID/관련프로세스/포트0. Actor생성0, World/settings/weather/view/Actor복원과 실제제동은 NOT_RUN. 전체 preparation exit1과 자원반납을 구분.

이번 구현은 알림9필드·Run/승인/source/helperSHA·UTF8·UTC문자형을 공식 writer/consumer에서 검증하고, 종료후 `m4_rpc_preparation.ps1:Test-M4RpcWorldId/Invoke-M4RpcPreparation` 및 `m3_pi_window.ps1:Assert-M4WindowRpcEvidence`에 정확한 uint64 정수 검증을 공통 연결했다. 숫자값을 double/string으로 변환하지 않고 null/bool/소수/음수/범위초과를 차단. Run/PID/지도/버전/시간/포트 보호·원격코어·시간정책·direct/FOLLOW는 유지. 실제 동결290소스/6helper 불변 확인후 종료후 수정2파일 분리; 수정 actual 재실행0.

최종 고유65 PASS(실행91/중복26/최초UTC검사FAIL1 보존), 종료후 영향검사49 PASS. 저장 실제 큰ID로 수정전거부→수정후RPC/창/JSON정밀도 보존을 확인했다. 대역 PASS는 actual아님. 과거R71 raw332/R72 raw51 hash불변, V1/이전본문/미커밋 보존. 신규M3/M5개발·전체회귀·Git/Notion/설치0. R19실패/R28directFOLLOW PASS/R56C7 PASS 유지.

다음 단일 개발목표는 **Windows 복구 확인 후 새승인으로 수정된 전달 경계를 통과한 실제 센서→원격Controller3주기**. 이미 완료한 수정/전체회귀를 반복할 필요 없음. 근거 `resume-73/FINAL_RESULT.md`, assessment.json, cycle-timing.json, test-summary.json, ROOT_CAUSE.md, final-independent-readback.json, execution-frozen-source-verification.json, source-manifest-final.json(실행본), source-manifest-post-execution.json(종료후), preservation-final.json.

---

## 2026-11-02 — 재개72: 실제0/3·UAC 알림 형식 차단 / v2 오프라인·M3 연속성 연결

**LIVE3_PREFLIGHT_BLOCKED, 실제 정상0/3·Controller.step/consume/apply/readback/ACK0. FUNCTIONAL_DIAGNOSTIC/STRICT_CYCLE NOT_RUN, CYCLE_DEADLINE 및 R67효과 NOT_VERIFIED.** Run `m4sr-live3-dd03a5daaec64769be063d3f3065bc54`에서 WSL신규1·Plan/import2 PASS(Context0), 이후 Codex 작성 알림JSON의 `RunId`와 공식consumer의 `run_id` 불일치로 StrictMode 예외가 발생했다. UAC/서버/RPC/SR/DDS/인지/차량명령0이며 OS승인취소나DDS실패가 아니다. 원본수정·자동재시도0, WSL예산소진·Run재사용금지.

holderSTOP LF exit0, import2 exit0, 소유PID잔존0. 초기Stopped→종료직후Running→14:43:57 KST 독립Stopped. 방화벽/WER **UNCHANGED_NOT_APPLIED**, Actor/World복원·서버exit·차량제동 NOT_RUN. 실행소스290/helper6 불변확인 후 종료 이후 변경을 분리했다.

실행 전 functional_v2의 정상CYCLE/요청10초를 peer/core/Phase/pending/consume에 일관되게 연결하고 기존strict.2초·Abort.2초·guard.05초·600/20초·센서유효성·가속0를 보존했다. v1/default/direct/FOLLOW/C7 기본은 불변. R71RPC→창→SR 보호경계 및 저장actualproof PS검사PASS이나 이번 actual은 그전차단. 종료후 기존delivery도구에 정확한 `write_uac_notification`/`--notify-uac`를 추가, 실제consumer오류재현과 수정대역PASS(실제재실행0).

별도 `experiments/m3_conflict_tracking/`에 현재RGB/Radar 관측의 잠정후보ID 연속성, 독립footprint/명시적free-space 입력검증, 같은ID 이탈관측→기존ConflictCore/Controller 연결을 구현했다. 관측소실을CLEAR로처리하지 않으며 실제footprint/free-space생산·실제ID정확도는미검증. actual_ready=false, Runner활성화0. 고유80개 최종PASS(실행89/중복9, 최초테스트참조오류3원본보존). M5PREFLIGHT_BLOCKED/eligible=false, 성공률분모0. 기존136전체/C7/threaded163재실행0.

다음 핵심은 **새승인+공식알림writer로 실제센서→원격Controller3주기**. M4 INCOMPLETE, 기존R28직접FOLLOW PASS와원격actual미완료구분. V1/과거본문/raw/미커밋보존, Git/Notion/설치0. 근거 `results/analysis/2026-10-12-m4-system-integration/resume-72/FINAL_RESULT.md`, assessment.json, source-manifest.json(실행동결), source-manifest-post-execution.json(알림수정후), preservation-final.json.

## 2026-11-02 — 재개71 종료: 실제 RPC 준비 PASS / 창 표시 경계 차단 / M3 센서 생산기·M5 적격성 연결

**LIVE3_PREFLIGHT_BLOCKED, 정상0/3·원격 Controller.step0·consume/apply/readback/ACK0**. 새 직접 승인 Run `m4sr-live3-12455ac5c84b4f479c706096dad93bb5`에서 WSL1·UAC Apply/Restore 각1(exit0)·CARLA1을 실행했다. R70 새 읽기전용 RPC 경로 actual PASS: client/server0.9.16, Town02, World3864824686713182196, 0.05739826초, 변이호출0. 그 다음 `m3_pi_window.ps1`의 종전 Show/Listen 단독조건이 `Owned RPC listener missing`으로 중단시킨 것이 CONFIRMED. 실제 SR/ROS2 peer·core/인지/차량명령0, CYCLE_DEADLINE 및 R67 소스검증 이동 효과 NOT_VERIFIED. 실제 창 부재나 사용자 조작으로 추정하지 않는다.

서버/감독기 exit0·강제종료0·프로세스/포트0. UAC 원복과 Persistent/ActiveStore·WER 독립 readback PASS. holder STOP LF exit0·소유PID잔존0, 즉시Running 이후 14:09:12 KST 독립조회 Ubuntu Stopped. 프로젝트/SR Actor생성0, runtime 미진입이므로 World/Actor 복원은 NOT_VERIFIED/NOT_RUN이며 정상복원 PASS로 바꾸지 않는다. 승인소진·자동재시도0·이번Run재사용금지.

정리 후 실행소스290/helper6 불변을 확인하고 신규변경을 분리했다. Live3 Show에만 공식 RPC gate의 Run/PID/실행파일/시각/버전/지도/World/300초 준비창과 현재endpoint소유 확인을 연결했다. default legacy Show/Close·가시성·런타임 직전 소유권 보호 유지. 수정 후 actual NOT_RUN. M3 `ConflictObservationAdapter`는 기존 raw RGB 차량/person+동일frame Radar+센서Ego4출처→표면반사점 위치·구역위험을 생산한다. bbox중첩은 모호함으로 제외, 원시radial속도를 Cartesian으로 사용하지 않음. frame-local ID만 기록하고 tracking/크기/오차/free-space/이탈은 미확정; CLEAR생성0. FrontPipeline opt-in hook 기본None, actual활성화0. 실제 SensorEgoProvider의 DERIVED Ego+4 SENSOR 출처를 코어까지 보존하여 UNKNOWN→기존Controller 제동을 오프라인 확인했다.

M5에 A/B·시나리오·평가단위·명시적 IN_ODD proof 결합을 추가했고 현재 진단을 정상주행 분모에서 제외했다. 원본6건 분류에서 R28 ACTUAL_PASS/R19 SAFE_ABORT(원판정NOT_PASSED) 유지, A/B 적격반복0·성공률null. R70에서 빠졌던 M1/M2 evaluate API도 R69동일해시 원문으로 최소복구했다. 고유 **62 PASS**(실행86/중복24/FAIL0), 해당 변경 영향만 검증했으며 기존136 전체·C7·threaded163 재실행0. 저장 R19 114218 형식재계산,114219 새추론없음 INVALID,114220 필요Ego원본없음 NOT_VERIFIED; 합성계약구역이고 새추론/actual 아님.

다음 M4 핵심은 **새 승인으로 보완된 창 연결을 거친 실제 센서→원격Controller3주기**이며 .2/.2/.05초·가속0 유지. M3는 실제 동일객체 추적/범위·이탈·독립자유공간이 남고 실제출발 NOT_READY. M5 반복평가·M4전체 INCOMPLETE,80%/90%달성률 미산정. V1·과거V2·R19FAIL/R28PASS/R56C7PASS·R70/R71실패·미커밋 보존, Git/Notion/설치0.

근거 `results/analysis/2026-10-12-m4-system-integration/resume-71/FINAL_RESULT.md`, assessment.json, cycle-timing.json, execution-frozen-source-verification.json, post-execution-implementation.diff, source-manifest-post-execution.json, test-summary.json, saved-sensor-contract-replay.json, m5-derived/, preservation-final.json.

---

## 2026-11-02 — 재개71 진행: 최종 준비 완료·새 직접 승인 대기

새 후보 Run `m4sr-live3-12455ac5c84b4f479c706096dad93bb5`의 최종 준비폴더에 운영소스290·helper6·before/preflight-sources 및 새 승인결합을 검증했다. 실행승인/관찰준비는 false, 사용영수증0, WSL/UAC/CARLA/RPC/SR/DDS/추론0·정상0/3 NOT_RUN. 사용자가 현재 Windows 세션에서 UAC를 직접 승인할 수 있는지와 새 단일시험 범위를 질문했고 답변 전 실제 자원은 시작하지 않는다. 재개70의 소진 승인 재사용금지. 정상 .2초/Abort .2초/guard .05초 및 기존 RPC 준비코드 불변.

기존 기능 확인 중 재개70 evaluation.py에서 M1/M2 공개 함수 evaluate가 사라졌음을 확인했다. 재개69 해시와 일치하는 원문 함수를 복구하고 R70 M5분류기는 보존했다. 해당 평가2+M5분류6 검사 첫 실행8 PASS. 136개 회귀 재실행0. 준비 작성용 인코딩 이름 오타1건은 자원진입 전 수정·기록, 운영 준비 코드 변경0. R70 실패원본·V1·기존미커밋 보존.

다음 행동: 이번 새 승인 후 동일 작업의 무가속3주기를 진행한다. UAC/준비 차단이면 먼저 정리하고 M3 실제센서 관측 생산기 구현·오프라인 연결로 전환하며, M5는 무가속/미실행을 정상주행 성공률에서 제외한다. 승인대기를 UAC실패로 판정하지 않는다. M4 INCOMPLETE, 실제 통합 새 성공 없음. 근거 `results/analysis/2026-10-12-m4-system-integration/resume-71/README.md`, pre-approval-assessment.json, final-folder-check.json, evaluation-restoration.diff.

---

## 2026-11-02 — 재개70: M4 RPC 준비 연결·M3 교차/보행자 코어·M5 분류 구현 / actual UAC 차단

**M4 실제 정상0/3, LIVE3_PREFLIGHT_BLOCKED(UAC_OR_LAUNCH_FAILED)**. Run `m4sr-live3-443628aa4f2447a58379adb4bb37b665`의 새 직접승인 후 WSL1회·환경import2회(Context/DDS/Client0)·읽기전용Plan PASS. 정식 UAC Apply요청1회에서 OS 취소반환(PID/자식exitcode 없음, helper exit1)으로 서버 시작 전에 종료했다. 사용자 취소 여부/창 표시 여부는 UNKNOWN. CARLA/RPC/SR/ROS2 peer·core/인지/차량명령0, step/consume/apply/readback/ACK0, CYCLE_DEADLINE 및 R67 이동 효과 NOT_VERIFIED. 재요청·재시험0, 이번 승인 재사용금지.

운영 구현: `m4_rpc_preparation.ps1`+`m4_readonly_rpc_probe.py`를 공식 Live3 준비분기에 연결했다. PID/실행파일/생성/부모/Run·endpoint 소유권과 외부점유·Crash 차단을 먼저 검사하고, 같은 240/300초창에서 버전0.9.16/Town02/World ID의 실제 읽기전용 RPC를 확인한다. null/0을 Listen으로 변환하지 않으며 OS와RPC 증거를 분리한다. RPC 전후 소유권·runtime 초기World 일치 검사를 추가했고 기존 direct/FOLLOW/Replay 경로와 정상/Abort .2초·guard .05초는 유지. **새 RPC 경로 actual 자체는 UAC 차단으로 NOT_RUN**.

`src/autonomy/crossing_yield.py`·`m3_conflict_core.py`에서 기존 실험을 운영 Python 코어로 통합했다. Route 충돌구역→기존 Behavior·lead/signal/curve/endpoint 최소제약→교차차량/단일보행자 독립상태→Baseline Controller.step. 현재점유 정지, 향후진입 감속, 같은ID의 신선한 이탈관측+명시적 자유공간 연속확인 후 해제, 소실/가림/stale/invalid/중복에 출발차단. feature flags 기본false, 실제Runner 활성화0; 실제추적/free-space producer는 NOT_READY. 합성16행 proposal 추적은 actual이 아니다.

`src/autonomy/evaluation.py`와 `scripts/evaluate_m5_results.py`에 7상태 분류·A/B 집계를 구현했다. 원본5건: R28 ACTUAL_PASS, R19 SAFE_ABORT(원본NOT_PASSED 유지), R69/환경B Radar PREFLIGHT_BLOCKED, R69실험 OFFLINE_ONLY. 명시적 IN_ODD 적격근거가 없어 성공률은 null/산출불가. raw와 원판정·manifest 해시를 보존하며 안전중단/오프라인을 성공에 포함하지 않는다.

집중/관련 고유 **136 PASS**(신규47/기존89), 테스트 진입오류2건 원본·수정 보존, 전체회귀/actual 반복 없음. 운영290·helper6 시험중해시불변. Apply미적용·Restore불필요(0회), 방화벽Persistent/ActiveStore 불변·앱WER없음, holder STOP LF/exit0, 소유준비PID잔존0. 즉시Running 이후 **13:47:19 KST 독립조회 Ubuntu Stopped**. 서버/Actor/World정리는 미생성/미진입 NOT_RUN이며 정상서버exit0으로 표현하지 않는다.

다음 핵심: 새 승인을 받을 경우 대화형 UAC가 실제 승인되는 환경에서 단일 Live3 RPC→원격Controller3주기를 실측한다. 재개70 Run 재사용 금지. M3는 실제sensor 추적/독립free-space 생산기 연결, M5는 환경A/B의 명시적 IN_ODD 적격기준·반복평가 연결이 남았다. 기능표 `resume-70/FEATURE_EVIDENCE_MATRIX.md`. M3부분/M4·M5미완료, 전체80% 산정하지 않음. V1·과거V2·R19FAIL/R28PASS/R56C7PASS/R62~69실패·미커밋보존, Git/Notion/설치0.

근거 `results/analysis/2026-10-12-m4-system-integration/resume-70/`: README.md, assessment.json, IMPLEMENTED_CONTRACTS.md, implementation.diff, source-manifest.json, test-summary.json, m3-proposal-trace.json, m5-derived/, prepare-attempt-01/, preservation-final.json.

---

## 2026-11-02 — M4 재개69 종료: 준비 관측 수정·재관측 실측 / Live3 차단 / M3 교차차량 후보 구현

**실제 정상0/3, LIVE3_PREFLIGHT_BLOCKED**. 새 직접승인으로 Run `m4sr-live3-2fed114eee4741c3ac2338e038b15b4d` 단일시험. WSL/CARLA 각1, UAC Apply/Restore 각1(exit0); RPC/SR/ROS2 peer·core/인지/센서/Actor 생성0. step/consume/apply/readback/ACK 모두0. 정상 CYCLE 자체가 미진입이므로 R67 소스검증 이동 효과와 CYCLE_DEADLINE 재발은 NOT_VERIFIED. 재시도0·승인소진.

관측기 실제 개선은 확인했다: enum FinWait1을 올바르게 정규화하고 불완전 관측을 즉시오류 대신 재관측했다. 총 **15개 OS관측**, RPC Listen관측 7개, 불완전관측 14개, FinWait1 정상정규화행 5개. 그러나 null이 남아 **PREPARATION_DEADLINE_300** 종료. null/미확인을 Listen이나 PASS로 바꾸지 않았다. 독립OS조회에서 adapted null의 CIM 원값 UInt8 **0**을 저장했으며 왜 그렇게 관측되는지는 UNKNOWN. 일반권한 CIM조회 거부1은 원본기록 후 승인범위 읽기전용 승격조회로 확인; actual 재시도가 아니다.

서버 정상창닫기·exit0/강제종료0·프로세스/포트0. Windows Persistent/ActiveStore 두규칙·WER 독립원복 PASS. holder STOP LF/exit0, 즉시Running 이후 **13:18:09 KST 독립조회 Stopped**. World/Actor복원은 RPC미진입으로 NOT_VERIFIED/NOT_RUN; 제동 NOT_EXERCISED. 운영284·helper6해시불변, 소스동결 유지. 관측기 운영1파일 최소수정·집중29/기존관련67 첫실행PASS, 전달/코어전체 반복0.

지시D에 따라 준비 분석에서 멈추지 않고 서버종료/소스검증 후 **`experiments/m3_crossing_yield/`에 교차차량 양보 후보를 별도 구현**했다. 충돌구역·센서자료형, 차체크기/위치불확실성을 포함한 제한된 등속 진입구간, 접근감속→정지유지→신선한 명시적 자유공간근거·연속확인 후 해제, 관측소실/가림UNKNOWN·invalid/stale/시계오류FAULT latch, 기존lead/signal 속도최솟값·이유 보존. 기존Controller로 HOLD proposal 계산까지 오프라인 연결. **26검사 첫실행PASS**, 합성26입력 YIELD/HOLD/RELEASE 추적 저장. 운영 import0·기본DISABLED·차량명령0. 이 결과는 실제 인지나 안전주행 PASS가 아니며 실제producer/지도adapter/free-space근거는 미구현/미검증이다.

다음 기능 우선순위: **M3 비신호 횡단보도 단일 보행자 점유·이탈확인 후보**를 같은 분리 원칙으로 구현하고 교차차량 sensor producer와 연결한다. M4 잔여 핵심은 CIM State0과 독립 OS 리스닝 근거의 한정된 교차확인·정확한 endpoint/PID 결합이며 null전체허용·추가actual자동실행은 금지. M5는 기능별 성공/안전중단/미실행 분리 및 대표환경 A/B 반복평가 연결. 35km/h·IN_ODD90%·11/9~15 핵심80%는 목표이며 달성률을 임의 산정하지 않는다.

V1·과거V2·재개68/이전실패·재개28직접FOLLOW/56C7원본·미커밋보존. Git/Notion/설치0, M3부분/M4·M5미완료. 근거 `results/analysis/2026-10-12-m4-system-integration/resume-69/assessment.json`, preparation-timing.json, cleanup-derived.json, first-blocker.json, m3-offline-assessment.json, preservation-final.json 및 `experiments/m3_crossing_yield/README.md`.

---

## 2026-11-02 — M4 재개69: 준비 관측기 수정 완료 / 새 단일 실제 승인 대기

**OFFLINE_PREPARATION_FIXED_READY_FOR_APPROVAL**. 운영 `scripts/observe_m3_pi_preparation.ps1`의 ConvertTo-M3TcpState/Get-M3PreparationAssessment만 수정. 실제enum FinWait1·정수6·문자열의 정규화 일치, null/누락은 Listen으로 바꾸지 않고 기한 내 재관측, Listen+FinWait1 동시 존재를 구분한다. 로컬2000–2002 외부PID 점유·서버신원/종료·Fatal/Crash는 즉시차단. RPC2000 Listen 증거·240/300초·단일tick/제어기·.2/.2/.05 계약 유지.

R68의 같은 raw 값/기록된 enum형으로 수정전 UNKNOWN_TCP_STATE → 수정후 WAITING_FOR_COMPLETE_OBSERVATION 재현. 이후 합성 정상관측에서 공식 caller Replay 진행, 계속 불완전하면300초차단. 집중29 + 직접 관련 기존67 = **96개 검사 첫 실행 PASS**, helper3개parse PASS. 전달36전체·코어전체회귀 재실행0. 소스1파일·기존검사1파일 수정/신규집중검사1파일; manifest284개 중 운영변경1개뿐. R68 raw/실패판정과 최초실패 원인은 보존한다. null/FinWait1 실측발생 원인은 여전히 UNKNOWN.

새 후보Run `m4sr-live3-2fed114eee4741c3ac2338e038b15b4d`의 실제 사용할 최종 prepare-attempt-01 폴더를 기존 deliver_helpers/write_preparation_metadata로 완성했다. before/preflight-sources·helper6·manifest·경로·한글/바이트/LF 확인, 승인서는execution=false/관찰false, 소진0. 새 직접 승인 질문을 보냈고 승인 전 WSL/UAC/CARLA/DDS/추론0·정상3주기 NOT_RUN. 준비복구는 자원기동 전 오프라인 파일수정만, 기동/시험 재시도0. 새시험 예산 WSL/CARLA/SR 각1, peer/core/인지worker 각1, UAC Apply/Restore 각1, 새센서3주기·최종throttle0/brake1. 소스동결·READY전/정리후전체해시 한계 유지.

다음 구현 우선순위: M4는 승인 후 같은 작업의 실제3주기·CYCLE계측. 준비장애가 또 막으면 동일분석 반복 대신 별도 M3 영역의 교차차량 양보→보행자→측후방 차선변경 중 실제 미구현 계약부터 오프라인 기능 개발; 검증 전 정상주행 활성화 금지. M5는 A/B 시나리오의 성공·안전중단·미실행을 구분하는 통합 반복평가 연결이며 완료 아님. 이전 직접FOLLOW/C7 성공과 새actual을 구분한다. V1·V2본문·미커밋 보존·Git/Notion/설치0, M3부분/M4·M5미완료.

근거 `results/analysis/2026-10-12-m4-system-integration/resume-69/README.md`, implementation.diff, test-summary.json, PORT_AND_READINESS_CONTRACT.md, final-folder-check.json, source-manifest.json, preservation-offline.json.

---

## 2026-11-02 — M4 재개68 종료: 서버 준비 TCP 상태 차단 / 정상 0/3

**LIVE3_PREFLIGHT_BLOCKED**. 새 직접 승인·관찰 준비 확인 후 Run `m4sr-live3-83261e2b1c4049008a8518c152c37362`으로 준비1회, WSL신규1회, UAC Apply/Restore 각1회(exit0), CARLA서버1회. 최종 준비 폴더의 before/preflight-sources와 helper6개 검증 통과로 R67 준비물 누락은 재발하지 않았다. 실제 서버 준비 관측기에서 **UNKNOWN_TCP_STATE → OBSERVER_EXIT_1 → PREPARATION_GATE_FAILED**. Client/RPC·SR·ROS2 peer/core·인지worker·센서/Actor 생성 모두0. 정상 step/consume/apply/readback 각0·ACK0, 정상 **0/3 NOT_RUN**. CYCLE_DEADLINE 개선/재발은 실제 미진입으로 NOT_VERIFIED.

서버PID2280의 두 번째 관측(age22.1507579초): port2002 Listen, port2001 State=null, port2000 실제enum6. 로컬 함수·명령 metadata만으로 enum6=FinWait1 확인. `ConvertTo-M3TcpState`가 enum/name의 숫자 포함 이름을 `^[a-z]+$`에서 거부하지만 정수6은 인정하는 **표현별 정규화 불일치 CONFIRMED**. null도 독립 차단되므로 enum 수정만으로 실행 가능하다고 주장하지 않는다. 실제 null/FinWait1 발생 원인·향후 Listen 가능 여부 UNKNOWN. 보호조건을 해제하거나 같은 승인으로 재시도하지 않았다.

서버 정상 창닫기·exit0/강제종료0, 프로세스·포트 잔존0. Windows 두 규칙 Persistent/ActiveStore 독립 원복 PASS·WER 앱키 없음, holder STOP LF/exit0. 즉시Running 이후 **12:55:21 KST 독립 조회 Stopped**. 실제 World/Actor readback·복원은 RPC 미진입으로 NOT_VERIFIED/NOT_RUN이며 프로세스 종료를 복원 PASS로 바꾸지 않는다. 실제 제동도 NOT_EXERCISED.

운영 소스284·helper6 해시 불변, 운영 변경0. 사전 집중4PASS·PowerShell3파일parse, 기존36전체 재실행0. 종료 후 TCP 정규화4형태 국소 재현은 결함 근거이며 새로운 기능 PASS가 아니다. V1·기존본문·과거실패/성공 원본·미커밋 유지, 승인소진·재사용금지, Git/Notion/설치0.

다음 하나: **준비 관측기의 TCP 상태 정규화·불완전 관측 판정 경계 최소 오프라인 보완**. 파일 `scripts/observe_m3_pi_preparation.ps1`의 ConvertTo-M3TcpState/Get-M3PreparationAssessment. null/FinWait1을 Listen으로 간주하지 않고, 기존 소유권·외부프로세스·240/300초 조건 보존. 이번에는 수정/추가 actual 없음. R66 CYCLE 실패·R67 offline 개선·R28 직접 FOLLOW와 R56 C7 성공의 범위 유지, M4 INCOMPLETE.

근거 `results/analysis/2026-10-12-m4-system-integration/resume-68/assessment.json`, first-blocker.json, tcp-normalization-reproduction.json, cleanup-derived.json, cycle-timing.json, preservation.json. raw는 `results/m4/m4sr-live3-83261e2b1c4049008a8518c152c37362-checks` 및 -server/와 prepare-attempt-01/.

---

## 2026-11-02 — M4 재개68: 최종 실행 폴더 검증 완료 / 새 승인 대기

**FILES_READY_APPROVAL_PENDING**. 새 후보Run `m4sr-live3-83261e2b1c4049008a8518c152c37362`. 기존 deliver_helpers→write_preparation_metadata 단일 준비 절차로 실제 사용할 prepare-attempt-01 폴더를 완성했다. before.json/preflight-sources.json의전체284해시 및진단script해시, helper6개원시바이트·BOM/NUL/LF·manifest/Run결합을 확인했다. 승인서execution_authorized=false·관찰준비false, 소진/claim0.

실제최종폴더검사4항목PASS(정상metadata, R67원본누락거부, 잘못된manifest거부, 미승인실행거부), 최종PowerShell3파일parse PASS/실행0. 파일10개검사전후SHA동일. 운영변경0/기존36전체재검사0. WSL/UAC/CARLA/DDS/추론0, 정상3주기actual NOT_RUN/제동 NOT_EXERCISED. 재개67준비실패와재개66CYCLE실패를그대로보존한다.

다음 하나: 지시4절의새직접승인·이번관찰준비확인. WSL1/CARLA1/SR1,peer1/core1/인지worker1,UAC Apply1/Restore1,새센서3주기·throttle0/brake1,기존.2/.2/.05·고정수명유지. 준비/실제자동재시도0. 실행중소스동결·즉시/일시디스크변경검출한계는기존checkpoint정책그대로명시한다. 승인후동일작업에서현재최종폴더를재검증하고공식진입점으로이어간다. V1/과거V2/원본/미커밋보존·Git/Notion0·M4 INCOMPLETE.

근거 `results/analysis/2026-10-12-m4-system-integration/resume-68/README.md`, final-folder-check.json, focused-checks.json, powershell-parse.json, source-manifest.json, planned-invocation.json.

---

## 2026-11-02 — M4 재개67 최종: 준비 메타데이터 누락 차단 / 실제3주기 NOT_RUN

**LIVE3_PREFLIGHT_BLOCKED**. 사용자 직접 승인 후 새 Run `m4sr-live3-0eab3edcdebf4de3bf3b878c7d86db74`로 준비1회·WSL신규1회. 현재주소/Plan/import 모두PASS였으나 제가 작성한 준비 폴더에 `preflight-sources.json`이 없어 run-once가 UAC 전에 exit1. UAC Apply/Restore·CARLA·SR·DDS Context·인지·차량명령 모두0, 정상0/3은 미실행이며 CYCLE_DEADLINE 재발로 해석하지 않는다. 최초실패 원본/누락상태 그대로 보존. WSL1회 예산소진·재실행0.

holder STOP LF exit0·소유잔존0, 방화벽동일/WER미생성·CARLA프로세스/포트0. 즉시Running 이후 **12:42:13 KST 독립조회 Stopped**. 초기 일반권한 조회 E_ACCESSDENIED는 읽기권한 제약이며 승인된 읽기전용 승격조회 exit0로 확인; 추가기동/종료 명령0. 실제 Actor/World복원·제동은 NOT_RUN/NOT_EXERCISED이며 성공으로 세지 않는다.

종료 후 전달 오류를 같은 작업에서 최소수정: `write_preparation_metadata`가 새 폴더의 before/preflight-sources 두 파일을 독점 생성하고 `verify_preparation_metadata`를 기존 `verify_delivery`에 연결하여 WSL이전 존재·일반파일·승인manifest 일치를 검사한다. 이전실패 폴더에 파일을 사후추가하지 않았다. 기존테스트 fixture도 같은 생성함수를 사용한다. 공식PowerShell 실제함수4PASS 포함 **고유36 PASS/0FAIL**; 실행50·관련수정후중복14, 최초 실제준비실패1은별개보존. 운영4파일 수정/새검사2·기존fixture1수정. 실제시도중 소스변경0; 종료뒤전달수정1파일은 별도final manifest로 구분.

CYCLE 개선은 offline only: READY전/정리후 전체해시, 요청중 메모리권한/manifest/binding 검사. 실제Python 코어 대역3주기 step/consume/apply/readback각3·ACK9. coreexit1은 원래deadline실패 전달이어서0으로 바꾸지않음. 정상/Abort.2초·guard.05·strict> 불변·완화프로필미도입. 실행중 디스크변경 즉시검출/변경후복원 검출은 보장하지 않으며 소스동결 조건을 사용자에게 명시하여 승인받았음. 이번 실제코어는 미진입이므로 성능개선·실제3주기·cleanup해결 주장불가.

다음 하나: **새 사용자 승인으로 보완된 준비 메타데이터까지 포함해 동일 무가속3주기 시험1회**. 과거승인재사용/추가현재실행금지. 현행 source는 `source-manifest-after-delivery-repair.json`; 당시실행manifest와초기diff는보존하고 최종diff는 `implementation-final.diff`. M3/M4/M5 기능별 상태는 README 표 유지·M4 INCOMPLETE. V1·과거본문·R66실패/이전원본·Git체크포인트보존, Git/Notion/설치0.

근거 `results/analysis/2026-10-12-m4-system-integration/resume-67/assessment.json`, test-summary-final.json, delivery-failure-reproduction.json, ROOT_CAUSE.md, prepare-attempt-01 원본, preservation-final.json.

---

## 2026-11-02 — M4 재개67: 반복 소스검증 경계 수정 / 실제 승인 대기

**OFFLINE_READY_PENDING_ACTUAL_APPROVAL**. Live3 core/peer 요청별 전체파일 검증을 READY 이전 및 자원정리 이후 checkpoint로 이동했다. SessionSourceCheckpoint 메모리 권한/manifest/binding 검사는 요청마다 유지하고 .2초 정상/Abort 기한은 불변이다. runtime 3파일+준비예산1파일 최소변경, 신규검사2파일. 기존 준비 cap3만 허용하던 검사를1~3의 더 엄격한 예산도 허용하게 보완해 이번 준비/WSL 각1회 후보를 구성했다. 기본direct/Controller/모델/phase기준 변경0.

집중 **30고유 PASS/0FAIL/0ERROR**,16+14 각첫실행. 실제Python 코어 대역3주기 step/consume/apply/readback각3·ACK9, 잘못된binding·중복/지연응답·Abort/제동후정리·source불일치·helper원시바이트·단일예산 검증. 대역은 CARLA/DDS actual이 아니다. R66의 정확한 해시시간은UNKNOWN, Windows 실제1회112.338ms와 가상250ms IO 병목 재현을 구분. coreexit1은 deadline실패 전달로 보존; 정상으로 위장하지 않음.

무결성 차이: active중 디스크를 읽지 않으므로 파일변경 즉시검출/변경후복원 검출은 보장하지 않는다. 실행 중 소스동결이 필요하고 종료 후 변경발견은 전체FAIL. 불변 실행사본/OS잠금 아님. 다음 사용자 승인에 이 차이를 명시한다.

새 후보Run `m4sr-live3-0eab3edcdebf4de3bf3b878c7d86db74` / execution_authorized=false·observation_ready=false, 승인·소진0. 실제 WSL/UAC/CARLA/DDS/추론0, 정상3주기 actual NOT_RUN·제동 NOT_EXERCISED. 재개66실패·62실패·기존28직접FOLLOW/56C7/50DDS 당시범위 유지. M4 INCOMPLETE. 다음 하나: 재개67 지시6절에 따른 **소스동결 조건의 무가속3주기 단일 실제시험 직접 승인 및 관찰준비 확인**. 승인 후 같은 작업의 기존공식진입점으로 이어간다.

근거 `results/analysis/2026-10-12-m4-system-integration/resume-67/README.md`, ROOT_CAUSE.md, implementation.diff, test-summary.json, source-manifest.json, preservation.json, prepared-entry.json. Git/Notion/설치0·V1/과거본문/미커밋 보존.

---

## 2026-10-30 — M4 재개66 실제 종료: 전달 PASS / 정상 0/3 / Abort 제동 CONFIRMED

**LIVE3_ACTUAL_PARTIAL_OR_FAILED**. 사용자의 직접 대화 승인으로 앞선 자동승인 차단을 해소하고 새 Run `m4sr-live3-4b7565b050c047f6834d46e8a993668a`을 1회 실행했다. 준비 1회·재전달 0회·WSL 신규 1회·UAC Apply/Restore 각 1회(exit0)·서버/SR 각 1회·peer/core Context 각 1·인지 worker 1. 전달 helper 6개와 운영 284파일의 고정 해시 유지, 실제 Bash 및 peer/core import PASS. 앞선 승인 대기 구간은 당시 기록으로 보존한다.

ActorPreparation **1.300000019 simulation초 PASS**, GNSS/IMU/RGB/Radar callback 각4. 실제 RGB108859 추론1회/저장 warmup0, 초기 PREPARE **1.881564744초**, 최초 응답 **1.515767265초**로 두 기존2초 관측 기준 충족. 첫 정상 요청108860(request-1)은 core callback까지 도착했으나 **CYCLE_DEADLINE**으로 step/consume/정상apply/readback 각0·ACK2(PARK/BEGIN)·END0, 정상 **0/3**. 준비 행 `normal_frames=29`를 정상 완료로 세지 않는다.

Abort→full-brake 다음 frame108861 readback **10.540232ms CONFIRMED**, 양의 최종 throttle0. 동일 SR PID에서 worker close는 제동 확인보다 **1.339734069초 뒤** 시작, worker exit0/강제종료0. 이번 실제는 DDS deadline 실패이며 인지실패 경로 전체를 실증한 것은 아니다. 정지차량의 명령 확인이며 이동차량 물리정지시간 보장도 아니다.

core exit1을 정상 cleanup PASS로 바꾸지 않는다(`DDS_CLEANUP_NOT_CONFIRMED`, `LIVE3_CORE_PROOF_NOT_MATCHED` 보존). core/peer IO·Context 닫힘, core alive=false/forced=false, 인지worker exit0, 최종 신규Actor0/friction단일정리, A~E World **13745125027081098829** 동일·Town02·지도load/reload0·settings/weather/view 복원 PASS. 서버exit0/프로세스·포트0, Windows 두규칙/WER 독립 원복 PASS. holderSTOP LF/exit0, 즉시Running 이후 **01:20:56 KST 독립조회 Stopped**. 전체 정상정리와 자원반납을 구분한다.

다음 하나: **request 수신→source 전체해시 검증→process_once 경계의 오프라인 지연 원인분석**. `run_core`는 수신큐가 비어 있지 않을 때 284파일을 동기 검증한 뒤 계산에 진입한다. 코드 경로는 CONFIRMED, 이번 해시검사의 시작/종료 시간은 미기록이므로 deadline 원인 확정은 UNKNOWN. 검증 삭제·기한완화·즉시 재시험은 하지 않는다. 이번 실제 진입 뒤 운영 변경/재시도0, 승인 소진·재사용금지. M4 INCOMPLETE, 재개62/65 실패·기존 성공/원본·V1/과거본문 보존, Git/Notion/설치0.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-66/assessment.json`, `ACTUAL_RESULT.md`, timing/sensor-control/cleanup-derived, `first-blocker.json`, `preservation.json`. 실제 raw는 `results/m4/m4sr-live3-4b7565b050c047f6834d46e8a993668a/`와 `-checks/`, `-server/`.

---

## 2026-10-30 — M4 재개66: 전달 수정 PASS / 실제 실행 승인 검토 차단

**DELIVERY_OFFLINE_FIXED_ACTUAL_APPROVAL_BLOCKED**. 재개65 LF→CRLF 전달 오류를 원시 바이트로 재현하고 새 `m4_live3_delivery.py:deliver_helpers/validate_bash/verify_delivery/claim_preparation` 및 공식 `invoke_m4_live3_preparation.ps1:Assert-Live3Delivery`에 WSL 전/각 import 전/UAC 전 검사 연결. 단순복사 바이트·해시 보존, 동적파일 UTF8/noBOM/LF, `/mnt/c` readback과 준비 최대3회·입증된 전달오류만 재전달하는 경계 구현. 운영1파일변경+1추가(현재284); R65의제동/기능/시간계약 변경0.

집중 Python12 PASS·공식 준비PS4 PASS·기존 승인/인자PS9 PASS. 최초12 setUp오류는 Windows임시폴더 권한 문제로 원본보존 후 검사전용경로만 프로젝트내부로 변경. R65 52/중첩18은 재사용하고 대형검사 재실행0. 실제 Bash검사는 아직NOT_RUN.

새 Run `m4sr-live3-4b7565b050c047f6834d46e8a993668a`은 자동승인검토가 구체적 관리자/실행 범위의 직접 대화승인 부재로 **CreateProcess 전 차단**했다. 사용자의 이번 관찰준비는 확인했지만 직접실행확인 질문 응답은 아직대기. 준비/재전달/WSL/UAC/CARLA/SR/DDS/추론/차량명령0, 정상0/3·초기2초NOT_RUN·AbortNOT_EXERCISED·복원NOT_REQUIRED_NOT_RUN. runtime/holder/승인소진 미진입. 현재 WSL상태도 조회하지 않음. 기존 승인 재사용/우회실행0.

다음 하나: 자동검토가 요구한 **재개66 직접 실행·준비변경·원복 승인 답변**. 응답 뒤 현재 고정 manifest/helper와 일치할 때만 기존 공식진입점으로 같은 작업의 단일 진단을 이어간다. 관련없는 검사·구현 반복 불필요. 기존R65환경차단/R62실패·V1/과거본문/raw·미커밋 보존, Git/Notion0, M4 INCOMPLETE.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-66/README.md`, `DELIVERY_REPAIR.md`, `implementation.diff`, `test-summary.json`, `assessment-before-direct-approval.json`.

---

## 2026-10-30 — M4 재개65: 오프라인 구현 PASS / LIVE3_ENVIRONMENT_BLOCKED

새 기능 진단 `phase_brake_only_live3_functional_v1`만 첫 startup PREPARE 및 첫 실제 RGB 응답2초를 관측기준으로 분리한다. 실제 대기는 세션 시작 전 고정 owner normal_until(기존600초 중 cleanup20초 예약, 잔여최대580초)에 종속한다. 기존프로필/C7/후속PREPARE2·worker2·CYCLE.2·Abort.2·guard.05·strict>는 유지한다. 기능 성공과 기존초기2초 충족을 분리하고 실패 후 fault해제/기한갱신은 하지 않는다.

책임을 인수한 phase/SR owner 경로에서 실패를 즉시 전달하고 제동 판정 후 worker cleanup/비필수 로그를 수행한다. owner 없는 기존 호출자의 cleanup은 유지한다. native진행불명·제동미확인은 정리성공으로 대체하지 않는다. 구현·대역검사는 PASS이나 실제 준비가 helper LF→CRLF 오류로 차단되어 새정책/제동효과 actual미검증이다. 같은 승인 재시도 금지; 다음은 helper 바이트보존의 최소수정이며 대규모 재검증·모델변경은 필요하지 않다.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-65/README.md`, `assessment.json`, `implementation.diff`, `test-summary.json`, `preservation.json`, `NEXT_ACTION.md`.

---

## 2026-10-29 — M4 재개63: 오프라인 원인분석 완료 / 운영 수정 미적용

PREPARE는 `ProposalLoop._start_sensors → PhaseContract.startup_prepare`에서 ActorPreparation·ROS HELLO→READY 후, 센서 생성 전에 시작한다. 최초 추론 worker timer와 다른 anchor다. 정확한 anchor 원시값은 미기록이나 동일 SR PID490의 READY 시각·실제 코드 순서·strict `>`·Abort 시각으로 첫 worker timer 시작 당시 잔여 **[1.657431306,1.657745016)초**, 선행 소비 **(0.342254984,0.342568694]초**를 파생 범위로 확인했다. 이를 새로운 실측 anchor로 표현하지 않는다. worker 자체2초timeout이 아니며 모델 지연 근본원인은 UNKNOWN.

**제동 전에 인지 worker를 동기식 정리하는 구조 CONFIRMED.** `_exchange` 실패→close/kill/wait→센서 실패행 flush→ProposalLoop 중단→제동 경계 순서다. actual close START→RETURN trace186.215ms, Abort→RETURN192.312ms, 이후 고정 .2초 예산 잔여7.688ms. Abort 후 새 APPLICATION_INTENT/APPLICATION/readback 기록0, api_returned=false·tick_used=false·readback=null. 주요 지연 기여 LIKELY이나 마지막 IO/분기의 정확한 비용과 수정 후 실제 성공 여부 UNKNOWN. worker exit-9는 기존 소유 핸들 fail-fast 정책이며 정상 cleanup PASS가 아니다.

분석용 실제 함수+명시적 API/프로세스/가상시계 대역 **고유8검사, 첫1회8 PASS/0 FAIL·exit0**. 느린 cleanup이면 제동 호출 전 기한 만료, 짧은 cleanup이면 기존 단일 tick/readback 가능, 미확인 PASS 차단·중복 Abort/unknown tick 재시도 금지·정상 terminal 구분을 검증했다. 실제 DDS/CARLA/WSL/추론/UAC0, 운영코드·기한·모델 변경0, Git/Notion0. 운영283파일·재개62 및 V1 보호262파일 해시 유지, 이 문서 이전 본문 바이트 보존.

다음 하나: **phase Abort 실패를 즉시 SR owner에 전달하고 worker 정리/비필수 실패 로그 flush를 제동 판정 뒤로 넘기는 최소 운영 수정 + anchor/제동 진입 계측의 집중 오프라인 검증**을 별도 지시로 진행한다. PREPARE2/worker2/cycle.2/Abortbrake.2/guard.05/strict `>` 및 단일 tick 불변. `PROPOSED_UNAPPLIED.diff`는 미적용·미검증 검토 초안이다. 실제 재실행 승인이나 준비 완료 판정이 아니다.

재개62 LIVE3_ACTUAL_PARTIAL_OR_FAILED·정상0/3·BRAKE_CONFIRMATION_TIMEOUT/NOT_VERIFIED 유지. 기존 실제Context/HELLO→READY·Actor/World/Windows/WSL 원복 PASS는 원래 범위 유지. 정상3주기 통합 NOT_PASSED / M4 INCOMPLETE. 재개19 FAIL·28 PASS·56 C7·58 offline·59차단·61사전검사 이력 소급 변경 없음.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-63/README.md`, PREPARE_TIMELINE / ABORT_BRAKE_TIMELINE / WORKER_CLEANUP_ORDER / ROOT_CAUSE_ASSESSMENT / MINIMAL_FIX_PROPOSAL, timing-bounds.json, test-summary.json, preservation.json. 실제 원본은 재개62 Run `m4sr-live3-580f949a847c44f5aa3d63d29b79a4e2` 그대로다.

---

## 2026-10-29 — M4 재개61: LIVE3_PREFLIGHT_ORDER_FIXED (offline only)

Launcher reserve 사전검사를 실제 WSL holder/UAC보다 앞에 연결했다. `scripts/invoke_m4_live3_preparation.ps1`을 새 상위 운영 진입점으로 사용하고, `scripts/invoke_m4_scenario_session.ps1 -LauncherPreflightOnly`에서 기존 승인/profile/전체 manifest·소진 검사를 먼저 수행한다. 원본 `start_m1_town02.ps1`의 읽기 전용 PlanOnly와 서버 직전 Start 검사를 재사용하며 C22GiB/D25GiB 및 비교 연산은 불변이다. 상위 준비가 기존 session 외부에 있었으므로 session 내부 검사만 추가하는 방식은 선택하지 않았다.

고유 집중 검사 첫 23 PASS/0 FAIL(exit0), 기본 비활성 CLI2건 PASS. 운영manifest282→283(기존281동일/session1변경/상위준비1추가). 디스크 실패·child 조기 종료·영수증 deadline 만료를 구분한다. 실제 CARLA/WSL/DDS/UAC/추론0, 새 actual 승인/Run 영수증0. 다음 실행은 새 승인 후 새 per-run helper/binding과 현행 manifest를 확인하고 새 상위 진입점으로 **센서3주기·가속0** 단일시험만 진행한다.

재개56 C7 actual7/7, 재개58 offline READY, 재개59 PREFLIGHT_BLOCKED 이력 보존. CARLA–ROS2 actual NOT_RUN / M4 INCOMPLETE 유지. 이번 변경의 실제 준비·실행 경로는 아직 NOT_RUN이며 대역 PASS를 actual로 확대하지 않는다.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-61/README.md`, `PREFLIGHT_ORDER_VERIFICATION.md`, `test-summary.json`, `source-manifest.json`, `preservation.json`, `NEXT_ACTUAL_PROPOSAL.md`.

---

## 2026-10-29 — M4 재개58: Live3 실행 소유권 연결 / LIVE3_OFFLINE_EXECUTION_READY

기존 runtime600초 안에 기존정리20초 예약(정상최대580/cleanup600), 요청전local anchor+remaining으로 Windows→SR→core 고정수명1회 전달. 새 sealed LiveAuthority/RuntimeOwner·전체운영282파일manifest·단일사용·World/Ego/config 검증, SRpeer1/ownedcore1·Context각1·STOP LF/exit/역순정리, 공식Windows→고정Bootstrap→execute→ActualLive3Runtime 연결 완료. 기존C7/40초/과거승인 재사용0; direct/FOLLOW 기본·Controller·센서/인지·phase기한/알고리즘 불변.

**오프라인 고유58 최종PASS/총101회·중복43; assertionFAIL0, 최초hardlink WinError5 오류12event 보존 후 독점writer+atomic rename으로수정.** 외부API대역새frame201–203 step/consume/apply/readback각3·ACK9·양의최종throttle0·정상terminal/단일정리. 운영Parser/argv9내부검사와기본Plan2·AST12 확인. 대역표시LIVE_RUNTIME은선택된코드분기이며actual증거아님.

실제WSL/DDS/CARLA/RPC/추론/차량/UAC/설치/시스템변경/Git/Notion0, 새actual승인·Run영수증0. V1·55전환전/56/57보호404파일·과거본문·기존미커밋보존. 재개56C7actual7/7 및57PARTIAL 이력유지. **CARLA–ROS2 NOT_RUN / M4 INCOMPLETE.** 다음하나는새승인범위의실제센서3주기·가속0; 실제SRvenvContext·통신시간·fullbrakereadback·전체원복은그때별도확인한다. 전체회귀/C7재실행은자동선행과제로추가하지않음.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-58/README.md`, lifetime/authority/ownership/next actual proposal, diff·test-summary·source-manifest·preservation 및최초검사원본.

---

# 2026-10-11 최신 — Candidate 2 오프라인 구현 완료 / 활성 HANDOFF V2

**OFFLINE IMPLEMENTED / CORE CHECKS PASS / actual NOT_RUN·성능 NOT_VERIFIED.** 새 정책 `approach_rise_continuous`를 Controller에 opt-in으로 구현했다. 센서속도·실제 시간 간격의 상승 추세와 목표 오차로 양의 적분 유입·잔량을 연속 억제한다. δ=.5m/s, Tp=.2s, τa=.1s, τI=.75s 한 세트를 고정했다. 기본 Baseline/Candidate1 이름·기존 Kp/Ki·조향·안전·신호·속도제약·종점 기준을 보존했다. 별도 Candidate2 JSON, Runner 진단 기록, 평가기 식별 및 session Policy 연결을 추가했다.

최종 핵심 **141 PASS / FAIL·ERROR·SKIP0 / exit0**(신규15+관련126). 저장된 Baseline 549/Candidate 1 570 총1,119개 명령·stamp·내부적분 및 과거 metric/pair 판정 완전 동일. 최초 신규 수치 비교FAIL1과 Windows cp949 읽기ERROR10은 원본 로그를 남기고 신규 수치 검사/프로세스 UTF-8 옵션으로 해결했다. 기존 테스트·평가 기준 변경0. 새 저장입력 명령 재계산은 C2 실제 속도/MAE 개선 증거가 아니다.

**최신 활성 인계: `CHATGPT_HANDOFF_V2.md`. `CHATGPT_HANDOFF.md`는 V1 과거 이력 보존용**이며 519,340bytes/SHA256 fc18118726a656bd3100cb5d3694be8b72ca5ba8fceceba1870f64bc0a0fde94를 유지한다. 앞으로 새 진행 결과는 V2에 기록한다. V1·기존 상태문서 과거 내용·실험 원본을 삭제하지 않았다.

기본 Baseline/후보1 미채택·성능FAIL/양쪽 직선기능PASS, Urban Baseline Endpoint actualPASS/Urban C1종합D, Overshoot·ROI OPEN, CurveLead RESEARCH/PAUSED, M3전체/M4/M5미완료 유지. 최종35km/h는 목표, 현재20은 중간검증이다. HEAD main/8f9914a86d1f831563b457260b7f434609dbcb03, 원격 main NOT_VERIFIED. 이번 CARLA서버/Client/RPC/주행·추론·설치·commit/push·Notion0.

구현·초기계수·검사·다음actual계획: `docs/M3_PI_CANDIDATE2_OFFLINE_2026-10-11.md`. 근거·최종 보존 대조: `results/analysis/2026-10-11-pi-candidate2-offline/`. 아래 과거 원문은 작성 당시 이력이다.

이번 결정: 기존 분석4절의 연속 가중치/지수 감소를 한 정책으로 구현한다. C2에만 명시적4계수와 schema2를 사용하며 common 비교에서 metadata 버전만 정규화한다. session candidate2도 기존 Baseline gate를 거친다. 후보의 자동 기본값 승격은 없다. V1은 동결, V2를 활성 재개 문서로 운영한다.

---

# 2026-10-11 최신 — 직선 PI 추종오차 분석·차기 정책 설계 완료

저장 baseline-05/candidate-05의1,119개 명령(stamp 포함)을 기존 Controller로 차이0 재현했다. 직접 기록과 재구성 P/I를 구분한다. 최초 해제4.50초에는 이미 GT21.278332km/h였다. I1.800760 해제로 PI가 동일 입력의+.195756(throttle)에서−.128381(brake)로 바뀐다. 이후 재축적·재해제8.65/12.60초가 확인됐다. 의미 있는 전환5회 전체를 분석했으며4.95초 throttle.002003의 strict전환은 기존.01기준에서 제외되는 이유도 남겼다.

시간창 도달후10.5초 중 목표미달7.00→9.05초. GT MAE의 초과구간기여−.327675보다 미달기여+.768555가 커서 총+.440880 악화됐다. ±.5km/h 누적체류는.25→.45초로 소폭 개선됐으나1초정착은 둘 다없다. 모든 안정성지표가 악화됐다고 단정하지 않는다. 센서구간평균과 급격한GT변화가 확인됐으며 엔진/기어·액추에이터 지연의 독립 기여는 미확정이다.

추천1개: 목표 접근·상승 추세에서 양의 적분 유입을 억제하고 잔량을 연속 감소시키는 opt-in 정책. 수학적 설계만 작성했으며 새 정책 구현·파라미터/Kp/Ki튜닝·새속도궤적 검증은 없다.20km/h 기존기준 우선 통과 후25→30→35 단계별 기준을 사전 확정한다.35도달·안정성 NOT_VERIFIED.

분석 무결성/오차기여8개 재합성 일치, 국소6검사PASS·exit0. CARLA서버/Client/RPC/주행·모델추론·설치·Git변경명령·Notion0. 기존소스/설정/평가기/raw 보존, 상태문서는 원문 바이트를 보존해 누적한다. 기본Baseline/후보1미채택·성능FAIL/양쪽기능PASS, Urban후보종합D, Overshoot·ROI OPEN, M3전체/M4/M5미완료 유지. remote main NOT_VERIFIED.

보고서: docs/M3_PI_TRACKING_CAUSE_AND_NEXT_POLICY_2026-10-11.md. 분석·CSV·그래프·검사·보존근거: results/analysis/2026-10-11-pi-tracking-cause/.

설계 제안(구현 결정 아님): 목표하향/히스테리시스/새feedforward를 묶지 않고 접근 추세의 연속적 적분억제 하나를 우선 검토한다. 상승률은센서입력으로 적분가중치에만 사용하고GT·새미분출력은 사용하지 않는다. 파라미터4개는후속오프라인단계에서고정,35기준은별도확정한다.

---

# 2026-10-11 최신 — 직선 PI 실제 비교 확보 / 후보 성능 FAIL

**VALID_COMPARISON / Baseline·Candidate FUNCTIONAL_PASS / CANDIDATE_FAIL / SERVER_EXIT_PASS.** 실행 보조 연결을 수정하고 유효한 baseline-05/candidate-05 한 쌍을 확보했다. 종료 조건 A에 따라 추가 실행 없이 종료한다.

15초 GT 최고속도 22.165569→21.827316km/h, GT >20 지속시간 3.500000→1.450000초로 줄었고 최초 목표 도달은 모두4.5초다. 목표 도달 이후 공간·시간×센서·GT×MAE·RMSE 8개 비교는 모두 악화됐다. 15초 GT 추종 MAE1.454916→1.895795 / RMSE1.554276→2.096513km/h, 의미 있는 가속·제동 전환0→5, 센서 목표 경계 통과13→6이다. 후보는 최고21km/h·시간창초과1초·경계2회 기준 일부와 추종8개 기준에 실패했다. 기본 Controller Baseline/후보 미채택 유지, 한 쌍으로 통계적 강건성 주장 없음.

서버3/4회, Runner2/4회(Baseline1/Candidate1), 확인된 인프라 재시도1, 성능 재시도0, 강제종료0. 첫 baseline-04는 새 창 helper의 로컬/UTC 시각 비교 오류로 주행 전 차단됐다. 정확한 소유권 확인과 WM_CLOSE로 정상 종료한 뒤 UTC 비교를 수정하고18PASS/0FAIL/0ERROR/0SKIP·exit0을 확인했다. 두 실제 주행은 동일 frozen312소스를 사용했다. 각 Runner/서버/supervisor exit0, 마지막 관련 프로세스·포트0.

두 실행 collision/controlINVALID/ABORT/SAFETY_STOP 각0, 명령 Baseline549/549/549·Candidate570/570/570, 차체최소여유 각1.076416m. 종점 센서/GT거리 약0.248262/0.248739m, 속도0/0m/s를21표본1.000000015초 유지, cleanup/복원PASS. 실제 주행화면·sparseRGB·로그 연결 보존, 전체영상이라고 주장하지 않는다.

추가: scripts/invoke_m3_pi_session.ps1, scripts/m3_pi_session.py, scripts/m3_pi_window.ps1, tests/test_m3_pi_session.py. 기존308소스·설정·평가기·테스트 불변. 초기 import ERROR와 exit전달 FAIL, 첫actual 창오류 원본·수정 전 소스·재시도 결정을 보존했다. 상태문서5개는 종료 시 누적, 과거 원문 바이트 보존. HEAD main/8f9914a86d1f831563b457260b7f434609dbcb03 유지; remote main NOT_VERIFIED. Git변경명령·설치·보안변경·튜닝·Notion 없음.

과거 Urban Baseline Endpoint PASS, Candidate Urban 기능PASS/공식성능NOT_EVALUATED/종합D 및 pair-01/02/03 차단 원본은 그대로다. Overshoot·ROI OPEN, Curve Lead RESEARCH/PAUSED, M3 전체·M4/M5 미완료 유지.

보고서: docs/M3_PI_STRAIGHT_SESSION_REPAIR_ACTUAL_2026-10-11.md. 근거: results/m3/m3pi-20261011-straight-pair-04-checks/ 및 baseline-05/candidate-05 raw·checks·server, results/analysis/2026-10-11-pi-session-repair/. 최종 보존 대조: 해당 analysis의 preservation-after.json.

설계 결정: 실행 메타데이터 전달과 현재 gate 소비를 상위 보조 도구에 한정한다. 날짜 신원 비교는 UTC로 정규화하고 콘솔 출력과 종료 코드를 분리한다. Baseline overshoot는 유효 비교 차단 조건으로 삼지 않되 자료·주행·정리 실패는 Candidate를 차단한다. 성능 FAIL을 기능/서버 PASS와 분리하며 후보 기본값 채택은 하지 않는다.

아래는 이번 작업 이전 원문을 그대로 보존한 이력이다.

---

# 2026-10-11 최신 — 직선 PI pair-03 사전검사 차단 / 서버 미시작

**BLOCKED_PRECHECK / NOT_EXERCISED / NOT_RUN.** 이번 서버·준비 호출부/관찰기·Client/RPC·Baseline/Candidate Runner/주행·actor/tick·재시도는 각각 0회다. 이번 관찰 준비 답변은 받았으며 사용자 미응답으로 멈춘 것이 아니다.

소스·설정·스크립트·테스트 308개와 고정 준비 호출 템플릿, 직전 산출물 manifest 1,242개가 모두 일치했다. 그러나 기존 pair-02 supervisor/owned_window/runner_console/invoke_once는 -02 경로가 코드에 고정돼 있고, server_precheck도 과거 준비 결과 경로를 읽는다. 새 -03의 감독·정상 종료·RPC/콘솔 전체 연결은 고정되지 않았다. 직전 오프라인 검증은 준비 호출 경계의 검증이며 전체 실행 생명주기 완료로 확대하지 않는다.

사용자 승인문 2·13·15절의 미검증 변경 시 시작 금지와 새 helper 작성/수정 금지에 따라 **서버 시작 전에 중단**했다. 준비 caller/observer 자체의 새 실패나 RPC timeout/PI 오류가 아니다. 즉석 경로 치환·보조 코드 작성·준비 관찰 재호출 없이 실제 파일/계약을 조사했다. 기존 124 PASS와 Launcher 26 assertions는 과거 오프라인 결과이고 이번 재실행은 없다.

Windows 호스트 사전 OS 조회에서 관련 프로세스 0/포트 2000–2002 비점유, 기존 Python 3.12.14 64bit/설치 CARLA 메타데이터 0.9.16/PowerShell 7.6.5를 확인했다. 초기 제한 셸 CIM 접근 오류와 호스트 읽기 성공을 분리 기록했다. carla import/RPC 0. 실제 창·센서·속도·평가창·Endpoint/cleanup은 NOT_EXERCISED이며 서버/Runner exit는 미생성으로 해당 없음이다.

시작 main/8f9914a86d1f831563b457260b7f434609dbcb03, modified 12/untracked 파일 131/staged 0/lock 0. Git 가시 650개·선정 근거 1,807개·소스 308개를 고정했고 변경은 신규 보고서와 상태문서 5개 누적 및 새 감사 자료뿐이다. 문서의 이전 전체 바이트·기존 FAIL/PASS/result는 보존한다. 최종 수치는 새 preservation-after.json에 기록한다.

과거 pair-01/02 BLOCKED, RPC 진단 PASS, Urban Baseline Endpoint PASS, Urban Candidate 기능 PASS/성능 NOT_EVALUATED/종합 D를 유지한다. 기본 Controller Baseline/후보 미채택, Overshoot·ROI OPEN, Curve Lead RESEARCH/PAUSED, M3 전체/M4/M5 미완료, remote main NOT_VERIFIED다. 코드/설정/테스트/helper·Git 이력·설치·시스템·Notion 변경 0.

**다음 한 가지 제안:** 과거 helper 원본을 보존하고 Run ID/경로 입력과 새 준비 gate 소비를 연결한 전체 생명주기 호출을 오프라인 구현·통합검증한다. 현재는 제안뿐이며 미구현·미승인이다. 추가 actual이나 튜닝을 시작하지 않는다.

보고서: `docs/M3_PI_STRAIGHT_ACTUAL_PAIR_03_2026-10-11.md`. 근거: `results/m3/m3pi-20261011-straight-pair-03-checks/`. 아래 과거 원문은 전체 바이트를 보존한다.

---

이번 결정은 실행 경계 누락에 따른 중단 기록이며 Core 범위·제어 정책·평가 기준의 설계 변경을 채택한 것이 아니다.

# 2026-10-11 최신 — 준비 관찰기 실제 호출 경계 오프라인 검증 A

**A — OFFLINE ACTUAL INVOCATION PATH VERIFIED.** 실제 pair-02 호출 명령을 기록에서 확보하여 수정 전 오류를 재현했다. 독립 pwsh -NoProfile -File은 PASS였고, 실제 상위 구조의 & observer.ps1은 Write-M3NewJson 오류를 재현했다. 진단 복사본에서 함수가 이미 정의되어 있어도 closure 안에서는 Get-M3LiveSnapshot 조회가 먼저 실패하고 실패 저장의 Write-M3NewJson 조회가 다시 실패함을 확인했다. 과거 actual 최초 예외는 저장되지 않아 PRIMARY_ERROR_NOT_RECOVERABLE로 유지한다.

신규 scripts/invoke_m3_pi_preparation.ps1이 독립 PowerShell -File 실행과 인자 전달, stdout/stderr·exit 수집, JSON 파싱 및 준비 게이트를 담당한다. observer는 최초 오류를 저장 전에 stderr로 보존하고 2차 기록 오류를 분리하도록 catch만 보강했다. 포트 enum·PID·신원·fatal/crash·240/300초·Live OS 수집 및 제어·설정·평가기·launcher 정책은 변경하지 않았다. 부모 안에서 observer를 직접 &로 호출하지 않는다.

이번 최종 고유 검사 **124 PASS / FAIL·ERROR·SKIP 각 0 / exit 0**: 신규 통합 32 + 확정 명령 전체 1 + 기존 관찰기 66 + 관련 연결 25. 별도 launcher 1 script/26 assertions PASS는 합산하지 않는다. 첫 통합 26 PASS/6 FAIL은 테스트 명령 인용 오류·메타데이터 안전검사 오탐이며 당시 소스와 로그를 보존하고 테스트만 수정했다. 과거 553개는 재실행하지 않았다.

저장 OS 관측의 244.2390523초 준비 판정을 상위 gate.json까지 확인했으며 새 서버 성공이 아니다. Live 분기는 OS 읽기·시계 대역을 둔 격리 복사본으로 검사했다. 이번 서버·Client·RPC·actor·tick·주행·추론 각각 0회. 과거 pair-02 BLOCKED_PRECHECK/NOT_EXERCISED/NOT_RUN/SERVER_EXIT_PASS는 그대로다.

정확한 다음 호출 명령·SHA256·cwd·로그·게이트·검사 ID는 results/analysis/2026-10-11-pi-preparation-invocation-offline/next-actual-invocation-verified.json 및 .ps1.txt에 고정했다. 신규 Baseline/Candidate -03 경로 충돌 없음 확인. 템플릿은 실행 승인이 아니며 실제 시작 전 소스/경로와 사용자 준비를 재확인한다. 실제 상위 명령도 임의로 간소화하지 않는다.

기본 Controller Baseline/후보 미채택, 기존 Urban Baseline Endpoint actual PASS, Candidate Urban 기능 PASS/공식 성능 NOT_EVALUATED/종합 D, Overshoot·ROI OPEN, Curve Lead RESEARCH/PAUSED, M3 전체·M4/M5 미완료 유지. 원격 main NOT_VERIFIED, OneDrive Cloud OUT_OF_SCOPE. 기존 원문·실패 폴더 보존, Git 변경 명령·설치·시스템 변경 없음.

보고서: docs/M3_PI_STRAIGHT_PREPARATION_INVOCATION_OFFLINE_2026-10-11.md. 근거: results/analysis/2026-10-11-pi-preparation-invocation-offline/. 시작 HEAD main/8f9914a86d1f831563b457260b7f434609dbcb03, modified 12/untracked 128/staged 0/lock 0. 최종 보존 대조는 preservation-after.json에 기록한다. 아래 과거 원문을 전체 바이트로 보존한다.

결정: closure 내부 함수를 전역에 임시 주입하거나 전체 구조를 재설계하지 않고 검증된 독립 프로세스 호출 경계를 고정한다. 오류 기록 실패는 최초 예외와 별도 보존한다. 동일 파일 해시만으로 호출 문맥 검증을 대신하지 않는다. 준비 정책·제어·평가기준 변경 없음.

---

# 2026-10-11 최신 — 준비 관찰기 반영 actual pair-02 / 호출 오류로 BLOCKED_PRECHECK

**서버 1회 / 준비 관찰기 LIVE 1회(exit 1) / 실제 Client·RPC·Runner·actor·tick·Baseline/Candidate 주행 각각 0회.** 검증된 scripts/observe_m3_pi_preparation.ps1을 사용했으나 Write-M3NewJson 함수를 찾지 못하는 오류로 중단했다. Codex가 검증된 독립 pwsh -File 대신 현재 PowerShell 안에서 & script.ps1으로 호출한 차이를 확인했다. 파일 해시뿐 아니라 실제 호출 문맥까지 일치시키지 못한 실행 연결 문제다. 호출 범위와 오류의 인과관계, 저장 실패 이전의 최초 예외는 추가 오프라인 재현이 필요하다. RPC timeout/서버 기동 실패/PI 오류로 분류하지 않는다.

준비 조건을 우회하거나 수정·재시도하지 않았다. 소유 서버 PID 14512 / Supervisor 25348, 생성 UTC 11:42:03.2519712Z. 실패 후 최초 기록된 LISTEN은 11:42:43.1833061Z(생성 후 약 39.9313초)이며 실제 포트 개방 순간을 의미하지 않는다. 240초 준비 관찰 미완료, 실제 지도·차체·센서 READY·주행 기능 NOT_EXERCISED. 원본 준비 폴더에 관측 JSON이 없으며 stderr와 외부 종료 코드 1을 보존했다.

WM_CLOSE 1회 / 강제종료 0 / 자동재시도 0. 서버 exit 0, Supervisor exit 0, 종료 후 관련 프로세스 0·포트 0 확인. **실험 유효성 BLOCKED_PRECHECK / 기능 NOT_EXERCISED / 후보 성능 NOT_RUN / 서버 SERVER_EXIT_PASS.** Candidate는 NOT_RUN_BASELINE_GATE_FAILED다. 속도·도달시간·오차·진동·종점 및 세 평가창의 실제 자료가 없어 평가기/비교 그래프를 생성하지 않았다.

시작 main/8f9914a86d1f831563b457260b7f434609dbcb03, modified 12/untracked 127/staged 0/lock 0. 최종 검증 소스·설정·스크립트·테스트 306개 일치와 새 helper manifest를 확인했다. 기존 제어·설정·평가기·launcher 변경 없음. 이전 91개/553개 PASS와 과거 actual 원본은 보존하고 이번 LIVE 호출 성공으로 확대하지 않는다. 최종 보존 대조는 새 pair-02-checks/preservation-after.json에 있다.

Controller 기본 Baseline/후보 미채택, 기존 Urban Baseline Endpoint actual PASS, Candidate Urban 기능 PASS/성능 NOT_EVALUATED/종합 D 유지. Overshoot·ROI OPEN, Curve Lead RESEARCH/PAUSED, M3 전체·M4/M5 미완료, 원격 main NOT_VERIFIED, OneDrive Cloud OUT_OF_SCOPE. Git 변경 명령·설치·튜닝·Notion 갱신 없음.

보고서: `docs/M3_PI_STRAIGHT_ACTUAL_PAIR_RETRY_2026-10-11.md`. 근거: `results/m3/m3pi-20261011-straight-pair-02-checks/`, `m3pi-20261011-straight-baseline-02-checks/`, `m3pi-20261011-straight-baseline-02-server/`, `m3pi-20261011-straight-candidate-02-checks/`. 아래 과거 원문은 전체 바이트를 유지한다.

판정 결정: 준비 관찰의 함수 조회 실패는 BLOCKED_PRECHECK이며 후보 성능 FAIL이 아니다. 과거 오프라인 Replay PASS를 이번 LIVE 성공으로 대신하지 않는다. 실제 도구 호출 전체를 검증·고정하는 오프라인 작업을 우선 제안한다. 제어·평가기준·서버 설정 변경 결정 없음.

---

# 2026-10-11 최신 — 준비 관찰기 정규화 수정 / A OFFLINE PREPARATION OBSERVER FIX VERIFIED

저장 OS State=2(System.Int64)를 문자열 Listen과 비교한 원본 오류를 재현했다. 실제 TCP enum 메타데이터로 정규화하는 재사용 코드 `scripts/observe_m3_pi_preparation.ps1`와 신규 검사 `tests/test_m3_pi_preparation.ps1`를 추가했다. 과거 results 안의 start_session.ps1/os_check.ps1은 수정하지 않았다. 원본값과 정규화 결과를 함께 남기고 포트·PID·프로세스 신원·fatal/crash·240/300초 정책을 유지한다.

최종 신규 고유 66개 + 관련 연결 회귀 고유 25개 = 91개 PASS, FAIL/ERROR/SKIP 각 0, 두 프로세스 exit 0. 기존 launcher 1개 스크립트의 assertion 26개 PASS/exit 0은 합계에 더하지 않는다. 초기 재현 추출/테스트 ID/명령 경로 오류 로그도 보존했다. 이전 553개 PASS는 역사적 결과이며 이번에 재실행하지 않았다.

저장 19개 생명주기 관측을 검사했고 실제 공유 루프·CLI Replay는 startup 관측 13개에서 서버 생성 후 244.2390523초에 SERVER_PROCESS_READY_FOR_RPC_PROBE/exit 0을 반환했다. 최초 기록된 LISTEN은 생성 후 20.9641708초이며 정확한 포트 개방 순간으로 해석하지 않는다. PORT_LISTEN_CONFIRMED와 준비 완료, 실제 RPC_VERIFIED는 별개다. 이번 RpcStatus는 NOT_VERIFIED다.

이번 서버 시작·실제 Client·RPC·actor·tick·주행 각각 0회. 이전 파일럿 BLOCKED_PRECHECK/NOT_RUN과 관찰기 exit 1, 서버 정상 종료 원본을 보존한다. 기존 Endpoint actual PASS, Candidate Urban 기능 PASS/성능 NOT_EVALUATED/종합 D, 이전 RPC PASS 및 이전 실패는 변경하지 않는다. Controller 기본 Baseline/후보 미채택, Overshoot·ROI OPEN, Curve Lead RESEARCH/PAUSED, M3 전체·M4/M5 미완료 유지. 원격 main NOT_VERIFIED.

보고서: `docs/M3_PI_STRAIGHT_PREPARATION_OBSERVER_OFFLINE_2026-10-11.md`. 근거: `results/analysis/2026-10-11-pi-preparation-observer-offline/`. 시작 HEAD main/8f9914a86d1f831563b457260b7f434609dbcb03, modified 12/untracked 124/staged 0/lock 0. 최종 변경·해시 대조는 해당 근거의 preservation-after.json에 기록한다. 아래 과거 원문은 바이트 단위로 보존한다.

결정: 증거 디렉터리의 일회성 오류 스크립트를 수정하지 않고 scripts/에 재사용 관찰 경계를 둔다. 실제 enum 대응으로 JSON 상태를 정규화하며 원본/정규화 값을 분리 기록한다. Replay와 Live는 동일 관찰 루프를 사용하고 서버 시작·RPC·종료는 이 도구의 책임에 포함하지 않는다. 준비 완료는 RPC 검증이 아니며 알 수 없는 상태·소유권·저장 실패는 차단한다. 제어·평가·관찰 시간 정책 변경 없음.

---

# 2026-10-11 최신 — 연결 수정 반영 파일럿: 준비 관찰 보조 코드 오류 / BLOCKED_PRECHECK·NOT_RUN

**서버1회 / Baseline0회 / Candidate0회 / 실제Client·RPC·actor·tick·주행 각각0. 자동재시도0.** 이번 actual 승인을 받고 새 소스304개 manifest와 환경을 대조한 뒤 Baseline용 서버를 시작했지만, Codex가 이번에 작성한 준비 관찰 보조 스크립트의 자료형 비교 오류로 실행 전 중단했다. 직접 원인은 CONFIRMED_EXECUTION_HELPER_PORT_STATE_SERIALIZATION_MISMATCH다.

포트는 실제로 생성 후20.964초부터 PID27432 소유 LISTEN이었다. OS JSON의 State=숫자2를 관찰기가 문자열 Listen과 비교해 ready=False로 잘못 처리했다. “포트가 열리지 않았다”는 진행 안내는 오류였으며 사용자에게 정정했다. 새 CARLA RPC timeout이나 Runner/PI 실패가 아니다. 저장 원본·열거형 확인으로 원인을 검증했고 실패 코드를 고쳐 재시도하거나 과거 판정을 PASS로 바꾸지 않았다.

준비 관찰은 300초 한도 도달로 exit1. 기존 WM_CLOSE 정상 종료1회 후 서버 exit0 / Supervisor exit0 / 관련 프로세스0 / 포트해제를 확인했다. 강제종료0. 실제 지도·차체·센서READY·제어·평가창·종점은 NOT_EXERCISED이며 서버 정상 종료를 기능 PASS로 대신하지 않는다. Candidate는 CANDIDATE_NOT_RUN_BASELINE_GATE_FAILED, 후보 성능 NOT_RUN. 속도·추종 수치나 비교 그래프는 자료가 없어 생성하지 않았다.

기존 생산 소스·설정·테스트304개, 기준·평가기 해시 유지. 과거553개 PASS는 저장 검증이며 이번 신규 PowerShell 관찰기까지 검증했다는 뜻이 아니다. 이전10/11 RPC PASS·E/NOT_RUN·오프라인A,10/10 RPC timeout,Endpoint PASS,Candidate Urban 기능PASS/성능NOT_EVALUATED/종합D 보존. 과거 RPC timeout 직접원인 NOT_CONFIRMED. Controller기본Baseline/후보미채택, Overshoot·ROI OPEN, Curve Lead RESEARCH/PAUSED, M3전체·M4/M5미완료, 원격main NOT_VERIFIED 유지.

보고서: `docs/M3_PI_STRAIGHT_ACTUAL_PAIR_2026-10-11.md`. 근거: `results/m3/m3pi-20261011-straight-pair-01-checks/` 및 `straight-baseline-01-checks/`, `straight-baseline-01-server/`, `straight-candidate-01-checks/`. 시작 main/8f9914a86d1f831563b457260b7f434609dbcb03, modified12/untracked123/staged0/lock0. 과거 원문은 아래에 그대로 보존한다.

판정 결정: 이번 준비 관찰 오류를 CARLA RPC 장애나 PI 성능 FAIL로 분류하지 않는다. 생산 연결코드는 실제로 실행하지 않았으므로 오프라인A를 실서버 PASS로 확대하지 않는다. 재시도·두번째 서버·튜닝은 하지 않고 저장 OS 입력의 오프라인 회귀검증을 다음 단일 작업으로 제안한다.

---

# 2026-10-11 최신 — 직선 PI 연결 인자 오프라인 검증 A / actual NOT_RUN

**A — OFFLINE CONNECTION WIRING VERIFIED.** 새 승인 범위인 오프라인 수정·회귀검증만 수행했다. `--host`, `--port`, `--connect-timeout` 전체 지정/전체 생략을 지원하고, 같은 설정을 pre snapshot → 상속된 Adapter.connect → post snapshot에 전달한다. 공용 SessionObserver에 port/RPC timeout opt-in만 추가했다. 옵션 생략 시 기존 localhost:2000, snapshot 상한30초 / connect10초, 호출 순서와 예외 처리 유지. CarlaAdapter.connect·Controller·JSON·신호·센서·tick·cleanup 시간제한은 불변이다.

기존 직선35 PASS 후 신규25 검사에서 테스트의 잘못된 로그 키 참조로 ERROR1/exit1을 발견했다. `motion_target`을 실제 `target`으로 고친 뒤 신규25 PASS/exit0, 기존 회귀528 PASS/exit0. 고유 **553 PASS / FAIL0 / ERROR0 / SKIP0**이며 35개 중복 및 반복 실행을 합산하지 않았다. 첫 오류 로그 보존. Baseline 저장167개 명령/timestamp 재현 PASS, 두 JSON 차이는 적분정책 하나, 기준·평가기 SHA256 불변이다. 이번 결과는 합성 입력/외부 경계 대역의 오프라인 검증이며 속도 개선이나 실서버 연결 성공이 아니다.

생산 코드 수정은 `scripts/run_m3_pi_straight.py`, `src/autonomy/adapters/m1_session_adapter.py` 두 파일, 신규 테스트는 `tests/test_m3_pi_connection.py`다. 명시적 모드의 요청값·전달값·관측 적용값·adapter 보고 endpoint를 구분하고 실제 네트워크 검증은 NOT_VERIFIED로 둔다. pre 실패의 post 미실행 사유와 connect/prepare/주행/cleanup/저장/post 예외를 보존하며 주소 우회 재시도는 없다.

서버/실제Client/실제RPC/actor/tick/주행 각각0. Git stage/commit/push 등·설치·튜닝·추론·Notion·OneDrive 설정 변경0. HEAD main/8f9914a86d1f831563b457260b7f434609dbcb03, 원격main NOT_VERIFIED 유지. 과거10/11 RPC PASS와 E·NOT_RUN,10/10 timeout,Endpoint actual PASS,Candidate Urban 기능PASS/성능NOT_EVALUATED/종합D 보존. 기본Baseline/후보미채택, Overshoot·ROI OPEN, Curve Lead RESEARCH/PAUSED, M3전체·M4·M5미완료 유지.

보고서: `docs/M3_PI_STRAIGHT_CONNECTION_OFFLINE_2026-10-11.md`. 새근거: `results/analysis/2026-10-11-pi-straight-connection-offline/`의 before/backup/시험로그/verification-summary/preservation-after/output-manifest. 기존 원문은 아래에 그대로 보존한다.

설계 결정: JSON에 통신 키를 넣지 않고 CLI opt-in을 사용한다. 공개 connect 인터페이스를 재사용한다. SessionObserver 기본 port2000/timeout30 및 전체60초 한도를 유지하며 실제 적용 timeout 목록을 별도 기록한다. 기본 runner 결과 형식은 유지하고 명시적 모드에만 연결 영수증을 추가한다. 광범위 공용 리팩터링과 런타임 Client 교체는 사용하지 않는다.

---

# 2026-10-11 최신 — 직선 actual 승인 후 정적 사전검사 차단 / E·NOT_RUN

**E — BLOCKED_PRECHECK / NOT_RUN.** 사용자가 Baseline1회→유효성/안전/정리 게이트 통과 시 Candidate1회, 서버최대2개를 새로 승인했으나, 시작 전 연결 계약 대조에서 차단했다. 이번 서버/Client/RPC/runner/actor/tick/실제주행은 각각0회다. Candidate는 CANDIDATE_NOT_RUN_BASELINE_GATE_FAILED이며 이유는 Baseline 실행 전 공통사전검사 차단이다. 실제 안전·기능 FAIL이나 새RPC timeout으로 분류하지 않는다.

승인 조건은 Windows호스트의 127.0.0.1:2000/timeout30초다. 실제 runner의 pre/post snapshot은 localhost 고정(50/126행), adapter는 a.connect() 무인자(53행)여서 상속된 CarlaAdapter.connect의 localhost:2000/10초를 사용한다. CLI는 config/output/actual-authorized만 있고 JSON에 연결키가 없으며 미정의키를 거부한다. 기존 보조 실행기도 이를 바꾸지 않는다. localhost와127.0.0.1의 동등성을 가정하거나 factory/monkey patch로 몰래 변경하지 않았다.

사용자 승인문3절의 “코드·설정 변경이 필요한 경우, 승인 없이 수정하지 말고 BLOCKED_PRECHECK로 보고” 조건을 적용했다. 서버OS/240초관측/LIVE_PRECHECK·센서READY·화면준비·actual은 진행하지 않았다. 사용자 관찰준비도 요청하지 않았다. 실제 성능자료가 없어 그래프/속도/오차/종점 성공을 만들지 않았다.

최종 오프라인 tests-04-final/result.json에 기록된 source/config/script/test303개와 현재 SHA256은 전부 일치한다. 과거35PASS/exit0는 저장결과 확인이며 이번재실행이 아니다. 두 JSON의 값 차이는 controller_integral_policy 하나다. 기준파일SHA bbad24ab2ce7c10f1e18209a46d4fa58489802ed824f411292f96cf84752535c, 평가기SHA 51b740f2034dc2e4d6132da5f5f99484e3760e7d16d4e10fe8d142bee9f90d92 유지.

10/11 RPC_READ_ONLY_PASS/SERVER_EXIT_PASS는 유지하며 근본원인은 NOT_CONFIRMED다. 과거10/10 직선실패원본, Baseline Endpoint PASS, Candidate Urban 기능PASS/공식성능NOT_EVALUATED/종합D 보존. 기본Controller Baseline/후보미채택, Overshoot·ROI OPEN, Curve Lead RESEARCH/PAUSED, M3전체·M4·M5미완료, 원격main NOT_VERIFIED, OneDrive클라우드 OUT_OF_SCOPE 유지.

시작HEAD main/8f9914a86d1f831563b457260b7f434609dbcb03, modified11/untracked120/staged0/lock0. Git가시639파일·소스303개·선정증거192개 대조와 문서5개 이전바이트 보존을 수행한다. 새근거는 results/m3/m3pi-20261011-straight-pilot-checks/에만 기록하며 actual/server폴더는 만들지 않았다. 코드/설정/기존테스트 변경0, 설치/튜닝/Git변경명령/Notion0.

[연결 차단 근거·미실행 항목·파일 보존·최소 수정안](M3_PI_STRAIGHT_ACTUAL_PILOT_2026-10-11.md)

**다음 행동 하나:** 직선 runner에 명시적 host/port/connect timeout 전달과 전후 snapshot 동일host 사용을 위한 최소 오프라인 수정·회귀검증만 승인할지 검토한다. 공용 기본값·cleanup/tick timeout·제어/센서/평가기준을 유지하는 구체안은 보고서7절에 있다. 현재 미승인으로 수정하지 않았으며, 수정 후 actual도 새 소스해시와 함께 다시 확인받는다. 추가실행 없이 멈춘다.

---

# 2026-10-11 최신 — 단일 버전 RPC A: 읽기 전용 PASS / 서버 정상 종료

**RPC_READ_ONLY_PASS / SERVER_EXIT_PASS.** 새 사용자 승인에 따라 m3rpc-20261011-version-only-01 전용 서버1회·Client1회·get_server_version1회만 수행했다. 차량/센서생성0, tick0, 실제주행0, 자동재시도0. 과거 RPC timeout 직접 원인은 NOT_CONFIRMED, 재발방지 NOT_VERIFIED이며 이번 조건의 연결 확인과 구분한다.

Windows호스트 D:/CARLA/client-check/Scripts/python.exe, Python3.12.14 64bit, 실제 carla 경로 D:/CARLA/client-check/Lib/site-packages/carla/__init__.py. 기존 Default launcher/CaptureLogs 고정, 서버·검사 동일호스트 실행문맥, 127.0.0.1:2000/timeout30초. 서버PID17376/생성UTC03:49:32.2885748, Supervisor24172, 생성후241.505906초에 요청하여 client/server0.9.16 응답. 포트2000 최초관측은 생성후11.589752초이며 정확한 Listen 전환시각은 아니다. OS타임라인48개·fatal/GPU패턴0·기존CrashContext메타정보동일.

원본 monotonic 응답시간0.0초는 GetTickCount64 해상도15.625ms의 한계이며 지연0을 뜻하지 않는다. UTC기록간격3.001ms에는 파일쓰기/처리가 포함되므로 순수RPC시간으로 제시하지 않는다. 수치보정을 위해 재호출하지 않았다. 과거 실패와 주소·실행문맥·대기조건이 동시에 달라 직접 원인을 확정하지 않았다. 공용소스·설정·제어정책 변경0.

소유신원 재확인 뒤 WM_CLOSE1회, 서버EXIT_OBSERVED/ExitCode0, Supervisor/Client프로세스exit0, 03:53:37.3051100UTC 관련프로세스0/포트2000–2002해제 확인. 강제종료0. 지도조회/변경·world API·actor·TrafficManager·실제주행은 하지 않았다. RPC PASS를 센서READY/Endpoint/PI성능 PASS로 확대하지 않는다.

Baseline Endpoint actual PASS, Candidate Urban 기능PASS/공식성능NOT_EVALUATED/종합D, 기존직선파일럿BLOCKED_PRECHECK/NOT_RUN 및 Baseline·Candidate actual각0회 유지. 기본Controller Baseline/후보미채택, Overshoot·신호ROI OPEN ISSUE, Curve Lead RESEARCH/PAUSED, M3전체·M4·M5미완료. GitHub원격main NOT_VERIFIED, OneDrive클라우드 OUT_OF_SCOPE.

시작HEAD main/8f9914a86d1f831563b457260b7f434609dbcb03, modified11/untracked119/staged0/lock0. 기존Git가시638개·source/config/script/test303개·선정증거143개를 시작해시와 대조한다. 문서5개의 이전바이트를 보존하며 새 결과만 누적한다. 실제시험원본/과거PASS·FAIL은 변경하지 않는다. 새진단 전용스크립트는 results/diagnostics/m3rpc-20261011-version-only-01-checks/ 안에만 있으며 기존테스트재실행·설치·튜닝·Git stage/commit/push·Notion0.

[단일 요청·실행환경·시각·원인등급·종료·보존 결과](M3_PI_STRAIGHT_RPC_DIAGNOSTIC_RESULT_2026-10-11.md)

**다음 행동 하나:** 새 공통 사전검사와 직선 Baseline1회→안전/자료조건 충족 시 Candidate1회의 최대한쌍 actual 파일럿을 별도로 승인할지 검토한다. 실제지도/차체/physics/센서READY/초기조건/관찰준비/단일tick/정리 검증과 기존고정평가기준을 유지해야 한다. 이번승인으로 주행을 시작하지 않으며 자동후속작업 없이 멈춘다.

---

# 2026-10-10 직선 PI 파일럿 사전검사 중단 — BLOCKED_PRECHECK / NOT_RUN

이번 최대 Baseline 1회 + Candidate 1회 승인은 공통 검사에서 중단했다. **Baseline 실제 주행 0회 / Candidate 실제 주행 0회**다. 준비용 전용 CARLA 서버 1회 시작 후 첫 `get_server_version()`에서 30초 RPC timeout(exit 1)이 발생했다. 차량·센서 생성/지도 변경/world.tick/runner/양의 throttle은 0회다. Candidate는 `NOT_RUN_BASELINE_GATE_FAILED`, 후보 성능은 NOT_RUN이다. 원인은 NOT_CONFIRMED이며 서버와 검사기의 실행 환경 차이를 우선 진단해야 한다.

303개 소스·설정·테스트 SHA256이 최종 오프라인 검사와 일치하고 설정 차이는 적분 정책 하나다. 기존 528개 고유 테스트 범위/최종35 PASS/저장167명령 회귀는 이전 오프라인 근거이며 이번 재실행이 아니다. 실제 차체·physics·센서 READY·초기조건과 고정 평가창은 미검증/미실행으로 유지한다.

서버 PID8984를 실행파일·생성시각·포트 소유권으로 확인하고 WM_CLOSE 1회로 정상 종료했다. 서버 exit0, 관련 프로세스0/포트 해제 확인. 강제종료·재시도·추가 주행 없음. `src/scripts/config/tests` 변경0, 기존 근거/미커밋 작업/과거 판정 보존. HEAD main `8f9914a86d1f831563b457260b7f434609dbcb03`; 원격 main NOT_VERIFIED, OneDrive OUT_OF_SCOPE.

10/10 Baseline Endpoint PASS와 후보 Urban 기능 PASS/공식 성능 NOT_EVALUATED/종합D를 유지한다. 기본 Controller는 Baseline, Overshoot/신호 ROI OPEN, 곡선 lead RESEARCH/PAUSED, M3 전체·M4·M5 미완료다. 속도·추종·제동 개선 효과에 대한 새 실측 결론은 없다.

**다음 행동 하나:** 차량 주행 없이 새 소유 서버1회 + 동일 호스트 실행 환경에서 읽기 전용 localhost RPC 진단1회 + 정상 종료만 승인할지 검토한다. 자동 반복·설치·제어 수정은 포함하지 않는다. 진단 뒤 직선 주행 재개는 별도 확인한다. 현재 승인으로 자동 재개하지 않는다.

상세: [신규 보고서](M3_PI_STRAIGHT_PILOT_2026-10-10.md). 증거: `results/m3/m3pi-20261010-straight-pilot-checks/final-assessment.json`, `preservation-after.json`; 형식은 새 직선 파일럿 판정이며 과거 Urban 재판정이 아니다.

---

# 결정 이력 (기존 기록을 삭제하지 않고 누적)

## 2026-09-22 — M3-B3B0 detector 후보 추천 / 설치 미실행

완성 가능성·라이선스·의존성·디버깅을 비교하여 Primary RF-DETR Nano(rfdetr1.10.1 검토 기준), Fallback torchvision SSDLite320 MobileNetV3 Large COCO_V1을 추천한다. RF Nano의 code/weights Apache-2.0과 SSDLite의 code BSD/weights별 조건 미확인을 구분한다. YOLO26n도 비교했으나 AGPL/Enterprise 배포 판단 부담을 반영했다. 추천은 실제 CARLA 적합성 검증이나 설치 실행 승인이 아니다.

첫 역할은 RGB→원영상2D bbox만이며 car 필수, truck/bus/motorcycle desired다. Raw1280×720과 native384 inference를 분리하고 원좌표·frame/time을 유지한다. WSL Python3.10 별도 환경/PyTorch 기본 추론을 우선 제안한다. Camera20Hz와 detector20/10Hz 후보, raw수집threshold와 production confidence를 분리하며 canonical 값은 calibration/holdout 후 결정한다. Custom training/association/Behavior는 포함하지 않는다.

[공식 출처·라이선스·환경·측정계획](M3_B3B0_DETECTOR_SELECTION_2026-09-22.md). 모델/weights 설치·다운로드·inference·새 테스트·CARLA·Notion0. 설계 문서는 미commit/미push이며 Actual vehicle detector inference=NOT_IMPLEMENTED/NOT_RUN이다.

## 2026-09-13 M1 계획 v1

사용자 구체화 요청에 따라 본체 고정 경로 추종+종점 정지+로그/평가+렌더링 증거로 최소 범위를 정의했다. 기존 decide에는 종점 접근 감속이 없고 본체 adapter는 미구현이므로 두 경계를 명시. 제안 수치는 M1_MINIMUM_PLAN.md에 고정 전 목표로 기록, 실측 성공이나 수업 합격 기준으로 표시하지 않는다. 명목3회 외 좌우 편차2회/중단1회로 검증을 구분한다. M1 코드·설치 착수 없음.

## 2026-09-12 1C 통과 후 D1 우선 유지

실제 WSL→Windows 제어와 RGB 스트림 반복·중단 정리·서버 재시작 연결 통과. 이번 최소 부하에서 D2 전환 근거를 발견하지 못했다. D1 최종 확정은 보류하고 ROS2/SR 및 본체 폐루프 검증을 구분한다. 설정 복원은 문자열 출력이 아닌 실제 속성 비교로 판정한다. 관찰용 RGB 이미지/로그는 발표 증거로 보존하되 M1 완성·센서 인식으로 표현하지 않는다. 상세 D1_1C_RESULT.md.

## 2026-09-06 D001: 연결 폴더를 루트로 유지

결정: 현재 Codex 폴더에서 M0를 수행. 이유: 로컬 빈 폴더로 읽기/쓰기와 터미널 접근 확인. 대안: carla-autonomy 하위 폴더 생성은 불필요하여 하지 않음. 조건: 향후 기존 파일/타 작업 변경은 매번 재확인.

## 2026-09-06 D002: 표준라이브러리와 src 구조

결정: dataclass, unittest, JSON으로 시작. 번들 Python3.12.14 사용, 별도 설치 없음. 핵심 코드는 >=3.10 문법. 이유: CARLA/GPU 없는 M0 검증. 대안: pytest/패키지 설치는 현재 불필요. config.py를 추가해 CLI와 테스트가 같은 설정 검증 로직을 공유. 조건: CARLA Python 조합이 정해지면 지원 문법/실행기를 다시 검토하고 기록.

## 2026-09-06 D003: 실제 실행을 보류하는 명시적 골격

결정: map/route/spawn 및 시나리오 위치를 null, adapter 동작은 NotImplementedError. 기본 설정 검사는 미설정 시 종료2. 이유: 검증되지 않은 위치/서버 연결을 성공으로 보고하지 않음. 대안: 임의 Town/좌표나 mock 연결 성공은 제외. 조건: M1 실제 지도와 경로 검증 후 채움. draft JSON은 OpenSCENARIO 성과가 아님.

## 2026-09-06 D004: 제약 결합 및 내부 좌표

결정: 같은 경로 앞 차량/신호/기본 속도 상한의 최솟값, 모든 이유 보존. 오른손 m/m/s/s/rad, 출처와 입력 시간 유지. 이유: if/elif 우선순위가 다른 정지 조건을 가리지 않게 함. 대안: 완전 planner/controller는 M0 범위 초과. 조건: 상수와 제동 상한은 mock 제안이며 M1 이후 실제 동역학/제어 검증 필요.

## 2026-09-06 D005: 버전 선정과 수업 의무 미확정

결정: 학교 환경 확인 전 전체 호환 조합 선정/설치 보류, ROS2와 OpenSCENARIO 통합 계획 유지. 이유: PDF 예제와 필수사항 구분, 현재 GPU 메모리 불확실, 버전 문서 차이. 대안: 독립 최신 버전 설치/Autoware 임의 제외는 채택하지 않음. 조건: 교수님 필수 요구 및 학교 이미지 확인 후 변경 기록.

## 2026-09-12: 발표용 시각자료를 개발 기록에 통합

사용자 요청으로 docs/PRESENTATION_EVIDENCE_PLAN.md를 기록 방침으로 채택. 현재는 환경/진행/시스템 경계/1A 문제 해결 근거를 정리하고, 후속 승인된 M1/M3/M4 실제 시험에서 렌더링 장면·같은 실행의 로그·정량 결과를 확보한다. 설계/구현/단위 검증/실제 검증을 구분한다. 별도 GUI 선행 개발은 제외하고 사후 그래프·영상 대응을 우선한다. M0~M5 목표와 입력/제어 구조는 바꾸지 않는다. 1C 논의·실행은 현재 보류. 도식·영상 제작 및 시험 실행 자체는 이번에 수행하지 않았다.

## 2026-09-06 D006: Git 소유권 경고의 국소 처리

결정: 사용자 연결 루트에만 git -c safe.directory=<root> 명령 옵션 사용. 이유: 호스트 소유자와 로컬 샌드박스 실행 계정이 달라 새 저장소도 소유권 경고 발생. 대안: 전역 safe.directory/작성자 변경은 하지 않음. 조건: 번들 Git 경로가 변하면 재발견. commit/remote/push는 현재 수행하지 않음.

## 2026-09-10 D007: 기본 방향 A 선택 및 D005 준비 관점 갱신

결정: 기본 추진 방향 A: CARLA + Python 직접 구현 + ROS2 + OpenSCENARIO. 목표와 스택 방향을 선택한 것이며 호환 버전·OS·설치 방식이나 실제 통합 성공을 확정한 것은 아니다.
목표: CARLA 환경에서 경로 추종·신호 대응·전방 차량 대응을 위한 판단·제어 로직을 직접 구현하고, ROS2와 OpenSCENARIO를 연동하여 반복 가능한 시나리오에서 직접 구현한 로직의 성능과 개선 효과를 정량적으로 평가한다.
이유: 사용자가 직접 구현·개선 평가 목표를 명시하고 문서 반영을 승인했다. 조교도 A 같은 구성이 괜찮다는 의견이다. 기술적 호환성/최종 결과물 완성 승인은 아니다.
대안: B(CARLA+ROS2+Autoware+OpenSCENARIO)는 미채택 대안으로 보존. 직접 기여 목표에 따른 선택이며 B 성능/구축 비용을 실증 비교하지 않았다. Autoware 도입 가치는 기능·통합 이점 대비 구축/통합 난이도·기간·직접 기여·분석 가능성·수업 적합성으로 재검토한다.
변경: 필수 도구 확인을 주요 차단 조건으로 두던 D005 관점을 갱신한다. 프로젝트 목표와 직접 구현 범위 확인 → 사용할 소프트웨어 스택 결정 → 각 프로그램의 호환 버전 조사 → OS/실행 환경 결정 → 필요한 설치 승인 → M1 실제 실행.
보존: M0 결과, F1~F5와 운영/제외 범위, M0~M5 구조. M2~M4 세부 조건은 후속 결과에 따라 별도 근거 기록 후 수정 가능.
미해결: CARLA 서버/클라이언트/Python 조합, ROS2 연결 방식, ScenarioRunner/OpenSCENARIO 지원 조합, OS/설치 방식, 실행 장비, 최종 센서 인식 및 Ground Truth 사용 범위, 실제 제출 날짜·평가 세부 사항·AI 사용/공개 규정은 미정이다. 초기 Ground Truth는 긍정 답변, Humble은 권장 후보. 설치 승인은 별도다. D001~D006은 과거 결정으로 보존한다.

## 2026-09-10T18:31:11.177759+09:00 설치 없는 호환성 조사

결정: A 목표와 M0~M5를 유지하고 0.9.16/Python3.10/Humble/SRv0.9.16/XML1.0을 우선 검증 후보로 기록한다. 이유: 명시된 CARLA/SR 대응 및 Python/ROS 지원 조건의 교집합. 대안: native ROS2 연결, 이전0.9.15, 별도 bridge는 각 제약과 함께 조사 문서에 보존. 미해결: 장비, ROS2 연결, 전체 의존성, 실제 통합. 버전/OS 최종 채택 결정 아님.

## 2026-09-10T19:20:54.365739+09:00 집 데스크톱 검토

결정: 학교 장비만 기다리지 않고 집 데스크톱을 실행 장비 후보로 검토. 이유: 사용자 제공 사양과 제한된 프로젝트 범위. 선택 제안: Windows 유지 시 D1 분리안, OS 경계 감소 우선 시 D2 Ubuntu 단일환경. 버전/OS 최종 채택 아님. A1 통신계층 우선 제안 유지. 미해결: 실측 환경, 사용자 OS 선호, 전체 의존성 및 실행 검증. 소유자/사용기간 문의를 새로운 차단 사항으로 추가하지 않음. 설치 승인은 별도.


## 2026-09-10: D1 우선 선호와 조건부 D2 전환
사용자 요청에 따라 Windows CARLA + WSL2 Ubuntu22.04(Python3.10/Humble/SRv0.9.16)를 우선 검증 후보로 계획. D1 최종 확정/설치 승인은 아님. docs/D1_VALIDATION_PLAN.md에 D: 중심 배치, 최소 연결→제어/스트림→반복→M1→ROS2/SR 검증 순서를 기록. Windows 내부 대조 시험과 WSL 경계 실패의 재현 근거로 중대한 호환성 문제를 판별해 D2 검토. 첫 실패/용량 부족/공통 의존성 문제만으로 전환하지 않음. D2 실제 부팅/디스크/드라이버 변경은 별도 승인. 점수 향상은 보장하지 않으며 직접 구현·통합·평가 증거 확보를 우선한다.


## 2026-09-10: D1 1차 설치 범위 구체화
계획 결정: 최소 연결 진단까지로 범위를 제한하고 공식 파일 총7.889 GiB(추가 패키지 별도)를 확인. 최신 디스크 C:27.28/D:161.45 GiB에 맞춰 1차 D:90/C:6 GiB 예산과 D:스왑4GB를 제안. Windows 진단은 확인된 기존3.12.14에 격리환경 사용, WSL 본체3.10 유지. 미확정 해제 크기는 승인된 다운로드 후 압축 목록으로 확인하고 예산을 넘으면 해제 전 중단. 모든 값은 계획이며 설치/설정 승인 아님. D1은 최종 확정하지 않고 D2 전환 근거 요구 유지.


## 2026-09-10: 승인된1A 실행 완료
사용자1A만 승인. Windows CARLA0.9.16과 기존3.12.14 기반 격리 client로 실제 연결 진단 PASS. M1본체/WSL호환성은 미검증. 초기 삭제 확인 실패는 get_actor 대신 최신 snapshot/현재 actor 목록을 함께 확인하도록 변경한 뒤 해결했고 원본 실패 보존. 지도 인자 결과를 믿지 않고 실제 map을 확인하여 API로Town02 로드. D1우선 후보 및D2전환 조건 유지.1B설치/시스템변경은 미승인.

## 2026-09-14 M1 종료 판정과 증거 유효성 보강

C 전 최소 수정 승인에 따라 주행 평가는 잠정 결과로 두고, 최종 충돌 회수·정리 결과·파일 저장을 거쳐 성공 여부를 확정한다. 실패는 이후 정상 단계로 덮어쓰지 않는다. 과거 충돌 진단은 구조/이벤트/환경을 확인해 연결 준비 조건으로 사용하되 현재 코드에 대한 검증으로 부르지 않는다. 정상/계획 중단/사용자 중단을 구분한다. Controller·경로·합격 수치는 보존한다. 상세 M1_PRE_C_FIX_RESULT.md.63개 대역/단위 시험 PASS, 실제 CARLA 후속 검증 미실행.


## 2026-09-14 Town02 준비 코드 책임 분리

승인된 준비안 구현: 서버 시작/감독은 Windows PS, 한 번의 전경 주행과 증거 판정은 세션wrapper, CARLA 전후 읽기는 신규adapter에 한정. 기존 runner/Controller/경로/평가 불변. 종료 기본은 정리된 Town02 열람 유지이며 지도 복귀·자동 재시작 기능을 넣지 않음. 수동 중단 원본 INTERRUPTED와 별도 시험 판정을 분리한다. 오프라인 검증만 완료, 실제 운영 적용/엔진 crash 해결은 미검증.

## 2026-09-14 전용 세션의 Town02 API 준비

사용자 승인: 시작 인수만으로 지도를 보장하지 않고 주행 전 adapter에서 실제맵을 확인한다. Town02가 아니면 기존 actor 부재 확인 후 load_world('Town02') 최대1회, 새 world 지도 확인 후 settings/weather/spectator 기준을 저장한다. 실패하면 N1 차단, 이미 Town02면 재로드 없음. 종료 시 다른 지도 복귀 없음. 서버시작/Controller/Route/runner/평가 기준은 유지. 이는 과거 crash 해결을 주장하지 않으며 실제 지도 준비와 N1은 별도 실행 검증이 필요하다.
## 2026-09-14 직접 복구 경로와 최종 N1 구분

승인된 이번 복구는 WSL Python → 기존 Town02 API 준비 adapter → 현재 runner → 저장 결과/복원 확인으로 한정한다. PowerShell preflight/NEW-REUSE 변수/Windows 실행ID 등 관리 계층을 복구 진입점에 넣지 않는다. 서버가 없어 기존 고정 시작 스크립트를 그대로1회 사용했다. 기존 주행/평가/신뢰성 보강은 유지하며 과거 코드로 되돌리지 않는다. 실제20km/h/capture=false1회 PASS는 직접 경로 복구 증거이며 최종 N1이나 반복 안정성 완료로 계산하지 않는다. 상세 M1_DIRECT_RECOVERY_2026-09-14.md.

## 2026-09-15 촬영 완료 기록과 중단 전달 순서

PNG 저장과 inventory 일괄 반환 사이의 Ctrl+C로 완료 파일이 미등록될 수 있으므로 한 이미지의 저장·완전성 확인·runner 소유 목록 등록을 끝낸 뒤 중단을 전달한다. 미완료/손상/누락/중복 검사를 완화하지 않는다. evidence 검사와 사후 복원 조회를 분리하되 어느 실패도 최종 PASS로 덮어쓰지 않는다. SIGINT 보류는 한 이미지 처리에 한정되며 강제 종료·물리적 안전을 보장하지 않는다. 신규19·전체85 오프라인 PASS, 실제 새 코드 미검증. 상세 M1_CTRLC_CAPTURE_FIX_2026-09-15.md.


## 2026-09-15 — M1 완료 범위와 코드별 검증 경계

약90m 거의 직선·20km/h·정상3회·±0.5m각1회·Ctrl+C보완후1회를 정의 범위 완료로 확정한다. 곡선/신호/앞차/ROS2/OpenSCENARIO로 일반화하지 않는다. 이전 Ctrl+CFAIL을 남기고 보완 전 성능시험과 보완 후 중단검증을 구분한다. Controller/Route/평가 및 합격 기준 변경 없이 기존 증거를 마감한다. 대표 캡처2장은 발표 근거로 선별하고 전체 PNG/raw는 로컬 보존한다. 상세 M1_FINAL_VALIDATION_2026-09-15.md.

## 2026-09-16 — M1 보존 및 Sensor-first로 M2 이후 방향 전환

### 배경과 확인된 사실

M1 완료 후 정해진 경로의 GT 제어를 넘어서 차량이 직접 인지·판단하는 범위를 구체화할 필요가 생겼고, 9/15 야간에 Level 3-like/ODD/Scenario 구조를 논의했다. 9/16 조교 면담을 거쳐 기본 인지·판단·제어 완성을 먼저 두는 방향으로 재조정했다.

M0와 M1은 완료 상태로 유지한다. M1은 **Ground Truth 기반** Town02 약90m 거의 직선·20km/h·정상3/3·±0.5m2/2·보완 후 Ctrl+C1/1 검증이다. 센서 기반 인지 검증으로 소급 재정의하지 않는다. 기존 실패·known-good 기준점과 성능 코드/합격 수치는 보존한다.

### 조교 면담 의견 — 우리 결정과 구분

수정 전사문과 요약에서 센서 기반 인지·판단·제어의 우선 완성, 범위 제한, GT의 평가 활용, 선택 근거·반복 실험·실패 분석에 대한 의견을 확인했다. 조교의 개인 조언을 수업 공식 요구나 인증 기준으로 취급하지 않는다. 반복 10회 등의 언급은 예시이며 확정된 필수 횟수가 아니다.

### 사용자 승인에 따른 우리 설계 결정

- 2026-09-16부터 M2 센서 입력/최소 인지·측위 → M3 센서 기반 신호·전방 차량 판단 → M4 ROS2 후 OpenSCENARIO/ScenarioRunner → M5 평가·재현성 마감 순서로 계획을 전환한다.
- 기존 Adapter/WorldState/Behavior/MotionTarget/Controller를 유지하고 Perception/Localization을 추가한다. 새 센서 주행의 동적 GT는 평가·검증 경로로 분리한다.
- Route와 Scenario를 구분한다. 미래 사건 정보가 Behavior 입력으로 유입되지 않도록 한다.
- Level 3-like ODD/Takeover/Fallback은 삭제하지 않고 **Stretch Goal**로 이동한다.
- Autoware는 핵심 로드맵에서 제외한다. 과거 검토는 보존하며 최종 선택 비교 아이디어로만 남긴다.
- 다음 작업은 **M2 센서 입력 계약 및 최소 검증 기준 확정**이다. 이번 결정이 센서 설치·코드 구현 착수를 뜻하지 않는다.

### 아직 미정인 후보

구체 센서 조합·도입 순서, GNSS+IMU → RGB → LiDAR, LiDAR 채택, 인지/측위 알고리즘, 정적 지도/초기화 허용 경계, 반복 횟수, 지표 임계값은 미정이다. ODD Hard Constraint + Weighted Risk Score 구조는 후보로 유지하고 가중치·임계값·전환 시간은 확정하지 않는다.

### 이력과 적용 범위

9/15까지의 로드맵은 당시 계획으로 보존한다. 이 항목은 새 결정의 추가이며 과거 결정의 원문을 고쳐 쓰지 않는다. 현재 문서 앞부분의 최신 설명과 과거 본문을 날짜로 구분한다. 코드·테스트·설정·기존 결과 파일 변경 없이 로컬 문서만 갱신하며 CARLA/WSL/테스트/설치/commit/push/Notion 수정은 수행하지 않는다.

근거: [수정 전사문](https://app.notion.com/p/3dd5985bbc7d8194be8bc0482df342d7), [면담 요약](https://app.notion.com/p/3dd5985bbc7d81dd9c10edb607d5b2d0), [면담 후 방향 정리](https://app.notion.com/p/3dd5985bbc7d8117a86eec1e96537dab). 상세 결정/후보 구분과 단계별 기준은 [9/16 로드맵](ROADMAP_SENSOR_FIRST_2026-09-16.md), [M2 계약 초안](M2_SENSOR_CONTRACT_PLAN.md)을 따른다.

## 2026-09-16 후속 — M2 GNSS+IMU 범위와 Gate 분리 확정

사용자 결정으로 M2는 Sensor-based Ego-State / Localization Closed-loop Validation이다. GNSS+IMU 센서값으로 EgoState를 만들고 기존 Route/Controller를 활용한다. RGB/LiDAR 실제 환경 인지·신호/앞차/차선·Behavior 관측 연결은 M3다. M2는 가짜 LeadVehicle/TrafficSignal을 만들지 않는 fixed cruise test harness 경로로 설계하며, M1 경로는 보존한다.

정적 Route/map/georeference·spawn 설정·장착/차량 제원은 허용하지만 spawn 위치/yaw를 estimator 정답으로 주입하지 않는다. 동적 GT는 평가/로그로 분리한다. 별도 GT 감독 개입은 ABORTED/SUPERVISOR_INTERVENTION이며 성공이 아니다. Contract Gate는 지금 채택하고, Performance Gate 수치는 첫 Shadow 분석 후 최종 폐루프 시험 전에 freeze한다.

이번 구현은 M2-A 순수 Python 센서 계약/좌표/초기화/차분/유효성/GT 분리까지다. 공식0.9.16 정적 좌표 프로파일을 명시하며 설치 지도와의 일치는 미검증이다. 수평/yaw-only 장착·동일 frame/time 쌍·명시적 timing 정책의 제한을 기록한다. 신규39/전체196 오프라인 PASS는 실제 센서/폐루프 완료가 아니다. [구현과 검증](M2_A_OFFLINE_2026-09-16.md).

## 2026-09-16 M2-B — GT 제어와 센서 Shadow 평가 분리

사용자 승인으로 M2-A만 독립 commit/push(`9e6b800`)하고 M2-B 실제 수집/Shadow까지 수행한다. 이번 GT 제어는 기존 M1 경로이며 센서계약·위치추정 검증을 위해 유지하는 명시적 시험조건이다. M2-C에서 GT 판단입력을 없애겠다는 기존 정보경계를 변경하지 않는다.

선택적 adapter_factory로 원래 M1 기본경로를 보존하고, Shadow adapter는 기존 GT read_ego/read_observations/apply_control을 그대로 상속한다. 센서실패는 별도 기록하고 GT제어 입력 대체·종료판정에 사용하지 않는다. 센서값 기반 Behavior 연결/가짜환경관측은 추가하지 않았다.

GNSS/IMU는 명시적 무잡음, 기준점장착, 초기 sensor_tick=.05에서 누락을 실제관측한 뒤 매frame0.0으로 전환했다. 월드dt=.05, 순수수집용TimingPolicy(.1,.1), callback대기2s는 이번 운영값일 뿐 성능합격값이 아니다. 누락FAIL은 보존하며 실제서버의 timer내부원인은 미확정으로 둔다.

Town02 실제 좌표 교차검증, 정지 재검증, GT제어 Shadow1회가 완료됐다. 2D/3D속도는 비교만 했고 baseline자동채택/필터추가/Performance Gate 확정은 없다. M2-C 전에 노이즈·속도정의·과도응답max·age/초기화/valid공급률과 독립시험자료를 결정한다. [M2-B 상세](M2_B_SHADOW_2026-09-16.md). M2전체완료·실차성능을 주장하지 않는다.

## 2026-09-16~17 M2-B2 — Robustness Shadow와 Entry/Completion 분리

사용자가 승인한 B2 범위에서 M2-B만14파일 `0d1e94d` checkpoint/정상FFpush. 기존unrelated 변경 제외. B2 자체는 미커밋으로 유지한다.

N0는 무잡음 통합 조건, N1/N2는 공식0.9.16 속성에 근거한 synthetic profile로 정의했다. 실제GNSS 정확도를 뜻하지 않으며 compass는 accel/gyro noise 영향이 없는 것으로 공식구현을 확인했다. every-frame 센서/20Hz/동일frame-time쌍/2쌍초기화, 잘못된입력 첫tick에 정상 EgoState 금지와 baseline 재초기화를 운영계약으로 정했다. M2-C에서는 첫invalid 제동요청+ABORT, GT fallback/자동재개 없음으로 계획하되 실제 구현·검증은 아직 없다.

Calibration seed42와 holdout1042 분리, 기존N0재사용+새7실행. 00:03:02 KST에 `config/m2_entry_gates_v1.json`을 freeze하고 00:04:10 이후 holdout을 각1회 평가했다. Entry(제한적 최초시도 조건)와 Completion(실제센서 폐루프 반복/편차/중단)은 별도다. Holdout 후 기준을 변경하지 않는다. Completion의 숫자/반복수는 이번 프로젝트의 제한 검증 설계이며 과목 공식기준 또는 신뢰도보장은 아니다.

2D속도 추천은 calibration의 altitude noise 비교에서 도출했다. N0/N1 holdout에서 고정2D 기준PASS, N2 위치/속도FAIL. 운영영역 N0/N1 제한은 수집 전 선언했고 N2FAIL을 숨기지 않는다. 현재provider는3D 불변이므로 **CONDITIONAL**: 2D 선택구현/회귀+M2-C 중단진입점 검토 후에만 최초센서제어를 승인받는다. N2는 현차분방식으로NO-GO. 종점 민감도/무잡음compass의 한계로 센서 폐루프 성공을 선행 주장하지 않는다. [근거와 고정기준](M2_B2_ROBUSTNESS_2026-09-17.md).

## 2026-09-17 M2-C0 — 제한된 2D baseline과 최초 invalid ABORT

사용자 승인으로 M2-B2 16파일만 `67cf6a7` checkpoint 및 정상FFpush를 완료했다. 이후 C0는 별도 미커밋으로 유지한다. 실제 provider를 수평2D 차분으로 전환하되 z 위치·원시센서 시각·유효성 계약과 기존3D 실험 기록은 보존한다. 이는 평탄한 현재 M2 범위의 선택이며 모든 환경에서2D 우월성을 주장하지 않는다.

첫 센서 폐루프의 준비 정책은 INITIALIZING 출발금지, 현재 센서 READY만 정상 제어 후보에 제공, 첫 invalid를 같은 cycle에 INVALID→ABORT로 기록하고 trial 끝까지 고정하는 것이다. 초기화 중 명백한 invalid도 보수적으로 중단한다. 이전 EgoState cache/최신frame 재표기/GT fallback/자동복귀는 없다. 새 trial은 새 provider/Gate/Controller로 시작한다.

제동 후보는 기존 M1 emergency/stop과 동일한 throttle0/brake1/steer0이다. 이번에는 명령 생성만 검증했고 실제 적용하지 않는다. 기존 Route/Controller로 후보를 계산하는 순수 dry-run 모듈은 adapter/actuator를 받지 않으며 가짜 주변관측도 만들지 않는다.

기존B2 Entry/Completion 숫자와 frozen파일은 유지한다. 새 Entry 검사기는 저장된 독립성능 근거를 확인하고 그 통과 여부만 arming에 사용한다. 첫 운영범위는 N0로 제한하고 N1은 N0 반복 검증 후 별도 승인, N2는 제외한다. B2의 후속N1 계획은 과거 설계로 보존한다. 실제 센서폐루프/물리제동/heading잡음/곡선 검증은 여전히 NOT_RUN. [C0 상세](M2_C0_READINESS_2026-09-17.md).


## 2026-09-17 C1 최초 N0 접합 및 실패 후 중지

사용자 승인에 따라 C0 센서 후보 명령을 실제 actuator에 연결하되 GT는 독립평가/실패감독만 사용. DERIVED는 sensor-derived 상태이며 원본 SENSOR와 구분해 기록한다. 실제1회 이후 중지. 종료·로그 hint누락/예산초과/사후결과저장누락의 첫 FAIL을 보존하며 Controller/Route/Gate 변경이나 budget완화로 숨기지 않는다. 센서 종료·로그 hint공유, GT평가 독립hint, 사후 중단 결과저장 보완은 수정 후보/미구현이다. 물리 종점정지가 관측됐어도 정상 종료·저장 실패를 FIRST_RUN_PASS 또는 M2완료로 기록하지 않는다.

### 2026-09-17 검증 의미 구분 — 수치 재계산과 정지 duration

확인 사실: 기존 M1/C1 종료·평가는20개 정지샘플을 사용했다. 20Hz의20샘플 timestamp span은0.95s이며 연속1초와 다르다. retry01 실제 raw span도0.950000014s다. 과거 기록은 소급 수정하지 않는다.

이번 적용: 후처리 numeric comparison은 명시적 물리량 tolerance를 쓰고 이산 필드는 exact 유지한다. 지표 abs1e-15/rel1e-14, 지도 좌표 차분의 재계산 progress만 abs1e-13m. 성능 threshold나 원시값은 바꾸지 않는다.

후보/권고: 이후 M2-C의 정지 성공은 timestamp 차이≥1.0s로 하고 sample count는 진단으로 둔다. StopDuration은 오프라인 구현/검증됐지만 실제 C1 종료·GT 평가 연결은 아직 적용하지 않았으며 후속 검토 대상이다. 센서 종료와 GT 평가 상태는 분리한다. 자세한 근거·테스트는 M2_C1_VALIDATION_SEMANTICS_2026-09-17.md에 기록했다.


### 2026-09-17 승인 결정 — M2-C elapsed-time stop criterion

앞 절의 후보가 이번 사용자 승인으로 확정됐다. 이후 M2-C 성공 판정은 sensor-derived timestamp에서 stop threshold 이하 및 기존 종점 조건이 연속1초 유지되는 기준이다. GT는 별도 timer로 평가만 한다. sample count는 진단이며 기존 M1/M2 결과를 소급 재판정해 덮어쓰지 않는다. retry01의0.95초는 새 기준 FAIL로 별도 기록한다.

표현 오차는 timestamp/duration/required의 ULP 합(최대1ps)만 허용한다. 임계값·물리 성능 허용범위 변경이 아니다. 연결 구현 및 Windows/WSL322개 오프라인 PASS, 실제 새 retry NOT_RUN. 상세 M2_C1_STOP_DURATION_INTEGRATION_2026-09-17.md.


### 2026-09-17 승인 결정 — cycle capture와 final evidence 집계 분리

기존 capture_bytes는 마지막cycle시점합계로보존하고소급rename/rewrite하지않는다. final drain후 final_capture_bytes/file_count와commit별장부를기록하고inventory및실제PNG합과대조한다. 최종budget200MiB는final값으로판정하며기존cycle조기차단도유지한다.

R3의기존최종livecounter는미기록이므로불변PNGpayload로재구성한장부를별도reaudit에만남긴다. 원본runtime PASS/최초audit FAIL/수정semantics reaudit PASS를분리하며새코드실제실행으로위장하지않는다. 사용자가승인한조건을충족한오프라인재감사에따라C5 3-seed PASS를인정한다. 성능threshold·주행알고리즘은변경하지않는다. 상세 M2_C5_FINAL_CAPTURE_REAUDIT_2026-09-17.md.


## 2026-09-21 — M2 마지막 실제 검증 범위 제한 (사용자 결정)

C5 checkpoint 이후 추가 검증을 늘리지 않고 C6 단일 availability loss→INVALID/ABORT를 마지막 실제 시험으로 채택했다. 새 live final capture counter도 이 실행에서 함께 검증한다. 별도 M2 Ctrl+C는 NOT_RUN/optional(M1 실제Ctrl+C, M2 정상복원 반복, C6 비정상종료lifecycle을 근거로 제외). N1±0.5m는optional,곡선은현재제한M2범위밖. 이전 필수/후보 분류 문서는 당시 제안으로 보존한다.

시험전 기준은 docs/M2_C6_SENSOR_LOSS_PLAN_2026-09-21.md, 실제결과는 docs/M2_C6_SENSOR_LOSS_2026-09-21.md. C6 PASS 자체로 M2 전체완료를 자동선언하지 않는다. 다음은 사용자와 완료여부 검토다.


## 2026-09-21 — M2 공식 완료 확정 (사용자 승인)

C6 actual sensor availability loss→INVALID/ABORT/물리정지/lifecycle와 live final capture accounting PASS를 마지막 실제근거로 사용자정의 M2 완료범위를 닫는다. M2 — Sensor-based Ego-State / Localization closed-loop validation COMPLETE. Entry Gate만으로완료한것이아니라 A/B/B2/C의누적검증과사용자범위확정에근거한다.

N1±0.5m,별도M2 Ctrl+C,curve route,N2 actual closed-loop,multiple dropout types는 out of M2 completion requirement / optional·future extension. 과거NOT_RUN/후보표는지우지않는다. 현재한계는Town02거의직선/합성noise/대표packet loss1종이며현실GNSS·heading잡음·모든fault·실차·Level3를주장하지않는다. 다음은M3최소Perception/Behavior범위설계,구현미착수. docs/M2_COMPLETE_2026-09-21.md 참조.

## 2026-09-21 — 정적 route-map 검사 의미 변경 (사용자 승인 범위)

canonical road/lane/s가 있는 경로는 같은 주소의 get_waypoint_xodr 중심선과 저장위치/heading을 비교한다. 기존0.15m 위치허용치를 늘리지 않는다. nearest get_waypoint의 동일차선 along-track sampling 차이는 진단에남기며 canonical 위치오류와분리한다. identity/폭/비junction/방향/s/order도검사한다. 모든점에s가없는legacy만기존nearest거리검사를유지;partial/invalidmetadata는fallback없이거부한다.

이는 정적 준비검사만의 변경이며 Route projection/Controller/Localization/기존M2주행기준변경이아니다. 별도Town04N0 단일곡선시범PASS를M2완료조건의소급변경또는모든곡선일반화로해석하지않는다. 근거/사전기준: docs/CURVE_CANONICAL_PREFLIGHT_2026-09-21.md;결과: docs/CURVE_SMOKE_RETRY_2026-09-21.md.

## 2026-09-21 — M3 최종 목표와 RGB + Multi-Radar 설계 채택

근거는 사용자가 구체화한 후속 통합 목표다. 조교 면담의 직접 요구사항으로 소급하지 않는다. M0/M1/M2 완료 및 별도 Town04 mild curve 실제1회 PASS와 과거 실패 기록은 유지한다.

Core는 신호·앞차 대응 외에 Route를 수행하기 위한 인접 1개 차선 이동, 이후 좌/우회전·moderate traffic·종점 정지를 포함한다. 추월·한 번에 여러 차선 이동·공격적 간격 승인은 제외한다. 단일 차선 roundabout 양보/진입/지정 출구는 Strong Goal(필수 아님), 높은 밀도와 복잡한 동시 gap 상호작용은 Stretch다. 기존 Level 3-like Stretch와 Autoware 핵심범위 제외도 유지한다.

기존 GNSS+IMU에 Front RGB + Front/Left/Right/Rear Radar를 추가하는 **기본 센서 방향만 채택**했다. RGB 의미 식별, Radar 거리/시선 방향 상대속도, 정적 Route/Map과 sensor EgoState의 차선 관련성으로 역할을 나눈다. Side RGB/LiDAR는 필요를 보여주는 Shadow 근거 후 재검토한다. GT는 평가·중단 전용 감독으로 분리하며 동적 객체 정답을 Behavior에 전달하지 않는다.

M3-A~G는 계약 → 전방 Shadow → 신호 → 앞차 → 측후방 Shadow → 차선변경 → 결합 검증이다. 이후 회전 기능 검증을 거쳐 M4 ROS2/OpenSCENARIO와 M5 기능별 반복/통합 Route로 연결한다. 상태 enum, maneuver 경로 생성·이동 중 보호정책, 모델/학습, 센서 사양, association/지연, gap/TTC, 밀도/반복수/roundabout은 아직 미정이다. 구현·실험 완료가 아닌 설계 결정이며 [상세 계획](M3_SCOPE_MULTI_RADAR_2026-09-21.md)에 기록한다.

## 2026-09-21 — M3-A 최소 계약 구현 결정

기존 자료형·판단 규칙 변경 대신 별도 LaneRelativeWorldState(WorldState 하위 타입)와 assemble_world를 추가한다. current lead를 재사용하고 좌/우 front/rear/side를 분리한다. 유효 부재는 coverage와 원 SENSOR 근거가 필요하며 required invalid는 WorldState 없이 예외를 반환한다. UNKNOWN 신호는 GREEN이 아니다. gap은 비음수 차선축 차체 clearance, target−ego 상대속도 및 간격 감소 positive closing helper를 고정한다. 실제 Radar geometry 변환은 미구현이다.

원 MeasurementOrigin을 재사용하고 DERIVED도 SENSOR 근거 및 독립 source 요구사항을 검증한다. 대표 stamp는 최신 원 측정이며 모든 기여 측정의 age/skew를 검사한다. 시간 정책은 명시적 인자로 받고 실측 수치를 고정하지 않는다. 선택적 측면 미제공은 None이지 빈 차선이 아니며, 조립기는 수신 이력 관리나 실제 lane-change 판단을 하지 않는다. 생산자가 거짓 source로 표시하는 GT까지 인증하는 구조는 아니므로 후속 실제 데이터 흐름 감사가 필요하다. [구현/검증 범위](M3_A_OFFLINE_2026-09-21.md).

## 2026-09-22 — M3-B1 raw collection 경계와 bounded history

M2 current-frame 측위 provider는 유지하고 Front RGB/Radar collector를 별도 순수 Python 모듈로 둔다. 원 simulation Stamp와 client arrival-monotonic을 섞지 않으며 raw same-frame pair는 아직 time-valid perception 관측이 아니다. Configurable frame-window/history와 bounded recent diagnostics만 보존하고, 두 stream 중 한쪽에서 퇴거된 frame은 재연결하지 않는다. missing gaps는 잠정/늦은 복구/미해결로 구분한다. 영상 payload/reference collection과 disk persistence는 분리한다. 이 운영 경계는 센서 실측 성능 Gate를 확정한 것이 아니다. 상세 의미·단위검증·미검증은 [B1 결과](M3_B1_SHADOW_COLLECTOR_OFFLINE_2026-09-22.md)에 남긴다.

## 2026-09-22 — M3-B2A callback admission / drain 오프라인 경계

B1 history와 별도 count/known-raw-byte ingress credit을 두고 변환 중 callback·queued·consumer 처리 중 packet까지 포함한다. 단일 consumer만 B1을 변경하고 callback에서는 encoding/IO/GT를 하지 않는다. measurement Stamp는 고정하며 tick publication 이전 callback은 consumer에서 bounded wait한다. 실제 time tolerance를 고정하지 않는다.

종료 final frame/time을 마지막 published clock에 고정한 뒤 bounded late admission→stop marker→seal→in-flight quiescence→ingress drain→collector finish→writer drain 순서를 강제한다. after-final/after-seal을 구분하고 queue-empty만으로 finish하지 않는다. overflow/변환/B1/writer failure는 숨기지 않고 latch/전파한다. selected unpaired RGB도 writer에 전달하며 RGB raw count/byte budget과 receipt 검증은 실제 PNG/filesystem audit와 구분한다. 실제 stop RPC/partial-start cleanup·전체 disk budget은 후속 adapter 책임이다.

[검증 및 미검증 범위](M3_B2A_SENSOR_INGRESS_DRAIN_OFFLINE_2026-09-22.md): 신규66/관련255/Windows·WSL575 PASS. Actual Front RGB/Radar CARLA collection NOT_RUN, actor/detector/association 미구현. fixture cap/time을 actual 성능기준으로 채택하지 않는다.

## 2026-09-22 — B2B-R Radar 거부 증거 / failure-only partial 종료

최초 actual frame17892 거부 원본에 offending value가 없어 원인을 확정하지 않는다. CARLA0.9.16 Radar.cpp의 trace endpoint/OutHit.Distance 구현은 depth≤configured range 가정에 의문을 제기하지만, 이번에는 판정 규칙을 완화하지 않는다. invalid detection 하나도 packet 전체 failure로 유지하고 first-failure field/value/index/frame/time을 strict JSON으로 보존한다.

정상 final과 실패 partial은 별개다. worker join/센서 seal/quiescence 후 미소비 payload를 명시적 discarded_on_failure로 기록하고, collector accepted/pair와 이미 저장된 evidence만 보존한다. 정상 finish 또는 writer 성공을 만들어내지 않는다. primary failure와 후속 오류, sensor finalization/actor cleanup/world restoration/external server lifecycle을 구분한다. [오프라인33/전체631 PASS 및 실제 미검증](M3_B2B_RECOVERY_2026-09-22.md). 실제 재실행은 별도 승인 후 동일조건1회만 검토한다.

## 2026-09-22 — M3-B3A: 모델 독립 2D 후보 계약

기존 B1 FrontRgbPacket과 source/frame/time/identity 계약을 그대로 사용한다. Packed BGRA bytes는 불변이며 별도 RGB/BGR 버퍼로 변환한다. reference 해결은 명시적 loader 책임으로 두고 자동 파일접근/모델별 resize·letterbox는 추가하지 않는다.

BBox는 원영상 픽셀의 반열림 [x1,x2)×[y1,y2), finite/positive area/in-bounds를 요구한다. out-of-frame은 이번에는 reject하며 implicit clipping하지 않는다. malformed detection이 하나라도 있으면 전체batch FAILURE로 후보를 보류한다. 정상 class/confidence 제외로 candidates0인 SUCCESS와 구분한다.

class mapping/confidence/channel order/byte·count cap은 명시적 config이며 production class set/threshold는 미확정이다. test threshold0.5를 실제 성능기준으로 채택하지 않는다. Camera stamp는 원측정이고 monotonic inference start/end는 별도 clock이다. GT/source mismatch는 거부하지만 출처 위장 인증은 범위 밖이다. 실제 detector/거리·속도/association/WorldState·Behavior 연결 없음. [신규55/관련369/Windows·WSL748 PASS](M3_B3A_VEHICLE_DETECTION_INTERFACE_OFFLINE_2026-09-22.md).

## 2026-09-22 — M3-B2D: raw validity와 startup-derived eligibility 분리

사용자가 승인한 no-predecessor 정책을 별도 오프라인 wrapper로 구현한다. 기존 B1 collector의 raw acceptance/geometry와 finite radial field 검사는 유지하며, 같은 session_reference/sensor_id/config_reference의 accepted 측정 중 더 작은 frame/time이 있어야 STARTUP_ELIGIBLE이다. 없으면 STARTUP_NO_PREDECESSOR로 속도 파생 관측 생성을 보류한다. raw packet 삭제·clamp·임의 N회 warm-up·속도 크기 임계값은 추가하지 않는다.

도착순서가 아닌 선행 측정의 존재를 검사한다. 늦은 predecessor가 와도 과거 결정을 소급 해제하지 않고, 늦은 RGB pairing에도 원래 Radar 판정을 전달한다. 상태는 instance 소유이며 재생성/world reload에는 새 instance가 필요하다. Gap은 별도 문제로 두고 새로운 연속성 조건을 만들지 않는다.

M3-A 타입은 확장하지 않는다. Geometry만 유효하고 velocity가 보류된 상황에서는 정상 derived observation 생성을 보류하고 raw geometry를 보존한다. 기존 invalid_reason 경계가 absence 위장을 거부한다. startup 통과는 종방향 상대속도 정확도 검증이 아니다. Live 연결/association/변환/Behavior는 이번 범위 밖이다. [신규39/관련330/Windows·WSL693 PASS 및 한계](M3_B2D_RADAR_STARTUP_VALIDITY_2026-09-22.md).

## 2026-09-22 — M3-B2B-V: Radar radial depth / forward range 의미 정정

두 actual BLOCKED는 보존한다. CARLA0.9.16 Radar.cpp의 sensor-local endpoint X=Range와 OutHit.Distance radial depth를 근거로 기존 depth<=range를 forward=depth*cos(altitude)*cos(azimuth) 상한 검사로 교체한다. 나눗셈 없는 후보A 채택, epsilon=max(1e-6m,8*2^-23*range),60m에서0.000057220458984375m. 기존 finite/type/음수/identity/domain 검사 유지, FOV<180°의 전방 ray 성립 조건 abs(azimuth),abs(altitude)<pi/2 추가. configured elliptical FOV membership 전체 검사는 범위 밖으로 남긴다.

기록 tuple depth60.12261199951172m의 forward59.72523525630811m는 epsilon 없이도 유효하다. 기존 actual 결과를 PASS로 바꾸지 않고 새 contract는 이후 실행에 적용한다. 신규23/관련307/Windows·WSL전체각654 PASS. actual raw collection NOT_VERIFIED, actual/API0, commit/push0. [계약 상세와 source](M3_B2B_RADAR_DEPTH_CONTRACT_2026-09-22.md).

## 2026-09-23 기록 — 09-22 M3-B3B1 isolated RF-DETR offline benchmark

RF-DETR Nano candidate만 별도 WSL inference venv에 설치했다(rfdetr1.10.1,torch2.10.0+cu128,vision0.25.0+cu128). 기존 project/system 환경 변경 없음. 공식Nano1개366,287,238bytes/MD5/SHA256 검증, inference 중 추가 network/model download 차단. 설치 provenance와 라이선스 범위는 [B3B1 보고서](M3_B3B1_RFDETR_NANO_BENCHMARK_2026-09-22.md)에 보존한다.

B3A로 전달할 bbox는 wrapper가 이미 원영상1280×720으로 복원하므로 재scale/clipping/NMS하지 않는다. 실제network384×384/CUDA FP32 eval. sparse COCO car3/motorcycle4/bus6/truck8만 명시적 VEHICLE mapping, source SENSOR 원stamp 유지/결과DERIVED. collection0.05는 수집 전 고정한 값이며 production threshold가 아니다.

22개 empty-road에서253차량후보와 배경오탐을 관찰했다. 설치/추론/interface PASS를 accuracy PASS로 표현하지 않는다. warmup 후 steady44회 mean24.200/P95 50.042/max58.044ms; every-frame20Hz live 보장 안 함. 다음에는10Hz+latest-frame 정책을 검토하되 아직 구현/확정하지 않는다. Positive Shadow 이전 production 채택/threshold확정/association/Behavior 진행 없음. Fallback은 미설치, Primary candidate유지.

## 2026-09-23 — M3-B3B2 detector scheduling / latest-frame offline policy

Camera sensor_tick=0/20Hz raw 수집은 유지하고, detector는 armed measurement frame을 기준으로 stride2 nominal10Hz eligibility를 사용한다. Callback 횟수나 global 홀짝에 의존하지 않는다. 단일 inference worker + pending1개 latest-frame mailbox, 교체된 frame은 SUPERSEDED_BY_NEWER, 미실행/성공후보0/후보존재/실행실패를 구분한다. Confidence는 B3A CandidatePolicy 인자로 유지하고 production threshold는 미확정이다.

원 Camera frame/time과 monotonic enqueue/start/end를 분리한다. Warm-up 결과는 Shadow 통계에서 제외한다. 종료는 신규수락 중지→pending취소→active 제한시간 대기→seal이며, timeout은 FAILED/DRAIN_TIMEOUT 및 미완료frame으로 남기고 late result로 성공 판정을 바꾸지 않는다. Python thread 강제종료를 보장하지 않는다. 결과/event/duration history는 각각 명시적 용량으로 제한한다.

B1 collector는 pairing 후 RGB/Radar payload를 제거한다. 따라서 현재 history만으로 늦게 끝난 Camera F의 Radar F 조회를 보장하지 못한다. 향후 association은 같은 session/config/frame F의 bounded retention과 B2D eligibility를 사용해야 하며 최신 Radar로 대체하지 않는다. 이번에는 retention/association을 새로 구현하지 않았다.

첫 actual Shadow 환경은 기존 project venv를 바꾸지 않는 perception venv runner+worker(A안)를 추천한다. 별도 process IPC(B안)는 실패 격리가 낫지만 복사/프로토콜/종료 관리가 추가된다. 아직 환경 연결/설치/actual 실행은 승인·수행하지 않았다. 신규41/관련446/Windows·WSL각811 PASS, actual single-lead Shadow NOT_RUN. [상세 정책](M3_B3B2_DETECTOR_SCHEDULER_OFFLINE_2026-09-23.md).

## 2026-09-23 — M3-B3B3 unified runner / single-lead Shadow 설계

승인된 A안은 격리 perception venv의 단일process runner+단일 inference worker다. 같은 repository ROOT/src를 사용하고 pip editable 설치나 project venv 복제는 하지 않는다. 실제 import 조사에서 perception의 project/torch/torchvision/rfdetr/CUDA는PASS, carla만ModuleNotFoundError. 추가계획은 carla0.9.16 CPython3.10 Linux wheel 하나이며 설치0. Unified import preflight는 아직BLOCKED다.

기존 sensor ego 제어와 detector Shadow를 분리한다. Raw consumer의 accepted RGB handoff, 단일 scheduler clock owner, exact scenario lead ID allowlist/소유cleanup, static 실제RGB warm-up10회, same-frame GT2D projection, bounded result/event writer가 최소 후속 연결이다. Radar는raw만, association/Behavior/GT fallback 금지. Near-plane/화면clip/가림UNKNOWN을 구분하며 collection0.05와 production confidence/IoU 기준미정을 유지한다.

저장된Town02 road12 길이176.700315812m/ego s45~135와 실제Lincoln bbox를 확인했다. Bumper gap30m의 lead는s79.892381668에서20km/h로 시작하면 약17.425428146초 뒤 road끝에 도달한다. 전체90m ego주행동안 단순lead경로가 유지된다고 가정하지 않는다. 첫 positive detector 관측은 기존90mgeometry의8초moving window 후 시험종료safe stop을 추천하며90m완주PASS로 표현하지 않는다. 이범위 및 load60/warm30/drain5초·storage/overlay상한은 사용자 검토와 offline 구현 전 고정대상이다. Actual scene은NOT_RUN.

First Shadow PASS는 unified환경/동시CUDA/scheduler/registeredlead의 실제검출·동일frameGT비교자료/정상저장·안전정지·cleanup이며 detector production accuracy승인이 아니다. A안 native worker강제종료 불가와8GB concurrent VRAM은 여전히 위험이다. [설계/근거/미결정](M3_B3B3_SINGLE_LEAD_SHADOW_RUNNER_PREFLIGHT_2026-09-23.md).


## 2026-09-23 B3B4 실제 8초 Shadow 계약과 실패 판정 보존

사용자 승인에 따라 관측시간은 session전체가 아니라 warmup10+ARMED후8.0 simulationseconds로 확정했다. Sensor/Controller unchanged, detector/Radar는Shadow only. Exact ownedlead ID만허용,평가GT는same-frame projection에한정. Confidence0.05/positive nonzeroIoU는수집·관찰용이며productionaccuracy합격수치가아니다. 고정대표frame5개,200MiB,실제1회,모델/devicefallback·retry금지. 상세기준은 [B3B4보고서](M3_B3B4_SINGLE_LEAD_SHADOW_2026-09-23.md).

실행결과positive79frames를확보했지만lead잔존검사의API의미문제로cleanup.ok=false가나와전체FAIL유지. Independentactor0/설정복원과모순되는필드가있어도원본PASS로바꾸지않는다. 향후CARLA actor-description cache와live snapshot의구분을offline보완검토하되이번에는수정·재주행하지않는다. Scheduler inherited offline scope label도실제run증거와구분해기록했다. M2공식완료에는영향없음.


## 2026-09-23 B3B4 cleanup 의미 보완 / immutable offline re-audit

기존 destroy 이후 get_actor(None) 검사를 actor-description cache와 생존의 혼동으로 분리했다. 새 cleanup은 owned IDs/destroy 결과, current world enumeration, 독립 SessionObserver enumeration을 보존하며 예상 밖 actor도 FAIL이다. action 실패/absence 성공은 각각 기록하고 observer 누락은 UNVERIFIED. 실제 제어·Localization·Controller·Route·sensor/threshold 변경 없음.

신규30/M3관련483/lifecycle134/Windows·WSL각881 PASS(exit0), immutable 원본55/55 유지하며 corrected re-audit25/25 PASS. 원본 overall FAIL/lead_absent=false와 원본보고서를 그대로 보존하고 corrected infrastructure PASS를 별도로 기록했다. lead139/child140 destroy bool은 직접 기록 부재이므로 실행 source SHA와 빈 오류목록의 추론이라고 명시한다. 독립 post actor0는 직접 관측근거다. 새 live cleanup actualNOT_RUN, 이번 CARLA/API/재주행/commit/push/Notion0. 후보4795개/positive79/79는 정확도검증이 아니다. [상세보고](M3_B3B4_CLEANUP_REAUDIT_2026-09-23.md).


## 2026-09-23 B3B4 corrected verdict 승인 및 checkpoint

사용자가 original overall FAIL / corrected cleanup PASS / infrastructure CORRECTED PASS / positive YES / new live verifier NOT_RUN / production accuracy NOT_VERIFIED의 분리를 승인했다. 코드·테스트11개는 3b72885323d6d558e08b4e09e7d0f566c648479a로 commit/push. 문서6개를 별도 checkpoint하며 raw55/weights/venv/unrelated53개는 제외한다. 실제 diff가 새 runner/adapter와 cleanup 모듈에 연결돼 두 code commit을 인위적으로 나누지 않았다. 기존881 Windows/WSL PASS sourcehash일치, source변경/재시험 없이 checkpoint. 후속 B3B5는 기존 JSONL만 재사용하는 offline calibration이며 실제주행/새 inference/production threshold 적용을 승인한 것이 아니다. 원본 보고서는 변경하지 않았다.


## 2026-09-23 M3-B3B5 confidence / unmatched candidate offline calibration

B3B4코드11개3b72885/문서6개79fcd29 정상commit/push 후 기존 immutable79frame/4795candidate를재사용했다. 새inference/CARLA/API0. IoU0.3/0.5/0.7별 confidence집단·45row sweep·79row temporal series·class분포를분리. Positive79/79와달리 baseline matchable은78/73/64이고22996최대IoU0.06963이다. Unmatched는한GTlead와겹치지않은후보이며FP로단정하지않는다.

임시 shadow_candidate_confidence_threshold0.10을미적용추천: 각IoU baseline frame집합유지, 후보4795→1468(69.385%감소), mean/P95/max18.582/28/33.0.15부터추가lead loss. 단일run으로선택·평가했으므로holdout없음/production thresholdNOT_VERIFIED. Rawclass혼동과bbox작아짐을관찰했지만per-frame거리미저장이라거리-score관계를만들어내지않았다. Confidence외ROI/NMS/class/productionconfig/association/Behavior 변경0.

신규33/M3관련516/Windows·WSL각914 PASS(exit0), sweep독립검산45/45 PASS. 原본55hash/原보고서/unrelated53보존. B3B5미commit/미push·staged0/Notion0. 다음하나:임시Shadow0.10추천검토. [상세보고](M3_B3B5_DETECTOR_CONFIDENCE_CALIBRATION_2026-09-23.md).


## 2026-09-23 M3-B4A minimal Radar-camera association

사용자 축소 범위에 따라 same-frame matching, polar→local Cartesian, static Radar→Camera projection, bbox membership, overlap AMBIGUOUS, bounded Radar64frame(최대256 point/frame), B2D 원 startup eligibility 보존만 구현했다. Association 입력 threshold0.10은 적용하되 detector raw0.05는 유지한다. 기존 single consumer에서 처리하고 기존 runner --association으로 선택 연결, 종료 drain 뒤 마지막 결과/별도JSONL/summary/top-level 검사까지 준비했다. GT는 평가에만 있고 association/제어로 전달하지 않는다.

신규36/M3관련552/Windows·WSL전체각950 PASS(exit0). 초기33 PASS 후 추가GT독립성 fixture에서 서로 다른 임시session 이름을 비교해1 FAIL; fixture session을 동일하게 수정했다. 실패로그보존, production 수정으로 기대값을 맞추지 않았다. B3B4 원본55/unrelated53 SHA불변. 신규 module/test 2개와 기존 adapter/runner 최소연결 외 algorithm/config 변경없음. Historical replay복원·clustering·bbox expansion·gap·relative speed·새calibration 없음.

Actual Radar-camera association Shadow=NOT_RUN. CARLA/API/새inference/staging/commit/push/Notion0. 다음하나: 결과검토 후 fresh-session single-lead actual association Shadow1회. [상세](M3_B4A_MINIMAL_ASSOCIATION_2026-09-23.md).


## 2026-09-23 M3-B4B actual association Shadow 1회

B4A9개선별checkpoint85c79796380bb689a85e595e5d1d99f2b9ae2ba9 push; B3B5미커밋/관련없는파일보존. 전용PID16420 fresh→Town02명시load1회→8초single-lead --association1회. Run m3b4b-20260923-single-lead-01. Thresholdassociation0.10/raw0.05·기존모델/센서/제어/30m조건불변.

Processed79/same-frame79/missing0, GTbestpositiveIoU79 중 Radar evidence79(100%); IoU≥0.5 diagnostic73/73. 내부824점 중822ambiguous/2unique이므로uniqueidentity/productiongap검증아님. Rawdepthmean36.323/P95 37.913/max59.763m. Candidate ASSOCIATED50/AMBIGUOUS750/NO_RADAR_EVIDENCE643. Point전체3880, unique62/ambiguous902/unmatched2916. GT는사후평가전용.

Runtime18/18/exit0, INITIALIZING1/READY191/INVALID0/GTfallback0/collision0, Sensor/GTstop1.000000015/1.050000016s, cleanup/restore/independentactor0/newliveownedIDverificationPASS/serverexit0. 원run57/기존B3B4원55/unrelated53hash불변. 보조audit Path/string TypeError1회만helper에서수정/기록; production수정·actual재시도0. M3-B4B ACTUAL RADAR-CAMERA ASSOCIATION SHADOW PASS. 결과미commit/미push/Notion0. 다음하나:저장point로최소gap대표값·혼입처리검토. [상세](M3_B4B_ACTUAL_ASSOCIATION_2026-09-23.md).


## 2026-09-23 — M3-B4C GT 누락과 estimator 선택 보류

Initial gap29.997m를79frame truth로 취급하지 않는다. GT-best Camera candidate는 평가용이며 production lead selection이 아니다. UNIQUE-only1/79로 기본안에 부적합. 822 ambiguous점은 겹침 flag를 보존하고 선택bbox 분석에 포함. Far-tail 확인만으로 min/P10 우위를 확정하지 않는다. 네 후보를 명시 선택 가능하게 두고 temporary 추천은 INSUFFICIENT_EVIDENCE. 다음 actual에는 same-frame GT bumper gap 평가 기록이 필요하다. [보고서](M3_B4C_GAP_CALIBRATION_2026-09-23.md).


## 2026-09-23 — M3-B4D actual gap Shadow FAIL / harness guard

B4C2852c7bcheckpoint push 후 same-frame GT 기록/lead15 mode 최소 추가。Actual1회4.6s에서새ego>6m/s감독ABORT(6.028864m/s, gap30.255255m). B4B정상max6.109467m/s이력을사전에반영하지못한harness조건오류; Controller/association성능실패아님. RuntimeFAIL/ABORTED원본보존, 재시도0. Partial45/45GT/association, minMAE0.019951m;30m이상만있어temporaryINSUFFICIENT_EVIDENCE. Cleanup/restoration/postactor0/serverexit0PASS, stop1s미검증. 관련102/WindowsWSL976PASS;fixture인자순서2error테스트수정로그보존. 원B4D55/B4B57/B3B4 55/unrelated53hash불변. 결과미commit/Notion0. 다음하나:6m/s감독조건검토. [보고서](M3_B4D_ACTUAL_GAP_2026-09-23.md).


## 2026-09-23 — B4D corrected actual gap Shadow PASS

6m/s신규상한은기존B4Bmax6.109467/M2N0max6.122784와충돌한harness제약이므로predicate제거/새숫자교체0. Adapter/runnerpreflight/test3파일만수정,관련102/WindowsWSL976PASS. Correctedgap-02actual1회8.000000119s/79Camera=Radar=GT,collisionINVALIDfallback0,stopdraincleanuprestorationactor0/serverexit0PASS. Originalgap-01FAIL62hash보존. Minimum−0.772536moutlier/maxjump1.201775로채택보류;P10MAE0.027550/RMSE0.033880/P950.064769/max0.114139m로temporaryShadow추천. Production/holdout아님,GT-bestbbox평가용. Gap26.182~33.373m,point1029전부ambiguous/startupeligible. 다음하나:저장radialvelocity의부호/투영검토. Actual추가0/relative-speed구현0/FOLLOW0/commitpush0/Notion0. [상세](M3_B4D_CORRECTED_GAP_2026-09-23.md).


## 2026-09-23 — M3-B4E relative-speed offline validation

**M3-B4E minimal relative-speed interpretation offline validation PASS.** 저장 B4D corrected 79 frame만 분석. Temporary gap=P10 유지; temporary relative-speed=eligible bbox raw radial velocity median. Scalar proxy MAE0.033187/RMSE0.052929/P950.104485/max0.207110m/s, 부호79/79. 실제 순간 GT velocity vector 미저장: scalar proxy와 position-derived interval reference를 분리했으며 production=NOT_VERIFIED/actual relative-speed Shadow=NOT_RUN. 신규11/관련243 PASS(exit0), CARLA/inference/Notion0. B4D checkpoint17e3307 main push 완료, B4E미commit. 원본FAIL55/correctedPASS57 hash불변. Median은한run의GT-bestbbox평가용임시안이며정확한순간종방향GT검증은다음actual에서필요. [보고서](M3_B4E_RELATIVE_SPEED_2026-09-23.md).


## 2026-09-23 — M3-B4F actual gap + relative-speed Shadow

**M3-B4F ACTUAL GAP + RELATIVE-SPEED SHADOW PASS.** Actual1회/8.000000119s/79 Camera=Radar=exact GT. P10 gap MAE0.027558/RMSE0.033897/P950.064769/max0.114139m; median relative-speed MAE0.033151/RMSE0.052912/P950.104473/max0.207109m/s, 부호79/79. Same-frame ego/lead GT velocity 벡터 평가 전용 기록. Collision/INVALID/GTfallback0, Sensor/GTstop1.000000015/1.050000016s, drain/cleanup/restoration/postactor0/serverexit0 PASS. 신규9/관련252/WindowsWSL996 PASS. B4Echeckpoint2a58354 push완료; B4F미commit. Production추정기NOT_VERIFIED/FOLLOW NOT_RUN, M2 COMPLETE유지. 전용PID24712 fresh→Town02명시load1회→19/19runtimePASS→independentasync/null/rendered/actor0→정상WM_CLOSEexit0. Source136hash/원FAIL55/corrected57/unrelated보존. 다음하나:GT-free LeadVehicleObservation 최소연결. [보고서](M3_B4F_ACTUAL_GAP_RELATIVE_SPEED_2026-09-23.md).

## 2026-09-23 — B4G sensor-only 선택과 GT 평가 분리 / actual FAIL 보존

GT 없는 typed selector로VehicleCandidate+same-frameRadar+sensorEgoState+정적Route/lane만 사용한다. Positive P10 nearest,1e-6m수치tie시confidence/support/index;geometry ambiguity유지/velocityeligible median. 정적map폭4m,기존Route.project재사용. Shadow age3.2s는64framehistory범위이며FOLLOW제어허용치가아니다. Validabsence와failure분리, GT evaluator는선택저장후읽고feedback없음. Actual79/79overlap만으로PASS하지않는다:frame7289의혼합지지/낮은IoU후보가3.832208m과소gap을생성했으므로성능FAIL/FOLLOW보류. 원runtime인프라PASS와최종성능판정분리, 자동수정·재주행없음. [근거](M3_B4G_SENSOR_ONLY_LEAD_2026-09-23.md).

## 2026-09-23 — B4G NMS 단독 미채택

Frame-local confidence-NMS(0.3/0.5/0.7)→기존nearestP10만시험했다. 실패후보는정상bbox와IoU0.047401,어떤후보와도max0.080552라강한중복이아니다. 따라서NMS가전반bbox정렬을개선해도frame7289거리이상치를제거하지못함. Threshold추가하향/새ad-hoc조건/GTfallback/추정기변경없이correctedselector선정과actual재시도준비를보류한다. NMSutility는offline분석에만있고runtime에는연결하지않음. [비교](M3_B4G_DUPLICATE_REPLAY_2026-09-23.md).

## 2026-09-23 — B4G lane filter 단독 미채택

Duplicate suppression=rejected as fix. Point-level corridor도nearhit가±2m안(offset−0.763361m)이어서해결하지못함. Far-tail제거만으로P10순위가달라져7289오차악화,7153에단일점후보선택새outlier. Lane폭축소/height/pixel/support-count/temporal조건을추가하지않고point-level lane relevance insufficient로기록. Estimator와productionselector는그대로유지. 다음후보는minimumRadar support/coherence gate하나이며이번에는구현하지않음. [근거](M3_B4G_POINT_LANE_REPLAY_2026-09-23.md).

## 2026-09-23 — B4G temporary Shadow support≥6 추천

Pointcount2~6만평가했다. ≥6이79/79retention과7289largefalse-near제거를함께충족하며평균/P95가B4F에근접. 다만max0.210600m는B4F0.114139m와동등하지않고same-run calibration이다. 더먼거리/가림의leadloss미검증이므로production기준아님. Gate는GT입력없으며기존bboxsupport를그대로세고P10/eligiblemedian불변. Duplicate suppression/lane filter/coherence동시적용0. Runtime연결/actual은다음승인후. [상세](M3_B4G_MIN_SUPPORT_2026-09-23.md).


## 2026-09-23 — B4G support6 corrected actual Shadow

**M3-B4G CORRECTED SENSOR-ONLY LEAD OBSERVATION SHADOW PASS.** Support6만runtime추가,actual1회8초/valid79/absence0/invalid0. GapMAE0.027588/RMSE0.036261/P950.071404/max0.139268m,relativeMAE0.033143m/s,maxgapjump0.530523m. 355candidate reject/GT overlap79;collision0/cleanup복원actor0/serverexit0. 관련651PASS,original63hash보존. Temporary support6 actual1회/production NOT_VERIFIED/FOLLOW NOT_RUN. Local checkpoint0068794;push자동승인차단/새변경미commit. [보고서](M3_B4G_CORRECTED_SENSOR_ONLY_LEAD_2026-09-23.md).


## 2026-09-23 — M3-D first sensor FOLLOW actual1회

**M3-D FIRST SENSOR-BASED FOLLOW CLOSED-LOOP PASS.** Actual1회8초,CRUISE120→FOLLOW37cycles(frame6152/elapsed6.15s),validlead79/79,controlvalid157+startupwait3,stale/invalid/collision0. 기존Behavior/Controller불변,target5.5556→4.9144m/s,egoFOLLOW시작5.1608→마지막4.4198m/s. 정지포함minGTgap10.209499m,stop/drain/cleanup복원actor0/serverexit0. 신규9/전체1058PASS,원B4G두run126hash불변. B4Gcheckpoint e2cbbd7 push완료;M3-D미commit. FOLLOW37주기/undershoot관측으로production/장기안정성미검증. [보고서](M3_D_FIRST_FOLLOW_2026-09-23.md).

Freshness0.25s=기존B4Gage0.10+detector0.10+control0.05. 초기gap12m로기존FOLLOW진입11.333m를통과하도록구성하고12mShadow-onlyGTguard는FOLLOW에서제외;기존collision/route감독유지. 신호는scenario-disabled이며sensor인식으로위장하지않음. Generic sensor-lead-summary의고정FOLLOW NOT_RUN문구는metadata불일치로원본보존/최종보고명시.


## 2026-09-23 — M3-D sustained FOLLOW 범위 고정 및 완료 해석

사용자 승인으로 first FOLLOW checkpoint55aa525를 선별 push했다. 추가 actual은 초기gap10m/window10s의 1회만 수행했고 기존 headway1.5s/stop3m/decel2m/s²/freshness0.25s 및 모든 추정·제어 알고리즘은 유지했다. 연속5초는 production 기준이 아닌 통합 관찰 목표이며 timestamp first-to-last로 판정했다. 실제 연속5.400000080s PASS로 M3 FOLLOW 1차 통합 완료 처리 가능, production 성능은 NOT_VERIFIED다. 여러seed/반복성은 M5로 유보한다. 다음 후보는 센서 기반 앞차 정지 대응이며 이번에는 실행하지 않는다. [상세](M3_D_SUSTAINED_FOLLOW_2026-09-23.md).


## 2026-09-23 — M3-D2 stopped-lead actual1회 FAIL

Sustained checkpoint11파일 a079634a8a9b248522e2c05473a9ab8d825137fb push완료. D2는기존Behavior/Controller·freshness0.25/P10/median/support6불변,lead7초cruise후1m/s²감속·window18초·initial10m로사전고정했다. 신규5포함관련18/M3 669/Windows1067 PASS(exit0) 후fresh PID22468로actual정확히1회.

Window+10.650s/frame3231에서age0.250000003725s(frame3226)의strictfreshness위반으로INVALID→ABORT. Lead완전정지이전이어서정상stopped-lead응답PASS가아니다. Target감소/ego감속은확인;ABORT후brake1·finalspeed0·hold1s·collision0·minGTgap6.285480m·drain/cleanup/settings-weather-spectator복원·actor0·serverexit0. Runtime no_invalid는Localization에한정되며leadcontrolINVALID1별도기록. Frame3228후속결과는drain에존재하나제어반영지연원인은미확정;3.725ns 경계차이만을유일원인으로단정하지않는다.

원본FAIL/ABORTED60파일과manifest보존,기존FOLLOW두run/B4Gcorrected189hash불변. 실제실패후수정·튜닝·재시도0. D2미commit/미push/Notion0. 다음하나:저장된관측전달/소비timing과freshness경계진단. [상세](M3_D2_STOPPED_LEAD_2026-09-23.md).


## 2026-09-23 — D2 freshness boundary minimal offline diagnosis

**D2 freshness boundary offline correction verified.** Frame3226→3231은5ticks이고age0.250000003725s는5×float32(0.05)다. 기존inclusive0.25s 경계의수치구현문제를국소수정했다. 단RGB3227 arrival186.8ms/ingress지연 및3228추론58.7ms도실측되어순수FLOAT_BOUNDARY로단정하지않는다. Timestamp기준/약3.725ns표현오차만허용,0.30s완화없음. 신규포함관련19/M3 674PASS,원60hash불변. OriginalD2FAIL/ABORTED·stopped-leadNOT_VERIFIED·sustainedFOLLOW PASS유지. CARLA/commit/push/Notion0. [진단](M3_D2_FRESHNESS_DIAGNOSIS_2026-09-23.md).

## 2026-09-23 — corrected D2 actual1회와 meaningful stale

**M3-D2 CORRECTED SENSOR-BASED STOPPED-LEAD RESPONSE FAIL / runtime ABORTED.** Corrected actual1회 `m3d2-20260923-stopped-lead-02`. Frame1633/source1628 age0.250000003725s는허용됐고,1634의6ticks/0.300000004470s는정상INVALID→ABORT. RGB1630 arrival287.333ms,다음결과는abort보다5.846ms늦어실제pipeline지연이다. FOLLOW123/CRUISE87,정상lead/ego정지NOT_REACHED;ABORT후stop hold1s/collision0/GTfallback0/cleanup복원actor0/serverexit0. Original60hash보존. Freshness checkpointbf15cfd push완료,관련94/Windows1073PASS. 추가완화·재시도없음. SustainedFOLLOW PASS유지,stopped-leadNOT_VERIFIED/M2 COMPLETE. [보고서](M3_D2_CORRECTED_STOPPED_LEAD_2026-09-23.md).

5tick표현오차구제는실제작동,6tick거부도유지됐다. 정상FOLLOW정지와ABORT정지를분리한다. 지연의정확한root actor는미확정이며0.30s확대의근거로사용하지않는다. Timing보강/actual결과는미commit,Notion수정없음.

## 2026-09-23 — D2 client-side completed-result handoff

**D2 critical-path ordering fix offline verified; actual revalidation NOT_RUN.** 1628 결과는 다음 tick1630 시작28.082ms 전에 이미 완성됐지만 기존 runner는 tick/수집 후에만 관측을 조립했다. 316.517ms는 생성→assembly 시작 구간이며 단일 lock/IO 원인은 미확정이다. FOLLOW cycle 입구에 완료 결과 poll을 추가하고 기존 제어 전 poll도 유지했다. timestamp/source/freshness0.25s 불변. 신규2/관련96/M3 677PASS. run01 FAIL(float경계+delay)/run02 FAIL(6tick실제지연)/sustainedFOLLOW PASS 유지. Checkpoint faab0df push 완료, 새 순서 수정은 미commit. [진단](M3_D2_CRITICAL_PATH_2026-09-23.md).

## 2026-09-23 — D2 retry03 actual1회 FAIL

**M3-D2 retry03 FAIL / runtime ABORTED.** Actual1회 m3d2-20260923-stopped-lead-03, +10.700s/frame4408/source4402 age0.300000004470s로INVALID. 5tick허용1회/6tick거부1회. Early consume source갱신은ABORT전102회로실제작동했지만실제지연은남았다. FOLLOW124/CRUISE86,정상lead/ego정지NOT_REACHED. Min/finalGTgap6.213182/6.222846m,collision0/GTfallback0/stop hold1s/drain/cleanup/복원actor0/serverexit0. Checkpoint048fcc4 push,관련96/Windows1075PASS,원두run120hash보존. 추가수정·재시도없음. SustainedFOLLOW PASS/정지응답NOT_VERIFIED/M2 COMPLETE유지. [보고서](M3_D2_RETRY03_2026-09-23.md).


## 2026-09-27 — D2 no-catch-up tick pacing actual1회

**M3-D2 SENSOR-BASED STOPPED-LEAD RESPONSE PASS.** Actual1회 `m3d2-20260927-stopped-lead-04`,18초완료/FOLLOW275/CRUISE82,exact tick<50ms0,observation RTF0.990463. Maxage0.150000002s/5tick0/6tick0/INVALID0. Lead exact0+11.65s,ego≤0.2 +14.95s/normal hold2.85s,normal exact0 NOT_REACHED(last0.038635m/s,target0.104557). 기존≤0.2m/s·≥1s 정지기준PASS이며 finalization 제동후0과구분. Min/finalGTgap3.136827/3.136949m,collision0/GTfallback0/drain/cleanup/복원actor0/serverexit0. Pacer8/M3 685/Windows1083PASS. Retry03 checkpointff78f54 push;신규수정/결과미commit. D2세FAIL180hash보존/sustainedFOLLOW PASS/M2 COMPLETE유지. [범위·수치·한계](M3_D2_NO_CATCH_UP_2026-09-27.md).

M3 FOLLOW actual RPC 경계에monotonic_ns pacer만추가;M1/M2 default tick동작불변. Missed deadline을추격하지않고매request재anchor. Freshness.25/기존FOLLOW·Perception·scenario불변. 181.969ms stall뒤에도50ms간격유지. Runtime기존28checks PASS/runnerexit0,serverexit0. Exact0은normal path미검증이므로잔여creep를숨기지않으며수정하지않는다. Handoff미stage/Notion0/자동추가시험0.


## 2026-09-27 — 앞차 기능 제한된 1차 통합 완료 승인

**M3 lead-vehicle function = LIMITED FIRST INTEGRATION COMPLETE.** 현재 ODD에서 sensor-only detection/selection, temporary gap/relative speed, CRUISE→FOLLOW, sustained FOLLOW, stopped-lead response actual verified. Normal stop은기존 sensor/GT≤0.2m/s 연속≥1s 기준이며 actual hold2.85s. Normal exact0 미도달(last0.0386m/s). Production following/estimators/selector, exact standstill, general real-time guarantee, multi-vehicle/occlusion/multiple-seed robustness NOT_VERIFIED. D2세FAIL보존. 다음범위는 Front RGB traffic-signal offline foundation이며 actual은자동실행하지않는다.


## 2026-09-28 — 단일신호 RGB 오프라인 기반

**Front RGB traffic-signal ROI/color foundation = OFFLINE VERIFIED (synthetic). Actual signal perception / RED stop / GREEN restart = NOT_RUN.** 기존TrafficSignalObservation/WorldState/Behavior/Camera packet/Route projection재사용,explicit ROI+HSV policy만신규구현;production thresholds없음. 신규17/M3관련702PASS. 실제저장single-lead image는신호calibration근거없음. Missing/UNKNOWN과validabsence분리/GTstate입력0. D2checkpointdb918fe push완료,앞차LIMITED FIRST INTEGRATION COMPLETE 및exact0/production한계유지. 이번코드/문서미commit,CARLA/Notion0. [상세](M3_SIGNAL_OFFLINE_2026-09-28.md).

17tests 최초projection기대값오류1개수정후PASS,원로그보존. 실제HSVcalibration값은미선정;미확인/실패를absence로바꾸지않는다. 기존FOLLOW/Behavior/Controller수정0.


## 2026-09-28 — signal Shadow actual1회 준비 실패

**M3 TRAFFIC-SIGNAL RGB SHADOW FAIL.** Actual attempt1 m3signal-20260928-shadow-01;Town02 road5/lane-1/light28 geometry selected. Prepare settling spectator RPC10s timeout,server PID14900 exit3. RGB/PhaseA/B0,HSV/holdout NOT_RUN;cleanup FAIL/post restoration NOT_VERIFIED. No retry. Foundation checkpoint78dc12d pushed;new9+signal17 tests26/M3 regression711PASS. M2 COMPLETE/lead limited integration unchanged. [report](M3_SIGNAL_SHADOW_2026-09-28.md).

Zero-image server failure와perception accuracy를분리한다. No retry/repair. Dynamic state는evaluator/scenario만,control미연결.


## 2026-09-28 — prepare-only preflight failure

**M3 SIGNAL PREPARE-ONLY SMOKE FAIL** — runner JSON/native tuple-list static-target comparison defect; prepare0/20ticks0/groupfreeze0/actors0. Server8900 normalexit0/postTown02asyncnullactor0. Previous RenderThread path not exercised; no retry. [report](M3_SIGNAL_PREPARE_SMOKE_2026-09-28.md).
JSON list/tuple 비교오류를servercrash와분리한다. 수정·재시도없음.


## 2026-09-28 — static metadata serialization fix

**PREPARE-SMOKE HARNESS FIX = OFFLINE VERIFIED.** list/tuple 구조만 정규화; 숫자·identity·필드비교유지/tolerance0. 신규6/prepare8/신호34/M3회귀719PASS. 원prepareFAIL/이전RenderThreadcrash유지,actual0. [report](M3_SIGNAL_STRUCTURE_FIX_2026-09-28.md).
Container타입만동등하게만들고whole-dict gate를유지한다.


## 2026-09-28 — prepare02 render-thread crash recurrence

**M3 SIGNAL PREPARE-ONLY SMOKE FAIL.** prepare02 static preflightPASS/group28,29,30/freezeSUCCESS; tick5432–5434,completeiterations2/20,3rdget_spectator10stimeout. PID24496 RenderThread2 accessviolation0x0/exit3;cleanupFAIL/postunverified. No retry;originalfailurespreserved. [report](M3_SIGNAL_PREPARE02_2026-09-28.md).
Same-class crash재현,exacttrigger미확정;센서/HSV문제로해석하지않는다.


## 2026-09-28 — Prepare isolation A

CandidateA user-approved isolation changes only settling follow block. One PASS strengthens suspicion without proving necessity/causation;timingconfound and triggerNOT_CONFIRMED remain. No automatic FullShadow/CandidateB/C. [report](M3_SIGNAL_PREPARE03_ISOLATION_A_2026-09-28.md).


## 2026-09-28 — Full Signal Shadow02 directory ownership failure

Checkpoint8f9bad58ea9f0706cdb238027fb26fc30fcba056 push완료(signal16개/hunks만). DynamicfollowOFF runtime수정,신호38/M3회귀723PASS 후actual1회. Base20ticksPASS,ControlTap shared outputroot mkdir collisionFAIL;RGB0/HSVNOT_RUN. No servercrash/cleanup복원actor0/exit0. Auto retry/fixNO,원evidence31hash불변. Mockticktests가actualtapconstruction을검증하지않은공백명시. 다음하나:전용sensorchild directory+offlineconstructionregression검토. [보고서](M3_SIGNAL_SHADOW02_2026-09-28.md).


## 2026-09-28 — Signal output ownership offline correction

Runroot/selected는runner소유,sensors child는ControlTap exclusivecreation. SignalShadowAdapter의super folder만변경;M1/M2/SensorTap불변. 실제tapconstructor/writer 신규4/신호42/M3회귀727PASS,actual0;Shadow02FAIL/원본43hash보존. No commit/push. [report](M3_SIGNAL_OUTPUT_OWNERSHIP_FIX_2026-09-28.md).


## 2026-09-28 — Shadow03 actual1회 RenderThread failure

Runtimecheckpointef35b7533a1157d5beb89fada2f5000e8d6258eb push후 source불변으로actual1회. Ownership/ControlTap/GNSS137/IMU138/RGB139preparePASS,settling20+runtime1/skip21. 첫RGBqueueEmpty;serverRenderThread2 read0x1e30d0168 atCarla+0x2e63aa9/exit3. 기존execute0와동일signature아님. RGB0/HSVNOT_RUN,cleanupFAIL/postunverified. Hash43보존,no retry/repair/Notion. [report](M3_SIGNAL_SHADOW03_2026-09-28.md).


# Signal RGB-absence isolation — 2026-09-28

**M3 SIGNAL RGB-ABSENCE ISOLATION PASS.** Actual1회, RGB actor0/callback0, settling20/20 + runtime20/20, GNSS/IMU pair20/20, crash/timeout0, cleanup/restoration/postactor0/serverexit0. RGB/render-capture가 더 강한 의심 경로이나 root cause NOT_CONFIRMED. 과거 FAIL 유지; RGB/HSV/RED-GREEN은 아직 미검증. [보고서](M3_SIGNAL_RGB_ABSENCE_2026-09-28.md).

Production RGB 기본값 True 유지, 이번 isolation만 False. 신규3/신호45 PASS, full suite/WSL 생략. 임의 추가시험 없음; 새commit/push 없음.


# Signal RGB spawn/no-listen — 2026-09-28

**M3 SIGNAL RGB-SPAWN-NO-LISTEN ISOLATION FAIL.** RGB139 spawned/listen0, settling20/20; new telemetry stored callable is_listening in JSON → TypeError before runtime (0/20). Final result serialization also failed. No render crash, serverexit0/postactor0; signal restoration values NOT_SAVED. Experiment question unresolved, prior RGB-absencePASS/history unchanged. [보고서](M3_SIGNAL_RGB_NO_LISTEN_2026-09-28.md).

신규2/신호47PASS와 actualFAIL 분리. Main telemetry JSON 미커버가 원인. 원본 console/evidence 보존, 수리·재실행·commit/push 없음.


# RGB no-listen telemetry fix — 2026-09-28

**RGB NO-LISTEN TELEMETRY FIX = OFFLINE VERIFIED.** Existing listening helper reused; primitive metadata + failure persistence. 신규6/신호53 PASS, actual0. Original no-listen01 FAIL/runtime0/20/render NOT_EVALUATED 유지. [보고서](M3_SIGNAL_RGB_TELEMETRY_FIX_2026-09-28.md).


# RGB spawn/no-listen02 — 2026-09-28

**M3 SIGNAL RGB-SPAWN-NO-LISTEN ISOLATION FAIL.** RGB139/listen0/callback0 confirmed; settling20/runtime2 then RenderThread1 null EXECUTE crash. Telemetry/result saved. Active listen NOT NECESSARY for reproduction; root cause NOT_CONFIRMED. cleanupFAIL/postunverified/server0xC0000005/portsreleased. [보고서](M3_SIGNAL_RGB_NO_LISTEN02_2026-09-28.md).


## 2026-09-28 — RGB recovery attempt1 RHI gate BLOCKED

공식0.9.16에서 camera BeginPlay render initialization/listener 경로 분리 및 FreezeAllTrafficLights 의미 확인. Recovery 전용 global restore + bounded same-frame collection, launcher DX11/logging 준비. 신호60/60와 launcher26 assertions offline PASS. Fresh PID19460 하나 시작했으나 stdout/로그에 active RHI 선언 없고 DLL 존재만으로 확정하지 않아 prepare 전에 BLOCKED. 센서0/조작0/수집0, 독립actor0, WM_CLOSE 정상 exit0/portsreleased. 조건부 시험2 전제 불충족, 추가actual0. RGB recovery/ROI/HSV는 NOT_RUN, usable config NOT_ESTABLISHED. 기존224 evidence와 FAIL/PASS 보존. [상세](M3_SIGNAL_RGB_RECOVERY_2026-09-28.md). Commit/push/Notion 없음; handoff uncommitted.


## 2026-09-28 — RHI record-only actual recovery2회 종료

사용자 승인으로 RHI hard gate를 진단기록으로 전환. Signal64/64PASS 후 recovery02(actual1) road5 RGB139/listen1/callback0, settling20/runtime2 then tick10s timeout, RenderThread1 pure-virtual Assert; crashcontext D3D11, cleanup미확인/serverexit3. 서버종료/ports0 후 recovery03(actual2) road15/lane1 scene bypass; static matchPASS 이후 canonical s preflightFAIL, actor0/runtime0. Offline installed Map에서1.245768µm s왕복차이가 기존1µm를 초과함을 재현. gate 미수정. 복원24signals/settings/weather/view 및 postactor0/exit0PASS. 두 번 모두 종료, 추가실행/commit/push/Notion 없음. RGB/ROI/HSV자료없음; 기존기록보존. [보고서](M3_SIGNAL_RGB_RECOVERY_RECORD_ONLY_2026-09-28.md).


# Road15 canonical route / RGB recovery — 2026-09-29

**Canonical 생성 경계 수정: offline9/9 및 실제 서버9/9 full route PASS. RGB 운용복구: FAIL/미달성.** Fresh세션2/2사용. road15-rgb-01은 추가 사전검사의 map 초기화 누락으로 freeze/actor 전FAIL(정상exit0). 수정 후 road15-rgb-02는 settling20/20, RGBcallbacks5/동일frame연결4 후 runtime7번째 tick에서10s timeout. RED/YELLOW/GREEN 평가frame0/0/0, calibration/holdout0, 원본PNG미저장(ROI값3frame만보존). CleanupFAIL/복원·postactor0미확인. **20:55:07 KST 현재 PID8144/ports2000–2002 잔존, 정상종료요청불응; 강제종료미실시.** 새crashartifact없음, 정확원인미확정. 관련90/90PASS, source172/과거329hash불변, commit/push/Notion없음. M2/앞차완료와 과거실패보존. [보고서](M3_SIGNAL_ROAD15_CANONICAL_RGB_2026-09-29.md).


# Empty-road Front RGB positive control PASS — 2026-09-29

`m3rgb-20260929-empty-road-positive-01`: 실제 B2B 성공 경로(M3FrontAdapter/RawWriter)를 재사용해 stationary startup30 + observation200 ticks 완료. RGB230/230, 관측200/200, gap0, nominal10s(실제 simulation10.000000149s). 첫 전체 BGRA frame15786부터 즉시 보존 및 preview 확인. Collision0, cleanup/restoration/post actor0 PASS, PID17084 정상 exit0/ports0. Actual1회, 신규4/관련195 PASS. 제한된 RGB known-good baseline 확보; 과거 신호 crash/hang 원인 미확정과 모든 FAIL은 유지. 과거 PID8144는 별도 승인 종료 완료. M2/앞차 완료 유지. 신호 RGB/HSV/RED-GREEN 검증으로 확대 해석하지 않는다. [보고서](M3_RGB_EMPTY_ROAD_POSITIVE_2026-09-29.md).

결정: 신호 통합을 현재 성공한 original B2B camera/collector 경로 위에 최소 연결하는 방향을 우선한다. 이번 성공은 signal crash의 source-level root cause 해결을 증명하지 않는다. production 기본 capture semantics 유지, 첫 원본 저장은 sole consumer에서 즉시 수행하고 callback에 PNG/RPC를 추가하지 않았다. commit/push/Notion 및 두 번째 actual 없음.


# B2B signal natural-cycle stationary collection — 2026-09-29

**B2B-based signal RGB acquisition / natural-cycle color collection / sensor-pose ROI / temporary same-run HSV / lifecycle PASS.** `m3signal-20260929-b2b-natural-01`, actual1회, road15/lane1. RGB1230/1230(관측1200/1200), nominal60s, gap0. 신호 mutation0, 자연 RED920/YELLOW61/GREEN219(관측만), ROI1200/1200 및 대표lamp 시각정렬 확인. 임시HSV S≥.5/V≥.3, calibration587/587·holdout588/588 label일치. 같은run시간분할이며 exact server-state timing 독립입증/production 검증 아님. Collision/crash/timeout0, cleanup/복원/postactor0 PASS, PID11808 exit0/ports0. 기존 known-good 수집 경로/구성 유지, SignalRecoveryAdapter lifecycle 사용0. RED stop/GREEN restart closed-loop NOT_RUN, 과거 FAIL과 원인미확정 유지. [보고서](M3_SIGNAL_B2B_NATURAL_2026-09-29.md).

결정: B2B camera/listen/collector/RawWriter 경로 그대로, 신호는 setter 없이 별도 consumer로 연결. 첫 원본 즉시저장,120tick full표본/색상대표/ROI budget 및 시간분할을 actual 전고정. 기존유지소스187hash불변. Offline227/227, 분석핵심2/2. 과거실패 인과원인 확정 금지. M2 및 앞차 limited integration 완료 유지. commit/push/Notion0.


## 2026-09-29 — RGB signal limited closed-loop PASS

NaturalSignalAdapter 수집기준 유지, shared frozen HSV/full policy, same-frame sensor ROI, inclusive.25s freshness, GREEN distinct2, 명시적lead disabled, 정확한등록신호만8m회피gate예외. 공용제어수식/gain변경0. Route/ROI/constructor검사 및 관련260/shared52/연결16 PASS, 실제1200frame+transition25 replayPASS. Actual control-01 한 번: RED정지여유1.997588m/hold20.4s, GREEN재출발1.251861m, 최종여유.745649m/속도0. Collision/INVALID/ABORT0, lifecycle/exit0PASS. 원본FAIL역사/production미검증 유지, commit/push/Notion0. 상세 및 정책/시간/원본경로: [M3_SIGNAL_CONTROL_2026-09-29](M3_SIGNAL_CONTROL_2026-09-29.md).


## 2026-09-29 — 승인된 신호 성공 구성 선별 checkpoint

단일접근로 LIMITED ACTUAL PASS만 보존. M2/앞차 기존완료 유지, M3전체완료 아님. 성공import의존성/config완결성 및 별도Git snapshot258tests/launcher23assertions PASS. 과거260/52/16은중복집합이며새actual0. 실패isolation/DX11/B3B5/autosave/raw/handoff제외. RED정지1.997588m와재출발후endpoint.745649m구분, RenderThread원인미확정/과거FAIL유지. [상세](M3_SIGNAL_CHECKPOINT_2026-09-29.md).


## 2026-09-29 — 앞차+신호 최소통합 first actual FAIL

동일immutableRGB fanout, lead_enabledTrue, 기존support6/P10/median/.25s/GREEN2/Behavior·Controller 유지. WSL기존perception 환경(Windows신호단독과차이)에서 freshactual1회. 새runner `a.apply`/기존adapter `apply_control` 불일치로 첫startupcycle중단. 과거renderer·perception실패아님. Windows/WSL관련349/349각PASS는전체runner계약을커버하지못함. RGB31/Radar31/warmup10까지실제확보, detectprocessed0/normalcombinedcontrolNOT_EXERCISED. Cleanup/복원/postactor0/normalexit0/ports0. 실패후소스수정·재실행0. 다음은호출계약최소수정+실제첫cycleoffline경계검증하나. 과거PASS·FAIL그대로. [상세](M3_COMBINED_LEAD_SIGNAL_2026-09-29.md).


## 2026-09-30 — combined runner 호출계약 수정 및 제한된 통합 actual PASS

없는apply→기존apply_control수정, 호출시도/반환/완료cycle분리및실패row/result보존. 실제runner/상속apply_control/Controller/JSONwriter를실행한3신규경계regression 포함관련59/59Windows·WSL각PASS. 기존source/config차이는runner1개, 신규test1개. 동일조건actual1회 m3combined-20260930-lead-signal-02:647명령/완료, GREEN정지앞차2s보호, GT2.165743m재출발, minGTgap2.982772m, normalINVALID/collision/GTdecision0. Cleanup/복원/post0/exit0/ports0. 최종GT속도.035078m/s로기존≤.2m/s≥1s기준만PASS, exact0/REDmovingleadactual/M3전체완료아님. Original01FAIL불변; commit/push/Notion0. [상세](M3_COMBINED_CORRECTED_2026-09-30.md).


## 2026-09-30 — 승인된 combined 성공 구성 checkpoint와 RED 메모

Combined원본FAIL/수정후LIMITEDACTUALPASS및미커밋의존코드9파일선별. 별도Git snapshot핵심32/32 PASS, importclosure53/config4가실행본과내용동일. 오늘actual/추론/tuning0. 현재두차량정지선앞배치로는lead가먼저제한하므로RED지배검증부적합; 이전GREEN에lead가선행통과하는대안은교차로진입등범위확정필요. [checkpoint](M3_COMBINED_CHECKPOINT_2026-09-30.md) / [1페이지메모](M3_COMBINED_RED_PLAN_2026-09-30.md).

## 2026-09-30 — RED 조합 최소 범위 설계 재검토

현재 HEAD471bf10 및 저장 evidence/동일 SHA의 Town02 XODR을 읽기 전용 분석. road15 stop s11.7158635와 junction242 경계s0를 구분해 이전 “lead 선 이후 이동=교차로 진입 필수” 설명을 교정했다. road15 내부 이동 우선, 부족할 때만 road277 직진 junction 대안 별도 승인. 현재 lead 선경계 safety와 짧은 인지 route는 그대로 새시험에 적용할 수 없음; ego 제어route/Behavior/추정기는 보존. 가림/후보실패로 생긴 valid absence를 실제 없음/통합PASS로 간주하지 않는다. 기하·시야·자연주기/출발시간 미확정, actual READY 아님. 코드/설정/테스트/actual/commit/push/Notion0. 상세 M3_COMBINED_RED_PLAN_2026-09-30.md.

## 2026-09-30 — RED 전용 최소 오프라인 연결

자연GREEN lead1m/s→freshRED slow.2m/s×16s/ego2m/s출발 후보를 별도 config/subclass/runner로 구현. 차체전체road15 경계 및 brake예산, egoroute불변과인지route s1연장, 관측상실FAIL과strict cap판정. LocalMap/fullgate/실제runner경계포함 고유75PASS, actual0. 명목target비교일치이나 실제lead속도저하 sensitivity에서최대.5967m/s차이로동일trajectory보장못함; TIMING FEASIBLE_WITH_ASSUMPTIONS. 정확한표/실패test이력/미검증은 M3_COMBINED_RED_PLAN_2026-09-30.md. 기존GREEN성과·source·raw보존, commit/push/Notion0.


## 2026-09-30 RED actual 단일 실행 / fresh lead-loss FAIL

WSL/Windows 각고유75 핵심PASS 후 actual1회. Evaluator의3연속/0.10s/lead변위0.005m 및속도0.05m/s/ego sensor+GT와target감소근거를사전고정;0.2요청과종료hold는분리. Event4+sample13을7+10으로재배정,총byte불변. 실제bboxexact/초기gap검사및source/consume/명령시각기록. GREEN2후6.000s,source10419validabsence→control10420ABORT.636STARTUP완료/NORMAL0,RED성과미실행.선택탈락세부원인미확정;실패후runtime코드수정/재시도0.Cleanup/복원/postactor0/exit0/ports0.기존PASS유지.[상세](M3_COMBINED_RED_ACTUAL_2026-09-30.md).


## 2026-09-30 — RED detector512 run-specific LIMITED ACTUAL PASS

실행별detector-input512만허용하고공용기본384/모델생성384를유지했다. 공식predict shape override,새GPU동기화0. 이번제한적actual PASS를production/전체M3완료로승격하지않는다. [상세](M3_COMBINED_RED_512_2026-09-30.md).


## 2026-10-01 — RED512 선별 checkpoint

RED 준비·진단·512 override의 의존성을 함께 보존. 공용384 및 기존 제어/추정기 유지. 214 실행 source hash 일치, runtime closure57 동일(줄바꿈 구분), snapshot52/52 PASS. 과거 두 RED FAIL과 비교 분석은 별도 보고서로 보존. GREEN384와 RED512 LIMITED ACTUAL PASS를 전이하지 않음. Actual/추론/튜닝0. [검증·환경·한계·재개법](M3_RED512_CHECKPOINT_2026-10-01.md).


## 2026-10-01 — 도시주행 후보와 최소 offline 연결

기존 RED512 시연 LIMITED ACTUAL PASS 및 main 6cc37db18153d567f232840220f7b2f2a9b4cacc 유지. Town02 road5/lane1 → junction188 road224/lane1 좌회전 → road8/lane1, 신호 XODR467→461 후보를 로컬 Map으로 생성/검증. 213점/109.140m, 최소반경8.107m. 신규 신호 전환·곡률 speed profile·실제 제한 표시·offline apply_control/writer 경계 구현; 관련55/55 PASS. actual/Client RPC/추론/설치/commit/push/Notion0. 기존 코드/gain/추정기/config 불변.

20km/h actual 준비는 아직 미완료: Radar±15° 대비 gap8m 후면중심 최대44.827°로 회전 앞차 측정 문제, 두 signal stop/lamp binding 미확인, live junction-body/TM adapter 미구현. 현재 후보는 실행용 완성 시나리오가 아니다. [상세](docs/M3_URBAN_FOUNDATION_2026-10-01.md).

## 2026-10-01 추가 — urban sensor / curved measurement

한 개의 도시 전용160° Camera/Radar 후보와 same-frame surface projection / interval Doppler prototype을 추가했다. 기존 기본값·live 동작은 변경하지 않았다. 기하 시야는 조건부 확보되지만16–20m support/검출 성능은 미검증이고, 선택 경로 회전 진입/중간에서 속도 UNOBSERVABLE을 유지한다. gap_m은 뒷범퍼 식별 없이 채우지 않는다. 신규14개 Windows/WSL, 기존 관련63개 WSL PASS(중복 합산 없음). actual/추론/commit/push0. 자세한 수치·가정·다음 조건은 [측정 보고서](M3_URBAN_MEASUREMENT_2026-10-01.md)를 따른다. 이전 foundation 결과와 actual 역사는 유지한다.

# 2026-10-01 방향분할 정지 수집 — FAIL / 성능 미평가

전방기존+좌측yaw−45° RGB90°/Radar80°3500pps 후보 및 독립 collector 추가,관련51PASS. fresh session1회는 초기map Town10HD_Opt→Town02 baseline 준비누락으로 preflight FAIL. 배치/actor/수집/추론0,센서성능 NOT_EVALUATED. PID4044 WM_CLOSE후종료/ports해제,exit−1073741510(정상exit0아님),강제종료0. 원본FAIL보존. 다음한작업:기존Town02 baseline준비연결과잘못된초기map경계offline검증. 재actual별도승인. 상세: docs/M3_URBAN_SPLIT_STATIC_2026-10-01.md

---

# 2026-10-01 split-static-02 최신 결과

Town02 baseline 연결 수정 및 핵심11/11 PASS. 승인된 fresh session1회, 고정 정지배치5/5 수집, 원본30장/오프라인512 추론30회 완료. 회전 구간 left support20–70점으로 방향분할 센서의 제한된 유용성 확인. 그러나 배경 혼입으로 회전 surface/interval은 INVALID 유지, 속도·tracking·도시주행 NOT_RUN. cleanup/복원/post actor0 PASS, 서버는 WM_CLOSE 후 exit−1073741510(0xC000013A), exit0 미충족; 포트해제/강제종료0. 전체 정상 lifecycle PASS 아님. 원본01 FAIL과160°후보 보존. 다음 한 작업: 저장 자료 기반 보수적 간격구간의 배경 혼입·single-body 가정 검증. 추가 actual은 승인 전 금지. 상세 docs/M3_URBAN_SPLIT_STATIC_02_2026-10-01.md 및 CHATGPT_HANDOFF.md. 아래는 당시 기록.

# 2026-10-01 도시 점군·조건부 간격 replay — B

도시전용 point-envelope 및 rear-center 조건부구간 구현/replay완료. 정상20영상(5배치/10시각) 전체188후보,추론/actual0. 계산17구간은근사참조모두포함하지만폭7.624–12.537m로너무넓어VALID0. sensor-only확정선택0(모호10/invalid10). WSL신규15+관련14=29PASS. 기존baseline/직선기본/160후보/원본보존,02서버exit0미충족유지. 다음한작업:저장자료의정확한차체가능pose제약으로외곽근사보수성과관측부족분리. live/actual준비완료아님. 상세 docs/M3_URBAN_POINT_INTERVAL_2026-10-01.md 및핵심표/가정/실패사례는CHATGPT_HANDOFF.md. commit/push/Notion0.

# 2026-10-01 공통 차체 자세 오프라인 비교 완료

대표4개→같은고정방법나머지16개1회.188후보중17후보에서공통자세발견,원외곽보다직접투영탐색범위가좁음.그러나difficult8790부분bbox에4.862916m차두실행가능자세존재,8810은한격자해만찾아참조미포함(Case C).연속영역/부분집합미탐색으로원외곽보존,공식유효구간0/확정선택0유지.수치what-if만5선택/5모호/10무효;10scene모두어느한방향witness있음. WSL22PASS. actual/추론/튜닝/제어/commit/push/Notion0.다음정보한가지:영상전체차체윤곽·가시후면의위치대응.상세·극단자세수치는docs/M3_URBAN_COMMON_POSE_2026-10-01.md와handoff최상단.과거서버exit0미충족불변.

# 2026-10-01 자동 RGB 영역·자세 비교 완료

기존OpenCV없어설치없이SciPy watershed 한방법사용. 대표4장전체후보→유용성확인후나머지16장1회(188후보/136unique ROI). difficult8790 후보8 가까운15.415m coverage30.2–41.5%,먼20.278m74.8–99.0%로저장자세구분에제한적도움(A). mask오분류/높이·폭·도로면가정남음,후면모두REAR_NOT_IDENTIFIED. 기존gap범위/공식유효구간0·확정선택0유지. WSL6PASS. actual/추론/격자재검색/live/commit/push/Notion0. 다음필요기능하나:자동영역의부분누락·배경혼입품질/신뢰도표현. docs/M3_URBAN_IMAGE_REGION_2026-10-01.md와handoff에수치·이미지경로기록. 아래과거기록보존.


## 2026-10-01 — 저장 영상+Radar 임시 gap 초안

고정watershed seed4민감도,관측좌우경계+포함률+Radar잔차 점수를구현. GT조정0, 저장32자세만평가/전체feasible미저장한계보존.20영상188후보 평가와JSON출력, 관련고유15검사PASS. B: 일부순위개선이나최대abs3.403951m. 공식valid/확정0 유지. 다음정보는 후면/방향 영상대응, 격자/threshold반복하지않음. 상세 M3_URBAN_IMAGE_OBSERVATION_2026-10-01.md. actual/추론/live/commit/push0.


## 2026-10-01 — raw Radar 가시후면/측면 fitting

저장archive재선택아닌 bounded6시도 soft_l1 표면모델,반대면금지/ray가시성/근접잔여점보존.대표2source성립후고정20영상평가:8/10장면임시rear-gap,출력8개MAE .047497m,max .071284m.2미출력·6local시도중단보존.13신규검사PASS.공식valid0/선택0·control_valid=False.명목route rear-center가정/실제3Dmesh미확인.제한된A,다음정보는시간연속rear/side대응,이번추가실행없음. raw/기존archive/unrelated보존,actual/모델/commit/push0.세부 M3_URBAN_SURFACE_2026-10-01.md.


## 2026-10-01 — 시간 연속 표면 수집 COMPLETE / 분석 B

m3urban-20261001-temporal-surface-01 fresh1회. ego고정/NPC약7.066m이동, 관측400ticks/20s, 정상RGB400+startup2장, 누락0/same-frame200쌍각방향. 후면근거150/200시각, front70/left103, 예측16영상은실측제외. 실측MAE .047029/.153884m, 좌측max+.354364m; lateral최대.380789m와명목중심가정편향미해결. causal4+수집10검사PASS. cleanup/복원/postPASS,serverexit0/포트해제. control_valid=False/velocityNone/공식valid0·확정선택0. 다음한가지:저장rear/side시간정보로차체lateral상태식별가능성검토(미승인후속자동실행없음). docs/M3_URBAN_TEMPORAL_2026-10-01.md. commit/push/Notion0.



## 2026-10-01 — 자유 rear-center/lateral 상태 오프라인 B

새 m3_urban_lateral 구현·정상200시각 한 번 replay. rear165/side부분23/예측11/모호1, 숫자199이나 width/identity 전부미식별/control_valid=False. 실측gapMAE.104034/max.317219m, rear lateral max오차.515493m. 동일선택면105대조 MAE .087913→.087777로 거의동일; 중심·폭 gauge해결아님. 기존150/200·baseline보존. WSL11PASS, actual/추론/live/commit/push/Notion0/staged0. 다음필요정보하나:rear좌우끝점/전체폭의독립센서근거. 자동후속실행없음. docs/M3_URBAN_LATERAL_2026-10-01.md와handoff에실패·표·비용기록.



## 2026-10-01 — evaluator-only 차폭 대조 C

동일164/200표본에서 정확한 bbox 폭 가정: gap MAE 0.104490→0.125980m, rear-center lateral MAE 0.082967→0.100005m. 현재 두 면 없는36시각은 미평가. frame1513 lateral오차0.308793m 잔존, frame1771은0.525397m로 악화. GT로 선택/heading/표면을 바꾸지 않은 ORACLE_WIDTH_DIAGNOSTIC이며 sensor-only 성능과 구분한다. 사용자 중단 조건에 따라 RGB 폭 관측/형상 유지 NOT_RUN. 다음 우선순위 하나는 rear/side 면 선택과 공통 heading의 독립 일관성 근거. 폭/mask/예측시간 튜닝으로 자동 진행하지 않는다. WSL4PASS/exit0, actual/추론/live/commit/push/Notion0, staged0. 기존 baseline·false validity·공식valid0/선택0 보존. 상세 docs/M3_URBAN_ORACLE_WIDTH_2026-10-01.md.



## 2026-10-02 — ego-only 도시주행 오프라인 READY / 연구 PAUSED

연구 checkpoint 0d5dee73e12009b3255bcfd6e84f3e332c3d849d를 origin/main에 push/localremote동일/staged0 확인. 78파일 선별, 별도 snapshot15검사와 WSL12모듈 import/config PASS; raw 약1.65GB와 handoff/unrelated 제외. curve lead perception=RESEARCH/PAUSED, control_valid=False, oracle C, production FOLLOW 연결아님. 연구의 과거 next-action은 현재 승인아님.

새 ego-only config/adapter/control/runner 및 session-local2신호 binding, junction188 전체차체 corridor, 기존profile·panel 연결. lead_enabled=False/lead=None, detector/좌측센서0, B2B 쌍 수집 계약상 전방Radar만 유지(제어입력아님). road5→road224 좌회전→road8/213점109.14m,20km/h/회전약10.25km/h. A stop52.318m/B104.267m, B activate83.140m; 실제 RGB/동적회전검증은 NOT_RUN. Windows 신규14+관련10=24PASS(exit0), local carla.Map만 사용/서버RPC0. URBAN_EGO_ONLY_LIVE_READY는 별도 승인된 첫 actual 준비 의미. 코드 미commit/미push, gain/모델/센서연구확장0. 문서 docs/M3_URBAN_EGO_ONLY_2026-10-02.md에 재개 명령/창·종료절차/미검증범위. 사용자 화면준비+freshactual1회 별도승인 전 대기.



## 2026-10-02 — B pre-observation boundary OFFLINE FIX VERIFIED / actual0

원본 ego-only-01 FAIL 보존. A retire후 다음B 관측/cache를 activation과 분리; control activation83.139991892/freshness.25/HSV/Controller/route/profile 불변. 도시전용 static+actor identity와 produced/insertion/consume monotonic 추가. 실제front_s/time 합성regression 수정전ABORT→수정후source13918 age.050000000745 소비, safety경계 유지. 활성화시 YELLOW제약은 계산하지만 cap이request보다커 mode즉시STOP_SIGNAL은 아님; 가까운위치STOP_SIGNAL 별도확인. 28PASS/1지도SKIP/exit0. 실제saved timeline1회구조replay:13918원RGB없어 픽셀재분류NOT_RUN,13919YELLOW를과거입력으로삽입하지않음. actual/추론/튜닝/commit/push/Notion0,staged0. 상세 docs/M3_URBAN_B_BOUNDARY_2026-10-02.md. 다음은사용자검토/별도actual승인대기. overshoot22.040km/h OPEN/90도완주미검증/curvelead연구PAUSED 유지.



## Urban ego-only corrected-actual checkpoint

Original ego-only-01 FAIL; B boundary OFFLINE FIX VERIFIED; corrected actual NOT_RUN. Actual13918 RGB absent/B pre-observation visibility unverified,90-degree completion/B handling/endpoint unverified. Straight overshoot22.040094km/h OPEN, curve lead RESEARCH/PAUSED, M3 not complete. Selected closure snapshot14core tests PASS/47imports/3config loads. No actual/inference/tuning. See docs/M3_URBAN_LIVE_CHECKPOINT.md. Separate approval required before corrected fresh actual1.

## 2026-10-02 — Urban ego-only 최종 validation: LIMITED ACTUAL PASS

m3urban-20261002-ego-only-02 = **URBAN EGO-ONLY LIMITED ACTUAL PASS**. Source4613276a88ec9794520aaa08860a603aaa9d2f43, actual 전후source/config/test282파일SHA256변경0. 직선→A RED12.10s정지/GREEN2재출발→90°좌회전·road8진출→B pre-observation/cache→activation에서source5191/age.050000000745s 정상소비→B RED1.000000015s정지. 여유1.997490m,최종sensor/GT0. collision/controlINVALID/ABORT0,command825/825/825,serverexit0/포트해제.

B boundary는 OFFLINE FIX VERIFIED에서 이번limitedactual의실제동작확인으로진전. original ego-only-01 **FAIL preserved**. endpoint **NOT_EXERCISED**(B RED가정상종료조건). GT최고22.040094km/h overshoot **OPEN ISSUE/not tuned**,B UNKNOWN8cycle/SAFETY_STOP·FPS NOT_MEASURED 유지. curve lead **RESEARCH/PAUSED**,M3전체/production/30km/h/다중seed·날씨·교통검증아님. 상세 [최종 actual 보고서](M3_URBAN_EGO_ONLY_CORRECTED_ACTUAL_2026-10-02.md).

Urban ego-only 기능개발은 여기서 종료. 추가actual/튜닝/endpoint시험/연구재개를자동진행하지않고,별도사용자결정에따라프로젝트전체최종정리·평가표·발표/보고서준비로전환한다. 기존 NOT_RUN/승인대기 구간은 당시 기록이며 현재 실행 승인으로 재사용하지 않는다.


## 2026-10-05 — 발표 제작 역할과 인계 범위

사용자의 최신 인계 요청에 따라 원본 프로젝트는 목적·메시지·논리·필수내용·사실·수치·인용·근거를 책임지고 PPT Design House는 구조의 시각적 해석·디자인·레이아웃·PPTX 구현·검수를 담당한다. 이번 작업은 명세서·원본 ZIP 정리로 한정한다. Brief Draft,승인 Gate Pending이며 이전 S1–S4 assistant 시안은 사용자 승인 디자인이 아니다. 글자크기/실제font face/색/ratio는 제작측 제안·검증 범위,내용상의 고정문구·단위·필수조건은 보존한다.

전체19장 계획을 인계하되 묶음별 검토 흐름을 유지한다. 자료 충돌과 누락은 Open Questions에 기록하고 임의 사실·수치나 빈 대체파일을 만들지 않는다. 이 결정은 실제 기능개발/설치/주행/공개/전송 승인이나 개발성과 변경이 아니다.


## 2026-10-05 — 교수님 공지를 발표/개발준비 명세에 반영

교수님 사용자전달공지에따라계획발표일10월8일을기록한다.최종발표12/10내부가정이나PPT파일제출시각과구분한다.프로젝트목표를임의축소하지않고기능별담당·산출물,도구별설치/기본실행/통합상태,오픈소스재사용과직접기여,입출력계약,비교baseline과고정조건,10/8개발준비확인을보강한다.ROS2/SR의초기환경확인을11월본통합보다앞당기는것은검토용일정제안이며이번실행승인이아니다.

v1미인계원본은보존하고v2를새인계본으로사용한다.Brief Draft와승인Pending유지.교수공지의도구나열만으로Autoware/Docker/C++도입을확정하거나김태호를공식팀장으로추정하지않는다.문서/ZIP완료와팀전체개발준비완료는구별한다.


## 2026-10-10 — 현재 목표 재확인과 승인 전 로드맵

근거는 이번 대화의 사용자 직접 지침이다. 10/8발표후팀에서새기능/Core/정량목표를추가확정하지않았으며,사용자가재확인한현재목표2대표환경/정상IN_ODD90%이상/파일럿후반복수확정을따른다. 과거3환경/99%/100회와충돌하는계획은과거안으로보존한다. 단일비신호횡단보도보행자제한대응포함Core유지,LiDAR제외,센서수/배치·Town15미확정. 최대35km/h는미달성목표,안전사건0은성공률과별도다. 사용자내부완성목표는12/10이다.

평가자발언의화자불확실성은유지하고,다른팀질의응답에서추론한평가방향을공식신규요구로격상하지않는다. 실구현·재현·팀원독립실행증거를우선한다. 이번결정은문서기준정리이며알고리즘·임계값·기능범위변경이나실험승인이아니다.

endpoint종료경로분리의오프라인구현을첫작업으로추천한다. B정지조기종료와목적지성공을분리하고기존제어/관측정책을재사용한다. ERROR12한정재확인을선행한다. overshoot는원인진단후개선,Urbanlead는곡선센서거리/속도유효성해결후통합을제안한다. ROS2/SR호환성·최소실행은일정초기에별도승인후점검한다. 모든구현/actual/설치/commit/push는미승인이다. 상세제안은DEVELOPMENT_RESUME_2026-10-10.md를따른다.


## 2026-10-10 — 승인된 Endpoint 종료 모드와 평가 계약

사용자는 ERROR12 재확인 및 Endpoint 오프라인 구현·검증만 승인했다. 동일29개가 프로젝트내 temp에서28PASS/1SKIP(exit0)로 실행돼 구현으로 진행했다. 실제주행·설치·튜닝·commit/push 권한은 확장하지 않는다.

기존 설정에는 termination_mode를 넣지 않고 기본 b_stop으로 호환한다. 기존 endpoint fallback도 원래 판정 보존을 위해 유지한다. 신규 config에서만 endpoint를 명시하며 알 수 없는 모드를 거부한다. Endpoint 모드의 B RED정지는 관측 사실이고 성공 종료가 아니다.

새 EndpointCompletion은 제어 결과와 평가GT를 읽는 평가 경계다. 두 신호 통과, 정상endpoint 제동, 센서/GT ego원점의 평면거리와 경로잔여거리 절댓값 각각≤0.5m, 양쪽속도≤0.2m/s ≥1초 연속, 정상 명령반환/차체조건을 요구한다. 0.5m는 이번 구현의 명시적 평가허용치로 실제 달성값이 아니며 actual계획에서 다시 확인한다. 기존 0.25m endpoint 감속 여유/PI/HSV/freshness/GREEN2는 변경하지 않는다. 기존 StopDuration을 재사용하고 누락frame/time은 hold를 끊는다.

원래 max2400ticks/dt0.05/예산을 유지하고 timeout은 원인별FAIL로 남긴다. 정지 달성 뒤 cleanup/restoration/collision 실패도 최종FAIL이며 최종actual PASS에는 서버 종료 근거가 더 필요하다. B-stop legacy endpoint 판정과 신규Endpoint 엄격평가를 termination_mode로 구분한다. 최종72개71PASS/1SKIP으로 OFFLINE VERIFIED,실제종점은NOT_RUN. 상세 M3_URBAN_ENDPOINT_OFFLINE_2026-10-10.md.


## 2026-10-10 — Endpoint 실제 검증 범위와 성공 해석

사용자 직접 승인된Town02/20km/h/ego-only Endpoint actual 최대1회만 수행했고전체목표흐름과종점정지/정리/server exit0를확인했다. 새알고리즘/정책결정이나gain/threshold수정없음. 원본PASS_PENDING_SERVER_EXIT를수정하지않고서버종료/포트해제를별도assessment로결합해단일시나리오PASS로판정한다. 소스285파일해시불변이다.

Endpoint위치허용0.5m와whole-body검사는동시에필요하다. 정상0.25m전정지기하는안전경계와양립하지만종점+.5m 일부자세는미승인교차로이므로위치조건만으로허용범위를확장하지않는다. GT는평가/안전감독에만사용하며센서관측을보정하지않는다.

이번최고GT22.040094010km/h는overshootOPEN, B UNKNOWN19와SAFETY_STOP24도미해결품질사항이다. 중대fault주입/반복성/M3전체PASS로일반화하지않는다. 다음권장한가지는기존overshoot의저장로그원인분석범위검토이며추가actual/튜닝승인을뜻하지않는다. 과거10월2일B-stopPASS/원본FAIL과10월3일DEMO는그대로다.


## 2026-10-10 — Overshoot 진단의 증거 수준과 다음 후보

현재20km/h 요청의최대GT22.040094010km/h는올바른20target의추종오차다. 저장입력/동일코드로3341명령을재구성해양의적분잔량이음의P를넘어throttle을남긴사실을CONFIRMED로분류한다. bounded PI의적분제한/포화저장억제는존재하므로무한windup이라고단정하지않는다. 차량동역학·50ms구간차분속도영향은지지되지만기여량과수정효과는미검증이다.

첫가속기준의세원본최대값/패턴일치를확인했지만전체실행의통계적독립반복재현성으로확대하지않는다. 같은50ms표본의관측span과ZOH초과시간근사를구별한다. 낮은signal/curve/endpoint target추종과정상20cruise초과는분리한다.

다음권장후보1은Controller.step의유효비정지e≤0에서양의적분잔량해제정책하나이며아직미구현/미승인. gain·추정기·신호·경로를유지하고undershoot/명령전환위험과기존안전계약을검증한다. 보고서의수치기준은파일럿제안이지최종성능목표변경이아니다. 실제비교/추가튜닝은별도승인,EndpointPASS·과거FAIL·BUNKNOWN19·M3미완료유지.


# 2026-10-10 최신 — 후보 1 PI 적분 해제 오프라인 검증 완료 / actual 승인 대기

**A — OFFLINE CANDIDATE VERIFIED.** Controller 기본은 기존 Baseline이며 명시적 `release_positive_on_target`에서만 error≤0/양의 저장적분을 현재 PI 계산 전에0으로 해제한다. Kp/Ki·±2·포화저장·조향·센서·신호·속도프로파일·경로·Endpoint·cleanup은 유지했다. 새 Endpoint 설정은 정책 한 키만 다르고 기존 성공 설정/기존 테스트 원문은 변경하지 않았다. runner는 선택 정책을 config 보조 기록/result/control row에 남긴다.

기본 Controller가 과거 세 실행의3341명령과 stamp를 **차이0으로 정확히 재현**한 뒤 후보 명령을 비교했다. 각 실행의 센서 목표초과36표본에서 throttle36→0, 원본 peak4673/29855/59014의 throttle0.033736361/brake0 → 후보0/0.326263639. 최초 목표 도달 전 명령 동일. 각87명령 변화(초기80/첫 신호 감속7); 목표미달50표본의 throttle 최대0.36 감소, 목표미달 후보brake0. 10/10 곡률176/Endpoint128/SAFETY_STOP24표본의 명령 차이0, 정지요구 해제15회 명령 동일. 과거 속도 궤적은 고정입력이므로 새 최고속도·overshoot 개선·후보 Endpoint actual은 **NOT_VERIFIED**다.

최종 관련28모듈 **465PASS/0FAIL/0ERROR/0SKIP, exit0**(신규27/기존438). 최초검사는462메서드/461PASS/1SKIP와 로컬Map setUpClass ERROR1,exit1이었다. 분석용 carla import 전면차단이 원인으로, 기존 테스트를 제외하지 않고 로컬Map만 허용·Client생성차단한 새 검사에서 모두 통과했다. Client생성시도0/실제연결0. 프로젝트내 프로세스 전용TEMP 사용, 시스템/전역환경 변경0. 첫FAIL기록 보존.

초기 가속↔제동 직접전환0→5(1초최대2), 합성 target±0.01m/s 교대20입력에서19전환(작은출력≤0.00559). 보상제거 후 가속저하·경계진동·음의적분 잔류는 actual에서 확인할 위험이며 추가 gain/필터/히스테리시스 변경은 하지 않았다.

10/10 Endpoint **수정 전 Baseline actual PASS**,10/2제한PASS,10/3DEMO,과거FAIL을 보존한다. 실제22.040094km/h overshoot OPEN,curve lead RESEARCH/PAUSED,M3전체/M4/M5미완료 유지. 이번 CARLA서버/Client연결/tick/주행·추론·설치·튜닝·commit/push·Notion0. 기존 로컬지도 API 검사와 actual을 구분한다.

시작HEAD8f9914a86d1f831563b457260b7f434609dbcb03,modified10/untracked94/staged0/lock0,실제GitHub main NOT_VERIFIED. 시작890파일SHA256·Controller/기존수정runner/문서원문 사본을 새 `results/analysis/2026-10-10-pi-integral-release-offline/`에 보존했다. 기능2파일과문서6파일의의도한누적외기존자료보존은 preservation-after.json에 기록한다. 이전 실제/분석 산출물은 덮어쓰지 않는다.

**다음 행동 하나:** 동일Town02/20km/h/ego-only/자연신호/기존Endpoint에 후보1만 켠 actual1회 승인 여부 검토. 과거10/10을보존Baseline으로비교하며 별도Baseline재실행/자동재시도는 제안하지 않는다. GT/센서peak≤21.0,GT>20 ZOH≤1s,도달≤5s,기존tracking악화없음,불필요제동0/진동기준,신호·차체·Endpoint·cleanup기준을 실행 전에 고정하는 상세계획을 작성했다. 이것은 최종성능요구 변경이나 actual 승인 획득이 아니다.

[구현·검사·명령 비교·위험·단일 actual 제안](M3_URBAN_PI_INTEGRAL_RELEASE_OFFLINE_2026-10-10.md)

---



# 2026-10-10 최신 — PI 후보 1 actual 1회 완료 / 기능 PASS·비교실험 D

**종합 D — BLOCKED / NOT_EXERCISED(효과검증 불완전)**. 실행 전 차단이 아니라 승인된 `m3urban-20261010-endpoint-pi-release-01`을 실제1회 완료했다. **주행 기능은 PASS**: A RED32.200000480s→GREEN2→좌회전90.020774841°→B RED28.600000426s→GREEN2/B통과→Endpoint정지. 차체최소여유0.443397767m,종점센서/GT각평면거리약0.247589114m·잔여약0.247589107m,속도0/0m/s·21표본1.000000014901s. 명령1956/1956/1956,collision/관측적색위반/controlINVALID/ABORT0,cleanup/복원/runner·server exit0/포트해제 확인.

속도 비교 사전조건인 ‘첫 정상throttle부터 연속 초기CRUISE’가 신호 안전정지로 끊겼다. 첫throttle35236/t78.058678258,최초GREEN1정지35245(+0.45s),추가UNKNOWN/GREEN1정지35257–62·35275–80로 초기13표본이다. 기준/시작점을 사후 변경하지 않아 제어성능 공식항목은 NOT_EVALUATED/NOT_COMPARABLE. 초기중단은 첫적분해제35355(+5.95s)보다 앞이므로 후보PI분기의결과라고단정할수없다.

전체 실제 GT/센서 최고21.668653260/21.666138482km/h로21상한도초과. 참고공간구간(고정연속구간대체아님)에서는 Baseline→Candidate GT>20 ZOH1.85→0.40s,도달4.50→5.95s,MAE1.396892→1.914301/RMSE1.514676→2.119610km/h. 전체주행초과ZOH는1.85→0.80s. 정상CRUISE명령전환0→2/불필요brake0,안전정지포함초기전환8·1초최대4. 후보개선성공/순수인과효과/후보채택으로해석하지않는다.

후보 옵션이 실제Controller로 전달되는27개오프라인검사와 설치지도1개PASS,기존465PASS당시파일일치 확인(465전체를이번에재실행한것아님). 실제후보1952명령과Baseline1687명령을각원본센서입력으로재구성해수치·stamp차이0. PI내부값은직접로그아닌재구성이다. actual전후source/config/test/script287파일변경0,평가기준SHA동일,코드·gain·HSV·경로·속도cap·로깅변경0.

전체SAFETY_STOP30=A UNKNOWN15/A GREEN대기6/B UNKNOWN8/B GREEN대기1. raw신호invalid134는사전관측등의무효자료이며controlINVALID0과구분한다. 중대센서고장주입NOT_EXERCISED. 실제증거50파일/124,432,444bytes,기존sparseRGB만보존;전체영상/FPS미측정을녹화나측정완료로표현하지않는다.

서버1개PID18584/UTC2026-10-10T06:03:54.3570154Z,runner1회PID3076/06:06:07.695517→06:08:20.309476UTC,WM_CLOSE1회/강제종료0. 자연신호/기존renderer/NO_CATCH_UP·dt0.05유지. 관련포트와서버프로세스해제. 재시도·Baseline재실행·튜닝·설치·commit/push·Notion0. 과거PID/승인은재사용하지않았다.

HEAD8f9914a86d1f831563b457260b7f434609dbcb03,시작modified11/untracked97/staged0/lock0,remote main NOT_VERIFIED. 시작937파일및이번raw해시보존검사를수행한다. 과거Baseline Endpoint actual PASS,10/2제한PASS,10/3DEMO,원본FAIL,curve lead RESEARCH/PAUSED유지. 기본Controller는Baseline,overshoot OPEN,M3전체/M4/M5미완료다.

**다음 행동 하나:** 이번저장로그로초기A신호UNKNOWN/GREEN2 안전정지13표본의원인을오프라인분석할지사용자검토. 그원인을분리하기전추가actual이나gain/신호threshold수정을자동진행하지않는다.

[고정기준·실제시간순서·정량비교·그래프·보존·다음행동](M3_URBAN_PI_INTEGRAL_RELEASE_ACTUAL_2026-10-10.md)

---



# 2026-10-10 최신 — 초기 A 신호 오프라인 분석 복구·완료 / 원인 분석 B

사용자가 전원 종료를 알린 뒤 기존 분석 파일 57개와 입력·소스·기존 근거 1,103개를 확인했다. 누락·예상 밖 변경·손상 발견 0, JSON 19개 파싱 및 그림 4개/자산 20개 읽기 검증 완료. 기존 명령 재구성·픽셀 계산·그래프를 다시 실행하지 않았다. 저장되지 않았던 최종 보고서와 다음 실험 설계안, 이번 상태 기록·종료 감사를 새로 완성했다. 21:10:56 KST 새 환경 확인에서 Python/CARLA 프로세스와 TCP/UDP 2000–2002 점유 0. 과거 서버 receipt를 전원 종료 증거로 사용하지 않았고 OneDrive 동기화는 NOT_VERIFIED다.

**원인 분석 B — 부분 확인.** 초기 안전정지 13개는 GREEN1 확인 대기 3개(35245/35262/35280), 유효 RGB UNKNOWN 10개(35257–61/35275–79)다. 모두 fresh/valid, A XODR467/actor33, 목표0·throttle0/brake1. RGB source는12개이며, source35277을 두 번 소비해 control35279의 age는0.10초다. 같은 frame BGRA가 있는 UNKNOWN 4개 source/5개 제어 표본에서는 ROI 내부 녹색 지지 부족을 재현했다. source35274는1/112<1%,35275–77은ROI 안0/밖7개 녹색 픽셀로 ROI 아래의 전구를 놓쳤다. 첫 UNKNOWN source35256–60의 픽셀이 없고 정확한 카메라 pitch/roll·독립 GT 신호 위상도 없어 배경 원인은 미확정이다. threshold/ROI/GREEN2 정책을 변경하지 않았다.

저장 입력의 신호→판단→제어 재구성은 Baseline1691행/Candidate1956행의16개필드와 일치했다(STARTUP 제외 Controller3639호출). 후보 입력→Baseline 명령의 첫 차이는35355, 그 이전119호출은 동일하며 초기13표본은 모두 그 이전이다. 따라서 초기 안전정지를 후보 적분 해제의 직접 결과로 볼 근거가 없다. 이는 저장 궤적을 고정한 명령 비교이며 새로운 실제 궤적 예측이 아니다.

첫 정상 throttle 뒤0.45초에 연속 비교 구간이 끊겼다. 안전정지 명령 ZOH합0.65초와 실제 도달시간 차이1.45초를 동일시하지 않는다. **기존 actual 기능 PASS / 공식 성능 NOT_EVALUATED / 종합 D 유지.** GT최고21.668653km/h>21, 도달5.95초, MAE1.914301/RMSE2.119610km/h를 보존한다. 분석 B와 actual D를 구별한다. Baseline 기본값·후보 미채택·overshoot OPEN·곡선 lead RESEARCH/PAUSED·M3전체/M4/M5 미완료, 기존 PASS/FAIL 원본을 유지한다.

다음 실험의 **미승인 설계 제안**은 신호 없는 직선의 Baseline/Candidate 속도시험과 기존 Urban Endpoint 기능 회귀를 분리하는 것이다. 새 대표 평가환경을 추가하지 않는다. 정확한 직선 위치는 미검증이며, 새 시나리오·설정 구현과 actual 실행은 하지 않았다. 다음 승인 요청 하나는 이 전용 시험의 오프라인 시나리오·설정·검증 구현이며 Controller/Behavior/HSV 정책 수정·튜닝·CARLA 접속/주행은 제외한다.

이번 전체 분석 및 복구의 신규 CARLA/Client/tick/actual·추론·설치·기능 코드/설정 변경·튜닝·commit/push·Notion은0이다. 복구 검사는 새 결과 경로에 기록했다. 과거 분석도구 진단 실패 로그3개와 차트 생성 실패 로그1개도 그대로 보존했고, 이를 전원 종료 손상이나 actual 실패로 재분류하지 않았다.

[13표본 전체·복구 근거·그림·비교실험 설계·보존 감사](M3_URBAN_PI_INITIAL_A_SIGNAL_SAFETY_STOP_ANALYSIS_2026-10-10.md)

---


# 2026-10-10 최신 — 직선 PI 비교시험 오프라인 구현·검증 완료 / actual NOT_RUN

Town02 road12/lane-1/section0/junction-1, 정규 s25→145의 241점·120.005856088m 경로를 로컬 carla.Map으로 검사했다. 해당 road 신호 항목0, dense 0.25m 연결·전체 차체 계획 검사 최소여유1.075906274m, 지도경사0, 기존 곡률 cap20km/h 유지. 40.1m 측정 종료 뒤79.905856088m가 남고 기존 endpoint cap 시작은109.467790245m다. 실제 actor·stop waypoint·차량 물리·센서 준비는 LIVE_PRECHECK_REQUIRED다.

기존 Controller/Behavior/Localization/ROI/HSV/GREEN2/freshness/Urban runner/성공설정 수정0. 시험 전용 source5·script2·config4·test/support5를 추가했다. 같은 runner/공용 Controller에서 controller_integral_policy의 baseline 또는 release_positive_on_target만 선택한다. GT는 평가·중단 감독에만 쓴다. source/route/criteria/실제 물리/초기 상태의 쌍 조건을 검사하며 Controller를 독립 초기화한다.

측정 원점은 첫 정상 양의 throttle 적용 cycle의 센서 진행량/시뮬레이션 timestamp다. 상대0~40.1m 공간창, 고정0~15초 보조창/10~15초 후기창을 분리했다. ZOH 시간 가중 오차·초과시간·도달·명령 전환, 새 Baseline 대비8개 추종 비교를 구현했다. 21km/h는 후보 성능 기준이며 Baseline 중단/clamp가 아니다. 미도달은 성능 FAIL, 교란/누락은 조건 미성립으로 구분한다. 종점 정상정지와 finally 안전제동·cleanup을 분리하고 partial/pending을 보존한다.

관련 회귀527개 고유ID PASS/FAIL0/ERROR0/SKIP0/exit0, 중복8 ID는 한 번만 실행. 마지막 시험 전용 기록 보강 후 신규35PASS/exit0. 최종 범위는 기존493+신규35=528개 고유ID이며 재검사를 중복 합산하지 않는다. Baseline 기존 첫171행 중167명령/stamp 회귀 일치, 실제 SensorEgoProvider→Controller와 GT 분리 검사. 합성2개462행씩의 저장→평가기 연결에서 미도달을 의도대로 FAIL 처리. 이 합성 결과는 실제 주행/성능 PASS가 아니다. 프로세스 전용 내부 TEMP 사용, Client 생성 시도0/실제연결0/actual0/추론0/설치0/튜닝0/stage·commit·push0/Notion0.

기존 A 분석B·초기13=GREEN1 3+UNKNOWN10·35355 이전119명령 동일, Baseline Endpoint actual PASS, 후보 Urban 기능PASS/공식 성능NOT_EVALUATED/종합D 유지. 후보 기본값 미채택, overshoot와 ROI 관측 OPEN ISSUE, curve lead RESEARCH/PAUSED, M3전체/M4/M5 미완료. 35km/h와 IN_ODD90%는 미달성 최종목표, 대표환경 A/B2개, 본 반복 횟수는 파일럿 이후 확정이다.

시작HEAD main/8f9914a86d1f831563b457260b7f434609dbcb03, modified11/untracked99/staged0/lock0. 재사용300파일 사본·SHA와 이전 복구manifest를 이용하고 대용량raw 전체를 재복사/재해시하지 않았다. 원격main NOT_VERIFIED, OneDrive OUT_OF_SCOPE. 이번 폴더의 단계별 완료·최종 보존receipt와 각 테스트 ID/소스 해시를 보존한다.

**다음 승인 한 가지:** 새 기준(15초 보조창·시간 가중 오차·0.01 유의 명령)을 검토한 뒤 **새 직선 Baseline1→후보1의 최대 한 쌍 actual 파일럿**. 각 독립 세션/초기화/출력경로/종료증거, Baseline 안전·자료 실패면 후보NOT_RUN, 자동 보충0/튜닝0/Urban 자동실행0. 지금은 미승인이므로 실제 실행하지 않는다.

[파일별 구현·계산식·지도·회귀·파일럿 계획](M3_PI_STRAIGHT_OFFLINE_2026-10-10.md)

---


## 최신 결과 — 2026-10-12 기록 / 2026-10-11 Candidate 2 actual

**현재 M3 부분 완료. 새 Baseline 1회 + Candidate 2 1회 실제 비교 완료: 비교 유효성 PASS, 두 주행 기능·안전·종점·정리 PASS, Candidate 2 제어성능 FAIL.**

- Run ID: `m3pi-20261011-candidate2-baseline-01` / `m3pi-20261011-candidate2-candidate-01`. 각 새 세션, 서버 총2회, 재시도0. 사용자 이번 관찰 준비 답변을 확인해 실행했으며 과거 승인을 재사용하지 않았다.
- 시간창0~15초 GT 최고22.165569→21.736745km/h, 센서22.120976→21.691411km/h:21상한 FAIL. GT 초과3.50→1.00초는 Candidate 2 PASS(원값1.0000000149초, 기존1e-6초 허용오차).
- GT 도달4.50→7.15초, 센서4.50→7.20초:5초 기준 FAIL. GT 추종 MAE/RMSE1.454916/1.554276→1.478942/1.596559km/h. 거리·시간×센서·GT×MAE·RMSE 총8비교 모두 악화. 후기10~15초 오차도 악화.
- 첫 억제1.15초/센서14.11km/h. 목표 통과 순간 적분0 초기화는 없지만 조기 억제·도달 지연과 잔량·재가속이 공존. 원인 기여는 가설이며 개별 인과 입증 아님. 시간창 직접전환0→4회(1초 최대2, 해당기준 PASS), 센서경계통과13→4회(≤2 FAIL), 연속1초 정착 미확인.
- collision/INVALID/ABORT/SAFETY_STOP0, 종점 두속도0m/s·1초이상·위치/차체경계/적용 PASS. 각 Runner/서버 종료0, 소유actor·센서·설정 정리 PASS, 포트해제 확인.
- 실제 Candidate 2 trace563개 및 Baseline 명령549개, 합계1112개 정확재현. Baseline 내부I는재구성, C2는실제기록과재구성일치. 과거141오프라인PASS/1119회귀는 별도 이력이며 이번 재실행 아님.
- 제품코드·설정·평가기준314파일 불변. 기본정책 Baseline 유지. V1 원문·기존미커밋작업 보존, Git HEAD8f9914a86d1f831563b457260b7f434609dbcb03 유지, 원격main NOT_VERIFIED, commit/push 없음.
- **다음은20km/h 개선 지속**: 초기·회복 구간의 억제와 목표 근처 적분잔량을 분리 분석해 접근 활성화 범위를 제한하는 최소수정안을 검토한다. 아직 수정·튜닝하지 않았다. 25→30→35는각단계기준확정·별도승인 이후이며 현재미검증. 새로운 actual은 새 승인 필요.

상세: [실제 비교 보고서](M3_PI_CANDIDATE2_ACTUAL_2026-10-11.md), `results/m3/m3pi-20261011-candidate2-pair-01-checks/comparison.json`, `final-assessment.json`, `preservation-after.json`. 아래 과거 기록의 ‘actual 미검증/승인 대기’는 작성 당시 상태이며 현재 판정은 이 최신 항목을 따른다.

---



## 2026-10-12 최신 — Candidate 3 최소 구현·핵심 오프라인 검증 완료

**현재 M3 부분 완료. Candidate 3 `near_target_approach_rise`는 구현·오프라인 PASS, actual NOT_RUN/성능 NOT_VERIFIED. 기본정책은 Baseline이며 C1/C2 과거 실제 성능 FAIL을 유지한다.**

- C2 초기5초 양의 유입 억제 .308173m, 잔량/trial 감소 .378197m. 고정 입력에서 먼 구간 억제만 제거하면 명령 차이 적분 +.152517초이며 전체 억제 제거 차이의65.53%다. 실제 도달 지연의 인과 비율은 아니다. GT 차분도 초기 높은 상승률을 보였다.
- C3는 `q=clip(1-e/delta,0,1)`, `g=q*q*(3-2*q)`, `w3=g*w2`. 기존 δ=.5m/s/Tp=.2s/τa=.1s/τI=.75s 유지, 추가 상태·튜닝계수 없음. 20목표에서18.2 이하 억제0,18.2~20 연속 활성화. 초기 회복을 돕는 대신 최고속도 초과를 악화시킬 위험도 남는다.
- Controller·직선 plan/후보 평가 식별·session candidate3 선택 연결, 별도 `config/m3_pi_straight_candidate3.json`. Kp/Ki·안전·신호·센서·종료·평가기준과 기존3정책 보존.
- 핵심82 PASS(신규8+관련74), FAIL/ERROR/SKIP0, exit0. 최초 신규 session 테스트대역 파일 누락으로1FAIL 후 대역을 보완했으며 원본로그 보존. 실제 CARLA 실행 없음.
- 새 Baseline549+C2563=1112명령 우선 재현, C1570 포함 총1682개 명령·timestamp·I·trace 정확 일치. 원본metric3개와 최신comparison도 동일. 저장 입력 C3 명령 재계산은 실제 성능 예측이 아니다.
- 다음: 새 승인 후 fresh Baseline1회와 조건부C3 1회의20km/h 비교. 21상한/1초초과/5초도달/8추종/진동/안전 기준 유지. 결과가 같은 문제를 보이면 적분 변형 반복보다 PI이득·출력변환·차량응답을 함께 검토한다.25→30→35는 미검증, 단계별 기준·승인 필요.

상세: [집중 분석·구현·검증 및 다음 실행계획](M3_PI_CANDIDATE3_OFFLINE_2026-10-12.md). 근거 `results/analysis/2026-10-12-pi-candidate3-offline/`. V1 원문, 기존 미커밋 내용·과거 실제 원본 보존. HEAD8f9914a86d1f831563b457260b7f434609dbcb03, 원격main NOT_VERIFIED, commit/push 없음. 아래는 이전 시점 기록이다.

---



## 2026-10-12 최신 — Candidate 3 실제 비교 완료 / 성능 FAIL

**M3 부분 완료 유지. 새 Baseline1회→게이트PASS→새C3 1회: 비교 유효성PASS, 두주행 기능·안전·종점·정리PASS, C3제어성능FAIL.** Run ID `m3pi-20261012-candidate3-baseline-01` / `m3pi-20261012-candidate3-candidate-01`, 서버2회·재시도0·실행중코드/계수/기준수정0.

- 시간창GT최고22.165569→21.954086km/h,센서22.120976→21.933110:21상한FAIL. GT초과3.50→3.05초:1초FAIL. GT도달4.50→4.50초(센서4.55):5초PASS.
- 추종8개모두악화. 시간창GT MAE/RMSE1.454916/1.554276→1.632211/1.753673km/h,후기창도악화. 직접가속/제동0→8회(1초최대2로해당기준PASS),센서경계통과13→12회(≤2 FAIL),불필요제동0.
- 첫억제1.40초·센서18.454836km/h,w=.054456. 첫GT초과4.50초I1.712827/throttle.442325,센서초과4.55초I1.590135/throttle.142454. GT최고8.50초I1.363088/brake.046707. 도달후미달7.00→7.45초,1초정착미확인.
- collision/INVALID/ABORT/SAFETY_STOP0,종점거리약.248262/.249044m·양속도0·21관측1초이상정지,cleanup·복원·Runner/서버exit0·포트해제PASS. 새실제명령549+559=1108개정확재현(C3 trace실제기록,Baseline I재구성). 과거82오프라인PASS/1682재현과별도결과다.
- **다음결정: 적분정책추가중단, PI이득·출력변환·차량동역학응답종합분석으로전환.** 새Candidate4·튜닝·추가실행없음. C3미채택,기본Baseline,과거C1/C2 FAIL유지.25→30→35확장보류·미검증. 이번승인실행은완료됐고다음실행은새승인필요.

상세: [실제 비교 결과](M3_PI_CANDIDATE3_ACTUAL_2026-10-12.md), `results/m3/m3pi-20261012-candidate3-pair-01-checks/comparison.json` 및final-assessment/preservation-after.json. V1원문·기존미커밋·과거원본보존,316소스/설정/테스트불변,HEAD8f9914a86d1f831563b457260b7f434609dbcb03유지,원격main NOT_VERIFIED,commit/push없음. 아래는이전시점기록이다.

---



## 2026-10-12 — 다음 개선 방향 선택 — 구현 전

저장된 Baseline/C1/C2/C3 3개 쌍, 총3,339명령을 정확 재구성했다. 양의 적분이 초과 중 throttle을 유지하고 GNSS 구간속도와 비균일 차량응답이 함께 나타났다. Baseline도 brake0에서 진동하므로 전환 문턱이나 적분 정책 추가만으로 해결하지 않는다. 다음 한 방향은 센서 상승률에 따른 제한된 양의 출력 감쇠이며, 적분을 보존하고 초기/감속 회복을 보호하는 최소 설계를 별도 승인 후 검증한다. 계수/효과/변속원인은 미확정. 실제 Controller·설정·평가기준 변경 및 CARLA/튜닝/commit/push 없음. 과거 FAIL/V1/원본 보존. 오늘 작업 종료. 상세: `docs/M3_PI_INTEGRATED_RESPONSE_DIAGNOSIS_2026-10-12.md`.


## 2026-10-12 — Candidate4 출력 감쇠 구현 및 핵심 오프라인 검증

Baseline 적분을 그대로 쓰는 명시적 출력정책 `near_target_rise_throttle` 추가. δ=.5m/s, τ=.1초, 상승률 척도2m/s², 최대감쇠.5 한 세트. 기존 PI 뒤 throttle만 연속 비율 감쇠하고 brake/안전/적분정책/평가기준 유지. 신규10+관련82=92PASS,3,339개 기존 명령·내부상태와6개metrics 일치. 첫 잡음입력 혼입1FAIL 수정 및 기존 cp949 읽기10ERROR를 프로세스-X utf8로 해소했으며 원본 실패로그 유지. 감쇠 중 적분이2까지 증가할 수 있고 기존 anti-windup은 감쇠를 보상하지 않는다는 위험을 확인·기록했다. C3고정입력8.50초에는C4 throttle .039175가 남아 원본C3 brake .046707과 다르며 실제 성능은 미검증. 새 승인 후20km/h fresh 비교가 다음 작업, 이번CARLA/RPC/튜닝/commit/push 없음. 상세: `docs/M3_PI_CANDIDATE4_OFFLINE_2026-10-12.md`. V1 및 이전 기록 보존.


## 2026-10-12 — 속도제어 PAUSED 및 체크포인트

## 2026-10-12 최신 — 속도제어 보류 / 환경 B 개발로 우선순위 전환

사용자 결정: C4 actual 비교와 추가 속도제어 개발은 **PAUSED**, 완료가 아니다. C1/C2/C3 실제 성능FAIL, C4 오프라인92PASS·actual NOT_VERIFIED, overshoot OPEN, 기본Baseline 유지. 최종35km/h·대표환경A/B·정상IN_ODD 성공률90% 목표 유지. M0/M1/M2는 정의된 범위 완료, M3부분완료, M4 ROS2/ScenarioRunner·M5반복평가 미완료다.

기존 Urban ego-only 신호/회전 및10/10 Endpoint 실제PASS를 보존한다. 다음은 **환경B 인접 같은방향 차선변경 경로·측후방 관측 유효성 기반 허용/거부의 최소 오프라인 구현**이다. 측후방 관측 미구현이면 NOT_READY로 actual 차선변경을 차단한다. 이번CARLA 서버/Client/RPC/실제주행·센서실배치·튜닝은 승인되지 않았다.

코드 체크포인트 `e99788835ff2b39ba2391293acfcf555d6285eb7`: 관련56개 소스/설정/테스트 선별커밋. HEAD 아카이브와 선별파일로 만든 별도 복원 작업사본에서 핵심62PASS/exit0, 커밋 내용과 검사사본 일치 확인. C4를 정식 성능PASS로 승격하지 않았다. 경량근거 `docs/checkpoints/M3_CHECKPOINT_2026-10-12.json`. GitHub main 사전조회는 기존HEAD8f9914a와일치했으며 아래 문서커밋 후 정상push 결과를 별도 기록한다. raw/영상/모델/환경/임시물은 로컬보존이며GitHub백업범위가 아니다. 새다차선코드는 이체크포인트와분리한다.



## 2026-10-12 — 환경 B 최초 범위와 actual 차단

속도제어 추가 후보/튜닝은 보류한다. 다차선 첫 범위는 평탄한 단일 직선의 같은방향 인접차선으로 제한하고 실제 지도 ID/폭/변경허용/차체를 검증한다. Town06 road40 lane−3→−4, 10km/h 목표, 5차 보간 경로를 채택했다. 검출 없음은 CLEAR가 아니며 목표 앞·옆·뒤 coverage/시간범위가 확인돼야 한다. 센서 producer 미구현 상태에서는 실제 실행을 NOT_READY로 유지하고 명시적 합성 MOCK만 검사한다. 이동 중 위험은 복귀 대신 경로 방향을 유지하며 제동하되 실제 안전성은 미검증으로 남긴다. Baseline/기존 소스 불변, 새 기능은 안정 체크포인트 이후 별도 미커밋. 상세 `docs/M3_LANE_CHANGE_OFFLINE_2026-10-12.md`.


## 2026-10-12 — 환경 B 위험 관측 우선, 자유공간 허용 보류

이번 lane−3→−4는 오른쪽 이동이다. 기존 좌측 연구의 미검증 거리/정체성 추정 대신 기존 raw 추출/강체좌표 변환만 재사용하고 오른쪽 Radar2개(+45/+135도)의 최소 위험 수집을 구현한다. 실제 자유공간 증거가 없으므로 CLEAR를 생산하지 않으며 빈 관측은UNKNOWN이다. 차량 진행방향 속도/충돌TTC는None, 단일점의 짧은 차분은 진단용으로 분리한다. 실제 Adapter는 합성 허용모드에 진입하지 않고full brake정지수집만 허용한다. 기존 속도정책·경로는 유지하고 실제 차선변경 승인 전에 센서 수신/가림/정체성·전체구간관측 근거를 먼저 검증한다.


## 2026-10-12 — 정지 Radar 관측은 차량주행과 분리

기존세션 도구에 명시적 정지scope와1회예산만 추가한다. 표적GT는 Adapter 독립평가에 격리한다. 빈공간UNKNOWN, 대응반사점없음NOT_DETECTED, 자료부족NOT_CONFIRMED, CLEAR불허. 당일준비답변 전 서버를시작하지 않는다.


## 2026-10-12 — 정지관측 준비실패 후 반복실행 금지

서버1회가준비중비정상종료했으므로센서미실행NOT_RUN과인프라실패를분리한다. 프로세스/포트해제는확인했으나정상종료PASS로승격하지않는다. 추가관련프로세스및비로컬TCP연결의원인은미확정이며별도진단범위에서확인한다. 이번추가시작/시스템변경없음.


## 2026-10-12 — 확인되지 않은 자식 프로세스 허용 금지

Windows/WER에서원서버fatal app exit기전은확인했으나추가PID역할/근본원인은미확정이다. 정상자식오탐으로추정해보호게이트를완화하지않는다. CARLA명령줄·조회누락기록만추가하며새실제실행은로그/스택확보계획과새승인후검토한다.


## 2026-10-12 — M4 통신 분리 및 실제 차량 경계 유지

새 메시지 정의로 코어를 다시 작성하지 않고 기존 dataclass→버전 명시 JSON→std_msgs/String의 최소 경계를 선택했다. Ego만으로 안전한 WorldState를 합성하지 않으며 기존 관측과 경로를 같이 전달한다. 독립 simulation clock·세션·synthetic 구분과 벽시계 timeout을 검사한다. 코어 오류/통신 소실은 invalid/full brake로 고정하고 새 세션 전 자동 재개하지 않는다. 실제 actuator를 연결하지 않아 이 통신 Node가 기존 M3 신호/속도제약/안전감독을 대체하지 않는다. ROS2 환경 미확인/미설치에 대해 오프라인 PASS를 실제 통합 PASS로 승격하지 않는다.

CARLA 장애는 앱별 WER 수집 준비안만 작성하고 적용은 별도 승인 대상으로 남긴다. 같은 이름 자식 프로세스 역할이 불명확하므로 보호 검사 해제·Launcher 변경은 하지 않는다. 관련 보고서: M4_ROS2_THIN_WRAPPER_2026-10-12.md, CARLA_CRASH_CAPTURE_PREPARATION_2026-10-12.md.


## 2026-10-12 — M4 실제 통신 검증과 실제 차량 통합 구분

사용자 승인에 따라 기존 WSL에 Humble ros-base 및 필수 의존성만 설치하고 source/ROS_DOMAIN_ID42/ROS_LOCALHOST_ONLY1/RMW Fast DDS를 실행 프로세스에 한정했다. 실제 DDS5사례 PASS는 합성 센서 자료를 전달한 통신 계층 결과다. M3 신호·속도제약·독립 안전감독과 actuator를 우회 연결하지 않는다. 기존 .2초 watchdog/.05초 확인주기·오류고정 정책을 유지했다. 다음은 ScenarioRunner/OpenSCENARIO 최소 실행 구조와 CARLA 비의존 인터페이스, 실제 CARLA 통합은 서버 안정성 및 새 승인 이후다.


## 2026-10-12 — ScenarioRunner 고정 버전과 단일 소유권

0.9.16 호환 브랜치 대신 공식 릴리스태그 v0.9.16/94ff3b8af752bad2b9d464ad5105868906aa34c0을 고정한다. SR의 --agent/--openscenario 병용 금지에 따라 OSC external_control와 향후 동일 프로세스 callback 경계를 선택했다. 현재 구현은 proposal만 계산하고 실제진입은 NOT_READY 차단. SR이 World/차량/tick을 소유하며 기존 자체tick M3 runner 동시 실행 금지; borrowed-Ego 센서 lease와 독립 복원/안전감독은 다음 작업. 기존 인지 numpy2.2.6을 SR요구1.24.4로 강등하지 않고 격리 설치계획을 별도 검토한다. 기존 actual PASS는 배치 근거일 뿐 새 정지lead 시나리오 성공이 아니다. XSD PASS/runtime NOT_RUN 구분. 상세 M4_SCENARIO_INTERFACE_OFFLINE_2026-10-12.md.


## 2026-10-12 — SR 공식 custom controller와 격리 의존성

--agent/--openscenario 병용 대신 공식 AssignControllerAction module로 프로젝트 ScenarioController를 import한다. external_control의 빈 run_step을 제어연결 완료로 취급하지 않는다. SR World/차량/tick 소유, project 센서 lease 소유, 명령 proposal 전용의 경계를 유지한다. 실제 SensorEgoProvider의4origin 검증을 적용하며 센서코어는 수정하지 않는다. SR numpy1.24.4 환경을 별도 생성하고 기존 M3 numpy2.2.6 인지 환경을 강등하지 않는다. 추론은 기존 DetectorBackend 계약을 이용한 최소 별도worker 전달을 다음 실제통합 준비에 검토하며 범용 IPC는 만들지 않는다. 초기정지/18초 종료는 성공조건에서 제외, 접근1m/최종GTgap3m는 사전 확인 전 승인false. 실제 actuation·안전/복원 경계는 이번 오프라인 hook PASS와 구분한다. 상세 M4_SCENARIO_HOOK_OFFLINE_2026-10-12.md.


## 2026-10-12 — 한 SR 세션의 센서코어·적용·독립 평가 경계

공식OSC Controller를같은프로세스에등록하며 ML환경은합치지않고 원본RGB/출처를검증하는별도worker를사용한다. GT는독립배치/안전veto/평가에만두고, 유효absence에서도정지lead시험의가속은열지않는다. validlead를추적한초기CRUISE는접근에사용할수있으나 최종정지는FOLLOW·낮은목표속도·승인간격·정상적용을요구한다. 기존 기본20km/h/PI를바꾸지않고 승인된trial요청10km/h만BehaviorConfig로전달한다. SRManager tick에기존NO_CATCH_UP를연결하되공식초기batchtick까지동일pacing이라주장하지않는다. 서버준비영수증과외부종료근거없이실행/PASS를열지않는다. Windows관리자확인취소는별도실행차단이며코어/Radar실패로분류하지않는다. 상세 M4_SYSTEM_INTEGRATION_2026-10-12.md.

## 2026-10-12 — 명시적 실행 승인과 사용자 실제 관찰 사실 분리

사용자의 최신 지시에 따라 승인 범위 안의 실행에서 대화상 준비/관찰을 재질문하지 않는다. 실제 관찰은 NOT_CONFIRMED로 두며 같은RunId와 사용자지시SHA가 있는 명시적 면제만 승인경계에서 받는다. 기존 실행·수치·진단·센서·안전·소유권·OS권한 게이트와 기본 비실행을 유지한다. 재개03에서는 Windows가 두기존CARLA규칙 DeferToUser+주소제한을 거부해 부분WER를실제원복했다. 추가Edge정책변경은 이번적용범위에없어 미적용. 준비실패를성능FAIL로분류하지않고 동일Apply를반복하지않는다.
## 2026-10-12 — M4 방화벽 Edge 순서와 실패 원값 보존

기존 두 CARLA 규칙만 승인된 EdgeTraversalPolicy Block을 먼저 확인한 뒤 주소/포트를제한한다. 복원은 주소/포트 원상태 readback 후 DeferToUser, 마지막 앱WER 제거. 부분Apply실패는 같은관리자finally복구를 시도하고 프로세스종료시저장백업으로별도Restore한다. 실제04 적용·복원실검증PASS. 세션전제검사실패 원값 누락을 막기위해 snapshot을검증전에저장하며 검사는완화하지않는다. 부모/자식종료영수증파일명분리. 원인미확정상태의두번째서버는자동시작하지않는다.

## 2026-10-12 M4 지도 검증의 단계 분리

실제 읽기진단에서 버전은 양쪽0.9.16, 초기지도는Town10HD_Opt였고 공식 SR XOSC 로딩 전 Town02 guard가 차단했다. 초기 World는 정확한 버전·빈Actor·비동기/렌더링 조건으로 복원근거를 확보하고, 승인된 실제시험에서 공식 SR가 Town02를 로딩한 후 Actor 생성/base설정/tick 전에 Town02를 엄격히 확인한다. 기존 공통검사·정규화·Launcher/시나리오·평가기준은 완화하지 않는다. 이번 실제 load_world는0이며 수정후 실증은 별도 승인 대상. 이전 World복원 미확인을 소급변경하지 않는다.


## 2026-10-12 M4 재개06 실행과 복원 경계

새 승인 예산은 과거 소비기록과 분리하고, 센서/제어중단 후 인지워커를 먼저 닫아 공식 Actor정리 및 World복원 전에 종료하도록 조정했다. 제어·센서·평가기준 불변. 실제실행은 초기 수직낙하로 준비감독중단 후 서버ACCESS_VIOLATION/World복원 미확인까지 발생해 두번째서버를 시작하지 않는다. 부분기록으로 normal FOLLOW PASS를 만들지 않고 runtime result부재 및 Actor/World최종확인 누락을 그대로 보존한다. 다음은 미니덤프·저장로그 분석이며 단순 안전기준완화/맹목재시도 금지.


## 2026-10-13 — M4 Actor 물리준비와 정상 센서제어의 검사시점 분리

재개06은 공식spawn+0.2m 이후 최초tick에서 수직낙하를 정상정지lead위반으로 판정했다. actual Runner에는 두Actor≤0.2m/s 연속1s/준비제한2s 및 기존배치·차체범위 guard를 필수주입하고, 안정화 확인후 센서lease와 기존ReadinessGate를 시작한다. 준비 중 추가tick/수면/GT정상제어입력/기준완화0. 센서유효성·정상정지판정은 그대로다.

공식Provider가 두차량을삭제하므로 Runner의 중복Ego삭제를 막고 미제거는오류로기록한다. map/settings/weather/view 최종복원은 runtime단일소유, 단계영수증과현재World재취득·기존비교로만성공을판정한다. 서버응답소실/원본부재를PASS로승격하지 않는다. 지형렌더링 충돌함수만확정했으므로 랜더러설정/좌표/물리/안전기준은추측변경하지않는다. [재개07 근거](M4_SYSTEM_INTEGRATION_2026-10-12.md).


## 2026-10-13 — M4 재개08 무가속 경계와 실제 결과 분리

사용자 승인에 따라 정상코어 진입을 막는 명시적 BRAKE_ONLY를 최종 API경계에 추가했다. 기존센서/ActorPreparation/안전/PI 기준은 유지. 실제안정화·센서PASS와 정상FOLLOW NOT_RUN, 최종Actor잔존0과 초기World복원 NOT_VERIFIED를 분리한다. 지도복원 중 같은 지형렌더링 함수위치 충돌이 재관측되어 추가실행 없이 예산종료. 렌더링우회/정리경고완화/자동재시작은 하지 않는다. 근본원인 OPEN, 다음은 새원본에 대한 오프라인 검토.


## 2026-10-13 — M4 재개09: Town02 초기 실행 구조 준비 / native 충돌 원인 OPEN

A안(M4 전용 초기Town02/동일World복원)을 다음 진단 구조로 선택한다. UE4 EngineIni 사본은 설치파일을 변경하지 않고 두 default map key만 바꾸며, 실제 초기map 확인 전 적용성공을 주장하지 않는다. Legacy기본·전체World복원계약 유지. Actor즉시잔존은PENDING, 같은World최종잔존은복원차단으로 구분한다. B추가sleep/tick은근거없어배제, C소유서버종료대체는복원계약변경이라미구현. Unreal유발원인OPEN/actual미실행. 상세는 docs/M4_SYSTEM_INTEGRATION_2026-10-12.md 재개09.


## 2026-10-13 — M4 재개10: UAC 취소로 실제 진단 NOT_RUN

재개10 요구에 맞춰 초기/공식 SR/Actor 생성/정리/설정 복원의 A~E World.id를 기록하고, 공급된 Client의 지도 전환 API는 시도 근거를 남긴 뒤 호출 전에 차단한다. 잘못된 초기 지도에서 Legacy fallback 없음. 이번 요청에서 금지한 저장 RGB 워밍업만 명시적으로 생략하며 기존 live 경로·기준은 유지한다. 이는 5개 오프라인 검사까지 통과했으나 UAC 취소로 실제 적용은 NOT_RUN이다. 권한 취소 후 미소비 서버 예산을 근거로 UAC 반복 요청하거나 실제 결과를 가정하지 않는다.


## 2026-10-13 — M4 재개12: 종료코드 수정·동일 Town02 World 복원 PASS / 센서 준비·전체 Actor 정리 미완료

성공한 관리자 작업은 명시exit0, 실제실패는자식code를보존하고 parent는별도PowerShell의code를수집한다. 실제Apply0/Restore0과Runtime1을구분한다. vehicle/walker/sensor0 및 settings/weather/view일치만으로 전체신규Actor0/전체환경복원을주장하지않는다. 추가ID116과워커timeout을새원본에따라미완료로기록하며 기존raw RESTORE_VERIFIED는조건범위를명시해보존한다.


## 2026-10-13 — 재개13: 미확정 원인의 계측과 전체Actor 판정

READY를 모델로드와 첫추론/센서readiness로 구분한다. 과거 시간기록 부족으로 warmup 생략을 원인확정하거나 자동복구하지 않는다. 동기detect 실패반환을 늦출 협조적추가대기는 도입하지 않고 기존fail-fast kill·정상EOF3초/fallback을 보존하며 시각/이유를 기록한다. 공식friction미등록코드만으로 역사적Actor116 정체를확정하지 않는다. unknown객체삭제0, 같은World 초기전체목록과최종typed목록을비교해 신규잔존/증거누락시전체정리PASS차단. settings/weather/view 복원은 독립판정으로 유지한다. 다음 actual은 별도승인한 BRAKE_ONLY 계측이며 정상FOLLOW나근본해결로승격하지 않는다.


## 2026-10-13 — M4 재개15: 확인된 마찰 Actor 소유권·단일 정리 오프라인 보완

재개14 실제spawn/미등록/잔존 근거에 따라 공식SR을 변경하지 않고 프로젝트PacedWorld가 확인된 ChangeRoadFriction 반환핸들만 별도소유한다. 공식type·code identity/파일경로·현재session/World/초기ID/Provider미중복 확인이 전제다. manager정리시도 후 finally에서 한 번처리하며 timeout/소유권불명은 추가RPC·삭제차단, 실패재시도0. destroy응답과 독립최종전체Actor잔존판정은 분리한다. 오프라인25PASS, actual NOT_RUN/후속별도승인. 과거실패·코어/센서/제어조건 불변.


## 2026-10-13 — 재개18: 다음frame 제어확인과 단일 FOLLOW 종료owner

CARLA0.9.16 get_control은 ActorSnapshot cache이므로 정상제어의 n요청/n+1확인(추가tick0)을 선택한다. 확인 전 다음가속·StopSample 누적을 금지하고 terminal brake도확인한다. 기존StopDuration/안전수치는 유지한다. FOLLOW_ACTIVE에서18초를 단일계산하고 원본보존 실행XOSC사본의 ActStop·StoryboardStop·EventStart18초를 false ParameterCondition으로 치환한다. 실제종료는 공식manager.stop_scenario만 사용하며 manager가cleanup한다. 보통StoryboardStop은 공식0.9.16에서criteria_조건으로만 수집됨을 확인했다. 정상stop후보와 전체PASS는별개다. 오프라인84PASS+공식parser/트리/manager대역PASS, actual NOT_RUN. 새실행허가나Legacy지도전환 허용을 추가하지 않았다.



## 2026-10-14 — M4 재개22: 완전한 M3 실측 날씨와 단일 SR 호출 Adapter

공식 OSC1.0/SR0.9.16 환경 파서는 fog_distance0.75를 fog_density100으로, wind를30으로 변환하고 M3의 전체14필드를 표현하지 못한다. 원본을 수정하지 않고 실행XOSC에 지원 환경정보를 명시하되, 프로젝트 PacedWorld가 검증된 공식 OSCWeatherBehavior의 최초 호출 하나를 완전한 M3 값으로 변환한다. 다른 초기 setter와 경쟁시키지 않는다. InitialWeather/InitialEnvironmentSettings 완료 및 적용후 get_weather 일치가 센서준비·정상제어의 필수조건이다. 추가 SR 호출/변경은 실패고정, 복원은 별도 기존 lifecycle이 저장한 실제 초기값으로 수행한다. 기존 평가기준·인지/제어는 변경하지 않는다. 오프라인 검증 완료이나 실제 CARLA 적용과 오분류 원인·개선은 미검증이다. 생성XOSC를 프로젝트 Adapter 없이 실행해서 동일 환경을 주장하지 않는다.


## 2026-10-14 개발 종료 — 재개22까지 누적 Git 체크포인트

마지막 공통 main `1a41596742b8e3f911b3768eb3d0894581fc3fce` 이후 M3 환경B·M4 ROS2/SR·공통 실행도구와 전체 문서·작은 재현 근거를 조사해 저장한다. 상세 분류·원본 보존·복원 조건은 `docs/GIT_CHECKPOINT_2026-10-14.md`와 `docs/checkpoints/2026-10-14/` 참조. push 결과는 후속 영수증으로 별도 확인하며, raw/모델/설치본은 LOCAL_ONLY 또는 EXTERNAL_DEPENDENCY/원격백업 NOT_VERIFIED이다. 과거 문서·실험 원본·V1 그대로 보존, 새 기능·실험·추론·시스템 변경 없음.

최신 개발 상태: 재개22 WeatherGate **오프라인63 PASS / 실제 ClearNoon NOT_RUN**. 재개19 readback64/64 PASS·전체 FOLLOW NOT_PASSED, 재개20 분류소실 CONFIRMED, 재개21 주행날씨 UNKNOWN, RGB timeout·Unreal 근본원인 OPEN. ROS2 DDS 제한 PASS/CARLA–ROS2 통합 미완료, M3 부분완료·속도제어PAUSED/C1~3 FAIL/C4 actual NOT_VERIFIED·환경B NOT_READY 유지. 기본Baseline과 최종A/B·35km/h·90% 목표 불변.

다음 하나: **M4 재개23 — ClearNoon 적용 후 단계별 readback과 초기 날씨 복원을 단일 실제시험으로 검증**. 새 승인 이후에만 진행하며 이번에는 실행하지 않는다.

---



## 2026-10-14 — M4 재개24: WSL 1회 기동·Windows 주소 일치 / NETWORK_NOT_VERIFIED

기존 재개23 예정 ID의 승인 선택 경계만 추가하고, M4Town02/BRAKE_ONLY/워밍업0/서버1/주행·throttle0을 양쪽 실행 언어에서 강제한다. 준비 코드와 실제 승인 영수증은 분리하며 이번 actual 권한은 없다. 기존 보호 조건과 IP 상수는 변경하지 않는다. WSL 단회 기동 후 Stopped 상태에서 Plan을 호출하면 추가 기동될 수 있으므로 이번에는 호출하지 않는다. 다음 환경 준비는 첫 기동 안의 네트워크 수집 및 세션 유지로 절차를 보완한다.


## 2026-10-14 — 재개28 승인 dispatch 분리

미등록 승인ID는 Legacy 경로로 fallback하지 않는다. 재개28은 새 ID/Run ID·FOLLOW/M4Town02·동일World·WeatherGate·warmup0·서버1/주행1/재시도0 전용 예산에 엄격히 연결한다. 기존 등록 승인경로와 BRAKE_ONLY 유지. Windows 기존 Restore는 독립 -File 자식 Process.ExitCode와 before.json 독립readback으로 확인한다. 정상 FOLLOW 단일actual PASS는 ROS2 제어경로 통합이나 분류 강건성 완료를 뜻하지 않는다. 상세 resume-28/README.md.


## 2026-10-14 — 재개29 ROS2–SR 소유권 검토

오프라인 설계만 수행. B안의 단일 ScenarioCoreBridge 원격계산과 기존 SR tick/ScenarioActuation·GT veto/readback 유지 방향 선택. 기존 ThinCore는 기본속도/차량기하/route·endpoint·provenance 경계가 다르므로 직접 대체 금지. session만 있는 v1 메시지에 없는 World/ego/request 및 EgoEstimate/LeadSelection 근거·원자reply는 별도 scenario schema 제안으로 남김. 운영구현은 미착수.

저장 resume28에서 core 검증 시작 간격 최대.234596751s, .2초 초과9개. 기존 .2초 watchdog 대역에서는 timeout latch; 실제 DDS 지연으로 해석하지 않고 기존 감시기 완화 없이 통합의 실행 제약으로 기록. 기존관련27+특성3 검사30PASS/exit0, 운영소스/설정/기존테스트 변경0, WSL/ROS2/CARLA/UAC/신규추론/commit/push/Notion0. 다음 별도 승인 작업은 B안의 CARLA 비의존 통신·단일코어 경계 오프라인 구현. M4전체미완료, 과거FAIL/OPEN 보존.

전체 변경대상·소유권·시계·장애·검증안과 근거는 `results/analysis/2026-10-12-m4-system-integration/resume-29/README.md` 및 같은 폴더 JSON/검사로그 참조.


## 2026-10-26 — M4 재개29 설계 재검토: 자체 ROS2 단일 코어 / 실제 통합 NOT_READY

기존 SR tick·센서·최종 ScenarioActuation을 유지하고 DDS를 통해 기존 ScenarioCoreBridge 한 개만 호출하는 최소안을 확정했다. 일반 ThinCore의 기본20km/h·차량기하·입력계약은 재개28과 달라 직접 대체하지 않는다. 새 scenario request/reply codec, 단일 backend 선택, SR 응답 감시·실패제동, 소유 ROS worker 정리가 필요한 **향후 구현**이다. 첫 수정 파일은 `src/autonomy/ros2_contract.py`.

- 공식 CARLA ROS Bridge의 passive/synchronous_mode/wait-for-control은 우리 자체 Node에서 읽지 않는다. passive는 tick을 맡지 않는 설정이지 apply_control 금지가 아니다. 공식 Bridge 추가 대신 자체 rclpy 경계를 선택. 프로젝트/저장 패키지 근거에서 공식 Bridge 사용은 발견되지 않았으나 현재 WSL 설치·실행은 NOT_VERIFIED(WSL 미기동, Windows CIM 조회 접근불가를 부재로 해석하지 않음).
- `use_sim_time`은 일반 rclpy Node에도 적용된다. 현재 watchdog create_timer는 clock 미지정이라 /clock 정지 시 callback이 멈출 조건부 위험이 있다. **steady clock 감시 분리**가 다음 구현 선행조건이며 이번 미수정. 자체 JSON SimulationClock은 ROS /clock과 다르다. .2초 감시/.05초 timer·센서 freshness·추론2초는 완화하지 않음.
- 저장 SR 처리간격 .2초 초과9개/최대.234596751s는 기존 제약으로 유지. DDS 지연 실측이 아니며, 새 경로의 실제 예산 검증 전 차량시험은 차단. 감지시각과 실제 제동/readback 시각을 구분한다.
- 이번 집중 **7 PASS / FAIL0 / ERROR0 / SKIP0 / exit0**(기존계약4+특성3). clock 미지정 확인은 위험 식별이지 해결 PASS가 아니다. 기존29의30PASS와 DDS5사례/출력32개는 과거 근거 그대로 보존. 새 통합·DDS actual은 NOT_RUN.
- 체크포인트: 시작 시 미반영14파일(코드/테스트8+문서6). 재개23~28 분석/raw 목록 **802파일·328,929,167bytes, tracked0/ignored802**. 대용량 raw와 Git 문서/소스 대상을 분리한 목록만 작성했으며 백업/commit/push 없음.

상세 코드 호출도·소유권/메시지/시간 계약·공식 출처·검증계획: `results/analysis/2026-10-12-m4-system-integration/resume-29/review-2026-10-26/README.md`. 체크포인트: 같은 폴더 `CHECKPOINT_TARGETS.md`, 파일별 metadata `checkpoint-inventory.json`. 재개28 직접 FOLLOW163/163 및 전체원복 PASS, 재개19 NOT_PASSED/64readbackPASS, 과거분류원인/timeout/Unreal OPEN, M4전체미완료 유지.

운영소스/설정/기존테스트 변경0. CARLA/RPC/SR actual/WSL·ROS2기동/새추론/UAC/시스템변경/commit/push/Notion0. HEAD `d5ee2cd3da9906111880d63cc96d5e5c07f30a13`·V1·과거V2/기존29/actual/미커밋 보존. 다음 별도 승인 작업은 **scenario codec과 단일 코어·로컬 통신실패제동의 오프라인 구현**이며 실제 실행 승인이 아니다.

---



## 2026-10-26 — M4 재개30: 독립 로컬 체크포인트 PASS / Scenario codec 오프라인 구현

기존 성공 경로를 수정하기 전에 **970파일·332,441,379bytes**를 `results/analysis/2026-10-12-m4-system-integration/resume-30/checkpoint/files/`에 실제 일반 파일로 복사하고 SHA256 전수 대조·복원용 사본 읽기를 확인했다. 기존 미반영14개 및 Git 제외802개(328,929,167bytes)를 포함하며 이전802목록 대비 추가/누락/크기차이0. V1 519,340bytes/SHA fc18118726a656bd3100cb5d3694be8b72ca5ba8fceceba1870f64bc0a0fde94 보존. 같은 로컬 저장장치의 사본이며 GitHub/외부 백업은 아니다.

- 운영 수정은 **src/autonomy/ros2_contract.py 하나**. 기존v1을 유지하고 `autonomy.scenario.v1`의 ScenarioBinding/Request/Reply와 encode/decode, `scenario_reply_from_core`를 추가. Run/Session/World/Ego/config/request ID·clock, EgoEstimate4 origins·전체 LeadSelection, 기존 core command/detail을 검증·보존한다. 응답은 항상 applied=false/actuation_enabled=false/command_is_proposal=true다.
- 현재 계약은 READY+유효 on-route sensed lead의 요청만 허용한다. INVALID/STALE/누락/absence를 정상 요청으로 만들지 않는다. 거부 시 실제 제동 연결은 아직 없다. 응답 RUNNING/ABORTED와 validity·사유·명령을 구별한다. source/frame/time·NaN/Infinity·누락/추가필드·타입·식별/상관관계·명령 범위/정지모순을 검사한다.
- 신규15+기존v1/Thin16+direct core관련3 = **최종34 PASS/FAIL0/ERROR0/SKIP0/exit0**. 첫33검사는19PASS/14ERROR였으며 기존 asdict의 Enum/tuple 표현을 코덱에서 JSON으로 정규화해 해결했다. 원본 실패·수정 로그 보존. 기존 core/Controller/안전 기준 변경0.
- 재개28 저장163개 요청·응답 전체 왕복 동일. producer selection82+stride2 원본재사용81의 모든근거 보존. direct와 codec 경유 기존코어의 명령/target/PI 동일, 당시 저장 command/target163개와도 차이0. **저장입력 재계산이지 새 actual이 아니다.** v1 329표본의 직렬화 바이트가 변경 전 사본과 동일.
- 중복/역행/late reply 추적·단일remote backend·SR 응답 감시/실패제동·steady-clock watchdog·ROS worker cleanup은 **NEXT_STEP 미구현**. 코덱의 correlation 검사는 현재 요청 대조이며 replay 방지가 아니다. .2초 watchdog/2초 추론 제한 및 timer clock 위험을 그대로 유지한다.

근거·필드표·매핑·diff·검사·보존: `results/analysis/2026-10-12-m4-system-integration/resume-30/README.md`, `checkpoint-manifest.json`, `tests-01/02/03.json/txt`, `saved-evidence-02.json`, `preservation-check.json`. 운영 변경파일 외에 신규 테스트 `tests/test_ros2_scenario_contract.py` 및 문서/분석만 추가했다. 기존14개 미커밋 및 V1/과거V2/actual 보존, HEAD `d5ee2cd3da9906111880d63cc96d5e5c07f30a13` 유지, commit/push/Notion0.

CARLA/Client/RPC/SR actual/WSL기동/실제ROS2·DDS/새추론/UAC/시스템변경/차량명령적용0. 재개28 직접FOLLOW163/163 PASS와 재개19 NOT_PASSED, 과거timeout/Unreal OPEN 및 M4전체미완료 유지. 다음 별도 승인 작업 하나: **기존 ScenarioCoreBridge 단일 backend + SR 요청추적·응답감시·로컬 실패제동·worker 정리의 오프라인 연결**. 실제 통합시험 승인 아님.

---



## 2026-10-26 — 재개31 단일 Scenario 코어와 명시적 오프라인 backend

ROS 일반 ThinCore를 재사용하지 않고 기존 ScenarioCoreBridge 하나를 endpoint가 소유한다. direct 기본값과 실제 runtime은 유지, remote는 offline_only 전송 대역을 명시 주입한다. 요청 claim 후 코어 최대1회, 응답 consume1회, 최종 적용은 기존 ScenarioActuation. .2초 monotonic stream/왕복 감시와 오류 latch를 유지하고 worker 소유 핸들만 정리한다. 실제 프로세스/steady timer·지연 예산 검증은 별도 승인 단계다. 검사85PASS, 저장163재계산/v1 329표본의 바이트 동일. 근거 resume-31/README.md. 실제 통합 완료 아님.


## 2026-10-26 — 재개32 Scenario DDS I/O와 독립 wall 감시

기존 std_msgs/String/Scenario v1을 유지하고 binding SHA namespace + Reliable/KeepLast1/Volatile + 앱queue1을 선택했다. ROS callback은 큐 저장만, 단일 코어 owner가 계산, 전용 I/O thread가 publish/spin을 담당한다. .2초 감시를 ROS clock/Executor 밖 monotonic thread(.05초 주기)로 분리했다. 실제 peer는 Session에서 차단한다. 독립감시 모의 PASS는 실제 scheduling/차량 제동 보장이 아니다. worker 종료 요청을 peer node 파괴보다 앞에 두며, 점유중 node 파괴 대신 cleanup FAIL 기록. 실제 DDS A/B/C는 별도 승인과 환경·작은 감독기 연결 이후 진행. 근거 resume-32/README.md 및 DDS_TEST_PLAN.md.


## 2026-10-26 — 재개33 단일 스모크 승인·준비·소유권

Scenario 전용 감독기에서 새 승인+소스SHA를 확인하고 exclusive 사용기록으로 단일 세션만 허용한다. 초기화 완료와 DDS 준비를 구분해 같은 실제 채널 HELLO/READY 왕복 뒤 활성 .2초 감시를 시작한다. 부모가 두 자식 OS 프로세스를 소유하고 peer는 세션에 묶인 graceful stop 요청/exit receipt만 사용한다. direct/Controller/codec 및 차량적용은 불변이다. 정상입력10개 외 확대는 새 승인 대상이며 현재 actual NOT_RUN. 구현·검증·초기 로깅 오류 수정 근거는 resume-33/README.md/PLAN.md.


## 2026-10-26 — 재개34 파일 기반 WSL 진입과 승인 소진

Windows .NET ArgumentList를 쓰더라도 WSL 기본 셸의 추가 해석까지 없어지는 것은 아니다. 신규 경로는 `wsl --exec /bin/bash <고정파일>`와 quoted Python 파일 인자를 사용하고, ROS source 이전에 경로를 readonly로 보존한다. 기본 호출은 Plan이며 새 EntrySession/승인/소스해시와 명시 실행 선택을 요구한다. 기동 시도 표식 이후 실패도 승인 소진으로 닫고 재시도하지 않는다. 실제 당시 변형 단계는 원본 부족으로 UNKNOWN이며 로컬 대역 메커니즘과 구분한다. 기존 감독기/코어/.2초 감시/소유 STOP은 유지. 상세 resume-34/README.md 및 NEXT_ACTUAL_PLAN.md.


## 2026-10-26 — 재개36 명시적 A163 승인 범위와 기록 완결성

기본10개 시험을 바꾸지 않고 새 승인 `test_profile=a163`/정확한scope163만 허용한다. 기존 동일 감독기·두 소유자식·Bootstrap·STOP을 재사용한다. A는 전체163개·매요청 상태·wire/proposal/events 완결성 검증을 통과해야 PASS이며 부분수신을 제외하지 않는다. RTT/stream/Core 평균·p50/p95/p99/최대는 (n-1)*p 선형보간으로 집계한다. 실제 cwd는 PWD 대신 os.getcwd로 기록·비교. .2초/.05초 및33초관측/40초사례/.05pacing 유지, B/C 실제실행은 별도다. Phase1만PASS이고 actual은NOT_RUN. 상세 resume-36/README.md.


## 2026-10-26 — M4 재개37 Phase 1: B 원본간격 복원 / 계산진입 경쟁 결함 / NOT_READY

재개28 실제 lead 검증 시작시각163개에서 인접간격162개를 보간 없이 복원했다. 합21.335612213초/최대.234596751초/.2초초과9개. 첫 초과 gap56(index55), frame112782→112783, .202501455초; 원본 commands85→86행/front56→58행과 각 SHA 보존. DDS RTT나 센서생성간격이 아니다. 기존 stream anchor는 정상응답소비/core완료이므로 발행간격>.2만으로 첫 실제timeout 위치를 확정하지 않는다.

**중대한 오프라인 결함 CONFIRMED**: 요청이 deadline100.200 직전100.199에 수신돼 입장검사를 통과한 뒤 decode 도중100.201이 되면, guard가 이미 STREAM_TIMEOUT을 latch했든 주기검사를 아직 하지 않았든 `ScenarioCoreEndpoint.handle → core.observe → Controller.step`이1회 실행된다. 이후 사후검사는 reply발행/추가consume을 막는다. 실제 DDS에서 발생했다는 뜻은 아니지만 “timeout이후step0” 요구조건 **2 FAIL**로 유지. 실제차량적용0.

- 변경: `scripts/check_m4_scenario_dds.py`의 B전용 `b163_original` 준비 scope/load·original_timing_plan·replay_b_offline 및 실제 B 승인/child 차단, `scripts/m4_dds_entry.ps1`의 WSL 전 B차단. 신규테스트2개. 보호/Controller/codec/센서/WeatherGate/direct/Bootstrap 변경0, .2/.05초 불변.
- 최종 고유 **63 PASS / 2 FAIL**: 새 정상·차단12 + 기존DDS/A/smoke43 + PowerShell8 PASS, 별도 deadline요구2 FAIL(exit1). 저장163개 command/target/full direct state 및 v1 329표본 바이트 동일. 초기보조오류와 빈간격 NOT_EVALUATED 보완 근거 보존.
- 대역 원본재생은56개 정상처리 후57번째 송신 전 STREAM_TIMEOUT, 추가step/consume0·단일정리. 별도 지연대역은2개 후중단·재생충실도FAIL. 이 대역 prefix 중단 PASS로 경쟁조건2FAIL을 덮지 않는다.
- **B_REPLAY_OFFLINE PASS(대역준비), STREAM_TIMEOUT_INGRESS_GUARD FAIL, WATCHDOG_RACE_TEST FAIL, EXISTING_A_REGRESSION PASS, PHASE2_EXECUTION_READY NOT_READY.** 실제 B/C DDS 및 CARLA–ROS2 NOT_RUN. 실제 B감독 branch·기대timeout 평가 연결은 결함수정 후 완성할 범위다. 실제 승인/Run/Session 생성0, WSL/ROS/CARLA/UAC/추론/설치/시스템변경/commit/push/Notion0.

근거 `results/analysis/2026-10-12-m4-system-integration/resume-37/README.md`, original-timing-schedule.json, timing-reconstruction.json, race-probe.json, tests-03/04/05, events-03/05, saved-regression.json, ps-01/result.json, diffs/final-*, assessment.json, preservation-check.json. V1·과거V2·미커밋·재개19/33 실패·28/35/36 actual PASS 모두 보존.

다음 하나: **새 승인 후 계산 진입 deadline 최종검사 최소 오프라인 보완**. 우선 `ScenarioCoreEndpoint.handle`의 decode 이후 코어상태변경 전 검사와 `ScenarioDdsCore.process_once`의 guard 전달/latch를 검토한다. 이번에는 구현하지 않았고 B 실제시험 승인을 요청하지 않는다. 코어 내부 step 직전의 만료 가능성까지 별도로 검사해 보장범위를 확정해야 하며, 단순2파일수정으로 모든 실시간 선점을 해결한다고 주장하지 않는다. M4미완료/다른OPEN 유지.

---


## 2026-10-26 — M4 재개38: deadline 계산 진입 경계 수정 / 오프라인 PASS

재개37의 동일한 두 테스트를 수정 전 다시 실행해 **2 FAIL(exit1)**을 보존하고, 운영 코드 수정 후 **2 PASS(exit0)**를 확인했다. 이번 관련 고유 검사 **107 PASS / FAIL·ERROR·SKIP 0**. 실제 WSL/ROS2/DDS/CARLA/추론/UAC 실행0, commit/push/Notion0.

`ScenarioDdsCore`와 `ScenarioCoreEndpoint`가 동일 SteadyGuard를 사용한다. decode 이후 outstanding 요청을 확인하고, `ScenarioCoreBridge.observe`의 상태 변경 전과 `SensorFollowControl.step`의 Controller 호출 직전에서 짧은 동일 잠금으로 최신 deadline/Abort를 검사해 계산 진입을 확정한다. Controller·Behavior 계산식/direct 기본 경로·codec·.2초/.05초/`>` 비교는 유지. 추가 두 파일은 위 검사 연결만 변경했다. STREAM_TIMEOUT 기록 deadline이 pending 도착시각이 아닌 실제 stream anchor를 가리키도록 진단값도 바로잡았다.

입장 거부 요청은 코어/Controller 상태 불변. 이미 시작한 observe의 부분 상태, deadline 전에 승인된 step의 만료 후 상태 변화는 보존하며 응답 발행/소비는 차단한다. Python 스케줄러의 강제 선점·취소 보장은 아니다. 종료 경쟁에서 계산 중이면 기존 `CORE_CALL_STILL_RUNNING/NOT_CLOSED`를 유지하며 정리 PASS로 위장하지 않는다.

저장163개 명령·목표/전체 direct Controller 상태 및 v1 329표본 바이트 일치. A163 실제 child 루프도 명시적 ROS API 대역/로컬 스레드로 검증했다(actual 아님). B 원본162간격은56개 정상 prefix 후 STREAM_TIMEOUT, 나머지107개 차단·추가step/consume0. 발행간격과 응답 완료 anchor 기준 경과시간은 구별한다.

**안전 결함의 오프라인 수정 PASS / 실제 B 준비 NOT_READY**: 기존 B 실행 차단은 유지했으며 B 전용 감독 branch·예상 timeout 평가 연결은 아직 미완료다. 다음 하나는 별도 지시로 그 오프라인 준비를 완료하는 것. 그 뒤 새 실제시험 승인을 받아야 한다. B/C DDS 및 CARLA–ROS2 NOT_RUN, M4 미완료. 재개19 FAIL·28/35/36 actual PASS·기타 OPEN 유지.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-38/README.md`, assessment.json, tests-01/07, tests-03/04/06/08, admission-events-08.json, a163-driver/, saved-regression.json, b-replay-summary.json, diffs/, preservation-check.json. V1·과거 V2·actual·미커밋 원본 보존.

---



## 2026-10-27 — M4 재개39 Phase1: B 감독기·예상 timeout 판정 오프라인 PASS

`b163_original`을 새 명시 승인계약으로만 연결했다. 원본163입력/162간격·SHA·순서 유지. 누적 목표와 실제 publish를 구분하며 outstanding1, no-catch-up/skip/retry0. 개별간격 허용오차0~10ms·누적drift 별도, 재생오차 시에도 이후 신규요청 차단. B 활성사례25초/전체40초, 기존 watchdog0.2초·주기0.05초·`>` 및 A/smoke 기본값은 불변이다.

기존 Scenario DDS/단일 Core/재개38 admission·Abort 경로를 호출한다. EXPECTED_FAIL_CLOSED / NO_TIMEOUT_VALID / SAFETY_CONTRACT_FAIL / REPLAY_FIDELITY_FAIL 및 cleanup NOT_CLOSED를 분리했다. 지역시계별 deadline·anchor·step/publish/consume 기록; decode 내부 시각은 NOT_VERIFIED. 이번 운영 src/Controller/codec/인지/안전보호 수정0.

관련 고유 **93 PASS(82 Python+11 PowerShell), 최종 FAIL·ERROR·SKIP0**. 원본 가상시계56개 정상 후 STREAM_TIMEOUT·107개 차단·추가step/consume0, 별도 가변지연 대역163개 NO_TIMEOUT_VALID. 저장명령·목표/direct전체상태163개 및 v1직렬화329표본 일치. 기존 재개37 동일2조건/재개38 경쟁11검사 PASS. 초기 새 테스트/trace 연결 오류와 Windows API대역 재생오차 FAIL은 보존했고 기존37/38 fixture는 바꾸지 않았다.

**READY_FOR_SEPARATE_ACTUAL_APPROVAL**: 다음 하나는 새 승인으로 B 원본간격 DDS1세션(WSL≤1, ROS자식2, 입력≤163/간격≤162, ≤40초, 재시도0). 이번 actual WSL/ROS2/DDS/CARLA/추론/UAC/설치/차량명령/commit/push/Notion0. B/C actual 및 CARLA–ROS2 통합 NOT_RUN, M4 미완료. 이전19 FAIL·28/35/36 PASS·37 최초2 FAIL·38보완·기타OPEN 유지.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-39/README.md`, VERDICTS.md, assessment.json, tests-08~13, b-events-13.json, saved-regression.json, source-manifest.json, diffs/, preservation-check.json. V1 원문·과거문서·actual·미커밋 보존.

---



## 2026-10-27 — M4 재개39 Phase2: 실제 B 예상 안전중단 PASS / 누적 저장 진행

실제 Scenario DDS B를새승인으로1회수행했다. **정상응답4개(frame112727~112730), 요청publish5/step5/consume4, EXPECTED_FAIL_CLOSED·cleanup PASS.** 요청5는core-local기한전에계산·응답했으나peer STREAM_TIMEOUT으로정상소비차단. 이후158개미발행(미완료suffix159). 원본163전체재생PASS가아니며 정상prefix·발행간격4개만검증했다.

peer anchor12.414817305→deadline12.614817305→latch12.614851575초. 만료후신규계산/결과소비·자동재개0. RTT4개평균14.063071ms/최대14.585422ms, 발행간격오차최대5.129906ms≤10ms, 누적drift15.043474ms별도. 사례3.723212362초. 실제ROS2자식2개/core·peer exit0/강제종료0/소유잔존0, STOP LF정리와WSL Stopped원복확인. 운영소스변경0, CARLA/추론/차량명령/UAC/설치/시스템변경0.

이번새승인으로Git/GitHub/Notion누적저장을진행한다. 로컬main·실제원격main의시작SHA는둘다`d5ee2cd3da9906111880d63cc96d5e5c07f30a13`(재개22까지체크포인트). 소스·문서누적미반영은재개23~39중심. Notion은페이지내용별마지막반영점이달라9/13~10/12이후누락을각각확인한다. 현재이구간작성시점의commit/push/Notion쓰기완료는아직PENDING이며검증후종료구간에추가한다. 약2주시험기간은사용자설명이며시작·종료일/무변경을추정하지않는다.

**다음하나: C장애주입오프라인준비.** 별도지시전실행0. Cactual·CARLA–ROS2통합NOT_RUN, M4미완료. 재개19FAIL/28직접FOLLOW/35smoke/36A163당시소스PASS·37최초FAIL·38수정·기타OPEN유지. 기존35/36 actual에38보호코드검증을소급하지않는다. 환경B다차선과DDS B는별개다.

근거 `results/analysis/2026-10-12-m4-system-integration/resume-39/phase2/README.md`, assessment/timing-summary/per-request-verification/execution-closed/preservation-check 및실제raw. 경량저장과최종동기화는 `docs/GIT_CHECKPOINT_2026-10-27.md`, `docs/checkpoints/2026-10-27-m4-resume39/` 참조. V1·과거본문·raw·미커밋원본보존.

---



## 2026-10-27 — 재개40 C 실제시험 보류 및 소비 확정 원자성 보완 제안

C01~C13 원본 Case ID를 보존한다. 추가25조건은 보충 검사이며 실제25사례 승인이 아니다. 장애 주입은 시험 전송 대역에서만 수행한다. 실제 C profile은 Windows/Python 양쪽에서 차단한다.

새 consume 경쟁 요구검사 FAIL(정상2개 후 timeout latch 뒤 내부 소비3회, 정상 명령 반환0)을 확인했다. 운영 안전 코드는 이번에 수정하지 않으며 기준을 완화하지 않는다. 다음 별도 작업은 기존 SteadyGuard의 짧은 잠금과 최종 tracker 소비/guard 완료를 함께 순서화하는 최소 설계·구현이다. codec/ROS/Controller 계산을 잠금 안에 넣거나 단순 추가 check로 해결됐다고 선언하지 않는다. 구현 완료가 아닌 다음 수정 제안이다. M4·actual C·CARLA 통합 상태는 미완료/NOT_RUN 유지.

근거: results/analysis/2026-10-12-m4-system-integration/resume-40/SAFETY_DEFECT.md 및 tests-02/04/05.


## 2026-10-27 — M4 재개41: 소비 확정 경쟁 최소 수정 / OFFLINE_CONSUME_RACE_FIXED

재개40 원본 실패 테스트를 그대로 재현: 수정 전 소비2→3·정상반환0, 1 FAIL/exit1. 수정 후 동일검사 소비2 유지·정상반환0, PASS/exit0. RequestTracker.consume와 SteadyGuard.commit_consume를 기존 guard lock 하나로 연결해 최신 기한·상관관계 검사부터 성공 집계·stream 완료까지 원자적으로 보호했다. timeout/Abort가 먼저면 신규 성공 기록0; 소비가 먼저면 과거 기록은 유지하되 이후 timeout/worker 종료 검사로 정상 반환을 차단한다. Tracker 전용 새 lock/성공 플래그·사후 카운터 취소 없음. decode/통신/Controller/대기는 잠금 밖이다.

최종 고유 **201 PASS / FAIL·ERROR·SKIP0**(신규12+관련187+A대역2). 수정 전 재현 포함 총203 실행/중복2 별도. 저장 command/target/direct전체상태163개 및 v1직렬화329표본 동일. 재개37/38 기한보호, B5계산/4소비, direct, worker소유/NOT_CLOSED 유지. 원본 실패 테스트·C 감독기·진입차단 파일은 바이트 불변. 과거 재개40 204 PASS/1 FAIL을 소급 수정하지 않았다.

운영 변경은 `src/autonomy/adapters/scenario_backend.py`, `scenario_dds.py` 두 파일. 신규 `tests/test_scenario_consume_commit.py`. Controller/ScenarioCoreBridge/codec/인지/0.2초/0.05초/`>` 기준 불변. **PHASE2_EXECUTION_READY NOT_READY**: C01 실제 child 감독·종료 판정 오프라인 연결이 다음 하나다. C 실제·CARLA–ROS2 NOT_RUN, M4 INCOMPLETE. 실제 실행·새 승인·WSL·UAC·설치·commit/push·Notion0. Python 스케줄링의 강제 선점·차량 안전을 보장하지 않는다.

HEAD `987261d0b15b31b66ab7511c5124231ab39844e8` 유지, 기존 미커밋 C 구현·V1·과거 V2·actual/FAIL 원본 보존. 근거: `results/analysis/2026-10-12-m4-system-integration/resume-41/README.md`, `LOCK_AND_STATE.md`, `original-race-comparison.json`, `test-summary.json`, `assessment.json`, `preservation-check.json`. 과거 actual을 이번 수정 코드의 actual 검증으로 표현하지 않는다.

---



## 2026-10-27 — M4 재개42: C01 실제 응답소실·안전중단·정리 PASS / B 정상 지속성 OPEN

새 승인으로 C01 단일 actual 완료: Run `m4dds-resume42-c01-49511ab5e83a4d6f85e3195abd97dfcd`. 실제 HELLO_READY, frame112727~112729 요청3·계산3·정상소비2. 첫2회 command/target=저장/direct, 3개 Controller상태=direct. 세 번째 응답만 application send→DDS queue 이전에 binding/Request/wire SHA로 한정해 차단; DDS 내부 패킷 유실시험 아님. peer 자체 STREAM_TIMEOUT(deadline10.397731492, latch10.399264866, 지연1.533374ms), 이후 추가발행/소비/자동재개0. RTT 정상2 평균14.239761ms/최대14.657263ms.

WSL 신규1·ROS2자식2·DDS1세션·재시도0. 사례1.923837초, core/peer/감독/유지exit0·강제종료0·소유잔존0·WSL Stopped→Running→Stopped. source/entry/helper hash불변, 새 승인소진. CARLA/RPC/주행/추론/UAC/설치/시스템변경/commit/push/Notion0. 과거실행승인 재사용0.

오프라인 고유108 PASS/FAIL·ERROR·SKIP0; 저장163개 command/target/direct상태·v1 329바이트표본동일. 재개38/41 안전코드·Controller·codec·0.2초/0.05초/`>`/anchor 정책은 바이트 불변. C01만 새계약으로 허용; C02~13은 계속차단. 변경은 scripts/check_m4_scenario_dds.py·m4_scenario_c.py·m4_dds_entry.ps1 및 관련검사. 원본소비경쟁 함수는그대로.

B 원본분석 CONFIRMED: 5번 실제발행간격198.642657ms, 이전소비기준 stream기한이 reply기한보다 먼저옴. reply callback은기한전, validation시남은시간0.819068ms에서소비전timeout. 첫원본0.2초초과구간까지간것아님. callback→validation5.299122ms는확인, 마지막예산소모의세부연산/OS원인UNKNOWN. anchor갱신결함증거없음. **안전중단 가능, 정상 처리 지속성 미해결**. 임계값완화없이 감시목적·시계·실행순서 계약을추후검토해야함.

다음하나: 남은 C02~C13 필수actual의묶음범위확정(실행승인별도). C전체·CARLA–ROS2미완료, M4 INCOMPLETE. HEAD `987261d0b15b31b66ab7511c5124231ab39844e8` 유지. 기존재개40·41미커밋과 V1/과거V2/FAIL/actual원본보존. 근거 `results/analysis/2026-10-12-m4-system-integration/resume-42/README.md`, b-timing-analysis.json, offline-gates.json, actual-readback.json, actual-raw-manifest.json, c-coverage.json, preservation-check.json.

---


## 2026-10-27 — M4 재개43: C02~C10 실제9 PASS / C11 준비 실패로 배치 중단

단일 승인 배치에서 C02~C10 실제 DDS 장애9개 PASS. C11은 HELLO 수신 뒤 `check_smoke_graph`의 DDS_GRAPH_CONFLICT_OR_NOT_READY→core exit1, peer WORKER_EXIT:1. 준비·fault주입·요청·계산·소비0. 거부된 그래프 목록 미저장으로 discovery 지연/잔여/다른노드 중 근본원인 UNKNOWN. 보호 유지, 자동수정·재시도0, C12/C13 NOT_RUN_AFTER_BATCH_ABORT.

총10세션·ROS2자식20·요청/계산26·소비/정상반환19. C03 실제중복callback2회·소비1회, C05 만료후 실제도착/거부, C09 소유core exit7(최초감지는graphloss; worker EXIT_FAILED 유지), C10 실제 /clock 1s→2s 양쪽readback·정지후 독립timeout 확인. 실제중source불변. C01/A/B actual 재실행0.

오프라인 고유137 PASS, 저장163 command/target/direct상태·v1 329표본동일. 운영src·재개38/41 안전코드·Controller·codec·.2s/.05s/anchor/direct 불변. 공통 C 배치/hook/독립판정과 Windows 단일holder 연결만 추가. 최초 오프라인 오류2건 보존. C11/12/13 대역PASS를 actualPASS로 확대하지 않음.

WSL 신규1 Stopped→Running→Stopped, 소유ROS/Windows잔존0·강제종료0·holder STOP LF exit0. C11 exit1/1·감독/상위exit1은 실패로 보존; 모든 실제 IO/guard/core 리소스 종료와 비영worker 상태 구분. CARLA/RPC/추론/차량/UAC/설치/시스템설정/commit/push/Notion0. V1·과거실험·기존미커밋보존.

다음 작업 하나: C11 readiness 거부 직전의 실제 graph 목록·시각 보존 및 기존 startup deadline 내 준비순서 검토. 이번에는 제안만 하며 추가수정/실행 없음. **C 전체 INCOMPLETE / B 정상 지속성 OPEN / CARLA–ROS2 NOT_RUN / M4 INCOMPLETE**.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-43/README.md`, `case-results.json`, `assessment.json`, `phase2/batch/`, `preservation-check.json`.

---



## 2026-10-27 — M4 재개44: 준비 graph 진단 보완·C11~C13 실제 PASS

거부 판정과 동일 graph 원목록·missing/unexpected/duplicate·predicate·조회시각·binding·고정startup8초·부모소유영수증 상태를 보존하도록 보완. HELLO 이후 단발 검사의 missing-only는 같은 기한 내 PENDING으로 처리하되 외부/중복/조회오류/binding오류/child종료는 차단. READY predicate 및 ACTIVE graphloss/.2초/.05초/anchor/재개38·41 보호와 전체 운영src 불변. C11 callback hook은 정상prefix2 이후만 arm.

이번 새승인 C11→C12→C13 실제3 PASS: 요청9·계산8·소비/정상반환6. C11 실제callback300.133ms·반환전STREAM_TIMEOUT·소비2; C12 실제core admission전300.117ms·만료신규step0·계산2; C13 malformed 실제수신후 정상reply1회재전송도latched ingress거부. 모두준비PASS·exit0/0·IO/guard/core닫힘·소유잔존0. 양쪽 실제graph는정확한2노드, missing/unexpected/duplicate0·진단오류0. 이번 actual에서 PENDING→READY 회복은미관측(대역근거).

WSL 신규1·3세션·ROS2자식6·재시도0, Stopped→Running→Stopped. 감독/Windows/holder exit0, 강제종료0, 소스해시불변·승인소진. CARLA/RPC/차량/추론/UAC/설치/시스템설정/commit/push/Notion0. 오프라인고유113 PASS, 저장163/direct상태·v1 329표본동일. V1·과거V2·FAIL/raw·기존미커밋보존.

**C01~C13은 각 실행·소스·주입 범위 actual 근거 확보**: C01=재개42, C02~10=재개43, C11~13=재개44. 하나의 최신소스에서전부actual한것아님. 공통startup변경의 C01~10/A/B actual은소급하지않음. 재개43C11거부목록미저장으로당시원인UNKNOWN, C10→C11전환문제재현/해결미확정, 기존FAIL보존.

현재범위직접차단없음. 다음작업하나: **B 정상 지속성을 위한 시간계약·SR 실행순서 검토**. B OPEN / CARLA–ROS2 NOT_RUN / M4 INCOMPLETE 유지. 추가실행없음.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-44/README.md`, `graph-and-fault-evidence.json`, `phase2/batch/`, `cumulative-C-coverage.json`, `preservation-check.json`.

---


## 2026-10-28 — M4 재개45: B 시간 계약·SR 실행순서 확정 / 오프라인 비교 완료

**권장안은 명시적 SR 단계 계약 `sr_step_bound_v1`의 다음 오프라인 구현이다.** 현재 .2s는 요청 응답뿐 아니라 직전 유효 소비(peer)/계산 완료·enqueue(core) 이후 정상 결과 지속성도 제한한다. 원본162 관측 간격 중 .2s초과9개·최대234.596751ms. 실제 B5 validation 잔여.819068ms·소비 전 timeout을 재확인했으며 마지막 연산/OS 원인 UNKNOWN, anchor 갱신 결함 근거 없음. 가상 성공 consume/RTT를 만들지 않았다.

공식 SR v0.9.16 고정 commit의 tree→센서/인지/코어/apply→다음tick 순서를 확인했다. 재개28 정상 적용163개는 다음tick 전, 대응 tick RPC 최대5.067553ms. 진행 중 tick과 반환 후 대기를 구분한다. 현재 실제 DDS backend·phase receipt·consume→apply/tick wall 검사 연결은 MISSING이다.

분석 폴더의 비활성 모형: 원본163/162간격 그대로, 합성 요청처리14ms에서 기존정책56개 후 STREAM_TIMEOUT; 제안 단계계약163개 command/target=저장·Controller상태=direct, step/consume각1회, 원본 stride2 재사용81개. World 정지/phase ACK는 합성 가정이며 actual PASS가 아니다. 신규모형/공식순서20 + 기존 admission/consume23 = 고유43 PASS. 최초 신규테스트1 FAIL(이미 exit한 worker에 stop을 기대한 오류) 및 분석기 encoding 오류 원본 보존, 운영소스 수정0.

제안은 PREPARE 총2s와 요청부터 적용/tick/readback까지 고정.2s, 유한 phase ACK·단일 SR permit·기존 owner 제동확인tick을 구분한다. 기존 stream의 anchor/활성구간이 바뀌므로 안전계약 변경이며 자동 채택하지 않는다. guard Abort만으로 제동 성공을 주장하지 않고, sensor/인지 cooperative cancel·최종 적용/tick 게이트·실제 소유권 증명을 선행조건으로 둔다. 모델2s를 무보호 주행허용으로 해석하지 않는다.

다음 작업 하나: 신규 비활성 `src/autonomy/adapters/scenario_phase.py`부터 계약을 구현하고 기존 경계에 명시적으로 연결한다(현재 파일 없음). 변경 후 actual 후보는 C01/05/09/10/11/12 중심이며 모든 C 자동 재실행 계획이 아니다. **B actual OPEN / CARLA–ROS2 NOT_RUN / M4 INCOMPLETE**. 과거 C11 원인 UNKNOWN·준비회복 actual 미관측, 재개19 FAIL·28 PASS 유지.

WSL/DDS/CARLA/RPC/추론/차량/UAC/설치/시스템변경/commit/push/Notion0. V1·이전 문서 본문·실제 원본·기존 미커밋 보존. HEAD `987261d0b15b31b66ab7511c5124231ab39844e8` 유지. 근거: `results/analysis/2026-10-12-m4-system-integration/resume-45/README.md`, `TIME_AND_ORDER.md`, `IMPLEMENTATION_PLAN.md`, `assessment.json`, `preservation-check.json`.

---


## 2026-10-28 — M4 재개46: sr_step_bound_v1 오프라인 정상주기 연결 / PARTIAL

기본 비활성 `scenario_phase.py`를 구현하고 Guard/Tracker/Session/PacedWorld/Actuation 및 센서·인지 대기 취소 경계에 명시적으로 연결했다. 기본 direct·legacy DDS 유지, 실제 rclpy/CARLA 활성화 차단. PREPARE proof조회/PARK ACK/센서·인지 총2초, BEGIN 전부터 consume/apply/tick/readback/END ACK까지 고정0.2초. 중복 ACK/재진입/consume로 갱신하지 않는다. 단일 기존 SR owner·짧은 guard lock·재개38 admission/41 consume 보호 재사용.

신규41 + 관련229 = 고유270 PASS. 실제 기존 함수 연결로 저장163 정상주기 command/target=원본, Controller상태=direct 재계산, 적용·tick·readback 대역163·step/consume각1회. 원본162간격·stride2재사용81 보존. 합성14ms요청+1ms적용+5ms tick·ACK/readback0이며 actual/실시간성 근거 아님. v1 329표본 바이트 동일. legacy 대조군은56개 후 STREAM_TIMEOUT 유지. 최초 테스트/환경 오류 원본 보존, 최종 관련검사 FAIL/ERROR/SKIP0.

**전체 PARTIAL:** 중단→기존 owner full brake API는 연결했지만 제동 확인용 tick/readback의 wall-time 예산이 기존 계획에 없어 사용자 §8에 따라 `BLOCKED_BRAKE_CONFIRMATION_BUDGET_UNDEFINED`. 임의 수치·추가 tick 없음. native RPC/계산 즉시 취소 미보장, 진행불명은 NOT_VERIFIED·계산중 종료는 NOT_CLOSED. 다음 하나: 해당 유한 회복 예산 확정 및 단일 제동 tick/종료 연결. 이후에만 제한된 새 phase DDS 연결을 검토한다.

ACTUAL_PHASE_PROTOCOL NOT_RUN / B actual OPEN / CARLA–ROS2 NOT_RUN / M4 INCOMPLETE. WSL/DDS/CARLA/추론/UAC/시스템변경/commit/push/Notion0. V1·이전 본문·actual/FAIL·미커밋 보존. 근거: `results/analysis/2026-10-12-m4-system-integration/resume-46/README.md`, `assessment.json`, `implementation.diff`, `new-13-evidence.json`, `preservation-check.json`.

---


## 2026-10-28 — M4 재개47: 제동 명령 확인 예산·단일 SR tick·종료 오프라인 연결

**OFFLINE_BRAKE_CONFIRMATION_CONNECTED.** 재부팅 후 HEAD/main·미커밋·재개46 최종11파일 해시 일치 확인. 신규 설계값 `BRAKE_CONFIRMATION_BUDGET_S=0.2`를 최초 SR local Abort에서 단일 확정했다. owner 지연·대기취소·full brake·확인 tick/readback 포함, 재진입/추가Abort/반환/cleanup으로 연장0. 기존 PREPARE2초/정상주기0.2초·direct/legacy·actual 차단 유지.

기존 SR owner가 정확한 중단/World/frame의 제동 확인 tick 최대1회를 발행하고 기존 다음 frame control readback 후 종료한다. 정상 in-flight tick은 반환 확정 전 중첩0·제동 receipt로 재분류0. API/tick 불명·만료·불일치는 NOT_VERIFIED 및 추가확인0; 기존 manager stop/cleanup 연결. 독립 guard 기존1thread/.05초는 회복 만료도 기록하며 apply/tick/cleanup은 하지 않는다. 확인과 cleanup/NOT_CLOSED를 분리하고 속도1m/s 대역에서도 물리정지/FOLLOW 성공으로 세지 않는다.

관련 **고유234 PASS(신규36+기존198)**, 저장163주기 command/target=원본·Controller상태=direct·기존적용/tick/readback163, v1 329바이트동일, legacy56 후 STREAM_TIMEOUT 유지. 최초 오류 원본 및 수정 이유 보존. CARLA0.9.16 tick의 정수0ms가 전역timeout으로 바뀌는 경계를 확인해 남은시간1ms미만 새tick 차단. per-call frame wait 제한은 tick cue RPC/진행중native 취소 또는0.2초물리정지 보장이 아니다. 상위 기존600초감시/종료예산 유지, 전체 native/OS 최악시간 미보장.

ACTUAL_BRAKE_CONFIRMATION/ACTUAL_PHASE_PROTOCOL/CARLA–ROS2 NOT_RUN, B actual OPEN, M4 INCOMPLETE. 재개46 PARTIAL·19 FAIL·28 직접FOLLOW PASS 보존. WSL/DDS/CARLA/추론/UAC/시스템변경/commit/push/Notion0. V1·과거본문·raw·미커밋 보존.

다음 하나: 별도 지시로 **실제 DDS용 phase 메시지·ACK 전송 경계를 기본 비활성 상태에서 준비**. 현재 OfflinePhaseLink는 대역이며 actual factory는 차단한다. 이후 새 승인별 DDS 검증→CARLA 무가속 검증, 정상 FOLLOW는 그 이후다.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-47/README.md`, `assessment.json`, `test-summary.json`, `abort-to-cleanup-events.json`, `implementation.diff`, `preservation-check.json`.

---


## 2026-10-28 — M4 재개48: phase wire·ACK DDS Adapter 기본 비활성 연결

**OFFLINE_PHASE_DDS_ADAPTER_READY.** 기존 PhaseRecord/PhaseContract/RemotePhase를 유지하고 `scenario_phase_dds.py`에 versioned envelope·`PhaseChannels`·`DdsPhaseLink`를 구현했다. 기존 ROS Node/executor에 `phase_request/phase_ack`를 분리하며 각 큐1, RELIABLE/VOLATILE/depth1, ACK 1개만 대기한다. ACK는 원격 단계 전이 확인이며 물리적 World 정지·apply/readback 증명이 아니다. SR의 기존 증거와 단일 tick/actuation 소유권 유지.

기존 child 감독기의 `prepare_phase_child`→`assemble_phase_child`, 결과/cleanup `finalize_phase_child`, manifest 선택과 Windows 시작 전 차단을 연결했다. factory 본체를 같은 외부 ROS API 대역으로 검사했다. 실제 rclpy/Node 생성은 `ACTUAL_PHASE_PROTOCOL_DISABLED`; direct/legacy 기본값과 실제 활성화 차단 유지. 이전 승인/Run/PID를 사용하지 않았다.

**Python 고유275 PASS(신규41+관련234), Windows 진입점 차단1 PASS.** 저장163개 command/target=원본·Controller상태=direct, 정상 apply/tick/readback/END 연결, phase 왕복489회(양방향978 wire), 원본162간격·stride2 재사용81·step/consume각1. v1 329바이트동일 및 legacy56 후 STREAM_TIMEOUT 유지. 최종 대역은 독립 clock 값 저장소와 1000s offset, 유한 encode/전송/handler/ACK 지연을 사용했다. 합성 지연을 실제 DDS 측정값으로 표현하지 않는다.

PREPARE 총2초/BEGIN 전부터 END ACK까지 고정0.2초/최초 SR Abort부터 제동 확인0.2초를 연장하지 않는다. BEGIN 이전 control을 뒤늦은 BEGIN으로 유효화하지 않으며, decode 이후 Abort/close 재검사와 late callback 폐기를 연결했다. ACK 누락/지연/중복/다른binding/역행·queue overflow·publish 실패·remote 미응답·blocked publish에서도 권한 재개0. 로컬 제동은 원격 ACK를 기다리지 않으며 기존 NOT_CLOSED/native불명·1ms미만 새확인tick 차단을 보존한다. 0.2초 물리정지/진행중native 강제취소/전체OS최악시간을 보장하지 않는다.

ACTUAL_PHASE_DDS / ACTUAL_BRAKE_CONFIRMATION / CARLA–ROS2 NOT_RUN, B actual OPEN, M4 INCOMPLETE. 재개19 FAIL·28 direct FOLLOW PASS·46 PARTIAL·47 오프라인 결과를 소급 변경하지 않았다. WSL/DDS/CARLA/추론/UAC/설정변경/commit/push/Notion0. V1·과거문서·raw·미커밋 보존. Python 실행341회 중 고유275·반복66, 실패/오류0; 새 검사 추가와 시계/결과수집 보완 후 영향받는 모듈만 재검사했다.

다음 하나: README의 **CARLA 없는 소규모 phase DDS 시험 제안**을 검토하고 별도 승인·profile/활성화 경계를 확정한다. 제안5사례(정상3요청→PARK누락→BEGIN지연→END누락→Abort후ACK), 각40초·동시child2·전체최대10·WSL최대1·재시도0은 아직 승인/실행하지 않았다. 현재 actual 차단을 임의 해제하지 않는다.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-48/README.md`, `assessment.json`, `final-03-phase-dds-evidence.json`, `test-summary.json`, `implementation.diff`, `preservation-check.json`.

---


## 2026-10-28 — M4 재개49: 제한된 phase 실제 DDS 5사례 PASS

**ACTUAL_PHASE_DDS_5_CASES_PASS.** 새 `phase_dds_test5_v1` 시험 profile·단일사용 권한으로 정상3요청→PARK ACK누락→BEGIN ACK지연→END ACK누락→Abort후ACK를 실제 ROS2 Humble/Fast DDS의 독립 두 프로세스씩 검증했다. 세션5·자식10·WSL신규1·재시도0. CARLA 없는 명시적 TestWorld/API 경로만 활성화하며 direct/legacy 및 CARLA runtime 기본 차단 유지.

정상112727~112729 command/target=저장값, Controller상태=direct, step/consume각3, ACK9·완료3. phase RTT평균12.253ms/최대12.806ms, 제어 RTT평균13.654ms/최대13.738ms, 정상주기44.596~47.498ms(0.2초 위반0). END누락의 계산/소비/대역적용/readback1 유지·완료0. 네 장애는 기대 timeout·정상권한 차단 PASS, 늦은ACK2건 실제 callback 후 소비/기한/정상권한 복구0. 로컬 제동 확인 대역5/5(2.793~3.291ms), 실제 차량 제동은 NOT_RUN.

Python 고유125 PASS(신규11/관련114), Windows Plan9 PASS, 저장163/phase489왕복 대역·v1 329동일. 최초 END누락 대역 호출순서1 FAIL은 원본 보존 후 감독 fixture만 수정했고 최종125 PASS. 실행147회 중 반복22. 실제 실행 이후 소스 변경0, 예산/임계값 변경0.

child10·감독기·holder exit0, 강제종료0·잔존0. STOP LF로 소유 유지프로세스만 종료, Ubuntu 초기/최종Stopped. V1·과거본문·raw·미커밋 보존, commit/push/Notion0. 실제 생성 전 timestamp 별도 계측은 NOT_VERIFIED; phase RTT는 같은 peer의 enqueue→consume. 최악시간/물리정지 보장으로 해석하지 않는다.

ACTUAL_BRAKE_CONFIRMATION / CARLA–ROS2 NOT_RUN, B 전체 정상 지속성 OPEN, M4 INCOMPLETE. 다음 하나: **새 phase 계약의 전체163주기·원본 간격 지속성 실제 DDS 검증 범위 확정**. 재개19/28 및 과거 B/C 판정 유지. 이번 승인 소진, 추가 실행 없음.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-49/README.md`, `TEST_SPEC.md`, `assessment.json`, `actual-summary.json`, `phase2/batch/`, `test-summary.json`, `implementation.diff`, `preservation-check.json`.

---



## 2026-10-28 — M4 재개50: phase 전체163주기·원본간격 실제 DDS PASS

**ACTUAL_PHASE163_TIMING_REPLAY_PASS (DDS+TestWorld).** 새 `phase163_original_test_v1`로 Ubuntu신규1·ROS자식2·세션1·재시도0, 사례26.240초. frame112727~112889 CRUISE40/FOLLOW123, command/target 저장값·Controller상태 direct163개 일치. publish/step/consume/정상대역apply·tick·readback/END완료각163, phase왕복489(앱메시지978), HELLO1/READY1, 마지막pending0.

원본lead검증시작162간격→PARK ACK후 저장입력제공 사건으로 명시적 대응. 개별 오차0.232~0.863ms(0~10ms PASS), 첫 실제입력 기준 drift88.791ms; raw 예약기점과 첫기록0.237ms 차이로 raw drift89.028ms도 별도 보존. 모든 입력은 첫 실제입력 기준 고정목표/no-catch-up 만족. 제어RTT최대15.141ms, phase RTT최대13.101ms, cycle최대47.965ms/200ms·최소여유152.035ms, 기한위반0. PREPARE2s·cycle0.2s·회복0.2s/guard0.05s 그대로.

Python고유62 PASS(72실행/10반복), Windows Plan12·판정기6 PASS, 저장163/v1 329동일. 최초 수치표현2FAIL 원본 보존 후 기존B의1ns 표현 규칙 적용. Windows 대역의 간격NOT_PASSED는 actualPASS로 소급 변경하지 않았다. 실행 후 source150해시불변. PhaseContract/Guard/Controller/codec/QoS/큐/direct/legacy 변경0,49profile기본3유지.

소유 자식2/감독기/holder exit0, 강제종료0·잔존0, STOP LF·Ubuntu초기최종Stopped. 최종 제동확인2.975ms는 외부API대역이며 actual브레이크NOT_RUN. 종료 TEST_NORMAL_END의 generic lateness 필드는 legacy anchor산출값으로 timeout지연이 아님; phase별deadline근거로 판정했다. V1·과거본문·raw·미커밋 보존, commit/push/Notion/CARLA/UAC0. 승인소진, 추가실행없음.

**B 기록 기반 DDS 지속성 PASS / 실제센서·CARLA 통합 지속성 NOT_RUN / M4 INCOMPLETE.** 과거legacy B EXPECTED_FAIL_CLOSED 및 재개19FAIL·28PASS 유지. 다음 하나: **CARLA 무가속 통합 연결의 사전검토 및 진입조건 확정**. 재개45 C영향표와49에서 확인한5사례/변경 후 필요한 Cactual을 구분하고, t0기록·종료시 lateness 계측 정의도 정렬 검토한다. 별도 승인 전 actual추가없음.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-50/README.md`, `assessment.json`, `cycles163.json`, `phase489.json`, `timing-statistics.json`, `phase2/batch/PHASE163/`, `preservation-check.json`.

---



## 2026-10-28 — M4 재개51: 실제 무가속 연결 검토 완료, 운영 구현은 다음 단계

**REVIEW_COMPLETE / LIVE_WIRING_MISSING / actual NOT_RUN.** 실제 SR runtime은 아직 direct 기본 경로이며, phase/DDS 조립은 시험 authority에 한정된다. 기존 BRAKE_ONLY는 DDS observe 이전 종료·정상 ready 거부·다음 frame readback 생략이 있으므로 그대로 새 통합시험으로 사용할 수 없다. 원본 proposal과 최종 full brake를 별도로 결합하는 진단 permit, 실제 World/Actor binding, core 소유 child factory, 초기 batch tick 추적 및 진단 종료 handshake가 필요하다.

권장 구조: 기존 WSL SR 프로세스에 peer Node/IO executor를 넣고 원격 ScenarioCoreBridge만 별도 ROS2 core 프로세스로 둔다. SR가 유일한 phase/tick/최종 apply owner이며 local direct 재계산·자동 fallback은 금지한다. ROS 참여2, 장기 Linux Python은 SR/core/인지/holder4 역할이다. 현재 전체 통합환경 import/실행은 확인하지 않았다.

다음 하나: **scenario_session.py부터 기본 비활성 PHASE_BRAKE_ONLY 오프라인 연결 구현**. 그 후 변경 영향 C01/C05/C09(PREPARE·REQUEST)/C10/C11/C12의 최소7 DDS세션을 별도 승인 대상으로 제안한다. 최초 CARLA는 추가 승인 후 새 센서3주기·가속0·terminal brake/readback·전체복원1회로 한정한다. 코드 누락이 있어 지금 actual READY가 아니다.

저장163주기·489ACK·frame·drift 정의의 정적 대조 및 재개50 source150개 해시 불변 확인(exit0). 신규 동적 안전 PASS가 아니며 전체 회귀는 실행하지 않았다. 88.791ms/89.028ms와 첫0.237ms 차이, TEST_NORMAL_END legacy lateness 해석을 보존하고 nullable 계측 정렬안만 제안했다. 운영 소스·정책·원본 변경0, WSL/DDS/CARLA/RPC/SR/추론/명령/UAC/설치/시스템변경/commit/push/Notion0.

**B 기록 기반 DDS 지속성 PASS / 새 실제 센서·CARLA 통합 지속성 NOT_RUN / 새 경로 실제 제동 확인 NOT_RUN / CARLA–ROS2 NOT_RUN / M4 INCOMPLETE.** 재개19FAIL·28PASS·50PASS 및 과거 OPEN 유지. 실제 승인·Run 영수증 발급/소진 없음.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-51/README.md`, `IMPLEMENTATION_PLAN.md`, `NEXT_TEST_SPEC.md`, `review-evidence.json`, `c-evidence.json`, `source-symbols.json`, `preservation.json`. V1 원문·과거 V2·미커밋 및 actual 원본 보존.



## 2026-10-28 — M4 재개52: PHASE_BRAKE_ONLY 오프라인 연결 완료

**OFFLINE_PHASE_BRAKE_ONLY_CONNECTED / actual 활성화 차단 유지.** ScenarioSession·ProposalLoop→기존 phase/DDS Adapter→단일 원격 ScenarioCoreBridge→안전감독→최종 full brake→SR tick→정확한 다음 frame readback→END3 및 정상 terminal/Abort 종료를 외부 API 대역으로 연결했다. 기본 direct·기존 BRAKE_ONLY·legacy 계약은 유지한다. 실제 클래스명은 ProposalLoop이며 재개51의 제안 이름과 구분한다.

명시적 `phase_brake_only_offline_v1`만 선택, 실제 Launcher/execute는 거부. fresh World/Ego/config binding, parent-owned child factory 비활성 조립, 로컬 미사용 Controller 제거, 초기 SR tick/cue 관측, readiness 완료 이후 새 frame, 고정 PREPARE2s/CYCLE.2s/Abort제동확인.2s/guard.05s 유지. 정상 terminal은 가짜 Abort가 아니며 단일 확인 tick/기한이다. native 진행불명·NOT_CLOSED를 성공 처리하지 않는다.

최종 관련 **Python 고유250 PASS + Windows dispatch 거부4 PASS**. 저장163 command/target/direct상태와 v1직렬화329 동일. 정상 새 합성3주기는 positive proposal을 보존하고 final/API throttle0·brake1, step3/consume3/tick3/readback3/END3/ACK9, terminal frame205 확인. 실제 센서·DDS·CARLA 성공이 아니다. test-08 Windows threaded PHASE163의135/163 PREPARE_DEADLINE FAIL 원본 보존; 변경 전·후 단독 대조 각각163/163 PASS이나 최초 지연의 정확한 원인 UNKNOWN. 임계값 완화0.

다음 하나: 재개51의 C01/C05/C09(PREPARE·REQUEST)/C10/C11/C12 변경영향7세션 실행 연결 고정 후 별도 실제 DDS 승인. 현재 actual capability·실환경 child/RPC/물리제동·전체복원 미검증이므로 CARLA actual READY로 확대하지 않는다. 최초 CARLA는 또 다른 승인 후 가속0·새센서3주기·terminal/readback·전체복원1회만 제안한다.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-52/README.md`, `implementation.diff`, `source-functions.json`, `test-summary.json`, `evidence-13-diagnostic-evidence.json`, `CHANGED_C_SCOPE.md`, `preservation.json`. V1·과거V2·19FAIL/28PASS/50actual·미커밋 보존, Git HEAD `987261d0b15b31b66ab7511c5124231ab39844e8` 유지. WSL/DDS/CARLA/RPC/SRactual/추론/차량적용/UAC/설치/시스템변경/commit/push/Notion0. 새 actual 영수증0.

**ACTUAL_PHASE_BRAKE_ONLY_DDS=NOT_RUN, ACTUAL_CARLA_BRAKE_ONLY=NOT_RUN, CARLA_ROS2=NOT_RUN, M4=INCOMPLETE.** 과거 RGB timeout·Unreal 원인 OPEN 유지.



## 2026-10-28 — M4 재개53: C7 오프라인 연결, 실제 실행 준비 차단

**ACTUAL_C7_NOT_READY.** `phase_brake_only_c7_v1`을 기존 child/phase/DDS/무가속 Session·Actuation·정리 경계에 연결했다. C01/C05/C09-PREPARE/C09-REQUEST/C10/C11/C12의 실제 프로젝트 child 함수 API 대역7사례 PASS, Windows 진입계약13 PASS. Python 고유262개 최종 261 PASS / 1 FAIL, 실행총289회(중복27회)를 구분한다. 저장163 command/target/direct 상태 및 v1 wire329 동일. 기존 direct/BRAKE_ONLY·정상3 override·deadline/consume 경쟁 기준 유지.

공통 threaded PHASE163은 **63/163 후 core CYCLE_DEADLINE→peer graph loss** 재현 실패(`test-05`). 재개52의135/163 PREPARE 실패에서도 core의 직전 CYCLE deadline이 먼저 만료된 사실을 확인했다. RemotePhase의 END COMPLETE 후 다음 PARK까지 직전 deadline을 유지하는 경계가 공통 원인 경로다. 당시 OS/Python 지연 유발 원인은 UNKNOWN이며, 임계값 연장·기한 재시작·PASS까지 재검사는 하지 않았다. 진단은 REPRODUCED_FAILURE, 실제 C7 승인 요청은 보류한다.

다음 작업 하나: **END→다음 PARK의 core 로컬 lease 책임을 오프라인에서 검토하고, SR 0.2초/제동0.2초를 약화하지 않는 최소 수정안을 별도 지시로 확정한다.** C7 실제 DDS/CARLA는 NOT_RUN, M4 INCOMPLETE. 과거19 FAIL·28 PASS·42~44/49~50 actual·52 실패/단독PASS 보존. WSL/DDS/CARLA/RPC/SR/추론/UAC/설치/시스템변경/commit/push/Notion 0회. 실제 승인·Run 영수증 미발급.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-53/README.md`, `C7_CASE_MATRIX.md`, `test-summary.json`, `c7-final-assessment.json`, `prepare-diagnostic.json`, `implementation.diff`, `preservation.json`. HEAD `987261d0b15b31b66ab7511c5124231ab39844e8` 유지. V1 원문과 기존 V2 본문은 보존한다.

---



## 2026-10-28 — M4 재개54: END 로컬 완료 기한 분리, C7 오프라인 준비 PASS

**OFFLINE_C7_EXECUTION_READY / actual NOT_RUN / M4 INCOMPLETE.** END 수신은 END_ACK_PENDING이며 ACK_END 인코딩·큐·native publish 반환까지 기존 core CYCLE 기한을 유지한다. 반환 후 동일 binding/epoch/frame/request와 guard를 확인한 원자적 COMPLETE만 이전 기한을 종료한다. SR BEGIN 전→END ACK 소비0.2초 및 최초 localAbort→brake0.2초는 불변. 다음 PARK 전에는 정상 제어 권한이 없으며 기존 시험 authority/case40초의 고정 session 만료와 graph/worker/상위 정리가 유한 대기를 담당한다. PREPARE2초 재사용·새 idle 상수 없음. 실제 CARLA 수명 계약으로 확대하지 않는다.

**Python 고유289 PASS**, 유효 검사 실행379회/중복90회. 별도 loader 오류1슬롯 포함 전체380슬롯; 최초 대역 오류·명령 선택 오류 원본 보존. C7 7사례, 정상3 proposal/full brake/readback/cleanup, saved163 command/target/direct상태 및 wire329 동일, direct/기존BRAKE_ONLY/legacy·admission/consume/제동 회귀 PASS. 합성 시계163 두 경로 PASS. 최종 wall-time threaded163 **단독1회 163완료/489ACK, step·consume각163, 명령·목표·상태/정리 PASS, core/peer exit0**. cycle최대188.000ms, .2초 초과0.

Windows 대역의 **원본 관측 간격 충실도는 NOT_PASSED**(기존 별도 판정 유지). 이는 프로토콜 연속성·정리 PASS와 구분하며 재개50 actual 간격 PASS를 대체하지 않는다. TEST_NORMAL_END generic lateness는 종료 사건의 legacy anchor 표기로 실제 CYCLE 위반이 아니다. 재개52 135/163·53 63/163 FAIL과 OS/Python 지연 원인 UNKNOWN 유지. V1·기존V2바이트·원본·미커밋 보존, 실행 후 소스 변경0.

다음 하나: **변경 영향 C7 실제 DDS 7세션의 별도 승인 검토**. 현재 CARLA/새 C7 actual/물리제동 NOT_RUN, 추가 실행0. WSL/DDS/CARLA/RPC/SR/추론/UAC/설치/시스템변경/commit/push/Notion0. 근거 `results/analysis/2026-10-12-m4-system-integration/resume-54/README.md`, `STATE_CONTRACT.md`, `test-summary.json`, `threaded163-summary.json`, `implementation.diff`, `preservation.json`.

---


## 2026-10-29 — M4 재개55 Phase2: 환경 보조 진입 차단 / C7 0/7

**ENVIRONMENT_BLOCKED / C7 actual NOT_RUN.** 사용자 직접 승인 후 전환 전 기준점을 `results/analysis/2026-10-12-m4-system-integration/resume-55/pre-transition/`에 보존했다. 기존 ZIP+delta27개로197파일 복원, 운영153해시 동일. 이후 기존 실행기1회·Ubuntu 신규1회.

추가 Clock import용 process-local BASH_ENV 보조물의 첫 `$0`/인자수 조건에서 `R55_IMPORT_GATE_UNEXPECTED_ENTRY`, exit64로 중단됐다. 기존 DDS/ROS 설치 실패가 아니며 새 helper 연결 실패다. 실패 hook의 $0/# 미기록으로 정확한 변형 단계 UNKNOWN. Clock/system/SRvenv probe·ROS자식·DDS세션0, C7 수행0/7·미수행7/7. 코드수정/재시도0.

STOP LF holder exit0·소유WindowsPID 잔존0, 초기WSLStopped→종료직후Running→후속Windows목록Stopped. 기존 감독기/runner exit64·외부도구 shell exit1 구분. 강제종료/전체WSLshutdown0, 프로세스환경 원복·전역설정 변경0. 새승인은 단일시도 종료로 소진, 실제batch/RunSession 생성0.

V1·이전본문·52/53FAIL·54최초오류/원본간격NOT_PASSED·19FAIL/28directPASS 보존. M4 INCOMPLETE, CARLA–ROS2 NOT_RUN. 운영코드/테스트/인지/Controller/기준 변경0·기존검사재실행0·CARLA/추론/UAC/설치/Git/Notion0.

다음 하나: 별도 지시에서 추가 BASH_ENV hook 대신 기존 환경검사 `run_m4_scenario_dds_environment.py:main`에 Clock import-only 검사를 직접 연결하는 최소 수정·오프라인 확인. 새 actual 승인 없이 추가실행하지 않는다. 근거 `results/analysis/2026-10-12-m4-system-integration/resume-55/phase2/README.md`, assessment/execution-closed/raw/helper-additions.diff.

---

전환 결정 원문: resume-55/pre-transition/DECISION.md. 실제 통합 근거 우선·중복/무영향 회귀 축소, 알고리즘/안전계약/실행승인 범위 불변. 과거 지연 비율·주원인 미확정.

## 2026-10-29 — M4 재개56: 환경검사 최소 수정 / 오프라인10 PASS

**OFFLINE_ENV_ENTRY_FIXED / actual NOT_RUN.** 기존 `run_m4_scenario_dds_environment.py:main` 내부에 시스템Python Clock import-only를 연결했다. 결과/오류를 environment-actual.json에 먼저 기록하고 실패하면 DDS supervisor 진입 차단. 공식 Windows/Bash 진입 구조 바이트 동일, 새 BASH_ENV/WSLENV 주입·shell/participant 없음. 재개55 보조실행 경로는 사용하지 않으며 원본 그대로 보존.

관련 Python6+PowerShell4=고유10 PASS, 실행10/실패0/재실행0. 기존289/threaded163/saved163/C7전체 회귀0. 운영 변경 환경검사1파일, 신규 관련테스트1파일. 코어/phase/Controller/인지/시간·안전·판정 기준 불변.

**실행 조건 확인 대기:** 전달된 재개56 지시가4절 "PASS가 나올"에서 끝나 이후 내용을 요청했다. 조건부 actual 승인 의사는 있으나 누락된 후속 조건을 추정하지 않았다. WSL/DDS/CARLA/추론/UAC0, actual 승인파일/Run/소진영수증0. 다음 하나는 나머지 지시 확인 후 해당 새 승인 범위의 조건부 실행 여부 결정이며, 같은 오프라인 검사를 관성적으로 반복하지 않는다.

resume55 세폴더100파일 해시 동일. 이전 exit64/C7 0/7·일부원인UNKNOWN·정리PASS, 54 원본간격NOT_PASSED, M4 INCOMPLETE 보존. V1/과거본문/raw/미커밋 유지. 기록 `results/analysis/2026-10-12-m4-system-integration/resume-56/README.md`, implementation.diff, test-summary.json, assessment.json.

---


## 2026-10-29 — M4 재개56: 환경 진입 복구 및 C7 actual 7/7 PASS

**C7_ACTUAL_7_OF_7_PASS.** 누락된 후반부의 새 승인 확인 후 기존10 PASS를 재실행하지 않고 공식 진입기로 단일배치 수행. 운영153 manifest 중 허용된 환경검사1파일 변화만 확인·새해시 고정. BASH_ENV/WSLENV 추가주입0, 실제 시스템Python/Humble/FastDDS/Clock import·cwd PASS. SRvenv import-only PASS도 차량통합 성공으로 확대하지 않음.

C01/C05/C09-PREPARE/C09-REQUEST/C10/C11/C12 순차7/7 PASS, 미실행0. 정상prefix2씩·정확한 주입·late소비차단·command/target/directstate·TestWorld fullbrake/readback·정리 PASS. 총step18/consume14/END14/ACK54. C09두개 IO:DDS_PEER_GRAPH_CHANGED+소유core exit7/주입근거 확인, 원본 EXIT_FAILED·DDS_CLEANUP_NOT_CONFIRMED 보존. 나머지core/peer 정상exit0. 정상prefix14주기최대 80.785ms, localAbort→대역제동확인 3.147~4.196ms. 실제 차량 제동시간이 아니다.

Ubuntu신규1/ROS자식14/동시세션1/재시도0. 감독기·환경·holder exit0/STOP LF/소유잔존0/강제종료0. 초기Stopped→holder종료전Running→종료후Windows조회Stopped; 종료직후상태는 미관측으로 구분. 승인소진, 재사용불가. CARLA/RPC/센서/차량/추론/UAC/설치/시스템변경/Git/Notion0. 실행중소스변경0.

재개55 exit64·0/7·정확한shell인자UNKNOWN 및 기존56오프라인 기록, V1·과거본문·미커밋·raw 보존. 재개54 원본간격NOT_PASSED 유지. **CARLA–ROS2/물리제동 NOT_RUN, M4 INCOMPLETE.** 다음 하나는 새 센서3주기·가속0 통합의 실제 runtime/child 소유권·별도수명 연결 차이 확인이며, TestWorld C7권한을 실제World에 재사용하지 않는다.

근거 `results/analysis/2026-10-12-m4-system-integration/resume-56/actual-01/README.md`, case-summary/timing-and-counts/execution-closed/assessment 및 원본 batch7폴더. 현재 정확한 연결 차이는 CONNECTION_DELTA.md. 추가 actual 없이 종료.

---



## 2026-10-29 — M4 재개57: live3 runtime 연결·집중검사 / LIVE3_OFFLINE_PARTIAL

별도 `phase_brake_only_live3_v1` 및 `Live3PhaseRuntime.bind/create_session/session_options` 구현. 현재 src/autonomy+entry/config 해시·Run/Session/World/Ego binding, explicit owner deadline/cleanup budget을 factory에 전달하고 C7권한/40초 재사용 차단. IntegratedRunner에서 새 runtime 선택→기존 sensors/session/단일원격core/Actuation 연결. 공통 DDS service factory만 추출, Controller/phase·codec·센서/인지/안전기준 불변·direct 기본 유지.

**외부 API 대역에서 새 synthetic frame201~203: step/consume/최종fullbrake/readback 각3, END3/ACK9, 양의 API명령0, 정상terminal/단일stop·정리 확인.** IntegratedRunner 구성 검사에서 두 번째 local Controller 생성 금지. 실제 센서/ROS/DDS/CARLA 성공이 아니다. 고유29 최종PASS; 메서드59실행/중복30. 첫29회는2PASS/28환경error event(Temp접근·검사출력경로누락), 환경수정후28PASS/1test기대오류, 해당1수정후PASS. 최초원본 보존, 검사제외/안전기준완화0.

**실제 실행은 아직 차단:** Windows 기존600초 감독은 있으나 SR/core 고정수명으로 전달되지 않음. 실제 live sealed authority·owned core child/Context·실제entry 연결 미완료. 테스트17초/0.7초는 fake-clock fixture이며 production예산 아님. 다음 actual 승인만으로 실행 불가. 다음 하나는 상위 수명→live 권한/child/dispatch의 최소 연결 구현이다. 범위 없는 전체 재검토·289/threaded163/C7 actual 반복은 제안하지 않음.

운영기존3+신규1파일/테스트기존fixture1+신규1. V1·55전환전/56원본346파일해시보존, 과거문서본문 유지. WSL/DDS/CARLA/추론/UAC/설치/시스템변경/Git commit·push/Notion0. actual 승인파일/Run영수증0. 재개56 C7actual7/7,54원본간격NOT_PASSED,52/53FAIL,28directPASS 각당시범위유지. CARLA–ROS2 NOT_RUN / M4 INCOMPLETE.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-57/README.md`, CONNECTION_IMPLEMENTATION, LIFETIME_AND_OWNERSHIP, NEXT_ACTUAL_PROPOSAL, implementation.diff, test-summary, live3-three-cycle-evidence 및 최초검사원본.

---
