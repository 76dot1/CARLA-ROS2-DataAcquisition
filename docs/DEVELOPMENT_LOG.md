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

기능 우선 정책 전환 전331파일 원문/해시를 저장하고 운영11파일·기존검사2·신규검사1을 수정했다. 집중 Python 고유52 PASS(총65회·중복13), 중첩PowerShell18. 최초 테스트 클래스 선택 오류는0검사 실행으로 보존했다. 구현은 제동판정 전 동기 worker 정리/비필수 flush 지연, 새 명시적 profile의 초기 고정 상위 기한 및 후속 엄격계약 복귀다.

자동 승인 검토의 첨부-only 차단 후 직접 사용자 승인으로 공식 상위 진입점1회 수행. WSL신규1·PlanPASS 뒤 새 import-only.bash의 CRLF 때문에 line3/exit2, supervisor1. helper 생성 실수 CONFIRMED; 실제 ROS/CARLA/추론/차량명령/UAC0. 실패 뒤 코드수정·재시도0. holderSTOPLF/exit0·WSL최종Stopped·소유잔존0·Windows무변경. CIM독립조회 접근불가도 원본 기록하고 Get-Process 읽기조회로 부재확인했다. 실행예산종료, M4 INCOMPLETE.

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

## 2026-10-29 — M4 재개62: LIVE3_ACTUAL_PARTIAL_OR_FAILED / 정상0/3

새run `m4sr-live3-580f949a847c44f5aa3d63d29b79a4e2`. 재개61 새상위진입점/운영283해시일치, WSL/UAC이전디스크PASS(C138107715584/D260512157696bytes), WSL신규1·Apply1·서버1(PID35560)·SR1. **실제peer/core Context각1·FastDDS HELLO→READY PASS**, 정상원격step/consume/apply/readback/ACK/END각0, 미수행3/3.

ActorPreparation약1.30sim초PASS, 실제GNSS/IMU/RGB/Radar각callback2(frame85232~85233). 최초RGB85233추론대기중 **PREPARE_DEADLINE**; 추론자체2초기한보다0.342255초앞서중단, 결과/유효LeadSelection0. Abort제동 **BRAKE_CONFIRMATION_TIMEOUT/NOT_VERIFIED**. 준비제동apply29/readback28 모두0/1·양의최종throttle0이나Abort후제동PASS로대체하지않는다. 원문normal_frames28은준비행카운터다.

core PID577 STOP LF/exit0·peer/core IO/Context정리PASS. 인지worker PID530 기존실패정책kill/exit-9→정상정리FAIL. A~E동일World2099935611538092694/Town02·지도reload0·Actor잔존0·settings/weather/view복원PASS. 서버exit0·충돌관측0. Restore1 exit0/독립readbackPASS·holderSTOP LF/exit0·WSL최종Stopped·소유프로세스/포트잔존0. 전체PASS아님. 재시도/운영소스변경/설치/Git/Notion0·승인소진재사용금지.

다음하나: **초기PREPARE 시작경계 및 인지실패→제동확인→worker정리 순서의 오프라인 원인분석**. 정확한phase시작시각과인지지연원인은미확정이며기한완화/실제재실행은하지않음. 과거56C7/58/59/61원래범위보존. CARLA–ROS2 Context/handshake만실측진전·정상3주기통합NOT_PASSED, M4 INCOMPLETE.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-62/README.md`, assessment/timing-derived/sensor-and-control-derived/보존 및 `results/m4/m4sr-live3-580f949a847c44f5aa3d63d29b79a4e2/` 원본.

---

## 2026-10-29 — M4 재개61: LIVE3_PREFLIGHT_ORDER_FIXED (offline only)

Launcher reserve 사전검사를 실제 WSL holder/UAC보다 앞에 연결했다. `scripts/invoke_m4_live3_preparation.ps1`을 새 상위 운영 진입점으로 사용하고, `scripts/invoke_m4_scenario_session.ps1 -LauncherPreflightOnly`에서 기존 승인/profile/전체 manifest·소진 검사를 먼저 수행한다. 원본 `start_m1_town02.ps1`의 읽기 전용 PlanOnly와 서버 직전 Start 검사를 재사용하며 C22GiB/D25GiB 및 비교 연산은 불변이다. 상위 준비가 기존 session 외부에 있었으므로 session 내부 검사만 추가하는 방식은 선택하지 않았다.

고유 집중 검사 첫 23 PASS/0 FAIL(exit0), 기본 비활성 CLI2건 PASS. 운영manifest282→283(기존281동일/session1변경/상위준비1추가). 디스크 실패·child 조기 종료·영수증 deadline 만료를 구분한다. 실제 CARLA/WSL/DDS/UAC/추론0, 새 actual 승인/Run 영수증0. 다음 실행은 새 승인 후 새 per-run helper/binding과 현행 manifest를 확인하고 새 상위 진입점으로 **센서3주기·가속0** 단일시험만 진행한다.

재개56 C7 actual7/7, 재개58 offline READY, 재개59 PREFLIGHT_BLOCKED 이력 보존. CARLA–ROS2 actual NOT_RUN / M4 INCOMPLETE 유지. 이번 변경의 실제 준비·실행 경로는 아직 NOT_RUN이며 대역 PASS를 actual로 확대하지 않는다.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-61/README.md`, `PREFLIGHT_ORDER_VERIFICATION.md`, `test-summary.json`, `source-manifest.json`, `preservation.json`, `NEXT_ACTUAL_PROPOSAL.md`.

---

## 2026-10-29 — M4 재개60: 디스크 읽기진단·순서 제안 / DISK_AUDIT_COMPLETE_PREFLIGHT_CHANGE_PROPOSED

최신C `2026-10-29T21:30:36.7927581+09:00` 가용 **139,019,038,720bytes/129.472GiB**, 기존22GiB부족0. D242.621GiB≥25. 조사초반20.559→132.089→최신129.471GiB로외부변화관측; 이번삭제/이동0·변화원인UNKNOWN.59실패당시exactbytesUNKNOWN/사후20.551GiB와혼동하지않음.

범위한정metadata조사: 프로젝트로컬할당10.616GiB(원본보호), DXCache9.794GiB·휴지통최소23.054GiB·TEMP0.523GiB는사용/복원성미확정REVIEW_REQUIRED/UNKNOWN. 확인된POTENTIAL_RECLAIMABLE0,접근거부영역UNKNOWN. OneDrivehydrate/정리0. 전체C사용량원인확정아님.

관리자준비Plan(D덤프2GiB+WSL)과LauncherPlanOnly(C22/D25)는다름. **새wrapper에서정확한scope/source검사후holder/UAC전에기존LauncherPlanOnly를재사용**하는최소제안과ServerWorker조기종료오류전달보완patch작성(미적용). Start직전재검사/기준/단일사용·원복/안전계약유지설계.8범주대역검사는설계만;git apply --check0은텍스트문맥확인뿐. 운영282해시일치/운영수정0/시험재실행0.

다음하나: **최소순서보완코드와집중오프라인검사승인**. 현재공간조건충족으로삭제승인은선행필수아님. 이번WSL/DDS/CARLA/RPC/추론/UAC/시스템변경/삭제/Git/Notion0.59LIVE3_PREFLIGHT_BLOCKED·CARLA–ROS2NOT_RUN·M4INCOMPLETE및과거V1/V2/raw/미커밋유지. 근거 `results/analysis/2026-10-12-m4-system-integration/resume-60/README.md`, DISK_USAGE_READONLY, RECLAIM_CANDIDATES, LAUNCHER_PREFLIGHT_ORDER, PROPOSED_CHANGE.patch, preservation.

---

## 2026-10-29 — M4 재개59: Live3 실제 진입 / LIVE3_PREFLIGHT_BLOCKED

새 승인 `m4-live3-a4c85851ea22483697cb1671f979b000`/run `m4sr-live3-a4c85851ea22483697cb1671f979b000`, 이번 관찰준비 확인 후 운영282파일58manifest동일·WSL신규1·네트워크/Plan·SRvenv/systemPython Humble/FastDDS import-only PASS. UAC Apply1/readback PASS 이후 기존 서버 Launcher가 **Disk reserve not met**로 프로세스 생성 전에 차단. 상위 SERVER_RECEIPT_TIMEOUT은 자식 조기종료의 공통 표시이며 충돌 증거가 아님. 종료후 독립 PlanOnly C 20.551GiB<22GiB(D 242.586GiB≥25GiB); 실패순간 exactbytes는 미기록으로 구분.

**서버 dispatch1/실제CARLA서버0, ROS Context/peer/core0, SR/RPC/센서/추론0, 신규주기0/3; step/consume/apply/readback/ACK모두0·NOT_RUN.** actual주기시간/제동/Actor/World복원 NOT_RUN; 외부원문RESTORE_NOT_VERIFIED 유지. supervisor exit1/서버exitnull. 실제CARLA–ROS2 및 M4완료를 주장하지 않는다.

Restore1 exit0/독립readback PASS·두규칙Active/Persistent원복·WER부재. holder STOP LF/exit0/소유잔존0/강제종료0. WSL초기Stopped→종료직후Running→Windows독립후속Stopped. 추가실행0/승인소진·재사용금지. 운영소스·안전기준 변경0, 기존V1/raw/미커밋·과거본문보존. 19FAIL/28directPASS/54원본간격NOT_PASSED/56C7actual7/7/58offline58PASS 원래범위유지.

다음 하나: C: 기존22GiB 여유조건 확보/확인 후 **기존 Launcher PlanOnly를 UAC 이전에 확인**하는 최소 준비 경계 보완 및 별도 새 actual 승인. 이번 파일삭제/기준완화/운영코드수정/재시도/설치/Git/Notion0. 근거 `results/analysis/2026-10-12-m4-system-integration/resume-59/README.md`, assessment/최초supervisor원본/Windows·WSL독립원복/preservation.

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

다음 한 가지: **별도 새 승인 후** 현 소스를 공통 동결한 fresh Baseline1회→조건 충족 시 Candidate2 1회의20km/h 직선 비교를 검토한다. 두 창의 최고21/GT초과1초/GT도달5초/추종8개/제동·전환·안전·종점 기준은 그대로다. 과거 실제 실행 승인·관찰 답변·source manifest·Baseline을 재사용하지 않는다. 이번에는 실행을 시작하지 않는다.

---

# 2026-10-11 최신 — 직선 PI 추종오차 분석·차기 정책 설계 완료

저장 baseline-05/candidate-05의1,119개 명령(stamp 포함)을 기존 Controller로 차이0 재현했다. 직접 기록과 재구성 P/I를 구분한다. 최초 해제4.50초에는 이미 GT21.278332km/h였다. I1.800760 해제로 PI가 동일 입력의+.195756(throttle)에서−.128381(brake)로 바뀐다. 이후 재축적·재해제8.65/12.60초가 확인됐다. 의미 있는 전환5회 전체를 분석했으며4.95초 throttle.002003의 strict전환은 기존.01기준에서 제외되는 이유도 남겼다.

시간창 도달후10.5초 중 목표미달7.00→9.05초. GT MAE의 초과구간기여−.327675보다 미달기여+.768555가 커서 총+.440880 악화됐다. ±.5km/h 누적체류는.25→.45초로 소폭 개선됐으나1초정착은 둘 다없다. 모든 안정성지표가 악화됐다고 단정하지 않는다. 센서구간평균과 급격한GT변화가 확인됐으며 엔진/기어·액추에이터 지연의 독립 기여는 미확정이다.

추천1개: 목표 접근·상승 추세에서 양의 적분 유입을 억제하고 잔량을 연속 감소시키는 opt-in 정책. 수학적 설계만 작성했으며 새 정책 구현·파라미터/Kp/Ki튜닝·새속도궤적 검증은 없다.20km/h 기존기준 우선 통과 후25→30→35 단계별 기준을 사전 확정한다.35도달·안정성 NOT_VERIFIED.

분석 무결성/오차기여8개 재합성 일치, 국소6검사PASS·exit0. CARLA서버/Client/RPC/주행·모델추론·설치·Git변경명령·Notion0. 기존소스/설정/평가기/raw 보존, 상태문서는 원문 바이트를 보존해 누적한다. 기본Baseline/후보1미채택·성능FAIL/양쪽기능PASS, Urban후보종합D, Overshoot·ROI OPEN, M3전체/M4/M5미완료 유지. remote main NOT_VERIFIED.

보고서: docs/M3_PI_TRACKING_CAUSE_AND_NEXT_POLICY_2026-10-11.md. 분석·CSV·그래프·검사·보존근거: results/analysis/2026-10-11-pi-tracking-cause/.

누적일지: 두 고정평가창의 원본수치를 재현하고 전환5회/재가속/오차기여를 분석했다. 후보일괄해제와출력부호변화는 확인,차량동역학 인과분리는 미확정으로 남겼다. 실행소스 수정없음.

---

# 2026-10-11 최신 — 직선 PI 실제 비교 확보 / 후보 성능 FAIL

**VALID_COMPARISON / Baseline·Candidate FUNCTIONAL_PASS / CANDIDATE_FAIL / SERVER_EXIT_PASS.** 실행 보조 연결을 수정하고 유효한 baseline-05/candidate-05 한 쌍을 확보했다. 종료 조건 A에 따라 추가 실행 없이 종료한다.

15초 GT 최고속도 22.165569→21.827316km/h, GT >20 지속시간 3.500000→1.450000초로 줄었고 최초 목표 도달은 모두4.5초다. 목표 도달 이후 공간·시간×센서·GT×MAE·RMSE 8개 비교는 모두 악화됐다. 15초 GT 추종 MAE1.454916→1.895795 / RMSE1.554276→2.096513km/h, 의미 있는 가속·제동 전환0→5, 센서 목표 경계 통과13→6이다. 후보는 최고21km/h·시간창초과1초·경계2회 기준 일부와 추종8개 기준에 실패했다. 기본 Controller Baseline/후보 미채택 유지, 한 쌍으로 통계적 강건성 주장 없음.

서버3/4회, Runner2/4회(Baseline1/Candidate1), 확인된 인프라 재시도1, 성능 재시도0, 강제종료0. 첫 baseline-04는 새 창 helper의 로컬/UTC 시각 비교 오류로 주행 전 차단됐다. 정확한 소유권 확인과 WM_CLOSE로 정상 종료한 뒤 UTC 비교를 수정하고18PASS/0FAIL/0ERROR/0SKIP·exit0을 확인했다. 두 실제 주행은 동일 frozen312소스를 사용했다. 각 Runner/서버/supervisor exit0, 마지막 관련 프로세스·포트0.

두 실행 collision/controlINVALID/ABORT/SAFETY_STOP 각0, 명령 Baseline549/549/549·Candidate570/570/570, 차체최소여유 각1.076416m. 종점 센서/GT거리 약0.248262/0.248739m, 속도0/0m/s를21표본1.000000015초 유지, cleanup/복원PASS. 실제 주행화면·sparseRGB·로그 연결 보존, 전체영상이라고 주장하지 않는다.

추가: scripts/invoke_m3_pi_session.ps1, scripts/m3_pi_session.py, scripts/m3_pi_window.ps1, tests/test_m3_pi_session.py. 기존308소스·설정·평가기·테스트 불변. 초기 import ERROR와 exit전달 FAIL, 첫actual 창오류 원본·수정 전 소스·재시도 결정을 보존했다. 상태문서5개는 종료 시 누적, 과거 원문 바이트 보존. HEAD main/8f9914a86d1f831563b457260b7f434609dbcb03 유지; remote main NOT_VERIFIED. Git변경명령·설치·보안변경·튜닝·Notion 없음.

과거 Urban Baseline Endpoint PASS, Candidate Urban 기능PASS/공식성능NOT_EVALUATED/종합D 및 pair-01/02/03 차단 원본은 그대로다. Overshoot·ROI OPEN, Curve Lead RESEARCH/PAUSED, M3 전체·M4/M5 미완료 유지.

보고서: docs/M3_PI_STRAIGHT_SESSION_REPAIR_ACTUAL_2026-10-11.md. 근거: results/m3/m3pi-20261011-straight-pair-04-checks/ 및 baseline-05/candidate-05 raw·checks·server, results/analysis/2026-10-11-pi-session-repair/. 최종 보존 대조: 해당 analysis의 preservation-after.json.

개발일지: 검증된 launcher/caller/observer/runner/evaluator를 재사용하고 새 ID와 gate 경계를 연결했다. 실패와 성능 악화를 모두 기록했다. 실제 주행 중 관련 소스를 수정하지 않았고 종료 후에만 UTC 비교를 수정했다.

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

# 2026-10-11 최신 — 준비 관찰기 실제 호출 경계 오프라인 검증 A

**A — OFFLINE ACTUAL INVOCATION PATH VERIFIED.** 실제 pair-02 호출 명령을 기록에서 확보하여 수정 전 오류를 재현했다. 독립 pwsh -NoProfile -File은 PASS였고, 실제 상위 구조의 & observer.ps1은 Write-M3NewJson 오류를 재현했다. 진단 복사본에서 함수가 이미 정의되어 있어도 closure 안에서는 Get-M3LiveSnapshot 조회가 먼저 실패하고 실패 저장의 Write-M3NewJson 조회가 다시 실패함을 확인했다. 과거 actual 최초 예외는 저장되지 않아 PRIMARY_ERROR_NOT_RECOVERABLE로 유지한다.

신규 scripts/invoke_m3_pi_preparation.ps1이 독립 PowerShell -File 실행과 인자 전달, stdout/stderr·exit 수집, JSON 파싱 및 준비 게이트를 담당한다. observer는 최초 오류를 저장 전에 stderr로 보존하고 2차 기록 오류를 분리하도록 catch만 보강했다. 포트 enum·PID·신원·fatal/crash·240/300초·Live OS 수집 및 제어·설정·평가기·launcher 정책은 변경하지 않았다. 부모 안에서 observer를 직접 &로 호출하지 않는다.

이번 최종 고유 검사 **124 PASS / FAIL·ERROR·SKIP 각 0 / exit 0**: 신규 통합 32 + 확정 명령 전체 1 + 기존 관찰기 66 + 관련 연결 25. 별도 launcher 1 script/26 assertions PASS는 합산하지 않는다. 첫 통합 26 PASS/6 FAIL은 테스트 명령 인용 오류·메타데이터 안전검사 오탐이며 당시 소스와 로그를 보존하고 테스트만 수정했다. 과거 553개는 재실행하지 않았다.

저장 OS 관측의 244.2390523초 준비 판정을 상위 gate.json까지 확인했으며 새 서버 성공이 아니다. Live 분기는 OS 읽기·시계 대역을 둔 격리 복사본으로 검사했다. 이번 서버·Client·RPC·actor·tick·주행·추론 각각 0회. 과거 pair-02 BLOCKED_PRECHECK/NOT_EXERCISED/NOT_RUN/SERVER_EXIT_PASS는 그대로다.

정확한 다음 호출 명령·SHA256·cwd·로그·게이트·검사 ID는 results/analysis/2026-10-11-pi-preparation-invocation-offline/next-actual-invocation-verified.json 및 .ps1.txt에 고정했다. 신규 Baseline/Candidate -03 경로 충돌 없음 확인. 템플릿은 실행 승인이 아니며 실제 시작 전 소스/경로와 사용자 준비를 재확인한다. 실제 상위 명령도 임의로 간소화하지 않는다.

기본 Controller Baseline/후보 미채택, 기존 Urban Baseline Endpoint actual PASS, Candidate Urban 기능 PASS/공식 성능 NOT_EVALUATED/종합 D, Overshoot·ROI OPEN, Curve Lead RESEARCH/PAUSED, M3 전체·M4/M5 미완료 유지. 원격 main NOT_VERIFIED, OneDrive Cloud OUT_OF_SCOPE. 기존 원문·실패 폴더 보존, Git 변경 명령·설치·시스템 변경 없음.

보고서: docs/M3_PI_STRAIGHT_PREPARATION_INVOCATION_OFFLINE_2026-10-11.md. 근거: results/analysis/2026-10-11-pi-preparation-invocation-offline/. 시작 HEAD main/8f9914a86d1f831563b457260b7f434609dbcb03, modified 12/untracked 128/staged 0/lock 0. 최종 보존 대조는 preservation-after.json에 기록한다. 아래 과거 원문을 전체 바이트로 보존한다.

개발 기록: 실제 명령 기반 원본 재현 4조건 → closure 함수 조회/이중 오류 경계 확인 → 표준 상위 호출부 추가·오류 기록 보강 → 통합/회귀 및 정확한 템플릿 재생 → 원본·Git 보존 감사. 재현 실패와 테스트 첫 실패를 최종 결과로 덮어쓰지 않았다.

---

# 2026-10-11 최신 — 준비 관찰기 반영 actual pair-02 / 호출 오류로 BLOCKED_PRECHECK

**서버 1회 / 준비 관찰기 LIVE 1회(exit 1) / 실제 Client·RPC·Runner·actor·tick·Baseline/Candidate 주행 각각 0회.** 검증된 scripts/observe_m3_pi_preparation.ps1을 사용했으나 Write-M3NewJson 함수를 찾지 못하는 오류로 중단했다. Codex가 검증된 독립 pwsh -File 대신 현재 PowerShell 안에서 & script.ps1으로 호출한 차이를 확인했다. 파일 해시뿐 아니라 실제 호출 문맥까지 일치시키지 못한 실행 연결 문제다. 호출 범위와 오류의 인과관계, 저장 실패 이전의 최초 예외는 추가 오프라인 재현이 필요하다. RPC timeout/서버 기동 실패/PI 오류로 분류하지 않는다.

준비 조건을 우회하거나 수정·재시도하지 않았다. 소유 서버 PID 14512 / Supervisor 25348, 생성 UTC 11:42:03.2519712Z. 실패 후 최초 기록된 LISTEN은 11:42:43.1833061Z(생성 후 약 39.9313초)이며 실제 포트 개방 순간을 의미하지 않는다. 240초 준비 관찰 미완료, 실제 지도·차체·센서 READY·주행 기능 NOT_EXERCISED. 원본 준비 폴더에 관측 JSON이 없으며 stderr와 외부 종료 코드 1을 보존했다.

WM_CLOSE 1회 / 강제종료 0 / 자동재시도 0. 서버 exit 0, Supervisor exit 0, 종료 후 관련 프로세스 0·포트 0 확인. **실험 유효성 BLOCKED_PRECHECK / 기능 NOT_EXERCISED / 후보 성능 NOT_RUN / 서버 SERVER_EXIT_PASS.** Candidate는 NOT_RUN_BASELINE_GATE_FAILED다. 속도·도달시간·오차·진동·종점 및 세 평가창의 실제 자료가 없어 평가기/비교 그래프를 생성하지 않았다.

시작 main/8f9914a86d1f831563b457260b7f434609dbcb03, modified 12/untracked 127/staged 0/lock 0. 최종 검증 소스·설정·스크립트·테스트 306개 일치와 새 helper manifest를 확인했다. 기존 제어·설정·평가기·launcher 변경 없음. 이전 91개/553개 PASS와 과거 actual 원본은 보존하고 이번 LIVE 호출 성공으로 확대하지 않는다. 최종 보존 대조는 새 pair-02-checks/preservation-after.json에 있다.

Controller 기본 Baseline/후보 미채택, 기존 Urban Baseline Endpoint actual PASS, Candidate Urban 기능 PASS/성능 NOT_EVALUATED/종합 D 유지. Overshoot·ROI OPEN, Curve Lead RESEARCH/PAUSED, M3 전체·M4/M5 미완료, 원격 main NOT_VERIFIED, OneDrive Cloud OUT_OF_SCOPE. Git 변경 명령·설치·튜닝·Notion 갱신 없음.

보고서: `docs/M3_PI_STRAIGHT_ACTUAL_PAIR_RETRY_2026-10-11.md`. 근거: `results/m3/m3pi-20261011-straight-pair-02-checks/`, `m3pi-20261011-straight-baseline-02-checks/`, `m3pi-20261011-straight-baseline-02-server/`, `m3pi-20261011-straight-candidate-02-checks/`. 아래 과거 원문은 전체 바이트를 유지한다.

누적 기록: 준비 확인 → 306개 해시 및 환경 대조 → canonical 서버 1회 → 수정 관찰기 LIVE 호출에서 함수 조회 오류 → RPC/주행 미실행 → 소유 서버 WM_CLOSE → server/Supervisor exit 0 및 포트 해제 → 결과·호출 차이·원본 보존. 검사 PASS 범위를 실제 호출 문맥으로 확대하지 못한 한계를 기록한다.

---

# 2026-10-11 최신 — 준비 관찰기 정규화 수정 / A OFFLINE PREPARATION OBSERVER FIX VERIFIED

저장 OS State=2(System.Int64)를 문자열 Listen과 비교한 원본 오류를 재현했다. 실제 TCP enum 메타데이터로 정규화하는 재사용 코드 `scripts/observe_m3_pi_preparation.ps1`와 신규 검사 `tests/test_m3_pi_preparation.ps1`를 추가했다. 과거 results 안의 start_session.ps1/os_check.ps1은 수정하지 않았다. 원본값과 정규화 결과를 함께 남기고 포트·PID·프로세스 신원·fatal/crash·240/300초 정책을 유지한다.

최종 신규 고유 66개 + 관련 연결 회귀 고유 25개 = 91개 PASS, FAIL/ERROR/SKIP 각 0, 두 프로세스 exit 0. 기존 launcher 1개 스크립트의 assertion 26개 PASS/exit 0은 합계에 더하지 않는다. 초기 재현 추출/테스트 ID/명령 경로 오류 로그도 보존했다. 이전 553개 PASS는 역사적 결과이며 이번에 재실행하지 않았다.

저장 19개 생명주기 관측을 검사했고 실제 공유 루프·CLI Replay는 startup 관측 13개에서 서버 생성 후 244.2390523초에 SERVER_PROCESS_READY_FOR_RPC_PROBE/exit 0을 반환했다. 최초 기록된 LISTEN은 생성 후 20.9641708초이며 정확한 포트 개방 순간으로 해석하지 않는다. PORT_LISTEN_CONFIRMED와 준비 완료, 실제 RPC_VERIFIED는 별개다. 이번 RpcStatus는 NOT_VERIFIED다.

이번 서버 시작·실제 Client·RPC·actor·tick·주행 각각 0회. 이전 파일럿 BLOCKED_PRECHECK/NOT_RUN과 관찰기 exit 1, 서버 정상 종료 원본을 보존한다. 기존 Endpoint actual PASS, Candidate Urban 기능 PASS/성능 NOT_EVALUATED/종합 D, 이전 RPC PASS 및 이전 실패는 변경하지 않는다. Controller 기본 Baseline/후보 미채택, Overshoot·ROI OPEN, Curve Lead RESEARCH/PAUSED, M3 전체·M4/M5 미완료 유지. 원격 main NOT_VERIFIED.

보고서: `docs/M3_PI_STRAIGHT_PREPARATION_OBSERVER_OFFLINE_2026-10-11.md`. 근거: `results/analysis/2026-10-11-pi-preparation-observer-offline/`. 시작 HEAD main/8f9914a86d1f831563b457260b7f434609dbcb03, modified 12/untracked 124/staged 0/lock 0. 최종 변경·해시 대조는 해당 근거의 preservation-after.json에 기록한다. 아래 과거 원문은 바이트 단위로 보존한다.

개발 기록: 원본 오류식 재현 → 실제 enum 확인 → 새 재사용 관찰 경계 작성 → 잘못된 상태/소유권·생명주기·시간·저장 예외 검증 → 최종 66개 + 관련 25개 검사 → 문서 누적·보존 대조. 첫 중단 로그와 중간 65개 PASS도 별도 보존하여 최종 결과와 구분했다.

---

# 2026-10-11 최신 — 연결 수정 반영 파일럿: 준비 관찰 보조 코드 오류 / BLOCKED_PRECHECK·NOT_RUN

**서버1회 / Baseline0회 / Candidate0회 / 실제Client·RPC·actor·tick·주행 각각0. 자동재시도0.** 이번 actual 승인을 받고 새 소스304개 manifest와 환경을 대조한 뒤 Baseline용 서버를 시작했지만, Codex가 이번에 작성한 준비 관찰 보조 스크립트의 자료형 비교 오류로 실행 전 중단했다. 직접 원인은 CONFIRMED_EXECUTION_HELPER_PORT_STATE_SERIALIZATION_MISMATCH다.

포트는 실제로 생성 후20.964초부터 PID27432 소유 LISTEN이었다. OS JSON의 State=숫자2를 관찰기가 문자열 Listen과 비교해 ready=False로 잘못 처리했다. “포트가 열리지 않았다”는 진행 안내는 오류였으며 사용자에게 정정했다. 새 CARLA RPC timeout이나 Runner/PI 실패가 아니다. 저장 원본·열거형 확인으로 원인을 검증했고 실패 코드를 고쳐 재시도하거나 과거 판정을 PASS로 바꾸지 않았다.

준비 관찰은 300초 한도 도달로 exit1. 기존 WM_CLOSE 정상 종료1회 후 서버 exit0 / Supervisor exit0 / 관련 프로세스0 / 포트해제를 확인했다. 강제종료0. 실제 지도·차체·센서READY·제어·평가창·종점은 NOT_EXERCISED이며 서버 정상 종료를 기능 PASS로 대신하지 않는다. Candidate는 CANDIDATE_NOT_RUN_BASELINE_GATE_FAILED, 후보 성능 NOT_RUN. 속도·추종 수치나 비교 그래프는 자료가 없어 생성하지 않았다.

기존 생산 소스·설정·테스트304개, 기준·평가기 해시 유지. 과거553개 PASS는 저장 검증이며 이번 신규 PowerShell 관찰기까지 검증했다는 뜻이 아니다. 이전10/11 RPC PASS·E/NOT_RUN·오프라인A,10/10 RPC timeout,Endpoint PASS,Candidate Urban 기능PASS/성능NOT_EVALUATED/종합D 보존. 과거 RPC timeout 직접원인 NOT_CONFIRMED. Controller기본Baseline/후보미채택, Overshoot·ROI OPEN, Curve Lead RESEARCH/PAUSED, M3전체·M4/M5미완료, 원격main NOT_VERIFIED 유지.

보고서: `docs/M3_PI_STRAIGHT_ACTUAL_PAIR_2026-10-11.md`. 근거: `results/m3/m3pi-20261011-straight-pair-01-checks/` 및 `straight-baseline-01-checks/`, `straight-baseline-01-server/`, `straight-candidate-01-checks/`. 시작 main/8f9914a86d1f831563b457260b7f434609dbcb03, modified12/untracked123/staged0/lock0. 과거 원문은 아래에 그대로 보존한다.

개발일지: 새 승인 → 304해시·225증거 보존 → OS/Python PASS → 서버1회 → 관찰기 오판/준비한도 중단 → WM_CLOSE 정상종료 → OS 원본/로컬열거형 재생으로 보조 코드 오류 확정 → 추가실행 없이 보고.

---

# 2026-10-11 최신 — 직선 PI 연결 인자 오프라인 검증 A / actual NOT_RUN

**A — OFFLINE CONNECTION WIRING VERIFIED.** 새 승인 범위인 오프라인 수정·회귀검증만 수행했다. `--host`, `--port`, `--connect-timeout` 전체 지정/전체 생략을 지원하고, 같은 설정을 pre snapshot → 상속된 Adapter.connect → post snapshot에 전달한다. 공용 SessionObserver에 port/RPC timeout opt-in만 추가했다. 옵션 생략 시 기존 localhost:2000, snapshot 상한30초 / connect10초, 호출 순서와 예외 처리 유지. CarlaAdapter.connect·Controller·JSON·신호·센서·tick·cleanup 시간제한은 불변이다.

기존 직선35 PASS 후 신규25 검사에서 테스트의 잘못된 로그 키 참조로 ERROR1/exit1을 발견했다. `motion_target`을 실제 `target`으로 고친 뒤 신규25 PASS/exit0, 기존 회귀528 PASS/exit0. 고유 **553 PASS / FAIL0 / ERROR0 / SKIP0**이며 35개 중복 및 반복 실행을 합산하지 않았다. 첫 오류 로그 보존. Baseline 저장167개 명령/timestamp 재현 PASS, 두 JSON 차이는 적분정책 하나, 기준·평가기 SHA256 불변이다. 이번 결과는 합성 입력/외부 경계 대역의 오프라인 검증이며 속도 개선이나 실서버 연결 성공이 아니다.

생산 코드 수정은 `scripts/run_m3_pi_straight.py`, `src/autonomy/adapters/m1_session_adapter.py` 두 파일, 신규 테스트는 `tests/test_m3_pi_connection.py`다. 명시적 모드의 요청값·전달값·관측 적용값·adapter 보고 endpoint를 구분하고 실제 네트워크 검증은 NOT_VERIFIED로 둔다. pre 실패의 post 미실행 사유와 connect/prepare/주행/cleanup/저장/post 예외를 보존하며 주소 우회 재시도는 없다.

서버/실제Client/실제RPC/actor/tick/주행 각각0. Git stage/commit/push 등·설치·튜닝·추론·Notion·OneDrive 설정 변경0. HEAD main/8f9914a86d1f831563b457260b7f434609dbcb03, 원격main NOT_VERIFIED 유지. 과거10/11 RPC PASS와 E·NOT_RUN,10/10 timeout,Endpoint actual PASS,Candidate Urban 기능PASS/성능NOT_EVALUATED/종합D 보존. 기본Baseline/후보미채택, Overshoot·ROI OPEN, Curve Lead RESEARCH/PAUSED, M3전체·M4·M5미완료 유지.

보고서: `docs/M3_PI_STRAIGHT_CONNECTION_OFFLINE_2026-10-11.md`. 새근거: `results/analysis/2026-10-11-pi-straight-connection-offline/`의 before/backup/시험로그/verification-summary/preservation-after/output-manifest. 기존 원문은 아래에 그대로 보존한다.

개발일지: 사전 보존 → runner/observer 최소 확장 → 기존35 → 신규25(첫 오류 기록 후 수정) → 관련528 → 기준/증거/원문 보존 대조. 이후 실제 실행 없이 종료.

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

# 2026-10-10 최신 — 직선 PI RPC 기존 기록 분석·진단계획만 완료

**PLAN_ONLY / NOT_EXECUTED. RPC 장애 NOT_RESOLVED / NOT_VERIFIED, 직접 원인 NOT_CONFIRMED.** 이번 사용자 승인은 저장 기록·현재 소스 조사와 계획 문서 작성뿐이다. 서버 시작·CARLA import·Client 생성·RPC·actual·모델 추론·테스트 재실행은 각각 0회다. 코드·설정·환경·Git 이력 변경 없이 문서와 보존 감사만 작성했다.

직전 Endpoint 재검증은 사용자가 다시 보낸 임시폴더/Endpoint 오프라인 승인에 따른 별도 작업이었다. 동일29개=28PASS/1SKIP, Endpoint포함72개=71PASS/1SKIP, FAIL/ERROR0, exit0 기록을 유지하며 이번에 재실행하지 않았다. 해당 재검증은 RPC 연결을 확인한 일이 아니며 별도 새 RPC 진단 결과는 확인되지 않았다. 과거 실제 실행 승인/관찰 준비 답변은 재사용하지 않는다.

실패 파일럿은 첫 get_server_version(localhost:2000)에서 timeout30000ms/검사exit1. 지도 조회·spawn·tick·두 주행 이전이며 서버PID8984의 WM_CLOSE/exit0/포트해제는 별도 성공이다. B의 서버/검사 실행 문맥 차이와 서버 준비/응답성이 원인 후보지만 확정하지 않았다. A/B는 Windows Python3.12.14 64bit·동일실행파일을 사용했고 로그 수집 옵션은 달랐다. A의 저장 성공precheck 첫server_version은 생성후234.077초, B는 요청 시작시각/간격 미기록이다. A의 서버 최초 요청시각 또는 필수 준비시간을 뜻하지 않는다.

권장 후속 범위는 새 소유서버 최대1회 → Windows호스트 D:/CARLA/client-check/Scripts/python.exe, 127.0.0.1:2000, timeout30초, get_server_version1회 → 신원 재확인/WM_CLOSE 정상종료·포트해제다. 기존 launcher/옵션을 보존하고 생성후240초/준비한도300초의 수동 OS관측 계획을 제안한다. 기존 snapshot 검사기는 world/map까지 호출하므로 사용하지 않는다. 재연결/지도/actor/tick/주행은 제외하며 현재 미승인이다. RPC결과와 서버정리를 나눠 기록하고 종료미검증은 SERVER_EXIT_FAILURE가 우선한다.

Baseline Endpoint actual PASS, Candidate Urban 기능PASS/성능NOT_EVALUATED/종합D, 직선파일럿BLOCKED_PRECHECK/두actual0회, 기본Controller Baseline/후보미채택, Overshoot·ROI OPEN, Curve Lead RESEARCH/PAUSED, M3전체·M4·M5 미완료를 유지한다. 원격main NOT_VERIFIED, OneDrive OUT_OF_SCOPE, 설치/튜닝/commit/push/Notion0.

시작HEAD main/8f9914a86d1f831563b457260b7f434609dbcb03, modified11/untracked118/staged0/lock0. 기존Git가시637파일·소스303개·선정증거143개를 시작해시와 대조하며 누적문서4개의 이전바이트를 보존한다. 감사근거는 results/analysis/2026-10-10-rpc-diagnostic-plan-01/preservation-after.json이다. 과거PASS/FAIL/result는 수정하지 않는다.

[실패단계·A/B/C 비교·단일 진단절차·판정·Git 보존 계획](M3_PI_STRAIGHT_RPC_DIAGNOSTIC_PLAN_2026-10-10.md)

**다음 행동 하나:** 보고서를 검토한 뒤 새서버최대1회+버전RPC1회+정상종료만 승인할지 결정한다. 승인 전 자동 시작하지 않으며 이번 계획은 구현/연결 성공 기록이 아니다.

---

# 2026-10-10 최신 — Endpoint 현재 구현 오프라인 재검증 완료

사용자가 재요청한 범위는 임시폴더 ERROR12 재확인과 Endpoint 종료 조건 분리의 오프라인 구현·검증까지다. 현재 종료 분리는 이미 구현돼 있어 재구현/되돌리기 없이 새 검사만 수행했다. **동일29개=28PASS/FAIL0/ERROR0/SKIP1, Endpoint 포함72개=71PASS/FAIL0/ERROR0/SKIP1, 각각 exit0.** 29개 ID가 원 로그와 완전 일치하며 과거ERROR12 전부 이번PASS다. 29개는72개에 포함된다. SKIP1은 이전과 같은 명시적 설치 지도 검사다.

프로젝트 내부 새 격리 TEMP/TMP/TMPDIR를 검사 프로세스에만 지정했다. 과거 실패 temp 경로는 없어 정확한 ACL 원인은 여전히 미확정이며 시스템 기본 temp를 복구했다고 주장하지 않는다. Windows 권한·전역환경·OneDrive 설정 변경0. CARLA/ROS2/모델 import를 차단했고 시도0, **이번 서버/Client/주행/추론0**이다.

기본 b_stop은 기존 B RED 종료와 fallback을 보존한다. endpoint는 명시적 전용 설정이며 B 정지만으로 성공하지 않는다. fresh GREEN2/신호 통과 뒤 정상 종점 제동, 센서·GT 각각평면/잔여거리≤0.5m, 속도≤0.2m/s, 연속시각≥1s, 차체·명령 적용·정리/복원을 모두 요구한다. 관련Endpoint22개 테스트PASS. GT 제어 대체, gain/감속/HSV/freshness 변경0. 기능 source/config/test303개 모두 작업 전과 동일하며 새 설계 변경은 없다.

기존10/10 Baseline Endpoint actual PASS와 후보Urban 기능PASS/성능NOT_EVALUATED/종합D,10/2제한PASS·01FAIL,10/3DEMO를 보존한다. 직선PI의RPC precheck BLOCKED/두 주행0회도 그대로이며 이번 재검증으로 해결되지 않았다. 기본Controller는Baseline,overshoot/ROI OPEN,curve lead RESEARCH/PAUSED,M3전체/M4/M5미완료다.

HEAD main `8f9914a86d1f831563b457260b7f434609dbcb03`, 시작modified11/untracked117/staged0/lock0. 원격main NOT_VERIFIED/OneDrive OUT_OF_SCOPE,commit/push/설치/튜닝/Notion0. 기존636개파일·별도증거82개와 과거FAIL/원테스트10개 해시를 대조한다. 문서4개는 이전바이트를 보존해 누적하고 기능파일은 수정하지 않았다.

보고서: [Endpoint 재검증](M3_URBAN_ENDPOINT_OFFLINE_RECHECK_2026-10-10.md). 새 검사근거: `results/resume/2026-10-10-endpoint-offline-recheck-02/`의 `same-29/result.json`, `endpoint-72/result.json`, `contract-review.json`, `preservation-after.json`.

**지금 사용자 행동 하나:** 재검증 보고서와 추가actual 단일 시나리오 계획을 검토한다. 기존Endpoint actual이 존재하므로 추가 실행은 별도회귀이며 최초검증으로 되돌리지 않는다. RPC연결·실제지도·센서·차체·새세션/화면 확인은 별도승인 뒤 진행할 선행조건이다. 이번 요청은 RPC진단이나 actual승인이 아니며 자동 후속작업 없이 멈춘다.

---

# 2026-10-10 직선 PI 파일럿 사전검사 중단 — BLOCKED_PRECHECK / NOT_RUN

이번 최대 Baseline 1회 + Candidate 1회 승인은 공통 검사에서 중단했다. **Baseline 실제 주행 0회 / Candidate 실제 주행 0회**다. 준비용 전용 CARLA 서버 1회 시작 후 첫 `get_server_version()`에서 30초 RPC timeout(exit 1)이 발생했다. 차량·센서 생성/지도 변경/world.tick/runner/양의 throttle은 0회다. Candidate는 `NOT_RUN_BASELINE_GATE_FAILED`, 후보 성능은 NOT_RUN이다. 원인은 NOT_CONFIRMED이며 서버와 검사기의 실행 환경 차이를 우선 진단해야 한다.

303개 소스·설정·테스트 SHA256이 최종 오프라인 검사와 일치하고 설정 차이는 적분 정책 하나다. 기존 528개 고유 테스트 범위/최종35 PASS/저장167명령 회귀는 이전 오프라인 근거이며 이번 재실행이 아니다. 실제 차체·physics·센서 READY·초기조건과 고정 평가창은 미검증/미실행으로 유지한다.

서버 PID8984를 실행파일·생성시각·포트 소유권으로 확인하고 WM_CLOSE 1회로 정상 종료했다. 서버 exit0, 관련 프로세스0/포트 해제 확인. 강제종료·재시도·추가 주행 없음. `src/scripts/config/tests` 변경0, 기존 근거/미커밋 작업/과거 판정 보존. HEAD main `8f9914a86d1f831563b457260b7f434609dbcb03`; 원격 main NOT_VERIFIED, OneDrive OUT_OF_SCOPE.

10/10 Baseline Endpoint PASS와 후보 Urban 기능 PASS/공식 성능 NOT_EVALUATED/종합D를 유지한다. 기본 Controller는 Baseline, Overshoot/신호 ROI OPEN, 곡선 lead RESEARCH/PAUSED, M3 전체·M4·M5 미완료다. 속도·추종·제동 개선 효과에 대한 새 실측 결론은 없다.

**다음 행동 하나:** 차량 주행 없이 새 소유 서버1회 + 동일 호스트 실행 환경에서 읽기 전용 localhost RPC 진단1회 + 정상 종료만 승인할지 검토한다. 자동 반복·설치·제어 수정은 포함하지 않는다. 진단 뒤 직선 주행 재개는 별도 확인한다. 현재 승인으로 자동 재개하지 않는다.

상세: [신규 보고서](M3_PI_STRAIGHT_PILOT_2026-10-10.md). 증거: `results/m3/m3pi-20261010-straight-pilot-checks/final-assessment.json`, `preservation-after.json`; 형식은 새 직선 파일럿 판정이며 과거 Urban 재판정이 아니다.

---

# 개발 이력 (누적)

## 2026-09-22 — B3A checkpoint / M3-B3B0 detector selection

B3A 기존 신규55/관련369/Windows·WSL각748 PASS 및 BGRA22개 input-contract 기록과 source hash를 확인했다. 새 테스트를 실행하지 않았다. 코드·테스트2개를 `107c1c8b071dfb6d909d6f6fa07a23d7df53d902`, 경량Markdown5개를 `9d4c932a68dd5fda717ce48949de930c3df25de1`로 각각 commit/push했다. actual remote main 일치/staged0을 확인했고 unrelated modified1/untracked52와 raw evidence는 제외했다.

공식 YOLO26n/SSDLite320/RF-DETR Nano 자료를 조사했다. 설치 안정성·직접 구현 경계·license와 원영상 bbox 출력 관점에서 RF-DETR Nano primary, weights 조건 확인이 필요한 SSDLite320 fallback을 추천했다. 모델 성능은 직접 측정하지 않았고 공식 다른 GPU benchmark를 RTX4060Ti 지연으로 사용하지 않았다. WSL별도환경/native384/원영상좌표 복원/20Hz와 detector rate 분리/positive calibration+holdout 계획을 문서화했다.

새 문서는 [B3B0 보고서](M3_B3B0_DETECTOR_SELECTION_2026-09-22.md), NEXT_ACTIONS/DECISIONS/이 기록에 한정한다. README/STATUS/production/test 수정0, 설치·weights/data다운로드·inference·CARLA/API·WSL기동·Notion0. B3B0 설계는 사용자 검토 전 미commit/미push로 남긴다. Actual vehicle detector inference=NOT_IMPLEMENTED/NOT_RUN, 다음 행동은 RF-DETR Nano 설치 범위 검토 및 승인 하나다.

## 2026-09-13 M1 계획 구체화

필수 문서와 types/behavior/본체 adapter/config/시험 계획 대조. 기존20km/h 초기속도 표기와 정지 출발 의미 분리, 종점 감속·정지 유지·관측 실패 구분을 구현 과제로 확인. 공식 CARLA 동기화/센서 문서 확인. M1_MINIMUM_PLAN.md 작성 및 현재 상태/다음 행동/시험/결정 기록 연결. 기존 미커밋 문서 보존. 이번 새 코드/단위 테스트/실제 CARLA 시험/서버 조작/설치/commit/push 없음. 문서 참조와 diff 검사로 확인.

## 2026-09-13 사용자 요청 렌더링 창 열람

기존 서버 부재 확인 후 CARLA를 -windowed -ResX=1280 -ResY=720 -quality-level=Low -nosound -carla-rpc-port=2000 -NoSplash로 실행, PID10672. 읽기 API exit0,0.9.16/Town10HD_Opt/frame640/no_rendering_mode=False. Computer Use로 실제 도시 화면 확인 및 전면 표시. 사용자 열람을 위해 종료하지 않음. 새 차량/제어/M1/설치/시스템 변경 없음. 원격제어 가능 여부 정정은 문제 해결 사례로 포함하지 않음. 이번 검증은 API/화면 확인이며 단위 테스트 재실행 없음.

## 2026-09-13 작업 환경 안내 정정 및 계획 재확인

사용자가 월요일~수요일 원격제어로 데스크톱 사용 가능하다고 정정했다. 운영 전제 변경으로만 기록하며 문제 해결 사례에 포함하지 않는다. 필수 문서/Git/기존 M1 계획 확인 후 현재 문서 정정. 시작 미커밋/루트 lock 출력 없음. M1은 직접 경로 추종 폐루프와 로그·렌더링 증거가 다음 목표. 이번 코드/설치/CARLA/단위 테스트 실행 없음, 문서 diff 검사로 검증. 원격제어 자체 검증이나 GitHub/Notion 갱신 없음.

## 2026-09-13 승인된16개 파일 커밋·push

사용자 확인 후 게시 승인 수신. 허용된 실행 환경의 git ls-remote exit0, 원격 main=f1c04a3으로 로컬 기준과 일치. 설치/인증 수집/설정 변경 없이 이전 helper 오류 해소. 명시한16개만 stage, staged 목록 완전 일치 및 diff --check exit0. ca5518f 생성 및 git push origin main exit0. 전체 원본/설치파일 제외 유지, M1 구현 없음. 직전25개 테스트 PASS 이후 코드 변경 없어 반복 실행하지 않음. 게시 완료 기록은 같은 승인 파일 내 후속 커밋으로 게시한다.

## 2026-09-13 노트북 인계 Git 사전 검토

9/16까지 데스크톱 사용 불가·노트북 이동 결정 수신. main/origin/HEAD와 수정8·미추적5개, staged 없음·루트 lock 없음 확인. 원격 ls-remote exit128: HTTPS helper 부재, 원격 HEAD 미확인. README 오래된1C 미실행 수정 및 현재 문서 갱신. 전체1C JSON은 삭제 없이 Git 제외하고 작은 요약 생성. 출처 해시/샘플 수·결과 대조와 단위 테스트로 검증. 상세 GIT_HANDOFF_REVIEW.md. 새 기능/설치/CARLA 실행/stage/commit/push 없음.

## 2026-09-13 Notion 진행 총정리·장비 이동 판단

필수 문서·실제 미구현 본체 Adapter·1A/1B/1C 근거·Git 상태·결과22개 파일 대조. Notion 스킬 적용, 기존 과목 아래05/06 작성·재조회 및 허브/과거02~04 후속 갱신. 상세 HANDOFF_2026-09-13.md. Git 원격 읽기 조회는 HTTPS helper 부재로 실패, 로컬 조회는 정상. 새 테스트/시뮬레이션/설치/설정 변경/commit/push 없음. 실제 주행 우선이면 데스크톱 M1 후 이동, 문서/Python 우선이면 현시점 인계 후 이동 제안. 결정은 사용자 대기이며 설계/환경 전환 확정 아님.

## 2026-09-06 M0-1: 로컬 환경과 원본 확인

작업 루트는 사용자 지정 로컬 Windows Codex 폴더. Get-Location/Get-ChildItem -Force 결과 비어 있었고 기존 AGENTS/프로젝트 파일 없음. 번들 Git rev-parse는 기존 저장소 없음(exit128)을 반환. 바로 위 폴더에는 Orientation.pdf(3,951,853 bytes), 요청 PPTX는 확인 범위에 없음. 전체 PC 검색/다른 폴더 수정 없음.

일반 PATH의 git/python/py/docker/ros2/nvidia-smi 발견 실패. Codex workspace dependency 조회로 Python3.12.14 및 Git2.53.0.windows.3 실행기를 찾아 --version 실행 성공. 새 설치 아님.
CIM OS/CPU/GPU 첫 조회는 샌드박스 접근 거부. 승인된 읽기 전용 재조회로 Windows11 Home, Intel Core Ultra5 226V, RAM/GPU 값을 확보. 디스크 최초 약21.66GiB에서 Python/호스트 재조회 약154.18GiB로 달라져 최초값과 재조회값 모두 ENVIRONMENT.md에 기록. 변화 원인은 추정하지 않음.

PDF 스킬을 읽고 pypdf로31쪽 텍스트 추출. 첫 시도는 cp949 출력 인코딩 오류로3쪽에서 중단(exit1). 원인 확인 후 -X utf8과 stdout UTF-8로 수정하여31쪽 추출 성공(exit0). Poppler pdftoppm으로 p5~6/28~30을 tmp/pdfs에 렌더링하고 시각 확인. PDF29쪽의 예제 명시, p5 일정 눈금, p6 평가표, p28/30 도구 목록 확인. 원본 이동/변경/공개 없음; 임시 이미지는 Git 제외.

공식 CARLA 릴리스/0.9.15 문서, bridge 문서, SR release/tag/지원 문서 및 UE5 native 문서를 읽음. ROS Humble 페이지는 차단 본문이라 확인 실패로 기록. 조합 전체를 선정하거나 설치하지 않음.

## 2026-09-06 M0-2: 문서·최소 코드 생성과 첫 검사

사용자 요구의 루트/docs/config/src/scripts/tests/results 구조 생성. 추가 config.py로 설정 검증 공유. 공통 dataclass, behavior의 최소 속도 제약 결합, MAE/RMSE/TTC/성공률, JSON 구조/실행 준비 검사, 명시적 미구현 adapter, doctor, unittest 실행기를 작성. 지도/경로/출발 위치 및 시나리오 필수값은 null로 보존. 제어기/실제 주행/ROS2/OpenSCENARIO는 구현하지 않음.

첫 테스트 명령: 번들 python.exe -X utf8 -S scripts/run_tests.py. 25개, 0.632s, OK, exit0. CARLA/rclpy 없이 import하는 별도 프로세스와 잘못된 설정 CLI 종료 코드를 포함.
git init -b main 실행 성공. 전역 작성자/원격/커밋 없음. doctor의 Git 조회는 호스트와 샌드박스 계정 차이로 dubious ownership(exit128) 발생. 연결된 루트에만 명령 단위 -c safe.directory를 추가해 해결; 전역 설정 변경 없음. 잘못된 scenario kind가 목록인 경우 예외 대신 오류 목록을 반환하도록 보강하고 테스트 입력 추가.

## 2026-09-06 M0-3: 최종 코드 검사 및 기록

2026-09-06 23:57:53+09:00부터 최종 코드 검증. 정확한 실행기/명령/작업 경로/출력은 m0_verification.txt에 저장, 환경은 m0_environment.json에 저장. 결과:

- 프로젝트 밖에서 절대경로 run_tests.py: 25 tests, 0.559s, OK, exit0. 실패/오류/건너뜀0.
- doctor.py: root_read_write=true, exit0. 현재 Python carla/rclpy/srunner 미발견. 서버 접속 시도 없음.
- check_config.py --draft: DRAFT VALID (not runnable), exit0.
- check_config.py: CONFIG NOT READY, exit2. map/route/spawn/map_route_verified, 신호 경계/빨강 지속시간, 앞 차량 spawn/속도 미설정 차단.
- Git status: main, no commits, 신규 파일 untracked; check-ignore: 수업 원본/.env/mock 결과/서버 실행 파일/tmp 렌더 제외; remote: 빈 결과, exit0.
- 코드/설정18개 파일의 SHA256를 증거 파일에 기록. 커밋 해시가 없는 현재 버전을 식별하기 위한 자료이며 성능 결과가 아님.

STATUS/NEXT_ACTIONS와 문서를 결과에 맞게 작성. 실제 CARLA/ROS2/OpenSCENARIO는 NOT_RUN, results에는 README만 있음. 학생 다음 행동은 터미널에서 M0 테스트1회 실행 후 결과 전달. 큰 설치/시스템 변경/GitHub/push/다른 프로젝트 수정 없음.

## 2026-09-07T00:00:26.903323+09:00 M0-4: 문서 포함 마감 검사

필수 경로31개 존재, 검증한 코드/설정 해시18개 일치, results는 README만 존재, Git lock 없음 확인. 최종 git status exit0: main/no commits, STATUS.md와 NEXT_ACTIONS.md를 포함한 신규 파일은 untracked. 코드 변경 없이 문서만 추가했으므로 테스트 중복 실행은 하지 않음.

## 2026-09-07T00:32:15.711296+09:00 M0-5: 학생 재실행 확인과 M1 준비 문서

사용자 요청: 학생 제공 이미지의 M0 결과 확인, 상태 문서/Git 확인, 큰 설치 없이 학교 환경과 M1 확인 사항 정리. AGENTS/PROJECT/STATUS/NEXT_ACTIONS 및 관련 환경/수업/결정/개발 기록을 읽고 이어서 수행.

첨부 이미지 codex-clipboard-8e9d4136-f2db-40ed-bfdb-e0e26fb26220.png에서 Windows PowerShell의 번들 Python 및 스크립트 절대 경로 실행, Ran 25 tests in 0.382s, OK와 프롬프트 복귀를 시각 확인했다. 화면에 종료 코드/실행 시각은 없어 추정하지 않았다. 이미지 수신/검토일은 2026-09-07. 이미지 자체를 저장소로 복사하지 않았고 테스트 성공 사실만 기록.

생성: docs/M1_PREPARATION.md (학교 문의문, 답변 항목/결정 영향, 분기, M1 단계별 증거, 짧은 behavior 학습 예). 갱신: STATUS.md/NEXT_ACTIONS.md/docs/ENVIRONMENT.md/docs/COURSE_REQUIREMENTS.md. 학교 문의는 전송하지 않음. 설계/버전 선정 변경이 없어 DECISIONS 기존 결정을 유지.

검증: 번들 git.exe -c safe.directory=<연결 루트> status --short --branch 및 remote 실행 모두 exit0. main/no commits, 신규 파일 untracked, remote 없음, .git 잠금 파일 없음. Python 읽기 검증에서 기존 m0_verification.txt의 코드/설정 18개 SHA256 모두 일치, 변경 문서5개 UTF-8 재읽기 통과. 명령 실행은 아래 PowerShell→번들 Python 표준라이브러리 검사로 수행했고 exit0 확인. 코드 변경이 없으므로 unittest는 이번 세션에서 다시 실행하지 않음(NOT_RUN); 학생 이미지의 PASS와 기존 자동 검증을 구분. CARLA/ROS2/OpenSCENARIO 실행 NOT_RUN. 설치/다운로드/시스템 변경/GitHub/커밋/push 없음.

다음 학생 행동 하나: M1_PREPARATION.md의 문의문을 수업에서 안내한 조교/교수님 채널에 보내기. 답변이 오면 다음 요청에서 전달.

## 2026-09-08T09:21:06.413366+09:00 프로젝트 경로 변경 확인

현재 루트: `C:\Users\WINDOWS_USER\OneDrive\Desktop\2026-2-2\프로그래밍프로젝트-Codex\Codex`. 이전 상위 폴더 이름이 프로그래밍프로젝트-Codex로 변경됨. 이 경로를 명시한 터미널 실행과 문서 쓰기/재읽기로 접근을 확인했다. 세션의 기본 작업 경로는 여전히 이전 위치여서 명시적 workdir가 필요했다. 새 경로가 세션의 기존 쓰기 허용 목록에 반영되지 않아 이 문서 갱신 명령에 한정한 권한 승인을 사용했다. 앱의 기본 경로나 지속 권한 설정을 변경한 것은 아니다.

README/NEXT_ACTIONS/ENVIRONMENT의 현재 경로를 갱신했다. 과거 m0_environment.json/m0_verification.txt의 경로는 당시 증거로 유지. 기존 코드/설정 18개 해시 일치. 코드 변경 없음, 단위 테스트 및 CARLA 실행은 이번 작업에서 NOT_RUN.

검사 명령: Get-Location, Get-Content, git -c safe.directory=<현재 루트> status --short --branch; Python 표준라이브러리 SHA256/문서 재읽기 검사. Git main/no commits 확인. 현재 경로 수정 외 설치/코드/설정/커밋/push 변경 없음. 다음 학생 행동은 기존 학교 문의문 전달을 유지한다.

## 2026-09-10T18:18:13.423939+09:00: A 방향 및 조교 답변 문서 반영

사용자 승인: 기존 M0를 유지하며 직접 판단·제어, ROS2/OpenSCENARIO 통합, 반복 정량 평가 목표를 누락/과장 없이 문서에 반영. 코드/설치 작업은 범위 밖.
시작: AGENTS/PROJECT/STATUS/NEXT_ACTIONS 및 관련 문서/Git 읽기. main/no commits, 신규 파일 untracked. 이전 쓰기 허용 루트가 남아 명시적 새 workdir와 문서 갱신용 권한 승인을 사용.
수정 대상13개: README, AGENTS, PROJECT, ARCHITECTURE, STATUS, NEXT_ACTIONS, COURSE_REQUIREMENTS, M1_PREPARATION, ENVIRONMENT, TEST_PLAN, DECISIONS, SOURCES_AND_LICENSES, 본 로그. 과거 문의/결정/환경 자료는 역사 기록으로 보존하며 현재의 필수 여부 대기 안내를 갱신.
출처 구분: 사용자 전달 조교 답변/사용자 목표와 A 선택/과거 공식 자료 조사. Humble은 권장, 장비는 미확보, AI와 제출 상세는 미정. 원문 작성일을 몰라 면담 상대 날짜를 환산하지 않음.
검증: 정확한 문자열 위치 확인, 쓰기 전 동시 변경 검사, 문서 UTF-8 재읽기, 코드/설정/과거 증거 해시 비교. 기존 코드/설정18개 해시 일치. 테스트 재실행 NOT_RUN, 실제 CARLA/ROS2/OpenSCENARIO NOT_RUN. 설치/다운로드/commit/push 없음. 다음 행동은 설치 없는 A 호환성 조사 요청.

마감 검증 2026-09-10T18:18:13.911399+09:00: 문서13개 쓰기/재읽기 PASS. M0 코드/설정18개 해시 일치, 소스/스크립트/테스트/설정/과거 증거 변경 없음. 새 테스트 실행 없음.

## 2026-09-10T18:31:11.177759+09:00 설치 없는 호환성 조사

작업: 기존 문서/Git 상태를 읽고 공식 릴리스·태그·wheel 목록·의존성·ROS 플랫폼 자료 비교. 명령: Get-Content, git --no-optional-locks -c safe.directory=<현재 루트> status --short --branch, Get-ChildItem .git -Filter *.lock -Recurse, 번들 Python -X utf8 -B - 로 문서 쓰기/재읽기와 SHA256 비교. Git 조회 exit0, main/no commits/untracked, lock 출력 없음. 보고서 신규 및 상태/다음 행동/환경/출처/결정 갱신. 18개 코드/설정 해시 일치. 테스트 재실행 NOT_RUN, 실제 CARLA/ROS2/SR NOT_RUN, 설치/다운로드 실행 없음. 일부 웹 경로 접근 실패는 공식 태그 소스와 대체 공식 문서로 보완, 실패 페이지는 읽었다고 하지 않음. 새 루트가 세션 쓰기 목록 밖이므로 문서 갱신 명령 한정 권한 요청을 사용함.

## 2026-09-10T19:20:54.365739+09:00 집 데스크톱 검토

작업: 사용자 제공 집 데스크톱 사양과 공식 CARLA/ROS/SR/WSL 자료를 비교해 D1/D2/D3 선택안 기록. 명령: Get-Content, git --no-optional-locks -c safe.directory=<현재 루트> status --short --branch (exit0, main/no commits/untracked), Get-ChildItem .git -Filter *.lock -Recurse (출력없음), 번들 Python -X utf8 -B - 문서 쓰기/재읽기와18개 SHA256 대조. 저장 후 문자열 재읽기 PASS, 코드/설정 해시18개 일치. 실제 데스크톱에 접속/실측하지 않음. 테스트/설치/서버/통합 NOT_RUN. 새 루트 문서 쓰기만 한정 권한 요청; 기존 기록 보존.


## 2026-09-10: D1 최소 검증 및 D2 전환 계획
AGENTS/PROJECT/STATUS/NEXT_ACTIONS, 호환성/결정/개발 기록과 Git를 읽고 공식 WSL 위치/네트워크, CARLA 동기 실행, Humble/SR 자료 확인. Get-Content 및 git --no-optional-locks status --short --branch 조회 exit0, main/no commits/untracked, .git *.lock 출력 없음. 같은 대화의 실측값을 출처로 사용하며 이번 하드웨어 재측정은 하지 않음.
D1_VALIDATION_PLAN.md 신규 작성, STATUS/NEXT_ACTIONS 최신 안내 추가 및 과거 기록 보존, DECISIONS/본 로그 누적. 문서만 갱신하고 파일 내용 재읽기 및 변경 대상 외 SHA256 일치 검사를 수행하는 명령을 사용. 실제 결과는 도구 출력에 기록. 코드/설정 수정 없음. 단위테스트·CARLA·ROS2·SR NOT_RUN. 다운로드/설치/시스템 설정/프로젝트 복제/커밋/push 없음.


## 2026-09-10: D1 1차 설치 전 체크리스트 확인
필수 문서/계획/Git 재읽기 exit0(main/no commits/untracked, lock 없음). 22:45+09:00 CIM 디스크/선택 기능, 경로 존재, .wslconfig, TEMP 드라이브, TCP2000/2001 대기, VC++ 런타임을 읽기 조회(exit0). 번들 Python -B -c 버전 조회 exit0(3.12.14 x64). 공식 HEAD/릴리스 API/PyPI JSON으로 설치파일 크기 확인(exit0). Python3.10.11 설치파일도 HEAD 조사했지만 최종 진단 설치 후보에서 제외.
원격 ZIP 메타데이터 진단은 요청 범위 최대2MiB/ResponseHeadersRead로 제한했으나 HTTP206 대신200 수신, 본문 읽기 전 예외·연결해제(exit1). 미확정 해제 크기를 성공으로 표시하지 않고 후속 승인된 다운로드 후 목록 조회로 진단 계획 변경. D1 호환성 실패 아님.
체크리스트/메타데이터 JSON 신규 및 STATUS/NEXT_ACTIONS/계획/결정/본 로그 갱신. 설치/대용량 파일 저장/설정/재부팅/프로젝트 복제/커밋/push 없음. 문서 재읽기·JSON 파싱·src/scripts/tests/config SHA256 전후 비교 명령으로 검증. 단위테스트 및 실제 CARLA/ROS2/SR NOT_RUN.


## 2026-09-10 22:53~23:05: 승인된 D1 1A
AGENTS/PROJECT/STATUS/NEXT_ACTIONS/체크리스트와 Git/lock/디스크 읽기 후1A수행. curl 공식ZIP 다운로드 exit0(7,812,252,810bytes). Python zipfile32,841항목/18.066GiB/경로검사/예산PASS, SHA256기록·CRC해제 exit0. 격리venv/pip wheel해시검사/import exit0. Windows 서버PID10664 시작, 실제 초기Town10HD_Opt였고 API로Town02 전환. 최초/재검증은 삭제판정 exit1, snapshot/actor목록/get_actor 불일치 진단 exit0, 판정 수정 후최종140frame/이동·정지/삭제/복원 PASS exit0. 상세명령·시각·실패/최종JSON은 docs/D1_1A_RESULT.md. 원본 실패는 보존.
기존25 tests PASS(exit0), 진단 모듈 CARLA 미로딩 import PASS. 실행경로로 PID확인 후이번서버만 종료. 마감 C:27.23/D:136.00GiB. WSL/방화벽/드라이버/시스템설정/재부팅 변경 없음. 문서·새 진단코드·실제JSON증거 기록, 본체src/config 수정 없음.1A완료와M1/WSL/ROS2/SR미실행을 구분. 다음은1B승인 여부결정.

## 2026-09-11: Notion 상세 진행 기록 작성
사용자 요청에 따라 기존 과목 페이지의 기록 경계 안에 상세 문서 4개를 생성했다. 목표·수업 근거·설계·완료 기준, 기술 호환성·D1/D2·실측·설치 예산, 개발 연대기·실패 원인·1A 실제 결과, 후속 단계·전환 조건·Git/GitHub/Notion 역할을 정리했다. 근거는 프로젝트 Markdown과 1A JSON이며 실제 실행일 2026-09-10과 문서화 날짜를 구분했다.
상위 페이지 https://app.notion.com/p/3ce5985bbc7d81969642dac929cfc928 의 진행 현황/다음 할 일/개발 로그/결정만 부분 수정. 기존 9월 7일 기록·과목 속성·완료 후 정리 양식 보존. 하위 페이지 4개의 ID는 3d85985b-bc7d-812b-ab73-d3d07408f4ad, 3d85985b-bc7d-81df-a7d2-de2506e35eb0, 3d85985b-bc7d-8189-883e-ee64578a6bd1, 3d85985b-bc7d-8170-836d-f2a0833328a9.
검증: Notion create_pages/update_page 성공 응답 후 상위/하위 총 5페이지 fetch로 저장 내용·목차·부모 경로 확인. 파일명이 웹 주소로 자동 변환된 표시를 인라인 코드로 보정. PowerShell Get-Content 및 git status --short --branch exit0, main/no commits/untracked. 문서만 변경하므로 단위 테스트와 CARLA 재실행 NOT_RUN. 설치·다운로드·WSL·시스템 변경·GitHub 생성/commit/push 없음. 다음은 상세 문서 04 확인; 1B 미승인, D1 최종 확정 보류 유지.

## 2026-09-11 11:03: 1B 승인 전 재점검
CIM 첫 제한 환경 조회 접근 거부, 읽기 전용 제한 밖 재조회 exit0. C:21.790/D:135.763 GiB, WSL 관련 기능 비활성. 공식 API/HEAD 크기 확인 exit0. D1_1B_PREAPPROVAL.md에 변경·재부팅·스왑·D:40/C:6 예산 기록. C: 잔여 기준 미달로 보류. 1B 설치/1C 연결 단계 구분 정정. 문서만 변경; 설치·시스템 변경·테스트/CARLA 실행 없음. STATUS/NEXT_ACTIONS 갱신.


## 2026-09-11 11:12 +09:00 공간 확보 후 재확인
사용자 공간 확보 완료 알림 후 Get-PSDrive C,D 읽기 조회(exit0). C:65.337 GiB(70,154,866,688bytes), D:135.763 GiB(145,774,198,784bytes). 기존 1B 추가 예산 C:6/D:40 GiB 차감 시 C:59.337/D:95.763 GiB로 잔여 기준20/25 GiB 모두 통과. 이전 C: 공간 부족 보류 사유 해소. 실제 설치 크기 확정이나 설치 승인은 아님. WSL 기능은 이번에 재조회하지 않았으며 이전 비활성 기록과 구분. 설치·설정·삭제·이동·CARLA 실행 없음.


## 2026-09-11 11:14~11:17: 승인된 1B Windows 단계
공식 파일2개 다운로드/해시/Microsoft 서명 PASS, 사용자 .wslconfig D:스왑4GB 생성. 관리자 helper로 MSI exit0, VMP DISM exit3010(재부팅 필요), 기능 Enabled 및 WSL파일2.7.13.0 확인. 자동 재부팅 없음. Ubuntu는 이미지 준비만 완료, 사용자 재부팅 후 기존 승인 범위로 설치 계속. scripts/install_1b_windows.ps1 구문 PASS, JSON/설정/문서 재읽기. 상세 docs/D1_1B_RESULT.md, 관리자 결과 JSON 보존. C:64.258/D:135.184 GiB. 1C/ROS2/SR/방화벽/본체 코드 변경·테스트 실행 없음.


## 2026-09-11 재부팅 후: Ubuntu·Python·일반 계정 준비
실제 LastBootUpTime 11:20:50.5+09:00, VMP InstallState1(Enabled), WSL2.7.13.0/status exit0. 설치 전 배포판 없음(exit4294967295). WSL help가 옵션을 출력하면서 exit4294967295 반환, 한국어 표시 깨짐은 ASCII 옵션/등록 정보와 실제 결과로 보완.
Ubuntu 이미지 공식 SHA256 재일치, 대상 부재 확인 후 wsl --install --from-file D:\WSL\downloads\ubuntu-22.04.5-wsl-amd64.wsl --location D:\WSL\Ubuntu-22.04 --name Ubuntu-22.04 --version 2 --no-launch 실행 exit0. Lxss BasePath D:\WSL\Ubuntu-22.04, Version2 확인. Ubuntu22.04.5 x86_64, Python3.10.12.
apt-get update 목록47.7MB. apt-get --assume-no --no-install-recommends install python3-venv python3-pip에서 다운로드11.2MB/추가10.1MB, 신규6·필수 Python 의존성 갱신5·삭제0·138개 미갱신 확인. assume-no exit1은 의도된 중단. 예산 확인 후 -y로 같은 패키지 설치 exit0. 전체 업그레이드 없음. 최초 dpkg-query 미설치 패키지 exit1은 설치 전 상태이다.
python3 3.10.12/pip22.0.2/venv·ensurepip import PASS, dpkg --audit 출력 없음. D:\WSL\swap.vhdx 존재 및 Linux swapon SIZE4294967296bytes(4GiB) 활성. 동적 스왑 VHDX 파일 Length37,748,736bytes는 논리용량4GiB와 다르다. Ubuntu ext4.vhdx 측정 당시1,790,967,808bytes. C:63.705/D:133.481GiB(사용자 venv 생성 전).
사용자 선택 WSL_USER 수신 후 adduser --disabled-password --gecos 빈값 및 기본 WSL 일반 그룹 adm,cdrom,sudo,dip,plugdev 추가. wsl --manage Ubuntu-22.04 --set-default-user WSL_USER 성공. 실제 기본 whoami WSL_USER. /home/WSL_USER/.venvs/carla-project를 해당 계정으로 생성, Python3.10.12/pip22.0.2/pip check PASS(exit0), 소유권 WSL_USER:WSL_USER.
passwd WSL_USER만 실행하는 로컬 대화형 창 PID25384를 열었다. 비밀번호 수집/로그/해시 조회 없음. 최초 상태 조회 L(잠김)로 아직 로컬 입력 대기, 후속 P 확인 전 전체 완료로 표시하지 않는다.
로컬 문서 기록 명령에서 따옴표 구문 오류(exit1)가 한 번 발생했고 해당 명령은 실행되지 않았다. here-string으로 수정하여 기록. 설치 실패와 구분한다.
1C/CARLA/ROS2/SR/방화벽·미러 네트워크/전체 프로젝트 복제 미실행. 본체 src/tests/config 수정 없음. 일반 계정 환경 검증은 수행했으며 프로젝트 unittest/CARLA는 NOT_RUN.


## 2026-09-11 1B 최종 완료
로컬 비밀번호 입력 후 passwd --status WSL_USER가 P(설정됨)를 반환(exit0). 비밀번호 문자열이나 해시를 읽지 않았다. 이전 L 상태는 입력 대기 당시 기록. WSL2/Ubuntu22.04/Python3.10/사용자venv/pip/기본 일반 사용자/D:배포판과4GiB스왑 활성 검증 모두 완료. 마감 C:63.739/D:133.419GiB. 1B PASS,1C·ROS2·SR·CARLA 실행 NOT_RUN 및 방화벽 변경 없음. 본체 폐루프 완료나 D1 최종 확정으로 해석하지 않는다.

## 2026-09-12 GitHub 비공개 첫 업로드 준비
사용자 요청으로 Programming-Project 비공개 저장소 생성/첫 커밋 업로드 승인 확보. 필수 문서·Git·lock 읽기, main/no commits/remote 및 작성자 없음 확인. GitHub connector/gh 없음. Browser 스킬로 사용 가능한 브라우저 확인: Codex 브라우저만 있으며 github.com/new에서 로그인 화면. 로그인 정보를 추정하거나 비밀번호/토큰을 수집하지 않았다.
번들 Python -X utf8 -S scripts/run_tests.py:25개 PASS,0.219초. git ls-files --others --exclude-standard 기반 파일 크기 확인, 최대 약50KB. 대표 토큰/개인 키 패턴 rg -l 결과 없음(exit1은 일치 없음). README의 최신1A/1B 상태 보완, .gitignore MSI/WSL/VHD/VHDX 제외 추가. 문서/무시 규칙만 변경하고 기존 코드 보존. GitHub 생성·commit·push는 로그인 전 미실행, 자동 업로드 미설정. 사용자 로그인 후 기존 승인으로 계속.

## 2026-09-12 발표용 자료 확보·기록 방침

사용자 제안에 따라 문서 방침 반영. 필수 문서/ARCHITECTURE/TEST_PLAN/types.py/behavior.py 및1A JSON 항목을 읽고 현재 자료형/순수 판단 함수/본체 adapter/Controller와1A 진단 경계를 확인. 시작 Git main...origin/main, 미커밋 변경·lock 출력 없음.
PRESENTATION_EVIDENCE_PLAN.md 신규: 우선순위, 단계별 자료 확보, 설계/구현/검증 표기, 실제 렌더링 촬영, run_id/frame 기반 영상·로그 연결, 정량 그래프/결측/실패 보존, GUI 후순위, 저장 위치/대용량 원본 분리. AGENTS/PROJECT/ARCHITECTURE/TEST_PLAN/STATUS/NEXT_ACTIONS/DECISIONS 연결. 기능 코드/설정 변경 없음. 1C는 사용자 요청으로 보류. 문서 diff·공백 검사와 참조 파일 존재로 검증; unittest·CARLA·새 시각자료 제작 NOT_RUN. GitHub/Notion 갱신·commit/push 없음.

## 2026-09-12 1C 승인·실행 완료

WSL venv carla0.9.16 설치 exit0. Windows/WSL API 조회 성공, 방화벽 변경 없음. 신규 carla_wsl_probe.py로 Town02 차량 및 RGB320×180,300tick 반복3회 PASS. 초기1회 설정 문자열 비교 FAIL: None 시간 간격의 비정상 문자열 관측, 실제 속성 비교로 수정 후 재검증. 실패 원본 유지. 50tick 의도적 KeyboardInterrupt 정리 PASS, 자신의 서버 재시작 후300tick PASS. 서버 종료. PNG16장과 원본/통합 JSON 확보. 상세 D1_1C_RESULT.md. unittest 직접 호출 src경로 오류3개/exit1 후 기존 scripts/run_tests.py25개 PASS/exit0. 기존 문서 변경 보존, GitHub/Notion 업로드 없음. M1/ROS2/SR 미실행.

## 2026-09-12 GitHub 첫 코드 업로드 완료
브라우저에서 thk0631/Programming-Project의 Private 표시와 사용자 초기 커밋27688627e0124ef295caa313d434482a81e1ec61(README만)을 확인했다. 저장소를 중복 생성하지 않았다. 기존 Git Credential Manager 인증으로 fetch exit0. 원격 초기 커밋에서 작성자 thk0631 및[EMAIL_REDACTED] 확인, 이 저장소 로컬 설정만 적용.
원격 초기 커밋을 부모로 main을 연결하고 read-tree로 index만 초기화해 로컬 파일 보존. README의 원격 과목 설명도 보존. 명시한 프로젝트 파일54개 stage, git diff --cached --check PASS. 첫 코드 커밋7ee5301 생성 및 push -u origin main exit0. 강제 push/이력 삭제/전역 작성자 변경 없음. LF/CRLF 경고는 Git 줄바꿈 안내이며 실패 아님. 후속 문서 커밋으로 업로드 완료 상태를 갱신한다. 1C/CARLA/WSL/ROS2/SR 실행 및 설정 변경 없음. 지속 자동 업로드는 미설정.

## 2026-09-14 중단된 M1 개발 이력 사후 복원

사용자 요청으로 새 개발을 중단하고 fa7a84e HEAD와 working tree(조사 시작 수정9/신규11)를 비교했다. M1 본체는 HEAD에 없으며 미커밋 상태다. 현재 소스, 실행 manifest/result/samples, 같은 작업의 이전 commandExecution/fileChange 기록을 구분하여 docs/M1_DEVELOPMENT_RECONSTRUCTION_2026-09-14.md 및 M1_HISTORY_EVIDENCE_2026-09-14.json에 정리했다. 사후 추출한 대화 도구 출력은 당시 저장 원본과 구별한다.

10km/h는723표본/최종 result 없음과 method JSON 직렬화 예외(H). 20km/h 첫 시험은 MAE0.501891 및 시점복원 FAIL, 수정 후 개발1회 MAE0.147175/종점0.249642/정리 PASS. 원본 재계산 일치. Controller의 이전 내용은 메모리에서 역패치해 당시 해시 일치 확인. bool 구독값 처리·PI 누적 초기화 조건·시점 수치 비교의 이유와 한계를 기록했다. 마지막 의도적 충돌 진단은 이벤트 frame214145/상대144/정리 PASS이며 정상 주행 성과와 분리한다. 지도 최종 복원·초기 서버 종료 원인 미확인, 마지막 서버 도구 출력 CARLA_EXIT=0 확인.

현재 runner는 마지막 PASS 해시와 다르고 CLI/테스트도 이후 보강됨. 기존31개/32개 시험 PASS는 H에서 확인, 현재34개 시험 재실행은 하지 않음. 최종 정상3/편차2/중단1 및 PASS 실행의 저장 영상은 미완료. 감사 중 읽기 재계산 명령의 manifest 키 가정 오류(exit1)를 로그 목표값 사용으로 정정(exit0); 원본 영향 없음. 이번에는 상태 문서와 감사 기록만 작성하고 소스·설정·시험 원본 보존, CARLA/설치/시스템 설정/commit/push 없음. STATUS/NEXT_ACTIONS의 미착수 표기를 과거로 보존하고 개발 시험 진행 상태로 정정했다.

## 2026-09-14 M1 재개 범위 계획
사용자 이력 검토 완료 후 필수 문서·Git/HEAD/lock을 읽기 확인. docs/M1_RESUME_SCOPE.md 작성, STATUS/NEXT_ACTIONS 갱신. A 준비검증부터 단계별 제안, 정상3/편차2/중단1 및 촬영 조건 고정, 직선/곡선·지도 복원·중단 방식의 검증 경계 명시. 코드·설정 수정/테스트/CARLA/설치/commit/push 없음. HEAD fa7a84e 유지. 계획 문서만 검토하고 실행은 보류.

## 2026-09-14 M1 재개 A — 기존 시험 실행과 정적 검토

Windows Python3.12.14에서 기존 실행기 -B -X utf8 -S scripts/run_tests.py:34개 PASS/0.233초/exit0. 마지막 PI 및 평가 회귀 시험2개도 실행 확인. runner/CLI 직접 테스트는 기존 suite에 없음. 종료 finally의 지연 충돌 판정, 진단 증거의 PASS 조건 미연결, 정리/JSON 예외, CLI 입력과 해시/실제 속도 인자 기록 보완 목록을 docs/M1_RESUME_A_RESULT.md에 기록. 이는 정적 검토이며 CARLA 장애 재현은 아님. 이전 감사의 보호 대상269개 해시 일치. 코드·설정·기존 테스트 수정/설치/CARLA/commit/push 없음. STATUS/NEXT 갱신, B/C 전 최소 보완안 검토 권장.

## 2026-09-14 C 전 최소 수정·회귀 시험안

필수 문서·Git 상태·runner/CLI/Adapter를 읽고 M1_PRE_C_FIX_PLAN.md 작성. 종료 지연 충돌의 최종 판정, 진단 유효성 검사와 과거 증거 한계, 정리/저장 오류 누적, CLI 경계 입력, CARLA 없는 R01~R14 회귀 시험 구체화. 소스3개·신규 시험2개를 제안하되 구현하지 않음. Controller/경로/평가 기준 유지. STATUS/NEXT 갱신. 코드·설정 수정/테스트 실행/CARLA/설치/commit/push 없음. 기존34개 PASS는 A 당시 실측으로 구분.

## 2026-09-14 C 전 최소 보강 구현·회귀 검증

사용자 승인으로 runner.py/m1_adapter.py close/run_m1.py와 신규 test_m1_runner.py/test_m1_cli.py 구현. 먼저 대역 회귀 시험으로47개 중 실패5·오류2(0.435초,exit1)를 확인하고 종료 판정·정리·진단·CLI 보강 후47개 PASS, 확장62개 PASS, 마지막 부분 로그 쓰기 실패까지63개 PASS(0.775초,exit0). 전체 최종 출력은 M1_PRE_C_TEST_EVIDENCE.json, 설명/시험 매핑은 M1_PRE_C_FIX_RESULT.md. 주행 평가 대역 사용을 명시하고 실제 CARLA 성과로 분류하지 않음.

마지막 충돌·close 이벤트를 최종 판정에 반영, 제동/정리/저장 오류 단계별 보존, 무효 진단은 연결 전 차단, 수동 중단과 계획 주입을 명시적 flag로 구별. prepare/listen/callback/Controller/route/evaluation 변경 없음. manifest 저장 재배치로 실제 cruise override도 저장 전에 반영된 작은 계획 차이를 보고서에 기록. 기존 감사269개 중 승인 소스3개만 변경/266개 일치. 기존 진단 JSON 새 검사 PASS는 읽기 검증이며 현재 코드의 실제 접촉 검증은 아님. 설치/CARLA/WSL 실행/commit/push 없음. HEAD fa7a84e, staged 변경 없음. B/C 실측 보류.

## 2026-09-14 승인된 C 개발 주행1회·지도 복원 실패와 복구

WSL 시작 후 Ubuntu22.04.5/Python3.10.12/carla0.9.16/게이트웨이172.29.80.1/스왑4GiB 활성 확인. 기존 Windows CARLA0.9.16 렌더링 서버PID33056 시작, 초기Town10HD_Opt/차량·보행자·센서0 및 시작 설정/시점 저장. Town02에서 기존 run_m1.py --speed-kmh 10 --capture를1회 실행, exit0/PASS.724표본/MAE0.043415/종점0.249504/충돌0/정리PASS. PNG377장171.43MiB,362장 주행frame와시각 일치. 본체33파일 세션 전후 해시 동일, 과거 원본 보존.

시작 지도 복원 요청에서30초timeout/세션exit1. 프로세스 및포트 부재·서버exit3 확인, 관련 Application 이벤트/로그 원인 근거 없음. 추가 주행 없이 서버1회 재시작PID2408, 기본Town10HD_Opt 확인 후 저장된 설정·날씨·시점 복구RECOVERED/exit0. 최초FAIL과복구를분리. 최종 재조회는 자동승인검토 모델용량초과로거부, 우회하지않고마지막확인18:55:02상태로보고. Windows/WSL Git표시차이원인미확인,설정변경없음. 상세 M1_C_2026-09-14_RESULT.md/SUMMARY.json,원본 results/m1/c-20260914-10kph-01. 최종반복/설치/commit/push없음. 주행한번완료,다음은지도전환/세션종료방침검토.

## 2026-09-14 C 복원 실패 증거 분석·종료 방침 제안

C 원본 helper/시작/결과/복구 JSON을 읽어 객체 정리 후 복원 구간의 timeout과 서버exit3을 대조했다. 호출별 단계/traceback이 없어 load_world 자체로 단정할 수 없는 한계를 M1_MAP_RESTORE_ANALYSIS.md에 명시. Town02 전용 운영·종료 시 불필요한 지도 재로드 생략을 미적용 제안으로 제시. D0 기존 로그 보강 후 필요할 때만 별도 승인 D1 빈 월드 왕복1회 제안. CARLA 접속/시험·코드 수정·설치·commit/push 없음. 과거 PASS/FAIL/RECOVERED 보존.


## 2026-09-14 D0 결과 반영·Town02 전용 운영 계획

CrashContext의 C PID33056/접근 위반과 C 결과 JSON을 읽기 재확인. D0 dump 시각18:52:06 및 Windows 이벤트 조회 결과는 직전 D0 확인으로 출처 구분. M1_TOWN02_OPERATION_PLAN.md 작성, STATUS/NEXT 및 기존 복원 분석에 최신 안내 추가. 주행별 Town02 정리/복원과 세션 종료 정책 분리, 정상3회+편차2회+수동 중단1회 유지, 지도 왕복 진단은 조건부 보류. 운영 계획은 미적용이며 Controller/경로/평가 수치 불변. 문서만 수정하고 테스트/CARLA/설치/commit/push 없음.


## 2026-09-14 Town02 실행 전 준비안 구체화

C helper/runner/CLI/adapter 정적 검토 후 신규5파일 및 P01~P12 검증안 작성. 고정IP/PID 및 종료 지도 재로드 제거, 전경 동일 프로세스 실행/읽기 전후검사/출력 오류 판정 책임 분리 제안. 수동 중단 원본 INTERRUPTED 정정,200MiB 주기검사 한계와 별도 종료 용량 확인 명시. 문서만 수정; 코드/설정/테스트 실행/CARLA/설치/commit/push 없음.


## 2026-09-14 Town02 신규5파일 구현·오프라인 검증

준비안 승인 후 시작PS/세션wrapper/읽기adapter/시험2개 구현. 기존33파일 C해시 불변. 초기87개→보강 후92개 unittest OK(2.177초), PS23검사 PASS. 모든 CARLA/서버 호출은 대역, PID123/exit3/disk full은 시험값. 실제 서버 실행/접속·WSL기동·설치·commit/push 없음. 상세 M1_TOWN02_PREFLIGHT_RESULT.md, 증거JSON. 최종 실측 승인 대기.


## 2026-09-14 N1 실제 실행 승인 범위 정리

현재 시작/세션 코드와 기존92개/PS23개 검증 기록 대조, 기존33+준비5파일 해시 일치 확인. N1 승인안 작성: 기존 서버 무조작, 새 서버 최대1회 및 준비 통과 시 정상 첫1회, 기존 합격 수치/촬영/정리·복원 유지. 실패 시 중지·제한된 기존 crash 자료 읽기만, 재시작·지도재로드·코드수정 제외. 현재 문서만 갱신, CARLA/WSL기동/시험/설치/commit/push 없음.


## 2026-09-14 승인된 N1 준비 중 WSL 권한 오류로 중지

PlanOnly exit0/프로세스·포트0/C59.52GiB·D133.31GiB 및38파일 해시 일치. wsl --list --verbose가 E_ACCESSDENIED 반환, WSL 단독 exit는 미수집(동일 셸 후속Python0). 사용자 실패시 중지 조건에 따라 권한상승/재조회/기동/시험 없이 종료. 서버시작0/주행0/N1 NOT_RUN. 원인 계층 미확인. 상태 문서/차단결과MD·JSON만 기록, 코드/설정/설치/commit/push 없음.


## 2026-09-14 WSL E_ACCESSDENIED 읽기 진단

동일 wsl --list --verbose/번들Python 비교: 제한환경4294967295/E_ACCESSDENIED, require_escalated 환경0/Ubuntu-22.04 Stopped WSL2. 출력UTF16LE·내부반환코드 직접수집. 기존 WslService Running. 실행 권한 경계 관련 실패로 좁혔고 정확한 Windows 접근 검사 원인은 미확인. WSL/CARLA 시작·설정/설치/N1재시도/코드/commit/push 없음.38파일 해시 동일. MD/JSON 증거와 상태 문서 기록.


## 2026-09-14 N1 허용 권한 재개·PowerShell 직접 실행 차단

기존 서버/포트0 및38파일 해시 통과. Ubuntu 실제시작/버전/주소/공간 통과. 셸 command-v는powershell 경로 반환, 이어 wsl --exec powershell.exe Get-Date는execvpe/No such file or directory/exit1. 사용자 조건대로 다른 방식 재시도 없이 중지. CARLA시작0/접속0/N1주행0, Ubuntu종료명령 없음. 코드/설치/설정/commit/push 없음. MD/JSON 증거 및 상태 갱신.


## 2026-09-14 WSL→PowerShell 호출 경로 읽기 진단

고정문자출력 비교4종: wsl직접basename exit1, 절대경로/셸/Python subprocess exit0. 현재 프로젝트와 같은 Python 실행 방식은 성공해 이전 차단이 Codex 준비 점검 방식에서 발생했음을 구분. 내부exec 탐색 원리 및 실제 서버 조회 전체는 미검증.38파일 불변. CARLA/N1재시도/코드/설정/설치/commit/push 없음. MD/JSON 근거와 상태 기록.


## 2026-09-14 N1 서버1회 시작·시각 파싱 차단

기존서버/포트0·38파일해시·환경/공간통과. 새서버PID22860 시작21:02:07,포트2000확인. 세션1회는Windows7자리소수초를Python3.10 fromisoformat이 거부하여exit1. API접속/runner/차량생성0,N1 NOT_RUN.21:03:30 PID응답확인후그대로유지. 실패 후코드/재시도/재시작/설정/설치/commit/push없음. 원본서버영수증과준비결과/오류발췌저장, 타임스탬프 회귀시험 공백 명시.


## 2026-09-14 서버 생성 시각 최소 수정안

실제영수증7자리 CreatedAt과 check_server/test코드 대조.2파일 변경안 및 T01~T12 계획 작성. 소수초를 자르지 않고 UTC초+100ns정수 비교, 잘못된입력 차단/PID·경로·포트검사 유지. 실제Python3.10과 기존전체시험을 후속검증으로 지정. 이번 문서만 갱신, 코드/시험/WSL/CARLA/N1재시도/설치/commit/push없음.38파일해시동일.


## 2026-09-14 시각처리2파일 수정·105개 회귀

Python3.10 실제7자리 fromisoformat 오류exit1 재현 후 parse_server_created_at 구현. UTC초+100ns정수 비교,명시적형식검증/오류라벨,기존식별검사유지. 신규13시험+기존92=105개 WSL12.202초/Windows2.959초 모두exit0. 승인2파일 외36개불변. 새해시증거 별도저장,기존원본보존. 서버/CARLA/N1/설치/설정/commit/push없음.


## 2026-09-14 기존서버 처리·N1 재개 계획

기존파일/영수증/시각수정결과를읽고현재38파일새해시일치확인. 기존PID22860은마지막관찰로만표시. 정확한소유권일치시재사용,없음/다른점유/상태불일치중지,새시작/종료/재시작제외하는N1정상1회승인안작성. 실제서버조회·CARLA접속/조작·WSL실행·N1재시도·코드수정·설치·commit/push없음.


## 2026-09-14 기존서버재사용N1 준비 Exec format 오류

소유권/38파일해시/환경공간통과후세션1회. Python subprocess의powershell.exe실행이Errno8/exit1로실패,API/주행0. 이전python-c성공과차이원인미확인. 실패후추가진단/재시도/서버시작종료재시작/코드설정설치commitpush없음. 결과문서/JSON/오류발췌보존.


## 2026-09-14 새서버승인재개·동일Exec format차단

사용자수동종료알림/이전exit0확인후새시작명시승인. PID2008새서버1회시작,셸경유세션1회exit1/Exec format. 실패후PID응답확인으로CARLA종료만의설명배제. API/주행0,N1 NOT_RUN. 서버유지,추가시도·코드/설정/설치/commit/push없음.38파일불변/원본증거및보고서보존.


## 2026-09-14 WSLInterop 등록 부재 실측

Python3.10/같은경로의성공·실패비교: 성공등록enabled/interpreter-init/MZ,실패등록부재. binfmt마운트및status존재하지만handler없음. 단순출력/실제check_server/절대경로함께errno8. import만의문제/호출방식만의설명수정. 관련설정/서비스읽기(systemdtrue,binfmt서비스조건skip),등록소실원인미확정. 서버조작/CARLA/N1/코드설정설치commitpush없음.38파일불변,진단MD/JSON보존.

## 2026-09-14 Windows 측 서버 확인 분리 후 호출 사전 점검

직전 승인 4파일 구현은 Windows 서버 확인/최종 판정과 WSL 담당 검증을 분리했다. 이번에는 새 PowerShell 7.6.5에서 관리 스크립트 로딩, 기존 WSL 환경·인수 전달·공간·코드 해시만 확인했다. 진단 명령 문자열 오류(exit1)는 명령 구성만 수정한 뒤 Windows/WSL 각각 exit0. 한글·공백·리터럴과 코드40파일 일치, 공간 기준 충족. CARLA 패키지는 메타데이터만 읽었으며 import하지 않았다. 서버 조회/조작·CARLA 접속·N1·코드/설정 변경·설치·commit/push 없음. 상세 M1_WINDOWS_CALL_PREFLIGHT_2026-09-14.md/JSON. 다음은 별도 승인된 기존 서버 신원 읽기 확인이며, N1은 NOT_RUN이다.

## 2026-09-14 22:03:40 KST 기존 Windows 서버 신원 읽기 비교

새 PowerShell7에서 기존 Get-M1ServerEvidence만 실행하여 종료 코드0/PASS. 기존 시작 기록과 PID2008, 생성 시각 2026-09-14T12:22:54.1647760Z, CARLA Shipping 실행 경로, 포트2000 소유자2008이 일치했다. 시작 기록 SHA256은 93993ac33e1cd28c5d01f1fba666411578756f4d19bb63b15228d3afd93886b1. 현재 지도·API 응답·주행은 조회하지 않았다. 서버 조작·WSL 호출·CARLA 접속·N1·코드/설정 변경·설치·commit/push 없음. 상세 M1_WINDOWS_SERVER_IDENTITY_2026-09-14.json. 상태/다음 행동 문서에 조회 시점과 검증 한계를 기록했다.
## 2026-09-14 N1 준비 진단의 -S 옵션 오류로 중지

승인된 기존 서버 재사용 N1 준비에서 코드40파일/서버 신원 검사가 먼저 통과했다. Codex가 작성한 읽기 진단 Python에 -S를 추가하여 site 초기화가 생략됐고, carla 메타데이터 조회가 PackageNotFoundError/exit1로 실패했다. 운영 Get-M1WorkerArguments의 -B -X utf8와 다른 진단 옵션을 쓴 작업 오류다. 직전 동일 가상환경에서 carla0.9.16 메타데이터를 확인했으므로 설치 제거로 단정하지 않는다. 사용자 조건대로 추가 시도 없이 중지. Windows 관리 스크립트 실행/실제 CARLA 접속/주행0, N1 NOT_RUN. 코드·설정·설치·서버 조작·commit/push 없음. 상세 M1_N1_SITE_PREFLIGHT_BLOCKED_2026-09-14.json. 다음 준비에는 운영과 동일한 옵션이 필요하다.
## 2026-09-14 기존 서버 부재로 N1 재개 중지

사용자가 진단 -S 제외 후 재개를 승인했다. 코드40파일 및 미사용 출력 경로 확인 후 Get-Process -Id 2008이 프로세스 없음으로 실패(exit1)했다. WSL 실행 전에 중지되어 -S 제외 후 패키지 재확인도 이번에는 수행하지 않았다. CARLA 접속/주행0, N1 NOT_RUN. 추가 조회/재시도/새 서버 시작/종료/재시작/코드·설정 변경/설치/commit/push 없음. 소멸 원인/시점 및 다른 서버 유무는 미확인. 상세 M1_N1_SERVER_ABSENT_2026-09-14.json.
## 2026-09-14 새 서버1회/N1 세션1회: 실제 지도 불일치

준비 PASS(기존 서버/포트0, 코드40파일, Python3.10.12/carla0.9.16, 공간). 새 서버 PID27484를 Town02 인수로1회 시작하고 기존 Windows 관리 스크립트를 정상1회 실행했다. WSL 실행 및 CARLA API 읽기 성공, 양쪽버전0.9.16. 실제 snapshot.map은 Town10HD_Opt여서 before_snapshot의 validate_snapshot에서 Session version/map mismatch/exit1. 버전은 일치하므로 직접 차단 원인은 지도 불일치다. drive_attempts0, 차량/센서 생성 및 촬영/주행0, N1 NOT_RUN(세션FAIL). 사후 Windows 서버 신원PASS. 지도전환/추가 API진단/재시도/재시작/코드·설정 변경/설치/commit/push 없음. Town02 인수가 실제지도에 반영되지 않은 원인은 아직 미확정. 원본 results/m1/n1-fresh-20260914-01 보존. 서버감독 세션84058은 서버 종료를 기다리며 유지한다.
## 2026-09-14 Town02 명시적 준비 최소 구현

사용자 승인으로 adapter/세션 호출/테스트3파일 변경. 준비 시에만 조건부 load_world('Town02') 최대1회, 반환 world 지도확인 후 기준 상태 저장. 예외/timeout/미확정 지도/기존 actor는 N1 차단. 주행 후 snapshot은 읽기 전용 유지. 관련56개, Windows/WSL 전체119개, PowerShell120+23검사 PASS. 코드37개 불변, 실제 서버/CARLA/N1/설치/설정/commit/push 없음. 새40파일 기준 M1_TOWN02_API_PREP_EVIDENCE.json, 상세 M1_TOWN02_API_PREP_RESULT.md. 과거 지도불일치 FAIL은 보존한다.
## 2026-09-14 N1 준비 명령의 변수명 충돌

코드40파일 기준 통과/Get-M1Environment 반환 뒤, 진단 $mode='NEW'가 기존 start_m1_town02.ps1의 Mode ValidateSet(PlanOnly,Start)와 충돌해 MetadataError/exit1. PowerShell 변수명 대소문자 비구분과 dot-source 범위를 고려하지 못한 Codex 진단 명령 오류다. 신원조회/WSL/CARLA/API 지도로드/N1/새서버시작0. 사용자 지시에 따라 수정 재시도 없이 중지. 코드/설정 변경/설치/commit/push 없음. 원문 M1_N1_MODE_PREFLIGHT_BLOCKED_2026-09-14.json 보존.
## 2026-09-14 22:52 KST 직접 실행 경로 복구1회 PASS

사용자 승인으로 scripts/run_m1_direct_recovery.py 및 tests/test_m1_direct_recovery.py만 신규 구현했다. 기존 Controller/Route/runner/평가/합격 기준/서버 시작 방식은 보존했다. WSL Python 관련17개 오프라인 시험 PASS(1.672s, exit0) 후 서버/포트 부재를 확인하고 기존 고정 스크립트로 서버PID19024 시작1회. 직접 Python 진입점으로 20km/h/동일 경로/capture=false 복구 시험1회 실행(exit0), 최종 N1과 구분한다. 초기 Town10HD_Opt → load_world('Town02') 1회 → Town02 확인 후 기준 저장 → 현재 runner → 저장/정리/복원 모두 PASS. MAE0.14895135197661208m/s, 종점0.2494585287075275m, 최종속도0,420샘플,충돌0. 마지막 성공 restoration, 예외없음, Town02 유지. 재시도/추가 코드 수정/설치/시스템 설정 변경/commit/push 없음. 상세 M1_DIRECT_RECOVERY_2026-09-14.md, 원본 results/m1/direct-recovery-20260914-01. 반복 안정성/최종 N1은 별도 승인과 검증이 필요하다.

## 2026-09-14 직접 복구 이후 남은 M1 범위 정리

기존 계획·실제 복구JSON·현재 진입점/runner/평가를 읽고 정상3회·편차2회·실제 수동 중단1회·원본 재계산/촬영 증거 마감을 유지했다. 복구PASS는 최종 묶음에 합산하지 않는다. 현재 직접 진입점은 capture=false/offset0/정상PASS 고정이므로 최종 검증용 인수/중단 별도 판정/촬영 결과 검사를 연결하는 최소 준비안이 먼저 필요하다. 관리 계층 재도입/Controller·Route·평가 변경은 제안하지 않았다. docs/M1_REMAINING_AFTER_DIRECT_RECOVERY.md, STATUS/NEXT를 문서로만 갱신. 코드 수정/테스트 실행/WSL기동/서버조회·조작/CARLA접속/설치/commit/push 없음. 실제 서버 현재 상태/공간은 미조회이며 과거PASS와 구분한다.

## 2026-09-14 직접 복구 known-good 선별 로컬 커밋 준비

사용자 승인으로 실제PASS 소스/설정 해시 일치를 확인하고 코드·테스트·문서 및 필수 충돌진단/작은 성공JSON4개를 선별했다. 관련Windows오프라인109개PASS(exit0), 코드/실행로직 변경이나 CARLA실행 없음. 설치물/venv/이미지/대용량로그/환경별서버영수증/Windows관리계층·과거진단은 제외한다. .gitignore 유지, 명시적 파일만 stage하며 로컬commit만 승인됨(push없음). 목록/한계는 M1_DIRECT_RECOVERY_KNOWN_GOOD.md. 결과의 과거HEAD/dirty는 당시 증거로 보존한다.

## 2026-09-15 최종 M1 진입점 최소 보완·회귀 오류 중지

사용자 승인으로 직접 복구 진입점과 관련 테스트2파일만 보완. 촬영bool/편차0±0.5/정상·중단 별도 판정/부분로그 및 이미지 증거 확인을 추가했다. Controller·Route·runner·평가·경로·합격 기준은 c9ca5d5와 동일. 기존 WSL 관련66개 회귀 시험은65성공/1오류,8.210s,exit1. 용량 초과 시험의 전역Path.stat Mock이 st_mode 정수를 제공하지 않아 glob에서 TypeError가 발생했다. 용량초과/손상PNG 분기의 실제 시험 완료를 주장하지 않는다. 실패 후 수정/재시험 없이 기록하고 CARLA/N1 이후 모든 실제 시험을 보류했다. 상세 M1_FINAL_ENTRY_OFFLINE_2026-09-15.md. commit/push/설치/설정 변경 없음.

## 2026-09-15 stat 대역 단독 수정과 지정 회귀 검증

사용자 승인 범위대로 tests/test_m1_direct_recovery.py의 stat 대역만 변경했다. 실제 stat_result 형식을 유지하고 PNG st_size만201MiB로 대체하며 나머지 stat은 실값 반환. 단독1/1 PASS(0.006s/exit0)→관련66/66 PASS(7.701s/exit0). production src/config/scripts 작업 전후 해시 일치. CARLA/N1/commit/push 없음. 상세 M1_FINAL_ENTRY_OFFLINE_2026-09-15.md 후속 기록.

## 2026-09-15 14:48 KST 최종 정상 N1 1회 PASS

사용자 N1만 승인에 따라 오프라인66/66 PASS 코드를 유지하고 기존 고정 서버 시작1회(PID23936), 직접 Python 정상 주행1회(exit0)를 수행했다. 초기 Town10HD_Opt→Town02 API load1회→실제지도 확인→기준 저장→20km/h/편차0/capture=true→저장/정리/복원 PASS. 실행ID final-20260915-N1, MAE0.10152602990836657m/s, 횡RMSE0.0010950958758172919m, 종점0.24943991342758715m, 최종속도0, 충돌0. 420샘플/225이미지(107181859bytes), 주행과 일치210이미지. 원본 로그 재계산 일치, 대표frame3145 화면 확인. 자기actor 삭제·설정/날씨/시점 복원·Town02 유지 PASS. production32파일/직접 테스트 실행 전후 해시 동일. 코드 수정/설치/시스템 설정 변경/commit/push/재시도 없음. 정상1/3 PASS이며 N2/N3/편차/중단은 NOT_RUN, M1 전체 완료 아님. 결과 상세 M1_N1_2026-09-15_RESULT.md, 원본 results/m1/final-20260915-N1. 이번 승인 범위대로 여기서 종료한다.

## 2026-09-15 15:27 KST N2 준비 FAIL, 주행 NOT_RUN

N1과 production32파일/직접 테스트 해시 일치 확인 후 동일20km/h/편차0/capture=true 조건으로 직접 진입점1회 실행(exit1). API/버전/Town02/actor부재 및 기준 상태 읽기 성공 뒤 validate_snapshot에서 synchronous_mode=true로 ValueError 발생. N1 종료false/null과 N2 시작true/0.05의 차이는 관측되지만 변경 원인 미확정. last_successful_stage=config, 실패town02_preparation, drive_attempts0, 지도로드0, 재시도0. 결과JSON은 results/m1/final-20260915-N2/recovery-result.json. 주행/촬영/cleanup·복원은 미실행. 실패 후 즉시 중지하고 코드·설정 변경/테스트/서버 조작/설치/commit/push 없음. 상세 M1_N2_2026-09-15_RESULT.md. 정상1/3 PASS 유지, N3 및 이후 미실행.

## 2026-09-15 N2 settings 원인 진단: 미확정 및 서버 부재로 중지

N1 run 환경/cleanup 및 종료 후 별도API settings, N2 before를 비교했다. false/null→true/0.05 차이는 확정하나 변경 주체 미확정. 전체 관련 Python/PowerShell과 tmp/결과 사본에서 설정 적용 경로를 조사했다. N1 close 후 직접 진입점에는 true 재적용 경로가 없고 N2는 지도로드/runner0. 현재 Windows CARLA 프로세스 없음과 기존감독기록 PID23936 종료관측16:06:28/exit1을 확인했다. 현재 읽기API1회는 server_version에서30초timeout/exit1, settings미조회. 코드원인 확인/서버 단독사용 확인 조건이 충족되지 않아 수정/회귀/N2재시도/서버조작/commit/push 없음. production32파일 해시 N1과 동일. 상세 M1_N2_SETTINGS_DIAGNOSIS_2026-09-15.md. 원인 추정으로 자동 비동기 설정 적용하지 않았다.

## 2026-09-15 16:20 KST N2 새 서버 재시도1회 PASS 및 종료 원인 정정

사용자가 PID23936 종료는 본인의 작업 관리자 직접 종료라고 확인하여 진단문서에 정정했다. N1 종료false/null→이전N2 준비true/0.05 변화는 별도 미확정 유지. N1 코드/테스트 해시 불변으로 고정 서버1회PID7764 시작, 지도로드 전 최초Town10HD_Opt/false/null/rendered를 읽어 저장하고 PASS 확인. 기존직접진입점에서 Town02 load1회→새지도/false/null 확인→정상주행1회PASS(exit0). ID final-20260915-N2-retry1, 20km/h/편차0/capture=true, MAE0.20888095843919868, 횡RMSE0.0011308887633574897, 종점0.24749022318909206, 최종속도0,충돌0. 425샘플/227PNG/108152964bytes, 주행일치212장. 원본재계산 및 대표frame8586 화면확인. 저장/cleanup/설정·날씨·시점복원PASS, Town02/false/null 유지. 코드·평가·합격기준 변경/테스트추가·실행/추가주행/설치/commit/push 없음. 이전실패보존, 정상2/3PASS이며 M1전체미완료. 상세 M1_N2_RETRY1_2026-09-15_RESULT.md.

## 2026-09-15 16:28 KST N3 PASS, 정상 반복3/3

N1기준 production32파일/직접테스트 해시 유지. 기존서버 단순API로 Town02/false/null/rendered/차량센서부재 확인 후 지도로드0/서버시작0/기준강제적용0으로 직접N3 정상1회PASS(exit0). ID final-20260915-N3, MAE0.15164052227183447, 횡RMSE0.0011465962358197634, 종점0.24880615989319976, 최종속도0/정지1초/충돌0. 423샘플/226PNG/108069587bytes, 주행일치211장. 저장/cleanup/설정날씨시점복원PASS, 종료Town02/false/null. 세실행 config/hashes일치, 원본MAE/RMSE재계산및정지조건확인, 대표frame201410 화면확인. 정상주행3/3 사전기준PASS. 이전N2준비FAIL과설정원인미확정은보존. 코드수정/파라미터조정/추가주행/편차/commit/push없음. M1전체미완료. 상세 M1_N3_2026-09-15_RESULT.md.

## 2026-09-15 정상3/3 기준점 기록·백업 선별

사용자 승인으로 기존실행JSON/코드해시/회귀기록을 읽어 정상3/3·편차0/2·실제Ctrl+C0/1을 확인했다. Notion9/15일일로그 생성 및 메인요약3/3반영,9/14과거기록보존. README/PROJECT/TEST_PLAN의 오래된 현재상태를 실제검증범위로 갱신했다. 진입점/테스트2개,상태문서,당일결과문서,작은원본JSON7사본과manifest 등23파일선별. PNG678장/원본JSONL/환경별서버기록/무관한과거진단/Windows관리wrapper제외,삭제없음. production해시유지,비밀정보패턴0/대용량0/사본불일치0/형식검사exit0. 기존66/66을재실행하지않고증거로보존. CARLA/추가주행/기능수정/설치없음. 커밋후원격이로컬조상인경우에만정상push하며실제결과는Notion/최종응답참조.

## 2026-09-15 17:25 KST +0.5m 편차 복구 실제1회PASS

정상3/3 c237fd0 코드/설정 불변. 기존서버API 준비PASS 후 kind offset/offset0.5/capturetrue/20kmh로1회실행(exit0), 서버시작/지도로드/재시도0. 최초샘플0.500000112675467m→1.750000026077032s에0.24691547733223787m 진입→21.1s까지19.35s관측유지/완주. 내부개발기준PASS(수업공식아님). MAE0.14514310511102238,횡RMSE0.12935524464351458,종점0.2483868629910594,최종속도0/1초정지/충돌0. 422샘플/226PNG,저장cleanup설정날씨시점복원PASS,Town02/false/null유지. 원본재계산/전체횡오차CSV/복귀요약/대표화면보존. 코드수정/추가시험/-0.5m/commit/push없음. 상세 M1_OFFSET_PLUS05_2026-09-15_RESULT.md. 현재정상3/3·편차1/2·Ctrl+C0/1, M1전체미완료.

## 2026-09-15 -0.5m 준비의 자동 승인 검토 차단

정상3/3 c237fd0 및+0.5m PASS 사용코드/설정해시 일치와 새결과경로부재 확인. WSL Python의 읽기API명령을요청했으나 exec_command CreateProcess 전 자동승인검토가 Selected model is at capacity 오류로거부했다. 사용자실행승인은있었으나도구가실행되지않았으며 CARLA조회/주행0,성능미측정,CSV미생성. 셸exit나ControllerFAIL이아님. 우회/재시도/코드설정수정/서버조작/commit/push없이중지. 정상3/3·편차1/2·Ctrl+C0/1 유지. 상세 M1_OFFSET_MINUS05_PREPARATION_BLOCKED_2026-09-15.md.

## 2026-09-15 -0.5m 재개 승인 후 서비스 차단 재발

사용자 승인 재개에서 코드불변을확인했으나 읽기WSL명령이동일자동승인검토모델용량오류로실행전에거부됐다. 후속요청CARLA접속/주행0,NOT_RUN유지. 프로젝트/CARLA/Controller/Route/WSL실패로분류하지않는다. 같은요청내추가시도/우회/코드설정변경/commit/push없음. 기존차단문서에후속기록추가.

## 2026-09-15 17:38 -0.5m 서버준비PASS 후 주행명령 승인차단

세번째사용자승인요청에서 코드불변확인/서버읽기API1회exit0, Town02/false/null/rendered/actor부재PASS. initial JSON저장. 이어진직접주행명령은자동승인검토Selected model is at capacity로실행전거부, 주행명령실행/차량센서생성/주행0. 이전두차단과달리이번읽기CARLA조회는수행됐으나실제-0.5m시험은여전히NOT_RUN. 추가시도/우회/코드설정변경/commit/push없이중지. 기존차단문서에단계별차이보존.

## 2026-09-15 Ctrl+C 촬영 일관성과 사후 복원 확인 보완

사용자 수동 manual-20260915-ctrlc-01은 핵심 중단/cleanup PASS, 로그161개·정상PNG90장·목록89개로 outer FAIL. 02326678.png 한 장 미등록이며 Ctrl+V 문자열 붙여넣기 후 Ctrl+C1회라는 사용자 관찰을 보존한다. Ctrl+V가 원인이라는 근거는 없다. 이번 승인에 따라 한 장의 저장·검증·공유 inventory 등록까지 SIGINT를 보류한 뒤 전달하고, 손상 파일은 성공 목록에서 제외하되 원본을 삭제하지 않도록 보완했다. runner 촬영 전달 두 곳 및 직접 진입점 evidence/restoration 분리, 공통 PNG 검증 모듈과 신규19개 테스트 추가. 성능 코드/경로/합격 기준 불변. 기본 권한 WSL 접근은 E_ACCESSDENIED로 시험 시작 전 차단됐으나 허용된 실행 권한으로 Python3.10.12 신규19/19(0.385s)→전체85/85(10.049s) PASS, 각각exit0. CARLA 없는 대역시험이며 실제 Ctrl+C 재시험/서버조작/설치/commit/push 없음. 과거 FAIL은 유지, M1전체/실제중단1/1 완료로 주장하지 않음. 상세 M1_CTRLC_CAPTURE_FIX_2026-09-15.md.


## 2026-09-15 마감 후속 — M1 정의 범위 검증 완료

M1 정의 범위 검증 완료: 정상3/3·초기 ±0.5m 편차2/2·실제 Ctrl+C1/1 PASS. Town02 약90m 거의 직선 경로·20km/h·Ground Truth·capture=true 범위이며 전체 자율주행 프로젝트 완료가 아니다. 곡선·신호·앞차·ROS2·OpenSCENARIO는 미검증이다.

사용자 수동 ctrlc-02 outer PASS/INTERRUPTED/141샘플/80PNG/목록80개/evidence·cleanup·사후복원 PASS, 충돌0. ctrlc-01 핵심중단 PASS·PNG90/목록89 outer FAIL → 승인된 촬영 중단 일관성 보완·오프라인19/85 PASS → 수동 재시험 PASS의 이력을 보존한다. 원본 -0.5m 횡오차 재계산은 +0.5m와 같은 방식으로1.75s 진입,19.30s 완주까지 유지로 확인하고 로컬 CSV를 생성했다(+는19.35s).

원본5회 성능 지표 재계산 일치, 모든7회 로그/PNG 구조 검토, 대표2장·SVG4종·작은 결과 JSON·해시를 선별했다. 추가 CARLA/WSL/주행/테스트/기능 수정 없음. 차트는 로컬 SVG를 PNG로 렌더하여 표시를 확인했다. 브라우저 file URL 미리보기는 정책상 차단되어 브라우저 검증으로 기록하지 않는다.

소스 버전의 차이를 명시한다: 정상/편차는 촬영 보완 전, Ctrl+C02는 보완 후. Controller/PID/Route/평가/config/합격 수치 불변. N2 상태변화 실행 주체 미확정·사용자 PID23936 종료·서비스 차단 NOT_RUN은 별개로 보존한다. 상세 [최종 보고](M1_FINAL_VALIDATION_2026-09-15.md). 다음1개: 조교님께 이 결과와 제한 범위를 보여 주고 후속 통합 우선순위를 확인한다.

## 2026-09-16 — M1 이후 설계 발전과 면담 반영 (회고 추가)

아래는 9/16에 작성한 시간순 기록이다. 기존 9/15 로그를 수정한 것이 아니며, 설계 논의를 코드 구현·실제 검증으로 기록하지 않는다.

### 1. 2026-09-15 M1 정의 범위 마감 — 실제 확인된 사실

Town02 약90m 거의 직선·20km/h·GT 기반 Route/Controller 폐루프에서 정상3/3·±0.5m2/2·촬영 보완 후 Ctrl+C1/1 PASS를 확보했다. 정상/편차와 최종 중단 시험의 코드 버전 경계, Ctrl+C01 실패→보완→02 PASS, N2 상태 변화 미확정, 사용자 PID23936 종료와 서비스 차단 NOT_RUN을 그대로 보존한다. 이 성과를 센서 인지·전체 자율주행 완료로 확대하지 않는다.

### 2. 2026-09-15 야간, 면담 전 — 설계 논의

M1을 바탕으로 “경로를 따라가는 것에서 어떤 상황을 인지하고 판단하는 시스템으로 발전할 것인가”를 논의했다. Route와 Scenario의 책임 분리, 미래 사건 정보의 판단 유입 방지, Level 3-like ODD/Takeover/Fallback 상태 구조로 설계 후보가 발전했다. Hard Constraint + Weighted Risk Score, ODD 밖 중단/최소 위험 정지, 다양한 시나리오·반복 평가를 검토했지만 센서 구성·가중치·임계값이나 실제 구현은 확정하지 않았다. 당시 ROS2/OpenSCENARIO 중심 단계와 Autoware 선택 비교 논의도 그 시점의 계획으로 남긴다.

근거: [면담 전 야간 설계 발전 기록](https://app.notion.com/p/3dd5985bbc7d814caa31f14aa3333437).

### 3. 2026-09-16 조교 면담 — 발언과 의견

면담 기록상 12:42 시작, 약24분56초 분량이다. 자동 전사보다 [수정 전사문](https://app.notion.com/p/3dd5985bbc7d8194be8bc0482df342d7)과 [면담 요약](https://app.notion.com/p/3dd5985bbc7d81dd9c10edb607d5b2d0)을 우선했다.

조교는 기본 인지·판단·제어를 현실적인 범위에서 완성하고, 최종 센서 입력과 GT 정답 평가를 구분하며, 도구/기능 수보다 선택 근거·반복 검증·실패 원인 분석을 남기는 방향으로 의견을 제시했다. 다중 센서 통합과 Level 3 범위를 과도하게 잡는 난이도도 논의됐다. 반복 10회~더 많은 실험의 언급은 예시로 보존하며 공식 수업 최소 횟수로 채택하지 않았다. Autoware·Level 3 관련 발언도 개인 조언과 우리 프로젝트 결정으로 구분한다.

### 4. 2026-09-16 면담 후 — 사용자 승인에 따른 설계 재조정

면담 의견을 바탕으로 **우리 프로젝트의 결정**을 명시했다: M2 센서 입력/최소 Perception·Localization, M3 센서 기반 신호·앞차 Behavior, M4 ROS2 후 OpenSCENARIO/ScenarioRunner, M5 반복 평가·재현성·마감. Level 3-like는 Stretch로 이동하고 Autoware는 핵심 범위에서 제외한다. 기존 M0/M1 사실·실패·known-good·Controller/Route를 보존한다.

센서 구성과 순서, LiDAR 채택, 알고리즘, 반복 10회, ODD 가중치·임계값은 확정하지 않았다. 다음1개는 **M2 센서 입력 계약 및 최소 검증 기준 확정**이다. 바로 설치하거나 구현하는 작업으로 넘어가지 않는다.

### 5. 이번 로컬 문서 작업 — 수행 범위

PROJECT/ARCHITECTURE/STATUS/NEXT_ACTIONS와 docs의 DECISIONS/DEVELOPMENT_LOG/TEST_PLAN을 갱신하고, [새 로드맵](ROADMAP_SENSOR_FIRST_2026-09-16.md)과 [M2 입력 계약 초안](M2_SENSOR_CONTRACT_PLAN.md)을 추가했다. 최신 설명과 당시 기록을 날짜·확정 수준으로 분리했다. 기존 9/15까지 본문을 보존하며 야간 정리의 미커밋 변경과 과거 진단 파일도 유지한다.

코드·설정·기존 결과 변경, CARLA/WSL/테스트 실행, 설치, commit/push, Notion 수정은 하지 않았다. 과거 테스트 PASS 수치는 새로 실행한 결과가 아니다. 이번 검토는 문서 diff·원문 보존·변경 범위 확인이다.

## 2026-09-16 후속 — M2-A 센서 계약/오프라인 기반 구현

사용자가 GNSS+IMU 자기 상태/측위 기반 M2 범위를 확정했다. 환경 인지와 Behavior 연결은 M3로 넘기고, GT 평가/감독 경로와 sensor EgoState 경로를 분리한다. 초기 위치/yaw 정답 주입과 가짜 빈 도로 센서 관측은 금지했다. M0/M1 결과와 과거 후보 기록은 보존한다.

공식 CARLA0.9.16 map API/GeoLocation/GeoReferenceParser/IMU 소스를 확인했고 구0.9.15와 투영식 차이가 있어 명시적 버전 프로파일로 제한했다. 신규4모듈(sensor_contract/sensor_coordinates/localization/ground_truth), 신규2테스트 파일을 추가했다. M1 Controller/Route/Behavior/types/runner/adapter/평가/config와 기존 tests는 수정하지 않았다.

Windows 번들 Python3.12.14에서 신규39/39 PASS(0.009s,exit0) → 전체196/196 PASS(3.538s,exit0; 기존157+신규39). 실제 CARLA/WSL/센서 생성·주행·설치 없음. GT observer 반사실 비교와 import 경계, 센서만 사용하는 Route/fixed target/Controller 연결을 오프라인으로 확인했다. 실제 성능 수치·설치된 Town02 좌표 일치는 NOT_RUN이다. 데이터 출처·시간과 오류 초기화·장착 평면 가정·미구현 실제 harness를 명시했다.

상태: M2-A sensor contract/offline foundation implemented; actual CARLA sensor validation NOT_RUN. 성능 Gate는 Shadow 분석 뒤 최종 시험 전에 freeze할 계획이며 수치를 확정하지 않았다. 다음1개는 정적 지도 좌표 교차검증과 최초 capture/Shadow 준비 범위 정리. commit/push·Notion 수정 없음. [상세 보고](M2_A_OFFLINE_2026-09-16.md).

## 2026-09-16 M2-B — 실제 GNSS/IMU 수집과 Shadow 평가

M2-A만16파일 선별: 기존9/15일일기록31줄·STATUS야간2줄·untracked43파일 제외. WSL Ubuntu22.04.5/Python3.10.12 신규39/전체196PASS, stagedcheck/파일크기/비밀정보확인 후 `9e6b800974f523308204367d9240f43cb545cc35` commit. remote main이 이전ba576cb이고 ancestor임을 확인해 정상FFpush, 최종local/remote일치. M2-B는 별도미커밋으로 유지한다.

고정기존시작스크립트로 CARLA0.9.16 서버1회 시작(PID21468), Town02정적6지점변환최대오차9.319479e-10m. 새Shadow adapter/collector와오프라인분포계산을 추가했다. 기존runner는 선택적adapter_factory만 보완했고 GT제어/Route/Controller/평가기준 불변.

실패도보존: 첫WSL테스트명령src경로누락→실행인수보완; 신규동일동작검사가wall_seconds까지동일비교하여214중1FAIL→wall시간만제외하여214PASS. 실제정지01 sensor_tick=.05에서두번째frame294075의GNSS/IMU모두누락,97READY/100,outerFAIL. 자기actor삭제·복원PASS. 결측값조작없이 매frame sensor_tick0으로보완, 신규19PASS→정지02 100쌍/99READY/누락0/복원PASS. 서버내부timer원인은추정이며직접확정하지않았다.

23:24:47~23:25:30 KST, `m2b-20260916-shadow-01`: GT 제어20km/h 정상1회, capture225장, GNSS/IMU각430개. GT 주행 MAE .102470148m/s, 횡RMSE .001073284m, 종점 .247238221m, 최종속도0, 충돌0, PASS. 센서 위치RMSE 8.382039e-10m, 3D속도MAE .018451548m/s, max .507483724m/s, heading 평균오차1.645441e-7rad. valid429/430, age0, pair frame차이0, 초기화 .05s. 무잡음 역변환 자료이므로 현실 측위 성능으로 해석하지 않는다.

2D/3D 동일428쌍비교MAE.018537247/.018491857m/s. 출발·종점감속의50ms해상도최적lag모두0frame이나subframe지연부재를뜻하지않는다. baseline과Performance Gate선택은유보. 위치·속도·heading시간CSV/단계별분포/입력해시를기록했다. 정적진단native객체를별도adapter로옮기고최종전체WSL216/216PASS;Windows전체216PASS. 실제주행manifest26소스·설정해시는현재와전부동일.

정지실패/재시험/Shadow모두GNSS/IMU포함자기actor잔존0,settings/weather/spectator복원PASS,Town02/비동기/rendered유지. 센서추가후실제Ctrl+C시험은NOT_RUN. 이전M1실패·성공/9월과거계획은덮어쓰지않았다. 설치/Notion수정/M2-B commit·push없음. **M2-B actual GNSS/IMU capture and shadow validation completed; M2-C NOT_RUN.** [실제보고](M2_B_SHADOW_2026-09-16.md), [작은요약JSON](M2_B_SHADOW_EVIDENCE_2026-09-16.json).

## 2026-09-16~17 M2-B2 — noisy Shadow / gate freeze / holdout

M2-B 독립14파일을 Windows/WSL 각216/216으로 재확인하고, cached check/차분/비밀정보·크기 확인 후 `0d1e94dd46f37c893f0eff8c71ab89b5ac12b9ab` commit, 정상FFpush·remote일치를 확인했다. 기존 STATUS 야간2줄/9월15일daily31줄/과거untracked43개/야간9월16일daily는 포함하지 않았다.

신규 잡음profile/분포분석/seed·freeze 보호/오류주입·민감도 코드 추가. N0는 기존무잡음원본, N1 low synthetic, N2 stress synthetic로 분리. GNSS각축std2.225mm/22.255mm,altstd.02/.2m; IMUcompass에noise가적용되지않는제한도기록했다. 새 실제7회(정지2/GT제어5)는코드/Controller조정없이모두수집·주행·저장·정리·복원성공. 실제재시도0, sensor closed-loop0. 정지N2실행부터한국시간9/17로넘어갔으며결과의실제시각과원래runID모두보존했다.

Calibration N1 정지2D/3D MAE .079871/.404344, 주행 .059226/.103066; N2정지 .801590/4.046634, 주행 .531563/2.475066m/s. 2D추천/현재3Dprovider유지. 00:03:02 gatefreeze(SHA256 fffc8a598ccaa418ceac958fd524beb4ad36646218dfa6ddfc21bc5c3b5ee044), 이후seed1042 holdout3회각1회평가. N0+.5 PASS/MAE.019052, N1-.5 PASS/.066697, N2 0m위치·속도FAIL/.593770. 최종Gate수치재조정/holdout재시험없음.

오프라인10종오류주입은전부정상상태차단·재초기화PASS. 한단계Controller민감도는종점~.25m부근명령이민감함을보여폐루프안정성을미검증으로남겼다. Windows/WSL 전체228/228(신규12포함)PASS. 보고서조립에서Point metadata(yaw)와Route generator입력2오류발생, 조립전용좌표선택/list전달수정후성공. 오류로그2개·성공로그보존, 주행/원본/Gate변경없음.

새GT주행PNG1124장, 각run raw/JSON/CSV보존. 마지막00:09:31Town02/async/rendered/차량·센서없음,settings/weather/spectator복원PASS. M2-C판정CONDITIONAL:추천2D실제구현/회귀와첫invalid중단경로필요. N2현estimatorNO-GO. M2-B2변경미stage/미commit/미push,Notion·설치없음. [상세보고](M2_B2_ROBUSTNESS_2026-09-17.md), [실측표](M2_B2_MEASUREMENTS_2026-09-17.md), [통합증거](M2_B2_EVIDENCE_2026-09-17.json).

## 2026-09-17 M2-C0 — 준비 구현 / 실제 센서 폐루프 NOT_RUN

M2-B2 checkpoint 전 Windows/WSL228/228을 재확인하고16파일만 선별했다. STATUS 이전 야간2줄 및 unrelated 변경은 제외했다. 부분패치 CRLF 거부와 패치생성 후 cp949 진단출력 오류는 기록하고, LF 패치를 index에 적용한 뒤 cached검사/목록/통계/핵심차분 검토를 완료했다. `67cf6a750c32f65d1fb3ac22ce57aed5bdaf9dce`, `M2-B2 robustness shadow and entry gate validation`, 정상FFpush 및 remote main 일치. C0는 이후 별도 로컬 변경이다.

실제 SensorEgoProvider를 2D수평차분으로 바꾸고 altitude-only는 속도를 올리지 않도록 했다. 과거3D 보고서/raw/고정기준은 불변이다. READY Gate/ABORT latch/기존Controller dry-run/독립집계 Entry CLI를 추가했다. 마지막정상state를 재사용하지 않으며 첫invalid 이후 정상센서가돌아와도정상명령은생성되지않는다. 실제CARLA/actuator연결없이M1의전제동값과같은후보만생성한다.

신규36개 최초PASS, 추가예외/연속결측/재시작3개 포함 Windows267/267(4.186s), WSL267/267(20.458s) PASS. 공유provider 변경에 따른 새Shadow요약의3D 오인 명칭을차원중립키로바꾸고1개회귀추가: **최종 Windows268/268(4.955s), 신규40개 PASS**. 과거출력JSON은수정하지않았다.

최종WSL268 명령은 자동승인검토가 `Selected model is at capacity`로 실행전거부했다. WSL/프로젝트 테스트FAIL이 아니며 **NOT_RUN**, 재시도/우회실행0. WSL267 결과는그때코드의PASS로만기록했다. 실제CARLA 접속·주행0, 설치·Notion수정0, C0 commit/push0. 다음은코드변경없이WSL최종268회귀확인1개다. [구현 보고](M2_C0_READINESS_2026-09-17.md), [작은 검증 증거](M2_C0_OFFLINE_EVIDENCE_2026-09-17.json).


## 2026-09-17 C0 checkpoint 및 C1 첫 실제 N0 FAIL

C0 후속 WSL268/268 PASS(19.534s) 확인, 관련16파일 c783acb 정상FFpush. C1 연결3파일+테스트1파일 구현. 테스트 대역 import/필드누락2건 보존 후 Windows/WSL282 PASS. 최초 sensor closed-loop1회 INITIALIZING1/READY880/invalid0, 센서 명령 재계산 차이0. 종점정지 자체는 관측됐지만 C1 종료·평가로그의 hint누락으로18m에 진행률이 고정돼 capture예산초과 FAIL. 에이전트 SIGINT는 cleanup 이후 evidence검사에 도착해 outerJSON 미생성. cleanup/독립복원 PASS. 실제시험 후 코드수정/재시도0, C1 commit/push0. 상세 docs/M2_C1_FIRST_RUN_2026-09-17.md.


## 2026-09-17 마지막 작업: C1 termination/evidence recovery 미완료 및 종료 정리

센서 hint는 C0 control.hint 재사용, GT hint 별도 유지, capture budget controlled FAIL, post-processing KeyboardInterrupt 및 top JSON 저장 보완. 새8개 포함 Windows290실행/285PASS/5FAIL(정확한0 기대1,JSON tuple/list4) 후 사용자 중지 원칙에 따라 코드 수정/재시험0, WSL/replay NOT_RUN. 실제CARLA 재주행/API접속0. 최초FAIL원본 등472개 hash일치,450PNG/inventory보존. CARLA26344 정상창닫기exit0/감시10420exit0, WSL이미Stopped. 종료 신원검사 시각 정밀도·날짜자료형2차단은 읽기 진단 후원래Ticks일치로 해소했으며 강제종료없음. commit/push/삭제/Notion없음. 다음1개: 현재 recovery 실패/미검증 지점부터 재개한다. 실제 C1 retry는 아직 수행하지 않는다. 상세 docs/M2_C1_RECOVERY_2026-09-17.md.

### 2026-09-17 C1 recovery 후속: 회귀 PASS, 추가 replay probe 미완료

- 기존5실패를 tests/test_m2_recovery.py의 목표속도 기대값 및 JSON-aware 전체 비교로만 수정. production/설정56파일 해시 불변.
- 실패5/5 → recovery8/8 → Windows290/290 → WSL Ubuntu22.04.5/Python3.10.12 290/290 순차 PASS(exit0).
- 최초 raw replay PASS: sensor progress89.760490m,segment44,endpoint0.248093m,target0,20cycle 정지,426cycle 종료. 최초 실제 FAIL을 PASS로 소급하지 않음.
- 추가 GT hint probe도426cycle 종료 및 sensor control trace 동일. 그러나 새 보조 검증35행의 tuple/list 직접 비교에서 AssertionError(exit1). 후속 capture 종료/persistence probe assertion 미실행. 자동 수정·재실행 없이 중지했다.
- 원본 보호472파일 SHA256 불일치0, 실제 CARLA 실행/접속0, retry NOT_RUN, commit/push/Notion0.
- 자료: results/m2/m2c1-recovery-20260917-02 및 docs/M2_C1_RECOVERY_2026-09-17.md 후속 절.
- 다음1개: 추가 replay 보조 검증의 직렬화 비교 오류와 미검증 assertion부터 재개한다. 실제 C1 retry는 아직 수행하지 않는다.

### 2026-09-17 C1 recovery 최종 후속: 오프라인 검증 완료

- 보조 probe의 tuple/list 비교를 JSON 정규화 전체 비교로 수정. 과거 실패 probe/로그는 남기고 새 결과03 디렉터리에 분리. production/설정/기존 테스트75파일 해시 불변.
- probe PASS → recovery8/8 → Windows290/290 → WSL290/290 PASS(exit0).
- raw replay426cycle/20cycle 정지/progress89.760490m. GT hint399회 교란에도 sensor trace/종료 동일. 종료 후 capture 호출0. 원본 종료 프레임까지223PNG/105,422,026bytes로200MiB 이내.
- top-level JSON 생성·parse·전체 비교 PASS. 최초 cleanup/독립 before-after 복원 결과를 출처와 함께 기록. 신규 실제 cleanup/촬영 검증으로 표현하지 않음.
- 최초 FAIL 보호472개 해시 일치. actual CARLA 접속/재주행0, retry NOT_RUN, commit/push/Notion0.
- 상태: M2-C1 first run FAIL preserved; termination/evidence recovery offline validated; retry NOT_RUN.
- 다음1개: M2-C1 최초 FAIL의 termination/evidence 복구 결과를 검토한 뒤, 동일 N0 조건의 C1 retry1회를 수행한다.

### 2026-09-17 M2-C1 N0 retry01 — 실제 실행 PASS / 사후 종합 확인 미완료

- recovery working tree 그대로 실제 sensor closed-loop1회, Windows/WSL290 PASS 기록 및 최초472해시 보존 확인 후 실행. 코드/설정 변경0, GT fallback0.
- runtime FIRST_RUN_PASS/exit0, sensor progress89.760490m,426cycle에서20cycle정지 종료. READY425/426,invalid0,GT종점0.248093m/속도0/충돌0.223PNG/inventory일치/105,133,083bytes,cleanup·복원PASS.
- 보조 사후 분석 exact float 비교가 Windows재계산/WSL저장값의 최대2.78e-16 차이로 실패. 판정항목은동일. 수정·재실행 없이1차진단후중지.
- 기존20cycle정지PASS와정지샘플관측span0.95s를구별. 연속≥1s를확인했다고표현하지않음. 종합FAIL/POSTRUN_VERIFICATION_INCOMPLETE,rawPASS는그대로보존.
- 신규보고 docs/M2_C1_RETRY01_2026-09-17.md. 결과 results/m2/m2c1-20260917-N0-retry01, 진단은별도 -audit 폴더. 추가주행/commit/push/Notion0.
- 다음1개: 사후 수치 비교 오류와20주기정지/연속1초실측의판정차이를검토한다. 추가주행·코드수정은아직수행하지않는다.

### 2026-09-17 C1 validation semantics: 오프라인 보완

- 기존 raw와 합산 경로를 비교: Windows 기본 합산은 최대2.78e-16 차이, 순차 누적은 WSL 저장값과 exact. WSL 기본/순차 재계산 모두 exact. 로그 값 변조가 아님을 확인했다.
- 비교 helper: 명시된 물리 지표 float만 abs1e-15/rel1e-14, frame/status/failure kind/배열 구조는 exact. 첫 Windows 후처리에서 재계산 progress exact 비교 FAIL(최대4.26e-14m)을 기록한 뒤 progress에만 abs1e-13m 적용. 이전 실패 디렉터리 보존.
- StopDuration 후보 구현: timestamp 차이≥1.0s, 조건 이탈 reset, 누락 frame 연속성 중단/역행·NaN 거부. 실제 live C1 종료 전환은 아직 미적용.
- 신규20/20, Windows310/310(5.840s), WSL310/310(25.831s), 양쪽 raw 후처리/legacy replay PASS.
- retry01의20샘플은0.9500000141561031s. 이후 raw 없음. 원본 runtime PASS/assessment FAIL을 그대로 보존하고 연속1초 PASS로 소급하지 않았다.
- 실제 CARLA 접속·재주행/commit/push/Notion0. 상세 docs/M2_C1_VALIDATION_SEMANTICS_2026-09-17.md.
- 다음1개: elapsed-time 후보를 M2-C 센서 종료와 독립 GT 평가에 연결하는 최소 범위를 검토한다. 실제 재주행은 하지 않는다.


### 2026-09-17 C1 stop-duration integration

사용자 승인에 따라 sensor 종료와 독립 GT 평가를 elapsed≥1초로 연결했다. sample 수는 진단이고 정지 이탈/비유효 상태는 hold를 reset한다. 시간 ULP 허용(최대1ps)만 적용. M1 평가 및 Controller/Localization/Route/힌트/예산 불변.

신규12개 포함32/32 → recovery22/22 → Windows322/322 → WSL collection322/322 PASS, 모두exit0. retry01 sensor/GT20샘플·0.9500000141561031초는 새 stop-duration FAIL. 과거 결과는 수정하지 않고 별도 JSON에 재평가. 보호720개 해시 일치, CARLA 접속/재주행/commit/push/Notion0. 상세 M2_C1_STOP_DURATION_INTEGRATION_2026-09-17.md.

다음1개: 통합 결과 검토 후 동일 N0 실제 C1 retry1회 범위 승인.


종료 전 후속 확인: 기존 서버 감시 로그에 PID23632 EXIT_OBSERVED가 추가됨. 이전101바이트 해시가 현재 로그 prefix와 정확히 일치한다. 최종 보호719/720 동일+감시로그1개 append, 최초 FAIL472개 및 실제 retry 원본 불변. 종료 주체/원인 미확정, 이번 작업 서버 조작0. 오프라인 회귀 결과와 분리해 기록한다.


### 2026-09-17 C1 N0 retry02 — elapsed-time 실제 검증 PASS

Windows/WSL322/322재확인후C1관련17파일만77c3523checkpoint/normalFFpush. sandboxHTTPS helper조회실패는승인된Git실행권한으로읽기조회성공,설치·설정변경없음. 기존unrelated/과거FAIL·run원본제외.

기존고정launcher서버1회PID16000,초기Town10HD_Opt에서기존APIload1회Town02준비. 이후코드변경없이retry02정확히1회. 센서제어427cycle,READY426/invalid0,progress89.760490/segment44. sensor/GT독립21샘플·1.0000000149011612초. runtimeFIRST_RUN_PASS/exit0,별도원본재계산RETRY_PASS/failure_kind=null.

speedMAE0.394493,lateralRMSE0.001289,endpoint0.248093,finalspeed0,collision0. PNG223/105231063bytes/목록일치,topJSON/cleanup/복원PASS,actor0,Town02async/rendered. 종료이후촬영frame0,기존finaldrain호출추가bytes0. 최초FAIL472/retry01원본236파일해시일치. 실제추가주행/실행코드수정/결과commit·push/Notion0. 서버종료원인추정안함. 상세M2_C1_RETRY02_2026-09-17.md.

M2-C1 N0 retry02 PASS with elapsed-time stop validation; repeated validation NOT_RUN

다음1개: retry02결과를검토하고동일N0반복검증범위를결정한다.


### 2026-09-17 M2-C2 N0 반복 센서 폐루프 검증 3/3 PASS

R1 retry02 원본235개 및 상세/평가/manifest 보존. HEAD77c3523을 유지해 동일 코드 조건을 명확히 했으며 결과용 commit/push는 생략했다. 기존 서버16000 재사용, Town02/async/rendered/actor0 확인 후 R2를1회 실행했다. 독립 판정PASS·콜백정리·복원·새 초기화 확인 후 R3도1회 실행해PASS. 추가시험0,코드수정0,Notion0.

각INITIALIZING1/READY426/invalid0/GTfallback0,427cycle,progress89.760490/segment44. Sensor/GT각1.0000000149011612초. 순항MAE0.394492799,횡RMSE0.001288763,종점0.248092725,속도0,충돌0. 각PNG223/목록일치/예산이내/JSON/cleanup/복원PASS,actor0. 독립Python과새센서ID,R2after→R3before동일snapshot으로상태유출미관찰.

min/mean/max/표준편차를계산했고핵심주행지표는세run동일했다. N0고정조건반복성만의미하며현실센서강건성으로일반화하지않는다. 최초FAIL/retry01FAIL/R1PASS과거원본유지. 상세M2_C2_N0_REPEATED_VALIDATION_2026-09-17.md,경량M2_C2_N0_SUMMARY_2026-09-17.json.

최종: M2-C2 N0 sensor closed-loop repeated validation 3/3 PASS.
다음1개: 결과검토후다음센서폐루프검증범위하나결정. ±편차/N1/fault/Ctrl+C 자동진행없음.


## 2026-09-17 — M2-C3 N0 초기 횡편차 복구

# 최신 상태 — M2-C3 N0 ±0.5m 복구 2/2 PASS (2026-09-17)

**M2-C3 N0 ±0.5m sensor closed-loop recovery 2/2 PASS**

- C2 경량5파일 checkpoint1940813 / normal FF push 완료. C2 checkpoint의 실행코드는77c3523과 동일.
- offset0 고정 진입점을 기존 spawn-offset 기능에 최소 연결한 뒤 관련38/Windows326/WSL326 PASS. Controller/Route/Localization/평가/센서설정 불변. 두 실제run 동일 코드,각1회PASS/exit0,재시도0.
- 실제 GT와 sensor 초기 ±0.5m를 별도 확인. 5초 이내 band 진입/연속1초 이상/완주까지 유지. sensor·GT 독립 정지≥1초,충돌0,저장·cleanup·복원PASS,잔존actor0.
- C3 변경/결과 미commit·미push. 최초FAIL/retry01/C2 원본해시 보존. N1/N2/fault/Ctrl+C/곡선/Notion0. M2 전체완료 아님.
- [상세 비교·수치](M2_C3_N0_OFFSET_VALIDATION_2026-09-17.md). 다음1개: C3 결과를 검토하고 N1 진입 전 위험과 다음 검증 범위를 결정한다.


실제 GT 복구 시각: +0.5m=1.850000028s, -0.5m=1.850000028s; 내부 기준,공식 수업 기준 아님. Route를 옮기지 않고 spawn만 법선방향 이동했다. 새 실제 실행은 총2회이며 추가시험 없이 중지했다.


## 2026-09-17 — C3 checkpoint와 팀원용 중간 milestone 안내

C3 승인 후 관련9파일만 `aeed1e0c351b356d04559e85859a25e681fc2c8f`로 commit/push했다. 기존 unrelated 변경은 제외하고 Windows/WSL326/326 PASS 당시 코드/테스트 hash와 현재 상태가 같음을 확인했다. 이번 작업은 테스트·CARLA·WSL 재실행,코드/테스트 변경,Notion수정 없이 기록만 수행했다.

README와 docs/00_START_HERE~06_TEAM_WORKFLOW를 추가/정리했다. M1 GT → 조교 면담/팀 Sensor-first 결정 → M2 Shadow/잡음Gate → C1 FAIL/복구/정지 의미 → retry02 → C2 정상3/3 → C3 편차2/2의 이유와 근거를 연결했다. GT의 평가 역할과 기존 중단 감독을 함께 명시하며 M2전체 완료·현실정확도·N1 폐루프 성공을 주장하지 않는다.

원본 상세 문서·과거 FAIL/PASS는 수정하지 않았다. GitHub에서 접근 가능한 tracked 보고서만 안내 링크로 사용하고,로컬 C1 개별 보고서 및 raw 증거는 임의 추가하지 않았다. 신규 clone의 실제 실행에는 로컬 Entry/충돌 증거가 필요하다는 제약과 미확정 팀 리뷰/권한/원본백업 규칙을 남겼다.

다음 기술 검증은 N1 synthetic noise/offset0 sensor closed-loop1회이며 NOT_RUN이다. 현재 N0 고정 경로의 최소 연결·회귀 범위는 다음에 검토한다. 이번 안내문서는 별도 `Add team onboarding and M2 progress guide` commit으로 보존한다.


## 2026-09-17 — C4 N1 최초 센서 폐루프1회

# 최신 상태 — M2-C4 N1 최초 센서 폐루프 (2026-09-17)

**M2-C4 first N1 synthetic-noise sensor closed-loop run PASS; repeated N1 validation NOT_RUN**

- N1 canonical B2 설정·holdout Gate 재확인,seed2042는C2와동일. profile전달/허용목록/표기만최소연결,Windows/WSL333/333 PASS.
- actual1회/exit0,INITIALIZING1/READY434/invalid0/GTfallback0. 순항MAE0.396179m/s,횡RMSE0.001206m,종점0.249077m,충돌0.
- Sensor정지1.000000015s/GT1.350000020s,PNG227/107705888bytes,저장·cleanup·복원PASS,잔존actor0.
- 보조역사해시검사는승인된m2_readiness profile변경1건으로FAIL. 원본검사를보존하고읽기대조로raw증거불변/실행후코드불변을확인. [상세](M2_C4_N1_FIRST_RUN_2026-09-17.md).
- N1한번의가능성확인뿐이며반복/heading잡음/실제fault/Ctrl+C/곡선미검증. M2전체완료아님. commit/push/Notion0.


N0대비noise만변경했다. 기존고정Gate/Controller/Localization/정지/복원알고리즘불변. 보조audit FAIL을수정하거나재실행하지않고별도근거로승인된코드변경과raw보존을구분했다. 다음은결과검토이며반복/N1편차/N2/fault/Ctrl+C는실행하지않았다.


## 2026-09-17 C4 checkpoint / C5 준비



과거 보호목록은 raw 증거와 live source/config가 섞여 있었다. 승인된 m2_readiness.py의 N0/N1 허용목록 변경을 raw 손상처럼 판정한 것이 직접 원인이다. 기존 digest를 바꾸지 않고 2,120개 증거와 7개 개발 파일을 분리했다. 증거 변경 0; 개발 파일의 과거 차이는 Git diff로 보고하며, 테스트 후 실행 코드 해시는 별도로 동결한다. 소스 변경 검사를 없애지 않는다.

새 scripts/evidence_scope.py는 unknown 경로도 보호하고, raw 누락/변경 또는 실행 후 코드 변경이면 실패한다. scripts/assess_m2_n1.py는 C4 사후 판정을 그대로 재사용하며 이 분리를 적용한다. C4 원본 audit는 덮어쓰지 않는다.

## Seed 전달 준비

기존 진입점/adapter/metrics에 있던 seed 2042 고정을 기본값 2042인 명시적 인자로 전달한다. CLI --seed → condition/noise_spec → GNSS/IMU attributes → 평가 metadata로 이어진다. seed 외 noise amplitude, estimator, Controller, Route, elapsed stop, READY/ABORT 및 고정 Gate는 변경하지 않는다. 전체 주행 함수와 주요 알고리즘의 AST/본문 불변을 확인했다.

R1=C4 seed2042, R2=3042, R3=4042를 실행 전에 확정한다. R2 실패 시 R3는 NOT_RUN. 실제 R2/R3 결과는 이 checkpoint에 포함하지 않는다. 현재 준비 시점 R2/R3 NOT_RUN.

## 오프라인 회귀

- audit 및 profile/seed: 13/13 PASS
- Windows Python 3.12.14: 339/339 PASS, 5.170초, exit0
- WSL Ubuntu22.04.5 Python3.10.12: 339/339 PASS, 28.876초, exit0
- C4 canonical B2 N1 definition 및 frozen Gate 불변
- 모든 원본 digest 보존, 새로운 보호 구분만 생성

C4 상세 보고/경량 summary/239파일 manifest를 보존한다. PNG/raw 로그는 Git에 넣지 않는다. 다른 기존 modified/untracked는 제외한다.

## 2026-09-17 C5 실제 실행 전 차단

C4 checkpoint8fa8e16 push성공. R2 seed3042준비snapshot이sync=true/delta=.05로기존시작검사에서차단됐다. R2/R3주행0/NOT_RUN. C4종료false/null기록과다르나변경주체미확정. 설정/코드자동수정·재실행하지않음. [전체보고](M2_C5_N1_BLOCKED_2026-09-17.md).

## 2026-09-17 15:35:53 재개 요청 후 재확인

기존 audit 수정/checkpoint/339회귀를 중복 수행하지 않고 테스트 코드 hash와 원본2,120개 불변을 확인했다. main/local/remote는8fa8e16으로일치,staged0. 읽기전용API1회에서Town02/actor0이나sync=true,delta=.05,rendered 상태가 유지되어 기존 validate_snapshot에서exit1로차단됐다. R2 seed3042/R3 seed4042는여전히NOT_RUN,추가실제주행0. 코드·설정·서버변경0,추가commit/push/Notion0. 변경 주체는 미확정이다.

동기20Hz는 실제주행 운영조건이며 시작전비동기baseline검사와 구분한다. 시작검사를 제거하거나 임의로baseline을 덮어쓰지 않았다. 새snapshot: results/m2/m2c5-20260917-N1-audit/preflight-R2-resume02.json, 판정: resume02-result.json. 이전차단결과는수정하지않았다. 실제측정없으므로R2/R3성능과N0 3회vsN1 3회통계는미확보.

## 2026-09-17 C5 R3 fresh-session isolated run

사용자가 승인한 R2 PASS 이후 R3 전용 세션 검증. SessionObserver에 snapshot identifier(episode ID 아님), frame, simulation timestamp 3필드만 추가했다. 신규3/3, Windows/WSL342/342 PASS 후 기존 launcher로 PID29180 1회 시작. fresh Town10HD_Opt/async/null/rendered/actor0에서 기존 explicit Town02 load 1회, 독립 관측/preflight PASS, N1 seed4042 주행 정확히1회.

R3 runtime FIRST_RUN_PASS(exit0): Sensor 제어429회, invalid0,GT fallback0,collision0,progress89.763862829m,Sensor/GT stop1.000000015s/1.050000016s. PNG225/inventory225,107,143,770bytes,top-level JSON·cleanup·복원 PASS. 다만 기존 사후 감사(exit1) 39항목 중 final_drain_no_extra_bytes FAIL. 마지막 cycle capture_bytes106,663,293과 최종합 차이480,477bytes는 종료 frame8100 이미지1장과 일치. 종료 frame 이후 이미지0/손상·누락0. finalizer에서 큐의 완료이미지를 저장한 뒤 cycle byte기록은 갱신하지 않는 경로를 확인했다. 검사를 완화하거나 코드를 수정하지 않았고 C5 3/3 최종 확정은 보류했다.

사후 독립 Town02/async/null/rendered/actor0 확인 후 전용 서버 정상창닫기. launcher가22:28:08.6098650KST exit0 확인,포트2000~2002 해제. shutdown 보조기록의 Process.ExitTime null 오류도 원본보존하고 launcher receipt로 종료 확인. 서버 종료 후 CARLA 접속0. R1/R2/R3 비교·기술통계는 별도 보고서에 기록하며 세 독립 서버 세션/현실 GNSS/heading noise 강건성으로 일반화하지 않는다.

반복 unexpected sync, in-place recovery 불일치, PID11004 UI hang와 사용자의21:07수동종료는 성능 FAIL과 분리한 원인미확정 session incident다. 이후 fresh-session-per-run 운영을 적용했다. 이전 FAIL/BLOCKED 원본 유지,추가 주행0,commit/push/Notion0. [상세 보고](M2_C5_R3_ISOLATED_2026-09-17.md). 다음 행동1개: final-drain byte 집계/감사 의미를 검토한다.


## 2026-09-17 C5 R3 final-capture semantics / offline re-audit

원본 capture_bytes는 마지막 control cycle의 filesystem 합계이며 별도 최종 누적 counter가 없었음을 확인했다. row/sample flush → cycle save_images/합계 → sensor termination → close → final drain 순서에서 마지막 frame8100 PNG480,477bytes가 cycle합에 반영되지 않았다. 원본106,663,293bytes와 최종107,143,770bytes의 차이가 정확히 일치한다.

저장 완료 commit별 장부와 final drain 후 최종byte/count를 추가하고 PNG/inventory/장부/최종합 및200MiB 검사를 유지했다. cycle==final 비교를 올바른 시점의 final comparison으로 교체했다. 신규15/15,관련72/72,Windows/WSL357/357 PASS(exit0). 실제CARLA0.

원본R3 runtime FIRST_RUN_PASS,최초audit FAIL,237개raw 및기존보고서보존. 보호267개와과거evidence2,359개hash불변. 재감사48/48 PASS: PNG/inventory225/225,107,143,770bytes,종료이후frame0. 당시livecounter는NOT_RECORDED이므로재구성장부임을명시했다. C5 distinct seeds2042/3042/4042 3/3 PASS 확정.28지표통계불변. 새finalizer의실제CARLA검증은NOT_RUN,과거run의소급코드검증주장없음. session incident 원인미확정은별도유지.

[별도 재감사 보고](M2_C5_FINAL_CAPTURE_REAUDIT_2026-09-17.md). commit/push/Notion0,다음행동은C5 checkpoint범위검토1개.

## 2026-09-21 C5 선별 checkpoint 보존

9/17 이후 별도 개발·실행 결과 없이 당시 코드/테스트87개 해시와 기존15/72/357/357 PASS 및재감사48/48 PASS 기록을 확인했다. 새 테스트·WSL·CARLA·Notion은 실행하지 않았다. 기존 증거2,359개/R3보호267개 해시불변을 확인했다.

관측 metadata와final capture 코드/테스트9개를 `bcfedb58bdf5084ad43fbb1ba03c2b6daa27a916` (`Fix final capture accounting and session observation metadata`)로 commit/정상push했다. 주행알고리즘·Localization·Route·합격기준 변경0. 두 번째 checkpoint는 C5 문서/경량 증거14개로 분리한다. raw/자동기록/과거unrelated 파일은 제외·원본보존한다. R3 runtime PASS/최초audit FAIL/corrected PASS, 새counter actual CARLA NOT_RUN 및원인미확정session incident를 유지한다. 상세 목록·증거·후보분류: [checkpoint 기록](M2_C5_CHECKPOINT_2026-09-21.md).

현재 C5 세 seed3/3 PASS이나 M2 전체완료는 미확정. 다음 행동1개는 M2 완료 기준 검토 및 추가 검증 필요 여부 결정이다. 필수후보(dropout/stale,Ctrl+C/lifecycle,새counter 실제검증)와선택(N1편차),현재범위불필요(곡선)를 제안했으며 실제시험을 승인·수행한 것은 아니다.


## 2026-09-21 — C6 실제 availability loss 1회 PASS

C5 checkpoint 승인 후 사용자가 M2 마지막 실제 검증을 단일 sensor availability loss로 제한했다. 기존 정상 drive를 유지하고 시험용 GNSS packet 경계/drop 및 고정제동 관측 harness를 추가했다. 사전 계획 고정→신규12/12→Windows/WSL369/369 PASS→fresh session1회→기존 Town02 load1회→실제1회 순서로 진행했다.

m2c6-20260921-sensor-dropout-abort-01: READY99회 후 cycle101/frame25046 GNSS 입력1개 차단, 동일cycle MISSING_MEASUREMENT/INVALID→ABORT. runtime ABORTED / test PASS18/18. throttle0/brake1/steer0 실제적용 확인,GT정지1.0000000149011612s,최종0m/s,충돌0. live final counter/ledger/inventory/PNG73장·33,537,084bytes 일치. cleanup/복원/독립post PASS,PID25964 10:36:23KST 정상종료exit0/포트해제. 과거원본2359개/R3증거267개/unrelated52개 불변.

정상 완주 evaluation 및 정상 Localization Gate의 미충족 표기는 보존하고 기대 ABORT의 별도 사전 안전기준으로 판정했다. 새 live counter 실제PASS는C6부터이며 C5 과거NOT_RUN을 수정하지 않는다. 추가실험/commit/push/Notion0. M2 완료는 사용자 검토 대기. 상세 docs/M2_C6_SENSOR_LOSS_2026-09-21.md.


## 2026-09-21 — C6 checkpoint 및 M2 공식 마감

사용자가 C6 PASS를 승인하고 M2의 현재정의범위 COMPLETE를 확정했다. runtime ABORTED는 의도한 sensor-loss safety path,test판정은PASS로유지한다. C6코드/테스트4파일을 a3886e6d486098a5e6228e2e9bd2fc66080f199d로선별commit/정상push;핵심Localization/Controller/Route/센서모델/합격기준은그대로다. 기존12/12·Windows/WSL369/369로그와코드hash를확인했으며 이번마감새테스트/주행/WSL0.

공식 docs/M2_COMPLETE_2026-09-21.md와 C6경량결과/87파일manifest,상태문서를 별도결과checkpoint로보존한다. 과거최초C1/retry01/R3audit FAIL,PID11004 incident,unrelated52파일은보존. Gitcheckpoint완료후Notion에공식반영하고재조회한다. M3는구현하지않고최소범위설계검토만다음작업으로둔다.

## 2026-09-21 — 별도 Curve Smoke 준비 실패, M2 완료 유지

사용자 승인 별도 Town04 곡선 시범시험. 최소 지도guard 선택/정적후보조사/harness 추가,신규7 및 Windows/WSL376 PASS. 실제lane centerline108후보에서 road45 lane-4/127.578m/27.568도 선택. freshPID7260,explicitTown04load1회,baseline/preflightPASS.

실행진입1회가 prepare에서 Route map mismatch로FAIL. 차량생성0/제어0/PNG0. get_waypoint 왕복조회 첫불일치0.315054m>기존0.15m,동일road/lane/폭/비junction. 61점중34점 불일치,대부분종방향차이. Controller/Localization/실제곡선추종성능은미검증. 실패후기준완화/코드수정/재주행0. cleanup/독립복원PASS,Town04/async/null/rendered/actor0,server정상exit0/포트0. 결과원본/정적상단뷰/해시보존,상세 docs/CURVE_SMOKE_RESULT_2026-09-21.md. M2 COMPLETE 유지,commit/push/Notion0. 다음은 준비검사의정적지도정합성결과검토1개.

## 2026-09-21 22:23 KST — canonical preflight 및 Town04 실제곡선1회 PASS

사용자 승인으로 기존 road45/lane-4/s380..500/61점 원본을 그대로 사용했다. 정적 route-map 검사를 같은 road/lane/s의 XODR 중심선과 비교하도록 최소 수정하고, 기존 위치0.15m/폭0.05m를 유지했다. nearest 역조회 along/cross 차이는 진단으로 남겼다. Controller/Localization/Route tracking/lookahead/gains/stop/센서 설정 불변. 신규22+기존curve7=29/29,관련143/143,Windows/WSL398/398 PASS. WSL 최초 E_ACCESSDENIED는 실행전권한차단이며 승인호출PASS. 설치map offline Town02 46/Town04 61점 및오류변형거부 확인.

fresh PID26020 → Town10HD_Opt async → explicitTown04 load1회 → 독립async/null/rendered/actor0 → curve-20260921-Town04-N0-02 정확히1회. READY564/INITIALIZING1/INVALID0/GTfallback0,127.329652m(segment59)까지진행,endpoint0.248094m/finalspeed0.000141449m/s,Sensor/GT연속정지각1.000000015s. 순항MAE0.392691m/s,lateralRMSE0.017424m/max0.025765m,충돌0. 292PNG/125,533,392bytes live counter/ledger/inventory/files일치PASS. cleanup/독립복원PASS,raw/resultJSON보존. 마지막 control16504/이미지16503(10Hz촬영),종료후stray0. 최초camera간격3frame1회 이후2frame290회도기록.

서버숨김창으로 CloseMainWindow=false가나와 PID소유UnrealWindow에 WM_CLOSE 정상종료메시지전송;force종료없음/22:22:09 exit0/포트0. 실제주행추가0. 기존curve원본20해시불변,실행source96해시불변,unrelated보존. 기존첫FAIL을덮어쓰지않고 docs/CURVE_SMOKE_RETRY_2026-09-21.md에별도기록. M2 COMPLETE유지,M3미착수,commit/push/Notion0. 다음은이번결과와검사변경검토1개.

## 2026-09-21 — 사용자 승인 Curve Smoke PASS checkpoint

M2 COMPLETE를 유지하고 별도 Town04 mild curve 실제1회 PASS를 사용자 승인 상태로 확정했다. 최초preflight FAIL/control0/NOT_RUN → along-track 분석 → canonical road/lane/s 검사 → 별도retry PASS 이력을 모두 보존한다. 현재source96개/기존22·29·143·Windows/WSL398 PASS로그를 확인한 뒤 curve 코드·테스트9개를 1aa201d77878f09cd1e6db50ce6437792675b568로commit/정상push했다. staged check에서 test_curve_smoke.py 마지막빈줄1개를 정리했고 AST동일/전후hash를 기록했다. 새 테스트·CARLA·WSL기동0.

두 번째결과checkpoint에는 다섯curve보고서와 checkpoint요약,정적route/CSV/SVG/경량JSON·해시,상태/온보딩갱신만선별한다. 최초FAIL·M2원본·292PNG/raw로그·unrelated는변경하지않는다. M2보호2,452개/curve323개hash확인. 최종상태 CURVE SMOKE PASS — actual CARLA curved-road closed-loop validation completed once. 일반곡선전체검증은아니며 sharper/repeated/N1 curve/intersection/roundabout 미검증. 다음은M3최소설계검토이고구현은시작하지않는다. Notion수정0.

## 2026-09-21 — M3 목표 확장 및 설계 문서 갱신

시작 branch main / HEAD 5510e41623f5b45f8ba08700232763c024642f16, staged0. 사용자가 전방 신호/앞차 중심의 앞선 설계를 도시형 최종 Route에 맞춰 확장했다. 회전 준비용 인접 1개 차선변경·좌/우회전·moderate traffic은 Core, 단일 차선 roundabout은 Strong Goal, 높은 밀도·복잡한 gap 상호작용은 Stretch로 구분했다.

기존 GNSS+IMU + 전방 RGB + 전/좌/우/후방 Radar를 Planned 기본 방향으로 기록했다. M3-A~G는 전방 검증과 측후방 Shadow/차선변경을 순서대로 배치한다. 범용 객체 프레임워크는 추가하지 않으며 관측 부재/실패·원 시각/출처·차선 관계·GT 평가 분리를 설계했다. 기존 정적 Route만으로 차선변경/회전 경로가 자동 생성되지 않는다는 연결 과제도 명시했다.

README/온보딩/현재 목표·상태/다음 작업과 [새 M3 설계](M3_SCOPE_MULTI_RADAR_2026-09-21.md), 결정 기록만 갱신했다. 모델·센서 사양·지연·gap/TTC·밀도·반복수는 미정이고 Side RGB/LiDAR는 근거 후 재검토다. M2 완료와 curve 실제1회 PASS 및 과거 FAIL/PASS는 변경하지 않았다. 코드·CARLA/API·센서 생성·설치·학습·새 테스트·WSL·Notion 작업은 하지 않았다. 다음 실제 구현 후보는 M3-A 관측/WorldState 계약의 오프라인 기반 하나이며 후속 승인 전이다.

문서 검토: 대상 Markdown10개 내 상대경로167개 존재 및 코드 fence 균형 확인, diff whitespace 검사 통과. 코드/설정/테스트/스크립트와 작업 전 unrelated를 포함한146파일 SHA256 불변 확인. 기존398/398은 과거 시험이며 이번에는 새 테스트를 실행하지 않았다. unrelated 일일기록/51개 untracked와 raw evidence는 선별 대상에서 제외한다.

## 2026-09-21 — M3-A 관측 계약 / WorldState 오프라인 기반

main/73c7a2adfe1db4796d718c06d1c1e763064c1a00에서 사용자 첨부 구현 요청에 따라 시작했다. 시작 local/remote main 일치, staged0, 기존 unrelated modified1/untracked52를 확인하고 보존했다. 새 m3_world.py는 기존 WorldState 하위 타입과 조립 함수를 제공하며 출처·원 측정 시각·coverage·차선별 앞뒤옆·gap/속도 부호를 검사한다. 필수 실패는 예외로 차단하고 UNKNOWN 신호는 기존 Behavior의 보수적 정지 판단에 남긴다. 기존 types/Behavior/Localization/Controller/Route/runner는 변경하지 않았다.

신규 초기48 PASS 후 교차slot 시계 모순과 GT 입력/import 경계 검토를 추가했고 최종50/50 PASS. 관련187/187, Windows3.12.14 전체448/448, WSL Ubuntu22.04.5/Python3.10.12 전체448/448 PASS(exit0). 실제 RGB/Radar/GT 생산자 연결은 미구현이고 CARLA/API/센서생성/모델설치/주행0. M2 및 곡선 성공 이력은 유지한다. [결과](M3_A_OFFLINE_2026-09-21.md), 로그 results/m3/m3a-offline-20260921/. 이번 변경은 미stage/미commit/미push이며 Notion 수정0이다.

## 2026-09-22 — M3-B0 Front RGB/Radar Shadow 설계

main/local/remote c413a3cfe9a961dfcb1e560394dc26f4fb7c1960와 staged0에서 읽기 검토했다. M3-A 오프라인 PASS는 유지한다. 기존 chase RGB와 전방 인지 카메라를 분리하고, Front만 대상으로 장착/spec 후보·좌표/원 측정 계약·검출/association·gap/radial 변환·시간/GT 경계·Shadow 시나리오/지표를 정리했다. CARLA0.9.16 공식 Radar 소스의 속도 부호와 GPU camera 지연 의미도 읽었다. 기존 결과에 ego box/roof 정적 치수가 없어 mount는 조건부 추천이다.

기존 adapter의 타 차량/신호 거부 및 M2 current-frame collector를 그대로 재사용할 수 없는 연결 과제를 명시했다. actual Camera/Radar tolerance NOT_YET_DEFINED, perception NOT_RUN/NOT_IMPLEMENTED. [B0 설계](M3_B0_FRONT_SENSOR_SHADOW_DESIGN_2026-09-22.md)와 NEXT_ACTIONS만 추가/갱신하는 문서 작업이다. 새 테스트/WSL/CARLA/API/센서/모델/코드/Notion/commit/push0. 다음 구현 후보는 독립 raw collector 오프라인 기반 하나이며 후속 승인 전이다.

## 2026-09-22 — M3-B0 checkpoint 및 M3-B1 raw collector 오프라인 구현

승인된 B0 Markdown3개만 b422422e2e8f3cec172ebbbbbb7d97c78b3dafc3로 commit/push하고 local/remote 일치·staged0 확인 후 B1을 구현했다. m3_raw.py와 m3_shadow_collector.py는 원 SENSOR stamp·arrival time·정적 config 참조와 bounded frame pairing을 분리하며 영상저장/인지/GT/WorldState/제어를 하지 않는다. 기존 M1/M2/M3-A 코드는 변경하지 않았다.

신규58 PASS 후 퇴거된 history의 측정 시간순서 검토에서 60 PASS/1 FAIL을 확인했다. high-frame timestamp를 payload와 별도로 보존하는 B1 내부 최소 보완 후 신규61/관련255/Windows509/WSL509 PASS(exit0). 실패/성공 로그는 results/m3/m3b1-offline-20260922/에 각각 보존했다. Actual Front RGB/Radar CARLA collection NOT_RUN, actual perception NOT_RUN/NOT_IMPLEMENTED, actual timing tolerance NOT_YET_DEFINED. 이번 WSL은 오프라인 회귀만이며 CARLA/API/센서생성/모델설치/Notion0. [B1 보고서](M3_B1_SHADOW_COLLECTOR_OFFLINE_2026-09-22.md). B1 변경은 미commit/미push로 사용자 검토 대기, 다음은 M3-B2 실제 연결 사전 계약 검토 하나다.

## 2026-09-22 — M3-B1 checkpoint 승인

사용자 승인 후 기존61/255/509/509 검증 로그·현재 source hash 일치를 확인하고 코드3개를 d2a1bf6081b07330c6d65d95a49dc89be04a3c34로 commit/push했다. B1 문서/상태5개는 별도 checkpoint로 보존한다. unrelated modified1/untracked52와 raw는 제외하며 새 테스트/WSL/CARLA/모델/Notion 작업은 수행하지 않는다. 다음은 B2 실제 센서 연결 전 계약을 문서로 검토하는 단계다.

## 2026-09-22 — M3-B1 checkpoint 완료 및 B2 연결 사전 계약

B1 코드3개 d2a1bf6081b07330c6d65d95a49dc89be04a3c34, 문서/상태5개 dcb2dea33f7af51fa6cf1505873ac9db3a7f6f31를 각각 commit/push했다. 기존 신규61/관련255/Windows509/WSL509 로그와 source hash 일치를 확인했으며 새 테스트·WSL은 실행하지 않았다. 기존 unrelated modified1/untracked52와 raw는 제외했다.

B2는 [연결 사전 계약](M3_B2_ACTUAL_SENSOR_CONNECTION_PREFLIGHT_2026-09-22.md)만 작성했다. B1 lock 범위, 기존 prepare의20 tick, close의stop/destroy/cleanup tick, CARLA0.9.16 stop/unsubscribe 소스를 읽었다. 작은 ingress+단일consumer, clock-domain 분리, partial-start/active callback/seal/drain 경계, 짧은 연속 raw window 및 empty-road bring-up을 추천했다. 실제 API/actor/코드 변경/테스트/모델/Notion0. B2 문서·NEXT_ACTIONS·본 로그 변경만 미commit/미push이며 actual collection NOT_RUN이다. 다음은 callback/ingress/drain 오프라인 경계 구현 하나다.

## 2026-09-22 — B2 설계 checkpoint와 M3-B2A 오프라인 연결 기반

시작 main dcb2dea33f7af51fa6cf1505873ac9db3a7f6f31. 사용자 승인 범위 B2 설계·NEXT_ACTIONS·본 로그3개만 ace8edc8cc6b566780f8e0088e7c5006d0a8d36e로 commit/push했다. local/remote 일치·staged0 확인 후 B2A를 구현했다. unrelated modified1/untracked52는 포함하지 않았다.

새 bridge/ingress/evidence-handoff3모듈과 신규테스트1파일을 추가했다. callback에서 payload credit 예약/immutable 변환, published tick 기반 단일consumer, final frame/late window/active callback Condition 대기, B1 finish 이후 selected writer drain을 검증했다. 실제 writer/PNG/CARLA API/actor/detector/association/모델/GT evaluator/Notion은0회다. 기존 M1/M2/M3-A/B1 source/기대값 변경 없음.

최초 신규60 PASS 후 동시성/종료 경계6개 추가로 최종66/66 PASS(0.043s), 관련255/255 PASS(1.047s), Windows3.12.14 전체575/575 PASS(6.071s), WSL Ubuntu22.04.5/Python3.10.12 전체575/575 PASS(37.363s), 모든 exit0. 실패0이며 순서별 원 로그·source hash는 results/m3/m3b2a-offline-20260922/에 보존한다. 기존 보호149개 및 B1 source/test3개 hash 일치. B2A는 미commit/미push·staged0이다.

최종 M3-B2A callback / ingress / shutdown-drain offline foundation PASS. Actual Front RGB/Radar CARLA collection NOT_RUN, actual timing tolerance NOT_YET_DEFINED. M2 COMPLETE/curve 실제1회 PASS를 변경하지 않는다. [B2A 결과](M3_B2A_SENSOR_INGRESS_DRAIN_OFFLINE_2026-09-22.md). 다음은 B2A 결과를 검토하여 첫 actual empty-road 수집의 운영 계약·adapter 연결 범위를 확정하는 작업 하나다.

## 2026-09-22 — B2A checkpoint 및 B2B 실제 정지 raw 수집 중단

B2A 코드4개 f538f21b1ef496fcfacb0e99dd9a675e1c6b0d76, 문서5개 1dfd2d2450abe8f9628e49c39357b19db72729a9를 각각 commit/push했다. 기존 unrelated modified1/untracked52 제외, main/remote 일치. B2B 신규 adapter/writer/runner/test와 사전 운영 계약을 추가했고 기존 제어/측위/경로/B1/B2A 알고리즘은 변경하지 않았다. 신규23/관련321/Windows598/WSL598 PASS, 모두 exit0 및 source hash 기록 후 실제 시도했다.

13:31:21 KST 전용 PID7560 시작, 최초 Town10HD_Opt async baseline 확인 후 기존 Observer로 explicit Town02 load1회. 13:32:48~51 run m3b2b-20260922-front-empty-01는 정지 prepare에서 Radar frame17892 INVALID_RADAR_DETECTION으로 중단했다. RGB/Radar actor 생성과 각19callbacks/accepted18,18same-frame pairs, staticBGRA2개7,372,800bytes 수신. 거부된 packet의 세부 값은 미기록이므로 근본 원인 미확정. ingress failure 뒤 정상 finish 미완료/진단 callback1개 잔존/final=None 후처리TypeError도 보존했다. actual control cycles0, actual driving NOT_RUN. 실패 후 source 수정/실제재시도0.

actor 제거와 settings/weather/view복원·독립 Town02 async/null/rendered/actor0 확인. Front finalization 실패 때문에 종합cleanup은 PASS로 쓰지 않는다. 서버는 PID 한정 정상 창닫기로13:33:53 exit0/port0. 최초 보조 조회 import 경로 오류(API호출 전)와 수정도 별도 실행관리 이력으로 남겼다. [B2B 상세](M3_B2B_RAW_BRINGUP_2026-09-22.md). 보호149개 및 검증된 B2B sourcehash 불변. B2B는 미commit/미push, Notion0. 다음 행동은 Radar 거부 진단과 failed-ingress 종료/후처리 보존 경계의 오프라인 보완 범위 검토 하나다.

## 2026-09-22 — M3-B2B-R diagnostics / failure finalization offline recovery

사용자 승인 범위에서 Radar 거부 진단, failure-only partial, primary/secondary 오류 분리 및 cleanup 세분화를 구현했다. 최초 B2B 소스/보고서9개 사본과 hash는 별도 results/m3/m3b2br-offline-20260922/before에 보존했으며 새 checkpoint commit은 만들지 않았다. 원본 run의 BLOCKED/제어0/frame17892/각19callback·18accepted/18pair/후처리TypeError를 변경하지 않는다.

공식 Radar.cpp 분석에서 depth≤range가 모든 ray hit에 보장되지 않을 가능성을 확인했으나 과거 offending value가 없어 원인은 미확정이다. validation threshold·packet rejection·사양·queue/window·제어/측위/경로는 유지했다. 최초 신규31개 중30PASS/1ERROR는 fake drive의 run 하위폴더 미생성으로 결과 저장이 막힌 경계였다. 원 로그를 남기고 하위 결과 저장을 독립 보호했다. 최종신규33PASS(0.103s),B2A66/B1 61/M3-A50/B2B23/capture15/coordinates12/localization27/shadow20PASS. Windows631/631(6.638s),WSL631/631(39.296s),모두exit0.

[복구 보고](M3_B2B_RECOVERY_2026-09-22.md). M3-B2B recovery diagnostics and failure-finalization offline foundation PASS; Actual Front RGB/Radar raw collection remains NOT_VERIFIED. 이번 CARLA/API/actor/재주행0,commit/push/Notion0. 다음 행동은 동일 B2B empty-road 진단 재실행1회 승인 여부 결정 하나다.

## 2026-09-22 — B2B diagnostic rerun 1회, raw depth 범위 거부 재현

사용자 승인으로 code/tests checkpoint 41ff4357e1bdc48cd39a7fa83ebcf26d482bc2d6, 첫 BLOCKED/복구 문서 checkpoint 390a974ce89aa0cd01530582b91a6e49bc2ee39a를 선별 commit/push했다. unrelated modified1/untracked52와 raw evidence 제외. 기존 Windows/WSL631 PASS source hash 일치 확인, suite 재실행 없음.

fresh PID15944에서 최초 Town10HD_Opt async baseline → explicit Town02 load1회 → 독립 async/null/rendered/actor0 확인 후 14:06:30~32 KST m3b2b-20260922-front-empty-diagnostic-02를 정확히1회 실행했다. static frame14316/index38/40의 depth60.12261199951172m > range60m가 INVALID_RADAR_DETECTION을 일으켰다. 초과량0.12261199951171875m, 정확한 tuple/source/frame/time을 보존했다. 실제제어0회/Camera view 승인NOT_REACHED. validator/사양/queue/window/제어코드 수정 및 추가재실행 없음.

각19callbacks/18accepted,18pair/710detections,accepted gap/duplicate/out-of-order/overflow0. 이번에는 callback38/38 및 PARTIAL이 저장됐고 이전 TypeError는 재발하지 않았다. 정상 FINAL은 없고 secondary finalization 두 항목과 종합cleanup ok=false를 유지한다. CARLA actor 제거와 독립 world/settings/weather/view복원은 성공했으며 전용server14:07:29 exit0/port0. 최초16파일 hash 불변. 새 run/분석/보고서는 미commit/미push, Notion0. [진단 재실행 보고](M3_B2B_DIAGNOSTIC_RERUN_2026-09-22.md).

최종 M3-B2B ACTUAL RAW SENSOR BRING-UP BLOCKED; actual driving NOT_RUN. M2 COMPLETE/curve1회 PASS 유지. 다음 판단 하나는 CARLA radial depth와 configured range의 의미를 검토하여 validation contract 최소 수정안을 결정하는 것이다.

## 2026-09-22 — M3-B2B-V Radar geometry 계약 수정 / offline validation

사용자 승인 범위에서 m3_raw.py의 공유 depth validator만 수정했다. 기존 radial depth<=range 대신 sensor-local forward 상한을 검사하며 float32 projection용 epsilon 및 비전방 ray guard를 명시했다. bridge/ingress/adapter/runner/실패 PARTIAL/cleanup 코드는 변경하지 않았다. 기존 recovery 테스트3개의 계약 기대값을 갱신하고 신규 geometry 테스트23개를 추가했다.

actual offending tuple은 validator/bridge/collector에서 PASS, 같은 각도의 ray endpoint+1mm와 negative/NaN/Inf/invalid angle/type/identity는 FAIL 검증. 신규23/관련307 PASS; Windows Python3.12.14 전체654/654(5.763s), WSL Ubuntu22.04.5/Python3.10.12 전체654/654(39.347s), 모두exit0, 이번 최초 테스트 실패0. 이전28,561조합과 확장3,780조합의 판정 차이를 geometry/rounding/non-forward로 분류했다. 과거 원본각16파일 hash불변, 과거BLOCKED/제어0/최초TypeError/두번째PARTIAL 보존.

[새 계약 보고](M3_B2B_RADAR_DEPTH_CONTRACT_2026-09-22.md). 최종 M3-B2B Radar depth validation contract corrected and offline verified; Actual Front RGB/Radar raw collection remains NOT_VERIFIED. 실제CARLA/API/actor/commit/push/Notion0. M2 COMPLETE/curve1회PASS 유지. 다음 행동은 결과 검토 후 동일 B2B actual bring-up1회 승인 여부 결정 하나다.

## 2026-09-22 — M3-B2B geometry contract checkpoint / actual raw Shadow PASS

Radar 계약 코드/테스트3개7c9e76faa6cd350c0677f6fa9add6124373bc76c 및 관련Markdown6개e445899367b7bfcbbf70b809bdb7e4ac455a4e3e를 각각commit/push했다. 기존654 PASS source109개 hash일치 확인, unrelated modified1/untracked52 보존. 이번 새 테스트/코드변경 없음.

process/port0 확인→canonical fresh PID29156(14:35:11KST)→실제Town10HD_Opt async→explicit Town02 load1회→독립async/null/rendered/actor0→m3b2b-20260922-front-empty-geometry-03를14:36:13~14:37:08 정확히1회 실행했다. static30tick 수집 이후 실제 Camera preview를 확인·승인하고 ego sensor control로 진행했다. INITIALIZING1/READY426/INVALID0/GTfallback0,progress89.760997m,endpoint0.247585m,Sensor/GT stop각1.000000015s,충돌0.

FrontRGB/Radar각457callback/457accepted,457pairs,19,606detections. rawdepth>60m303개 모두geometryPASS,forwardmax59.999565m,reject0. 정상FINAL/드레인0pending/22BGRA81,100,800bytes집계일치/전체90,221,375bytesbudgetPASS/JSON12parsePASS. cleanup/독립settings·weather·spectator복원PASS,postactor0,전용server14:37:44 exit0/port0. 중복unsubscribe warning4줄은 원콘솔에 보존했고예외/잔존actor0이다.

최초Radarframe13461의40detections에서rawvelocity2122.156~3070.814m/s가 관측됐고 이후값은-6.127133~0.000980m/s다. 원본값삭제/필터/새합격기준추가없음. 원인미확정이며raw수집PASS와속도/Perception의미검증을구분한다. [상세결과](M3_B2B_GEOMETRY_BRINGUP_2026-09-22.md). 기존두BLOCKED각16hash불변. runtime원본RUNTIME_PASS_PENDING_SERVER_EXIT를수정하지않고별도final-assessment에서serverexit까지결합해PASS기록.

최종M3-B2B ACTUAL RAW SENSOR BRING-UP PASS; Actual Front RGB/Radar raw Shadow collection verified. M2 COMPLETE/curve1회PASS 유지. 새로운actual결과미commit/미push,Notion0,추가run0,Perception구현0. 다음행동하나는저장된rawRadar의시작packetvelocity과도값과radialvelocity부호·좌표의미를오프라인으로검토하는것이다.

## 2026-09-22 — B2B 성공 checkpoint / M3-B2C startup velocity offline review

승인된 성공 기록 Markdown4개만 `7babf32245993e134a3ca314052c2cbeadace02b` / `Record M3-B2B actual raw sensor bring-up`로 commit/push했고 remote main 일치 확인. 초기 sandbox의 Git HTTPS helper 조회 실패는 권한 범위 내 정상 Git 환경에서 조회/push하여 해결했으며 프로젝트 실행 실패가 아니다. unrelated modified1/untracked52는 제외했다.

기존 geometry-03의457packet/19,606detections를 읽고 packet별 min/mean/P5/P50/P95/max/maxabs 및 첫40개 tuple/frame/time을 별도 CSV/JSON으로 기록했다(14:57:31KST 집계, 분석exit0). 큰 속도는 첫 frame13461/time18.691299077123404s의40개뿐,2122.156006~3070.813721m/s. 다음456packet -6.127133~0.000980m/s. static30개GNSS 수평위치 동일,첫frameGT속도/measurement Radar transform/서버PrevLocation은 미기록. 공식Radar.cpp의위치차분구조와현재raw복사경로를확인했으며startup transient는가장강한가설이나확정하지않았다.

같은frameGT speed>1m/s의372packet/14,789detection은모두음수로source부호와일치하는정황. hitID/target별GT가없어물체별속도정확도검증은아니다. 첫20분포/기록한계/후속A~D 비교는 [B2C 보고서](M3_B2C_RADAR_VELOCITY_REVIEW_2026-09-22.md). C안velocity만startup-invalid를추천하되미구현/N값미정. IMUframe13462의기존accel과도값도참고로남겼고범위확장하지않았다.

실제CARLA/API/WSL/새테스트/production변경/필터/Notion0. raw원본에쓰기없음,새분석은별도results/m3/m3b2c-velocity-review-20260922에저장. 이번분석기록은미commit/미push. 다음행동은Radar raw와velocity-derived observation의startup validity를분리하는오프라인계약설계1개다.

## 2026-09-22 — B2C checkpoint / M3-B2D startup validity offline foundation

사용자 승인으로 B2C Markdown4개만 b961e3ab20c5e5eeb4d5316db317415afc82e3f1 (Record M3-B2C Radar startup velocity analysis)로 commit/push했다. DECISIONS에는 당시 B2C 변경이 없어 제외했다. unrelated modified1/untracked52 및 raw evidence는 포함하지 않았다.

기존 B1 collector를 재사용하는 m3_radar_startup.py, 신규 unittest39개, actual 첫5packet/202detections fixture를 추가했다. raw validity/finite field/startup eligibility 분리, 같은generation의 더 작은 accepted frame/time 확인, 늦은 RGB pairing의 원래 판정 보존, 새instance reset을 검증했다. 기존 source/테스트111파일 hash불변이며 기존654 PASS 대상109파일도 불변이다. live ingress/adapter/M3-A/Controller/Localization/Route 및 기존 기대값 변경0.

최초 신규39/39(0.019s), 관련330/330, Windows Python3.12.14 전체693/693(5.752s), WSL Ubuntu22.04.5/Python3.10.12 전체693/693(39.548s), 모두exit0. 최초실패0. 기존914 rawpacket replay는 Radar457/19,606detections 중 첫1개 STARTUP_NO_PREDECESSOR, 후속456개 STARTUP_ELIGIBLE,457pair/raw상태/값 모두동일. 최초BLOCKED16/진단BLOCKED16/성공42파일 및 unrelated53파일 hash불변 확인. 별도 results/m3/m3b2d-offline-20260922에 로그/replay/sourcehash/verification을 남겼다.

최종 **M3-B2D Radar startup velocity validity offline foundation PASS**. **Actual Radar longitudinal relative-speed accuracy = NOT_VERIFIED**. B2D live통합NOT_RUN, 이번CARLA/API/actor/detector설치/Notion0, B2D미commit/미push·staged0. 과거B2B raw actualPASS/M2 COMPLETE/curve1회PASS 유지. Startup 원인NOT_CONFIRMED도 유지한다. [결과 보고](M3_B2D_RADAR_STARTUP_VALIDITY_2026-09-22.md).

다음 Perception 첫 구현 작업 하나는 저장된 Front RGB 기반 최소 차량 후보 검출 Shadow 인터페이스의 오프라인 구현이다. 착수 시 모델/알고리즘·설치 범위를 확정하며 이번에는 진행하지 않는다.

## 2026-09-22 — B2D checkpoint / M3-B3A vehicle-candidate interface offline

기존 신규39/관련330/Windows·WSL693 PASS sourcehash와 현재 파일 일치 확인 후 B2D 코드·테스트·경량fixture3개 f970486a0a1b044b86ba4b1d09960417d47134ce, Markdown5개 66d818b76a3ba6d5eb150446f1b44d636aaf2737을 선별 commit/push했다. 실제 local/remote main 일치, staged0, unrelated modified1/untracked52 제외. B2D 실제 relative-speed NOT_VERIFIED는 유지한다.

신규 m3_vehicle_detection.py와 test_m3_vehicle_detection.py를 추가했다. 기존 RGB raw validation을 재사용해 BGRA shape/stride/immutable/reference 경계, 별도 RGB/BGR 버퍼, 모델 독립 batch/candidate/provenance/진단 계약을 구현했다. Bbox는 원영상 반열림, out-of-frame reject, malformed는 전체batch FAILURE, class/confidence 정상필터링과 구분. 실제 detector/모델/NMS/resize/association/GT평가/Behavior 구현 없음. 기존 raw/collector/ingress/측위/제어/경로/테스트 수정0.

신규55/55(0.008s), 관련369/369, Windows Python3.12.14 전체748/748(5.823s), WSL Ubuntu22.04.5/Python3.10.12 전체748/748(40.268s), 모두exit0. 최초실패0/기존기대값완화0. 저장된 actual B2B BGRA22개81,100,800bytes는 원본 hash/shape/channel/frame/time만 읽기검증했다. 실제 detector 호출0이며 영상의 차량부재 성능검증이 아니다. 로그/환경/이미지검사/sourcehash는 results/m3/m3b3a-offline-20260922에 별도로 남긴다.

**M3-B3A Front RGB vehicle-candidate detection interface offline foundation PASS; Actual vehicle detector inference = NOT_IMPLEMENTED / NOT_RUN.** B2B actual raw PASS/B2D offline PASS/M2 COMPLETE/curve1회PASS 유지. B3A미commit/미push·staged0. 이번CARLA/API/actor/설치/모델다운로드/Notion0. 다음 작업 하나는 lightweight pretrained 차량 detector 후보를 비교·선택하기 위한 요구사항 확정이며 이번에 모델을 선택하지 않았다. [상세 보고](M3_B3A_VEHICLE_DETECTION_INTERFACE_OFFLINE_2026-09-22.md).

## 2026-09-23 기록 — 09-22 M3-B3B1 설치·저장영상 inference

B3B0 Markdown4개만 9e939361c2600a5ec62b5c5f68dcb450ed61ebf1로 선별 commit/push했다. 이후 전용 WSL venv에 Nano만 설치, 기존 project venv freeze --all 불변. 준비 최초200MB임시상한은 공식weight366,287,238bytes와 달라 exit1; metadata로 동일Nano의 정확한 size/MD5를 확인해정정, 최초plan/실패를보존했다. 추가model0.

새 dependency-free m3_rfdetr.py/test_m3_rfdetr.py와 별도 benchmark script를 추가했다. 신규22/관련424/Windows전체770(5.837s)/WSL전체770(41.437s) 모두collected=executed,exit0. 기존114source변경0. 23:59:15.390080~23:59:32.308664 KST(09-22)에 CUDA모델 load2.410800s/최초inference1517.785ms, warm-up10/같은frame50/22장×2=44를분리해총105calls,22/22입력B3A성공/exception0. actualmodel384×384/원bbox1280×720/원stamp보존, peakallocated160.441MiB/reserved186MiB. steadyimagesmean24.200/P9550.042/max58.044ms.

raw2517/차량후보253/nonvehicle2264, 차량confidence0.050054~0.262711이며 대표영상 배경오탐확인. AccuracyNOT_VERIFIED,productionconfidenceNOT_DEFINED. 환경보존보조검사는 before freeze --all / after기본freeze 옵션차이로최초exit1; 별도동일옵션검사PASS,원실패보존. DINO구조/OpenCVfallback/unoptimized경고기록. B2B16+16+42파일/unrelated53개hash불변.

**RF-DETR Nano offline inference benchmark PASS; CARLA vehicle detection accuracy NOT_VERIFIED.** B3B1미commit/미push·staged0. 이번CARLA/API/actor/newscene/Behavior/fallback/Notion0. 자정이후는문서및보존검사만수행했다. 다음결정하나는 single-lead Shadow detector처리주기/latest-frame정책 승인이다. [상세결과](M3_B3B1_RFDETR_NANO_BENCHMARK_2026-09-22.md).

## 2026-09-23 — B3B1 checkpoint / M3-B3B2 scheduler offline foundation

기존22/424/Windows·WSL770 PASS 기록과 sourcehash를 확인한 후 B3B1 코드3개 d2de46fed046038d8f6764b45b837841968c0cd8, Markdown5개 4360cfed610404f036d38c0fb0bf0bbd6e23ec87을 선별 commit/push했다. 문서 staged diff check는 보고서의 Markdown trailing spaces만 최초 exit2였고 공백만 정리 후 PASS했다. 프로젝트 테스트 FAIL은 아니다. Weights/venv/raw/unrelated는 제외했다.

새 m3_detector_scheduler.py와 test_m3_detector_scheduler.py를 추가했다. Model-independent B3A backend 기반으로 measurement-frame cadence, 단일 worker/pending1개, 상태 분리, 원stamp/monotonic 진단, warm-up, bounded history, shutdown cancellation/timeout/late-result seal을 구현했다. 기존 production source/tests/config 및 실제 adapter는 수정하지 않았다. Accepted RGB의 actual runner handoff와 Radar paired-frame retention은 후속 설계가 필요하며 이번에 연결했다고 주장하지 않는다.

신규 최초41/41(0.156s), 미완료 active frame 진단 보완 후41/41(0.152s), 관련446/446, Windows Python3.12.14 전체811/811(6.005s), WSL Ubuntu22.04.5/Python3.10.12 전체811/811(40.828s), 모두exit0/collection=execution. 테스트 최초실패0/기존기대값완화0. 실제100ms 초과 fake 지연 중 pending peak1/49개superseded/101과201만처리한 case는 backlog 정책의 단위검증이며 actual RF-DETR/CARLA 처리율 검증이 아니다. 로그/환경/보존 검사는 results/m3/m3b3b2-scheduler-20260923에 별도로 남긴다.

**M3-B3B2 detector scheduling/latest-frame offline foundation PASS. Actual single-lead vehicle detection Shadow = NOT_RUN.** 이번CARLA/API/actual추론/새모델다운로드/positive scene/association/Behavior/Notion0. B3B2미commit/미push·staged0. 다음 작업 하나는 A안 기반 single-lead detector Shadow actual runner의 최소 연결·실행 전 계약을 설계하고 승인받는 것이다. [보고서](M3_B3B2_DETECTOR_SCHEDULER_OFFLINE_2026-09-23.md).

## 2026-09-23 — B3B2 checkpoint / B3B3 single-lead runner preflight 설계

기존B3B2 final-preservation과현재source/doc해시가일치하고41/446/Windows·WSL811 collected=executed PASS기록을확인했다(재시험0). 코드2개7fb7622c7c62592535db74b6be58f6d8fea29f99,Markdown5개aa0ad72c8335a7c5beba28bcd30a1910f090c8c3를각각 staged list/diff/check/stat 확인후commit/push했다. 실제remote main일치/staged0,unrelatedmodified1/untracked52/raw/weights/venv 제외.

00:57:12~00:57:19KST 두WSLvenv의metadata/import/CUDA가시성을읽었다. perception에는carla가없어unified환경BLOCKED; project에는carla0.9.16만있고ML미설치인원래분리를확인했다. 두환경의autonomy.__file__은동일workingtree,Python3.10.12/CPython3.10ABI동일. torch2.10.0+cu128/vision0.25.0+cu128/rfdetr1.10.1/CUDA12.8·RTX4060Ti 확인. model생성/추론/socket접속/설치없음. 기존inference-freeze에기록된76개버전도현재metadata와일치한다. 진단process exit0은증거저장성공이며unifiedPASS는아니다.

Source 검토로 prepare의 traffic0 전제, supervisor의 모든 다른 차량 차단, raw consumer의 RGB payload handoff 부재를 확인했다. 같은 frame의 GT 보관, output 지속 저장 경계, lead 소유권과 cleanup도 설계에 반영했다. 정적 Town02.xodr/기존 route/bbox로 lead 진행 가능 길이를 계산하고8초 관측 window를 추천했다. 도로조회 API는 사용하지 않았다. 이번 보고서/STATUS/NEXT_ACTIONS/DECISIONS/DEVELOPMENT_LOG만 수정했으며 실행코드/설정/테스트/README 변경0.

B3B3 design reviewed; unified environment preflight BLOCKED by missing CARLA client; Actual single-lead vehicle detection Shadow NOT_RUN. 새로운suite/CARLA/API/actor/모델추론/설치/다운로드/association/Behavior/Notion0. B3B3미commit/미push·staged0. 다음하나는계약검토후 unified environment preflight + single-lead Shadow runner 최소offline연결구현이다. [상세보고](M3_B3B3_SINGLE_LEAD_SHADOW_RUNNER_PREFLIGHT_2026-09-23.md).


## 2026-09-23 M3-B3B4 unified single-lead Shadow — actual 1회, 전체 FAIL 보존

B3B3 문서 checkpoint b86c42c9b29c28dbc118e922e64d64e65321829f commit/push. Perception venv에 carla0.9.16만 추가, 기존 ML/project venv 불변 확인. 최소 consumer bridge/lead scenario/GT2D evaluation/8초 window/종료 연결 구현. 신규40·관련453·Windows/WSL각851 PASS 후 actual `m3b3b4-20260923-single-lead-01` 1회 실행. staticwarmup10, observation8.000000119s, eligible/processed79/79, visible/positive79/79, rawRGB/Radar222/222. INITIALIZING1/READY191/INVALID0/GTfallback0/collision0, Sensor/GTstop1.000000015/1.050000016s.

전체 FAIL 직접조건은 lead_absent=false(get_actor cached actor-description 조회). 독립post는Town02/async/null/rendered/actor0이며기존cleanup/restoration/drain PASS. 공식CARLAsource상cachedlookup이liveabsence검사가아닌것이강한설명. 원본FAIL유지,실행후코드수정/재주행0. 전용PID25676정상WM_CLOSEexit0/port0. Positive vehicle detection observed=YES와infrastructureFAIL분리,accuracy/threshold미검증. 원본55파일97,577,178bytes/200MiB이내. [고정기준·전체결과·원인·evidence](M3_B3B4_SINGLE_LEAD_SHADOW_2026-09-23.md). B3B4미commit/staged0/Notion0. 다음한가지:leadcleanup판정의offline보완범위검토.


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


## 2026-09-23 — M3-B4C gap offline calibration

B4B checkpoint 2f5faef push 후 저장79frame만 분석. Rigid extrinsic/ego bbox clearance 및 min/P10/P25/median 구현. GT lead 3D 미저장으로 reference0/79, errors=null, INSUFFICIENT_EVIDENCE. 신규18/M3관련570/Windows·WSL968 PASS. WSL 최초 E_ACCESSDENIED는 테스트 미시작, 권한 확장 후 exit0. B4B57/B3B4 55/unrelated53 원본 불변. CARLA/inference/Notion0, B4C 미commit. [보고서](M3_B4C_GAP_CALIBRATION_2026-09-23.md).


## 2026-09-23 — M3-B4D actual gap Shadow FAIL / harness guard

B4C2852c7bcheckpoint push 후 same-frame GT 기록/lead15 mode 최소 추가。Actual1회4.6s에서새ego>6m/s감독ABORT(6.028864m/s, gap30.255255m). B4B정상max6.109467m/s이력을사전에반영하지못한harness조건오류; Controller/association성능실패아님. RuntimeFAIL/ABORTED원본보존, 재시도0. Partial45/45GT/association, minMAE0.019951m;30m이상만있어temporaryINSUFFICIENT_EVIDENCE. Cleanup/restoration/postactor0/serverexit0PASS, stop1s미검증. 관련102/WindowsWSL976PASS;fixture인자순서2error테스트수정로그보존. 원B4D55/B4B57/B3B4 55/unrelated53hash불변. 결과미commit/Notion0. 다음하나:6m/s감독조건검토. [보고서](M3_B4D_ACTUAL_GAP_2026-09-23.md).


## 2026-09-23 — B4D corrected actual gap Shadow PASS

6m/s신규상한은기존B4Bmax6.109467/M2N0max6.122784와충돌한harness제약이므로predicate제거/새숫자교체0. Adapter/runnerpreflight/test3파일만수정,관련102/WindowsWSL976PASS. Correctedgap-02actual1회8.000000119s/79Camera=Radar=GT,collisionINVALIDfallback0,stopdraincleanuprestorationactor0/serverexit0PASS. Originalgap-01FAIL62hash보존. Minimum−0.772536moutlier/maxjump1.201775로채택보류;P10MAE0.027550/RMSE0.033880/P950.064769/max0.114139m로temporaryShadow추천. Production/holdout아님,GT-bestbbox평가용. Gap26.182~33.373m,point1029전부ambiguous/startupeligible. 다음하나:저장radialvelocity의부호/투영검토. Actual추가0/relative-speed구현0/FOLLOW0/commitpush0/Notion0. [상세](M3_B4D_CORRECTED_GAP_2026-09-23.md).


## 2026-09-23 — M3-B4E relative-speed offline validation

**M3-B4E minimal relative-speed interpretation offline validation PASS.** 저장 B4D corrected 79 frame만 분석. Temporary gap=P10 유지; temporary relative-speed=eligible bbox raw radial velocity median. Scalar proxy MAE0.033187/RMSE0.052929/P950.104485/max0.207110m/s, 부호79/79. 실제 순간 GT velocity vector 미저장: scalar proxy와 position-derived interval reference를 분리했으며 production=NOT_VERIFIED/actual relative-speed Shadow=NOT_RUN. 신규11/관련243 PASS(exit0), CARLA/inference/Notion0. B4D checkpoint17e3307 main push 완료, B4E미commit. 원본FAIL55/correctedPASS57 hash불변. Median은한run의GT-bestbbox평가용임시안이며정확한순간종방향GT검증은다음actual에서필요. [보고서](M3_B4E_RELATIVE_SPEED_2026-09-23.md).


## 2026-09-23 — M3-B4F actual gap + relative-speed Shadow

**M3-B4F ACTUAL GAP + RELATIVE-SPEED SHADOW PASS.** Actual1회/8.000000119s/79 Camera=Radar=exact GT. P10 gap MAE0.027558/RMSE0.033897/P950.064769/max0.114139m; median relative-speed MAE0.033151/RMSE0.052912/P950.104473/max0.207109m/s, 부호79/79. Same-frame ego/lead GT velocity 벡터 평가 전용 기록. Collision/INVALID/GTfallback0, Sensor/GTstop1.000000015/1.050000016s, drain/cleanup/restoration/postactor0/serverexit0 PASS. 신규9/관련252/WindowsWSL996 PASS. B4Echeckpoint2a58354 push완료; B4F미commit. Production추정기NOT_VERIFIED/FOLLOW NOT_RUN, M2 COMPLETE유지. 전용PID24712 fresh→Town02명시load1회→19/19runtimePASS→independentasync/null/rendered/actor0→정상WM_CLOSEexit0. Source136hash/원FAIL55/corrected57/unrelated보존. 다음하나:GT-free LeadVehicleObservation 최소연결. [보고서](M3_B4F_ACTUAL_GAP_RELATIVE_SPEED_2026-09-23.md).

## 2026-09-23 — M3-B4G sensor-only lead actual Shadow FAIL

B4F f6165c7 checkpoint main push 후 sensor-only typed selector + 별도 GT evaluator 연결. 신규15/관련267/Windows·WSL1011 PASS; GT input/type/source 경계, same-frame sensor EgoState, nearest P10+route relevance, median/startup/absence/failure/tie 검증. Actual1회8.000000119s/79 validlead, overlap79/79이나frame7289 낮은IoU0.092453 bbox의5점에서19.689695m nearhit가P10을22.677373m로내림(GT26.509581m,error−3.832208m). GapMAE0.075827/RMSE0.432960/maxjump3.951513m;relativeMAE0.033145m/s. Infrastructure20/20 및stop/drain/cleanup/restoration/actor0/serverexit0 PASS, 최종selectionFAIL 분리. PID19632 fresh정상→Town02명시load1회→run1회→WM_CLOSEexit0; 추가run/튜닝0. B4F59/originalB4D55/correctedB4D57/unrelatedhash불변. B4G미commit/staged0/Notion0. 다음하나:저장frame7289의후보선택/relevance최소보완검토. [보고서](M3_B4G_SENSOR_ONLY_LEAD_2026-09-23.md).

## 2026-09-23 — B4G duplicate suppression replay: no effective correction

기존79frame no-suppression 전체selection exact재현. Confidence-ordered directNMS IoU0.3/0.5/0.7만비교,GT는evaluator전용. 문제candidate10↔GT-best1 bboxIoU0.047401/maxotherIoU0.080552로모든기준에서singleton유지. 셋모두gapmax3.832208m/frame7289선택동일. NMS0.3의GTIoU≥0.7은28→75frame으로개선하지만핵심outlier해소실패라채택안함. 신규8/관련275PASS(exit0),분석첫시도Routeyaw추가field TypeError는utility의xyz명시로해결. Productionselector/estimator변경0,actual/inference/commitpush/Notion0. OriginalFAIL원run63개hash보존. 다음하나:낮은IoU후보의혼합Radar지지구분최소기준검토. [보고서](M3_B4G_DUPLICATE_REPLAY_2026-09-23.md).

## 2026-09-23 — B4G point-level lane relevance insufficient

저장79frame/두규칙만비교,baseline79전체selection원본일치. SensorEgoState+정적Route+기존4m폭에서각Radar점투영. Frame7289nearhit clearance19.689695m/egox22.129597m/laneoffset−0.763361m로IN;far-tail만제거돼P10 22.677373→21.930454m/error−4.579127m. Bbox포함unique1166point중98제거,전체3992중1941제거. Frame7153에서support1 candidate31로바뀌어GTIoU0/maxerror6.435956m. OverallMAE0.165463/RMSE0.889480/P950.084302m,valid79/overlap78. 신규5포함관련133PASS(exit0),original63hash불변. Production/actual/inference/commitpush/Notion0. 다음하나:minimumRadar support/coherence gate검토(미구현). [보고서](M3_B4G_POINT_LANE_REPLAY_2026-09-23.md).

## 2026-09-23 — B4G minimum support-only offline replay

전체candidate1475개support/confidence/P10/selected집계;GT-best79개support min6/P57.9/P2510.5/median13/P7515/P9518.1/max22. 확정7289문제후보support5,lowIoU진단8개는support3~16으로GTidentity와구분. ≥2/3baseline동일,≥4/5outlier잔존,≥6은79/79lead유지하며7289candidate1/gap26.526934/error+0.017353m. GapMAE0.028157/RMSE0.039953/P950.066222/max0.210600m,relativeMAE0.033152m/s. 7153lanefilter실패는재현하지않고원래정상candidate8유지. 신규7포함관련135PASS(exit0),original63hash불변. Temporary Shadow minimum support6추천,production/runtime actual검증아님. 이번은utility/tests/docs만,actual/inference/commitpush/Notion0. 다음하나:승인후support6최소연결+correctedactual1회. [보고서](M3_B4G_MIN_SUPPORT_2026-09-23.md).


## 2026-09-23 — B4G support6 corrected actual Shadow

**M3-B4G CORRECTED SENSOR-ONLY LEAD OBSERVATION SHADOW PASS.** Support6만runtime추가,actual1회8초/valid79/absence0/invalid0. GapMAE0.027588/RMSE0.036261/P950.071404/max0.139268m,relativeMAE0.033143m/s,maxgapjump0.530523m. 355candidate reject/GT overlap79;collision0/cleanup복원actor0/serverexit0. 관련651PASS,original63hash보존. Temporary support6 actual1회/production NOT_VERIFIED/FOLLOW NOT_RUN. Local checkpoint0068794;push자동승인차단/새변경미commit. [보고서](M3_B4G_CORRECTED_SENSOR_ONLY_LEAD_2026-09-23.md).


## 2026-09-23 — M3-D first sensor FOLLOW actual1회

**M3-D FIRST SENSOR-BASED FOLLOW CLOSED-LOOP PASS.** Actual1회8초,CRUISE120→FOLLOW37cycles(frame6152/elapsed6.15s),validlead79/79,controlvalid157+startupwait3,stale/invalid/collision0. 기존Behavior/Controller불변,target5.5556→4.9144m/s,egoFOLLOW시작5.1608→마지막4.4198m/s. 정지포함minGTgap10.209499m,stop/drain/cleanup복원actor0/serverexit0. 신규9/전체1058PASS,원B4G두run126hash불변. B4Gcheckpoint e2cbbd7 push완료;M3-D미commit. FOLLOW37주기/undershoot관측으로production/장기안정성미검증. [보고서](M3_D_FIRST_FOLLOW_2026-09-23.md).

Freshness0.25s=기존B4Gage0.10+detector0.10+control0.05. 초기gap12m로기존FOLLOW진입11.333m를통과하도록구성하고12mShadow-onlyGTguard는FOLLOW에서제외;기존collision/route감독유지. 신호는scenario-disabled이며sensor인식으로위장하지않음. Generic sensor-lead-summary의고정FOLLOW NOT_RUN문구는metadata불일치로원본보존/최종보고명시.


## 2026-09-23 — M3-D sustained sensor-based FOLLOW

- First-run checkpoint55aa52588380983f637e2435a0cd0156714ba627 commit/push 완료, raw/unrelated 제외.
- Scenario-only gap/window 전달과 sustained elapsed-time 판정 보완. 신규·관련13/13, Windows1062/1062 PASS(exit0); WSL전체unit suite 재실행 없음.
- 실제 run m3d-20260923-follow-sustained-01 정확히1회. Town02/N0/seed2042/ego20·lead15/실제초기간격9.997271m/window10.000000149s. FOLLOW115주기 중 연속109주기5.400000080s, CRUISE82, startupwait3. 중간 mode전환2회는 앞차초기출발/ego접근으로 설명되며 sustained중전환0.
- Validlead99, stale/INVALID/GTfallback/collision0, minGTgap9.586026m. Target변화와ego응답 확인; sustained undershoot1.409238m/s도 보존. Raw22/81,100,800bytes accounting일치, 전체104,280,619bytes. Drain/cleanup/restoration/actor0/서버PID24656 exit0/port해제PASS.
- 원firstFOLLOW63+originalB4G63+correctedB4G63hash불변, 실행전source108hash일치. 공용evaluator의stale FOLLOW NOT_RUN문구와unsubscribe경고는원본보존/보고서에구분.
- M3-D SUSTAINED SENSOR-BASED FOLLOW PASS; production NOT_VERIFIED; 반복검증M5유보. 이번새변경미commit/미push/Notion미수정. [상세](M3_D_SUSTAINED_FOLLOW_2026-09-23.md).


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

Actual exactly1;signal35+pacer8 offlinePASS. Prepare03no-follow20/20,skip20,postactor0/serverexit0PASS;historical22hashesunchanged. No retry/FullShadow/commit/push. [report](M3_SIGNAL_PREPARE03_ISOLATION_A_2026-09-28.md).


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

Windows/WSL핵심동일52각PASS 후freshactual1회,관측506/506·정상RED독립감속/정지PASS. 원본과실패보존,source214불변,drain/복원/exit0. 초기fixture수정과관측범위한계는상세보고에보존. commit/push0. [상세](M3_COMBINED_RED_512_2026-09-30.md).


## 2026-10-01 — RED512 선별 checkpoint

RED 준비·진단·512 override의 의존성을 함께 보존. 공용384 및 기존 제어/추정기 유지. 214 실행 source hash 일치, runtime closure57 동일(줄바꿈 구분), snapshot52/52 PASS. 과거 두 RED FAIL과 비교 분석은 별도 보고서로 보존. GREEN384와 RED512 LIMITED ACTUAL PASS를 전이하지 않음. Actual/추론/튜닝0. [검증·환경·한계·재개법](M3_RED512_CHECKPOINT_2026-10-01.md).


## 2026-10-01 — RED512 관찰 시연

사용자준비완료승인후freshactual1회 `m3combined-20261001-red512-view-01`. 동일PID창만표시,기존runtime코드/정책불변.522관측/1045완료cycle,독립RED감속7sample/.300s,정상정지6.20s,정지선1.997512m,cleanup/복원/postactor0/exit0/ports해제. LIMITED ACTUAL PASS. 시연창표시와사용자관찰확인은구분. commit/push/튜닝/재시도0. [상세](M3_RED512_VIEW_2026-10-01.md).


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

## 2026-10-05 — 계획발표 첫 묶음 설계 검토

후속 직접 대조: Notion 페이지 최신 v4 읽기, Orientation p4–7 UTF-8 추출(exit0), M1 carla-N1-driving.png 시각 확인, 10/3 assessment JSON 읽기(exit0). 기존 동일 단계 기록을 보존하고 S1–S4의 구체 문구·16:9 좌표 배치·발표 연결문을 채팅 검토안으로 제시한다. OBS 저장 검증은 미실행이며 재현 assessment로 대체하지 않는다. 최초 PDF 콘솔 출력 cp949 오류는 -X utf8로 해결했으며 CARLA 재실행과 무관하다. 코드/단위시험/실제 CARLA/PPTX 제작 없음.

요청된 S1–S4만 채팅 검토안으로 설계. Orientation.pdf 31쪽 중 p4–7 텍스트 원본, Notion 발표 준비 페이지 3ee5985bbc7d81d78de2d6d7fb712b1b의 최신 v4, PROJECT/STATUS/NEXT_ACTIONS/DECISIONS/CHATGPT_HANDOFF와 기존 발표 문서 대조. 기존 14장안보다 최신 19장·계획80% 방향 우선, 현재 actual 범위는 유지. 적용 후보와 시험환경 유형을 분리하고 세부 ODD/Town 미확정 표시. M1 실제 캡처를 시각 확인하여 표지 후보로 지정하되 GT 기반 선행 실행 표기 필수. 10/3 assessment의 재현 성공과 OBS 파일 저장/화질 미검증을 구분. PPTX/새 주행/코드/설치/commit/push 없음.

검증: git status --short, git diff --numstat 및 .git 내부 lock 조회(exit0, lock 출력 없음). Orientation 추출 최초 cp949 출력 오류(exit1)는 PDF 읽기 실패가 아닌 문자 인코딩 문제였고 Python -X utf8로 진단 변경 후 p4–7 추출 exit0. 이번 변경은 문서 기록뿐이므로 단위 테스트와 실제 CARLA는 NOT_RUN. 다음은 사용자 S1–S4 검토이며 승인 후 PPTX 중간본 제작.


## 2026-10-05 — PPT Design House 인계 Brief/ZIP 완료

사용자의 두 번째 첨부 요청에 따라 0–12항 UTF-8 Brief와 20261005_carla_plan_handoff.zip 생성. 전체19장 권장계획·Must retain on slide 조건·원본근거·편집성·제작QA TBD·19개 충돌/미정 항목·Pending 승인 Gate를 기록했다. 최초 첨부/최신 첨부,Orientation 원본,Notion10/5 snapshot,선별 문서·actual assessment/receipt·실제코드·설정·M1 evidence·Urban 첫BGRA 원본을 포함했다. fixed final copy 파일은 없으며 confirmed_content는 파생정리,이전S1–S4는 미승인제안이다.

명령: 번들 Python `python -X utf8 tmp/handoff/build_package.py` exit0; `python -X utf8 tmp/handoff/verify_and_zip.py` 최종 exit0. 원본사본96개/파생source3개/Brief·manifest·check3개=102파일,7,188,139bytes. 상대링크125개·원본SHA256·ZIP CRC·내용바이트·UTF-8·S1–S19·수치/코드명검사 PASS. ZIP SHA256 c0a2c1786413b9da0acccc4ae84d90ad0908692999cc0cff101eca7f11de395e. 첫 verify exit1은 archive decode의CRLF와read_text의LF정규화 차이. 별도 진단에서바이트동일/CRC오류0/정규화동일 확인 후 원바이트 decode 비교로 수정. 맹목 재압축으로 자료를 바꾸지 않았다.

위치 results/presentation_handoff/ (Git ignore 확인). 권장 외부 로컬 경로 thk06와 현재 계정경로 thk0631의 차이를 기록하고 자동이동하지 않았다. 모든 원본 바이트 보존,기존 미커밋 작업 보존. 소스스냅샷은 이 완료기록 이전 상태다. OBS영상파일/역할표/최종route/공식제출정보 Missing 또는TBD. 새CARLA/모델추론/단위시험/설치/PPTX/commit/push/외부전송0. 다음 한 행동은 ZIP을 Design House 작업에 첨부하여 Brief 검토.


## 2026-10-05 — 교수님 추가공지 반영 v2 인계 패키지

사용자는v1미인계상태에서추가공지기반수정검토/새ZIP을요청했다.공지전사(원메일/게시시각미제공),10/8발표확정,6항대응표,도구별설치/기본실행/통합증거,기능책임·팀장TBD,baseline B1/B2/B3후보,10/8준비와조기ROS2/SR확인제안,오픈소스/직접기여·실험예산제안을작성했다.19장/목표35·3환경·≥99%·actual결과불변.허가/실행사항은계획·TBD로구분했다.

공식읽기: CARLA0.9.16 GlobalRoutePlanner,SRv0.9.16 OpenSCENARIO지원표,ROS2 humble Turtlesim tutorial source. docs.ros.org HTML차단을공식GitHub문서원문으로대체했다.원문전체/도구/설치파일복제없음.기존1A/1B/1C보고·1A최종JSON·1C요약JSON·호환성조사6개원본추가.공지의도구나열을모두필수로해석하지않고팀별Docker/C++필수여부확인항목기록.실제팀장선임을김태호총괄정보로추정하지않음.

명령 `python -X utf8 tmp/handoff/revise_v2.py` exit0 및 `python -X utf8 tmp/handoff/package_v2.py` exit0. S18화면문구의내부실행승인표현을‘준비·검증예정’으로명료화한뒤필요검사재실행exit0. ZIP112파일/7,234,042bytes,source108개(원본102/파생6),Brief상대링크141개/개정문서합계149개PASS.원본/압축바이트·CRC·UTF8·섹션0–12·S1–S19·OQ24개·수치경계확인. v1 SHA256 c0a2c1786413b9da0acccc4ae84d90ad0908692999cc0cff101eca7f11de395e불변. v2 SHA256 f8d11a09b7bdd2f02660d7f270505b36b63c325d3d1b52174c2c5a3e0cdacf72.

산출물 results/presentation_handoff/20261005_carla_plan_v2_handoff.zip 및같은이름폴더의Brief/변경표. Git ignore확인.이번새CARLA/ROS2/SR실행·설치·코드수정·단위시험·PPTX·commit/push·외부전송0.팀준비완료/실험성공을추가하지않음.이완료기록보다이전의소스상태스냅샷은보존자료다.


## 2026-10-06 — 전체 개발 이력 Work 인계 패키지

새 Work가 처음부터 현재까지 이어 읽도록 `results/work_handoff/20261006_project_history/`와 `results/work_handoff/20261006_CARLA_PROJECT_FULL_HANDOFF.zip`을 구성했다. 루트 `00_READ_ME_FIRST.md` → guide01–06 → 필요한 원문 순서다. 확보된9/10~10/6 사용자/공개 답변·진행1563메시지와 첨부55개, 전체 main80commit bundle, 현재 코드/config/tests/docs·미커밋 차이, 실행 텍스트 근거·발표v1/v2를 포함한다.9/10이전 대화 원문은 복원했다고 주장하지 않고 초기 문서·Git으로 보완한다. 전체 raw픽셀/영상·환경·weights는 제외 목록과 로컬 위치를 남겼다.

공식 Urban ego-only-02 LIMITED ACTUAL PASS와10/3 VIDEO_CAPTURE_REPRODUCTION을 구분하고 과거FAIL·curve lead RESEARCH/PAUSED·overshoot OPEN ISSUE를 유지한다. 최신 발표는10/5 v2/19장/10월8일이며35km/h·3환경·100회+·99%는 향후목표다. OBS파일/화질 NOT_VERIFIED, PPT Gate Pending 유지. 새 기능개발·actual·모델추론·튜닝·설치·commit/push·Notion0, staged0. 이번 검사는 인계파일 복사/링크/해시/ZIP 및 Git bundle의 보존 검사다.

포함파일·출처·제외목록·검증결과는 패키지 inventory에 있다. 초기 작업사본의 해당4문서도 history/document_snapshots_before_handoff에 보존한다. 과거 명령은 새 실행승인이 아니며 OneDrive는 OUT_OF_SCOPE다.



## 2026-10-10 — 개발 재개 감사와 로드맵 제안

실제 저장소/ZIP/과거bundle/로컬raw를 구분해 점검. main/HEAD/localmain/origin추적참조8f9914a86d1f831563b457260b7f434609dbcb03,시작staged0/modified8/untracked87/lock0. 95개미커밋원바이트ZIP일치,선택60개actualmanifest일치,checkpoint→HEAD문서11개. remote읽기exit1/getaddrinfo오류로현재GitHub NOT_VERIFIED. 성공실행계약/source/config/실패·cleanup경로검토.

허용된 WindowsPython3.12.14 소규모검사1회: import53/JSON4/route/apply_control확인,29개중16PASS/0assertionFAIL/12ERROR/1SKIP,exit1. ERROR12=기본sandbox임시폴더PermissionError. runner/Bcache/파일저장일부검증미완료이며기능튜닝/반복테스트안함. 감사폴더내새2디렉터리작은파일쓰기/읽기진단만성공,시스템권한변경없음. 오류원본과명령은results/resume/2026-10-10-baseline-check/에보존. 실패계층이환경접근이라는증거는있으나정확한ACL원인/우회후통과미확인. 다음승인범위에ERROR12한정재확인제안.

사용자10/8피드백반영:새기능/목표변경확정없음. 현재재확인목표2환경/90%/파일럿후반복수확정,제한단일보행자Core,35km/h미달성. 직접피드백과다른팀평가발언추론구별·화자특정안함. 10/2공식actual과10/3시연/원본FAIL/endpoint미검증/overshootOPEN/곡선leadPAUSED보존.

문서 docs/DEVELOPMENT_RESUME_2026-10-10.md에코드별범위,endpoint/overshoot/Urbanlead의의존관계,입출력·완료기준,외부최소실행조기점검,12/10내부목표일정·팀3역할교차검증제안. PROJECT/STATUS/NEXT_ACTIONS/CHATGPT_HANDOFF최상단에현상태추가,DECISIONS누적,기존본문보존. 다음추천은endpoint종료경로분리오프라인구현하나이며사용자승인대기. actual0/모델추론0/튜닝0/설치0/기능코드·config·기존테스트변경0/commit0/push0/Notion0. 감사전용도구·결과/문서만추가.


## 2026-10-10 — Endpoint 종료 조건 분리 OFFLINE VERIFIED

사용자 직접 승인 범위: 동일29개 임시폴더 재검사 및 Endpoint 오프라인 구현·검증. 시작 HEAD8f9914a86d1f831563b457260b7f434609dbcb03,main,modified9/untracked88/staged0/lock0. 관련392개 사전해시, runner 원본, 과거 actual의 작은 결과/manifest/receipt와 이전 감사 결과를 보존했다. remote main NOT_VERIFIED 유지.

프로젝트 내부 temp를 검사 프로세스에 지정해 동일29개28PASS/0FAIL/0ERROR/1SKIP(exit0). 기존ERROR12 해소 확인. 이전 sandbox temp는 현재 조회되지 않아 ACL 근본 원인 미확정; 권한·전역설정·OneDrive 변경0. 기능 runner1개 수정, 종료평가 모듈/Endpoint config/22개 신규테스트 추가. B-stop 원래 판정과 fallback 보존, Endpoint는 B통과·양쪽 위치0.5m/속도0.2m/s/1초·명령/차체/정리/복원 조건을 요구한다. 센서/제어/신호 정책과 기존 config/tests 변경0.

첫 구현 검사69개: PASS57/FAIL11메서드(하위21event)/ERROR0/SKIP1/exit1. 신규 테스트가 tuple과 JSON 배열을 직접 비교한 원인을 확인해 기존 테스트와 같은 JSON 의미 비교로 수정. 최초 receipt passed47은 하위사례 event를 차감한 값이라 고유 통과 수와 다르며 원문을 보존하고 failure-analysis.json에서 구분했다. 최종72개71PASS/0FAIL/0ERROR/1SKIP(exit0), 실제 addSuccess 집계. 기존Urban29+Endpoint22+M1 9+M2정지시간12이며 중복 실행 합산 아님. 기존 지도 SKIP 유지.

상세 docs/M3_URBAN_ENDPOINT_OFFLINE_2026-10-10.md, 감사 results/resume/2026-10-10-endpoint-offline/. 기존 문서본문/원본FAIL/10월2일PASS/10월3일DEMO와 미검증 한계 보존. 다음은 Endpoint actual1회 계획 검토이며 실제 실행하지 않고 정지한다. actual0/추론0/설치0/튜닝0/commit0/push0/Notion0.


## 2026-10-10 — Endpoint 실제 검증1회 PASS 및 정상 종료

승인된 `m3urban-20261010-endpoint-01` 실제 주행 **1회 PASS(Town02 ego-only 단일 범위)**. A RED20.900000311s → GREEN2/재출발 → 약90.040352° 좌회전 → B RED26.500000395s → GREEN2/통과 → 종점 정지 완료. B 정지로 조기 종료하지 않았다. 종점 sensor/GT 평면거리 각각0.249176072m, 잔여거리0.249176010m, 최종속도0/0m/s, 연속정지1.000000014901s(21표본). collision/control INVALID/ABORT/관측된 적색위반0, 명령1691/1691/1691, 차체 최소여유+0.443895296m. 정리/복원 정상, runner/server exit0, 관련 포트 해제 확인. 원본 PASS_PENDING_SERVER_EXIT는 수정하지 않고 별도 assessment로 PASS를 판정했다.

요청20km/h 대비 sensor max22.019349353/GT max22.040094010km/h **overshoot OPEN** 유지. SAFETY_STOP24=A UNKNOWN2+B UNKNOWN19+GREEN1대기3이며 원관측 invalid도 별도 존재한다. 안전정지 시 throttle0/brake>0, 중대 센서고장 주입시험은 NOT_EXERCISED. 이 결과는 속도목표·반복성·M3전체 완료가 아니다. curve lead RESEARCH/PAUSED 및 M4/M5 미완료 유지.

기존 설치 지도 검사를 이번에1PASS/0SKIP(exit0)로 실행했다. 경로213점/109.140007249m, 정상 종점정지와 차체 조건 양립 확인. 마지막72개71PASS/1SKIP 이후 source/config/test/scripts285파일 변경0이며 전체72개를 이번에 재실행한 것은 아니다. 시작400파일 원본 보존,6문서에만 누적기록. 기존 FAIL/10월2일PASS/10월3일DEMO는 그대로다. 기능코드/config/test/정책/renderer 변경0, 추가actual0/모델추론0/설치0/튜닝0/commit0/push0/Notion0.

사전 source285/보존400파일 확인, 설치 로컬지도 기존SKIP시험1PASS/0SKIP. 정상목표에서차체기하 양립하나+.5m overrun 일부미승인junction76 위험을 확인해 기존차체guard 유지. 일반권한프로세스/포트조회 접근거부는 승인된 읽기권한으로 해소. 최초 API 지도는Town10HD_Opt라검사exit1, actor0 확인후기존SessionObserver로Town02준비/검증exit0. 새서버1개/주행1회, source/config unchanged. 분석도구최초body_assumption 자료형오류exit1은 실제bounding_box_corners 사용으로분석만수정, actual재실행0. diagnostics 보존.

원본result PASS_PENDING_SERVER_EXIT/ENDPOINT_STOP_COMPLETED, endpoint frame60517–60537/t128.753908243–129.753908258. runner13:47:03.562414–13:48:59.343934 KST/exit0. 소유서버PID12052신원재확인/WM_CLOSE1회/server supervisor13:49:20.376129 exit0/13:49:32.832275포트해제. 실제원본121,310,899bytes. 종점전체RGB/별도영상은저장안됨,프레임대체0. 원격main NOT_VERIFIED. 다음은overshoot저장로그원인분석범위검토하나,사용자확인전추가작업0.

상세 [M3_URBAN_ENDPOINT_ACTUAL_2026-10-10.md](M3_URBAN_ENDPOINT_ACTUAL_2026-10-10.md). 과거원문/실패/원본실행근거는보존하고이번결과를추가한다.


## 2026-10-10 — Overshoot 저장 로그 분석 완료

저장된10/2 공식·10/3 DEMO·10/10 Endpoint 원본에서 최고속도를 각각 다시 계산했다. 세 실행 모두 sensor22.019349353/GT22.040094010km/h이며 peak frame4673/29855/59014, simulation time17.898104563/16.847237658/53.603907123s다. 첫throttle 이후8.150000121s, 경로s38.003513427m가 같고 초기482행의 위치·속도·명령 패턴도 일치한다. 서로 다른 원본 해시와 이후 신호 대응 차이를 확인했으므로 보고서 숫자 재사용이 아니다. 동일 N0/초기조건에 따른 초기 동작 일치이며 전체 주행의 통계적 재현성 주장은 하지 않는다.

peak 최종target은20km/h였다. 당시 재구성 P−0.308511707보다 I기여+0.342248067이 커서 throttle+0.033736361/brake0이었다. 양의 적분 잔량으로 목표초과 중에도 가속명령이 남는 현상은 CONFIRMED. 적분범위±2/포화 시 저장 억제가 있으므로 무한windup이나 anti-windup 부재는 원인으로 확정하지 않는다. 차량 동역학과 GNSS50ms 구간 차분속도의 영향은 SUPPORTED_HYPOTHESIS이며 기여량·특정 수정 효과는 미검증이다. 센서 frame/time 정합과 원측정 재생을 확인했고 GT를 제어 입력으로 대체하지 않았다.

초기CRUISE의 GT>20은3구간/37표본, 최대초과2.040094010km/h(10.200470%), 평균초과1.157058847km/h. 관측span 합1.700000025s / 다음tick까지 표본을 유지하는 ZOH 근사1.850000028s를 구별한다. 재구성 명령3341개 불일치0, 원측정 재생 READY속도3440개 차이0, frame/time 검사 통과. PI 내부값은 직접로그가 아닌 재구성이다. 그래프5개/CSV/입력67파일SHA256/검사 로그를 새 `results/analysis/2026-10-10-urban-speed-overshoot/`에 보존했다.

이번은 **분석 완료 / 개선 미구현 / overshoot OPEN**. Endpoint ego-only 단일actual PASS,10/2 제한PASS,10/3DEMO,원본FAIL을 그대로 유지한다. B UNKNOWN19/SAFETY_STOP24는 별도 관측 문제이며 신호 정책을 수정하지 않았다. M0/M1/M2 정의범위 완료, M3전체/M4/M5 미완료, curve lead RESEARCH/PAUSED,35km/h 미달성 목표를 유지한다. CARLA server/client/tick·actual·추론·설치·production/gain/설정 변경·commit/push·Notion 모두0.

순수 Python 분석은 기존Controller/SensorEgoProvider와 저장입력을 사용했고 simulator/model import를 차단했다. analyze.py 첫실행은 warmup INITIALIZING의 ego=None 자료형 처리오류 exit1; 실제 측정이 없는 초기상태를 구별한 뒤 재구성3341명령/3440READY속도 검사 exit0. 원본/첫실패로그 보존. supplement.py exit0, 그래프는 기존bundled ReportLab/pypdfium2로 생성. 최초B 조향축 범위 문제를 시각검토에서 찾아 figures-v2로 고쳤으며 전체 데이터 축포함 검사/5개 최종 그림 확인. 설치0.

1순위는e≤0에서양의적분잔량해제의오프라인구현검토,2순위는접근구간throttle제한보류. 개선효과·정확한구동계지연·특정gain의정답은미검증이다. 속도초과감소와기존신호/곡률/Endpoint비악화를함께검증하는파일럿기준을제안했으며구현/actual은사용자다음승인대기. 상세 [M3_URBAN_SPEED_OVERSHOOT_ANALYSIS_2026-10-10.md](M3_URBAN_SPEED_OVERSHOOT_ANALYSIS_2026-10-10.md).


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



## 2026-10-12 — 통합 진단 완료

저장된 Baseline/C1/C2/C3 3개 쌍, 총3,339명령을 정확 재구성했다. 양의 적분이 초과 중 throttle을 유지하고 GNSS 구간속도와 비균일 차량응답이 함께 나타났다. Baseline도 brake0에서 진동하므로 전환 문턱이나 적분 정책 추가만으로 해결하지 않는다. 다음 한 방향은 센서 상승률에 따른 제한된 양의 출력 감쇠이며, 적분을 보존하고 초기/감속 회복을 보호하는 최소 설계를 별도 승인 후 검증한다. 계수/효과/변속원인은 미확정. 실제 Controller·설정·평가기준 변경 및 CARLA/튜닝/commit/push 없음. 과거 FAIL/V1/원본 보존. 오늘 작업 종료. 상세: `docs/M3_PI_INTEGRATED_RESPONSE_DIAGNOSIS_2026-10-12.md`.


## 2026-10-12 — Candidate4 출력 감쇠 구현 및 핵심 오프라인 검증

Baseline 적분을 그대로 쓰는 명시적 출력정책 `near_target_rise_throttle` 추가. δ=.5m/s, τ=.1초, 상승률 척도2m/s², 최대감쇠.5 한 세트. 기존 PI 뒤 throttle만 연속 비율 감쇠하고 brake/안전/적분정책/평가기준 유지. 신규10+관련82=92PASS,3,339개 기존 명령·내부상태와6개metrics 일치. 첫 잡음입력 혼입1FAIL 수정 및 기존 cp949 읽기10ERROR를 프로세스-X utf8로 해소했으며 원본 실패로그 유지. 감쇠 중 적분이2까지 증가할 수 있고 기존 anti-windup은 감쇠를 보상하지 않는다는 위험을 확인·기록했다. C3고정입력8.50초에는C4 throttle .039175가 남아 원본C3 brake .046707과 다르며 실제 성능은 미검증. 새 승인 후20km/h fresh 비교가 다음 작업, 이번CARLA/RPC/튜닝/commit/push 없음. 상세: `docs/M3_PI_CANDIDATE4_OFFLINE_2026-10-12.md`. V1 및 이전 기록 보존.


## 2026-10-12 — 속도제어 PAUSED 및 체크포인트

## 2026-10-12 최신 — 속도제어 보류 / 환경 B 개발로 우선순위 전환

사용자 결정: C4 actual 비교와 추가 속도제어 개발은 **PAUSED**, 완료가 아니다. C1/C2/C3 실제 성능FAIL, C4 오프라인92PASS·actual NOT_VERIFIED, overshoot OPEN, 기본Baseline 유지. 최종35km/h·대표환경A/B·정상IN_ODD 성공률90% 목표 유지. M0/M1/M2는 정의된 범위 완료, M3부분완료, M4 ROS2/ScenarioRunner·M5반복평가 미완료다.

기존 Urban ego-only 신호/회전 및10/10 Endpoint 실제PASS를 보존한다. 다음은 **환경B 인접 같은방향 차선변경 경로·측후방 관측 유효성 기반 허용/거부의 최소 오프라인 구현**이다. 측후방 관측 미구현이면 NOT_READY로 actual 차선변경을 차단한다. 이번CARLA 서버/Client/RPC/실제주행·센서실배치·튜닝은 승인되지 않았다.

코드 체크포인트 `e99788835ff2b39ba2391293acfcf555d6285eb7`: 관련56개 소스/설정/테스트 선별커밋. HEAD 아카이브와 선별파일로 만든 별도 복원 작업사본에서 핵심62PASS/exit0, 커밋 내용과 검사사본 일치 확인. C4를 정식 성능PASS로 승격하지 않았다. 경량근거 `docs/checkpoints/M3_CHECKPOINT_2026-10-12.json`. GitHub main 사전조회는 기존HEAD8f9914a와일치했으며 아래 문서커밋 후 정상push 결과를 별도 기록한다. raw/영상/모델/환경/임시물은 로컬보존이며GitHub백업범위가 아니다. 새다차선코드는 이체크포인트와분리한다.



## 2026-10-12 — 체크포인트 완료와 환경 B 첫 구현

기존 개발성과를 코드/문서/V1 원문 보존의3커밋으로 선별 저장하고 일반push 완료. 최종 HEAD와 실제 원격main은1a41596742b8e3f911b3768eb3d0894581fc3fce로 확인했다. Notion 프로젝트 루트·목표·다음 단계 3페이지 갱신 완료. V1 원문 및 기존 미커밋/실제 실패 근거 보존.

새 환경B Town06 road40 lane−3→−4 경로·명시적 세 영역 관측 계약·5단계 상태기계와 기존 Behavior/Controller 연결을 구현했다. 설치Map10기준점 대조와 신규12+관련50=62검사 통과. 초기 위치경계1e−6m 수치오차 보정 전6실패 항목, 기본temp 접근거부27ERROR도 로그 보존하고 수정/환경분리 뒤 같은 검사 통과. 신규 코드와 최종 상태문서는 체크포인트와 별도 미커밋으로 남긴다.

측후방 센서 producer와 실제 Adapter는NOT_READY. CARLA 서버/Client/RPC/주행 없음. 속도제어PAUSED, C1~C3 actualFAIL/C4 actualNOT_VERIFIED/overshoot·anti-windupOPEN, 최종35·A/B·90% 유지. 상세: `docs/M3_LANE_CHANGE_OFFLINE_2026-10-12.md`.


## 2026-10-12 — 환경 B Radar 위험 producer와 Adapter 연결

새 오른쪽 Radar2개 배치·원본ID/frame/time/Ego 대응·반사체 차선기하·RISK/UNKNOWN/INVALID/STALE·정지수집 Adapter를 구현했다. 실제 CLEAR는 미구현/NOT_READY. 콜백부터 기존 센서 EgoState·판단·Baseline 명령까지 핵심80PASS/exit0, 서버/Client/RPC/실제센서생성/주행 없음. 차량속도/TTC는None, 단일점 차분은 별도 불확실 진단일 뿐 실제 성능이 아니다.

최초1FAIL은 .15와3*.05의 fixture 시각 불일치였으며 원본clock사용으로 수정했다. 기존12검사가 중복 수집돼 모듈 import로 수정했다. 초기33검사 로그·수정21PASS·최종80PASS 모두보존. 실제 경로/속도제어/신호/Urban/종점 코드 변경 없음. 새로운 변경은 미커밋 보존, V1 그대로, commit/push/Notion 없음. 상세 `docs/M3_LANE_SENSOR_ADAPTER_OFFLINE_2026-10-12.md`.


## 2026-10-12 — 환경 B 정지 Radar 실제 진입점 준비

정지4장면/320frame·타깃소유정리·독립GT평가·기존session 연결완료. 핵심29PASS, 초기47중46PASS/과거PIhash검사1FAIL 원본유지. 이번준비답변없어actual NOT_RUN, 서버/Client/RPC0. 위 정지시험 보고서 참조.


## 2026-10-12 — 정지 Radar 실제시도 인프라 차단

## 2026-10-12 최신 — 환경 B 정지 Radar actual 시도 / 준비 중 서버 비정상 종료

**BLOCKED_PRECHECK(인프라 실패), Radar 관측 NOT_RUN.** 이번 사용자 준비 답변 후 서버1회 시작(PID12884,16:49:58 KST), 약103초 관찰에 추가 동명 프로세스PID12804가 나타나 `UNEXPECTED_RELATED_PROCESS` 차단. 서버는16:51:45경 exit−1073740791(0xC0000409), supervisor/preparation exit1로 종료됐다. 추가프로세스의역할·비로컬TCP연결1건과종료의인과관계는미확정이다.

우리Client/RPC·Town06전환·Runner·Actor/Radar생성·주행·차선변경0, 재시작0. A빈공간/B전방/C측면/D후방모두NOT_RUN, 수신률N/A, RISK/UNKNOWN/검출판정NOT_EVALUATED. 센서실패나성공으로판정하지않는다. 화면Show단계도도달하지않았다.

사후관련프로세스0/포트0, Actor미생성으로cleanup/World복원NOT_EXERCISED. **포트해제확인과정상서버종료는별개이며정상종료PASS아니다.** 원본로그·실패보존,226개실행소스hash변경0. 기존핵심오프라인29PASS/과거PIhash검사1FAIL도보존한다.

**다음:** 저장된시작·OS·종료근거의좁은진단과로컬접속범위/서버안정성확인계획. 이번에는추가실행·네트워크설정변경없이종료. 새정지관측은별도승인대상이고실제차선변경/CLEAR허용은NOT_READY유지.

[실제 시도 결과 및 준비 기록](docs/M3_LANE_RADAR_STATIC_ACTUAL_2026-10-12.md), 근거 `results/m3/m3lane-20261012-radar-static-01-checks/final-assessment.json`. V1/과거actual/기존미커밋보존,HEAD1a41596742b8e3f911b3768eb3d0894581fc3fce,commit/push/Notion0. 속도제어PAUSED,C1~C3성능FAIL,C4actual미검증,overshootOPEN. 아래는과거시점기록이다.



## 2026-10-12 — 서버비정상종료 저장증거진단

## 2026-10-12 최신 — 환경 B 서버 종료 진단 / 재실행 보류

**추가PID12804 역할미확정,서버PID12884의fatal app exit확인,근본원인UNKNOWN.** Windows Application Error1000/WER1001에서같은서버PID·생성시각·경로/Report ID,오류모듈ucrtbase.dll10.0.26100.9444/offset0xa527e,예외c0000409·데이터7을확인했다. 코드7은FAST_FAIL_FATAL_APP_EXIT분류와일치하지만호출스택이없어유발CARLA함수·GPU/메모리/네트워크원인은미확정이다. WER Report.wer는확보,이벤트의임시덤프/메타데이터는조회시없었다.

추가PID는부모12884/생성16:51:41.082만확인,경로null/명령줄미기록. 정상자식오탐으로확인되지않아기존UNEXPECTED_RELATED_PROCESS차단유지. 원서버Application Error기록16:51:41.162는차단관찰16:51:41.600보다앞선다. observer는종료를호출하지않으므로검사가서버를죽였다는근거없음. 비로컬TCP소유PID12884/연결1건은확인됐으나원인·위협여부미확정.

최근정상3세션과executable경로/작업폴더/서버인자(실행별로그경로제외)동일. Launcher/준비도구도실패당시동일. 별도Unreal.log부재는정상세션에도있었음. 이번은observer의CARLA명령줄·null조회상태기록만추가,판정/차단조건불변. 관련기존66+신규2=**68PASS,exit0**,저장실패6표본차단재현.

**정지Radar 즉시재개NOT_READY.** 예외직전로그/호출스택확보방법·접속범위와새실행범위를먼저확정해야한다. 기존승인은종료됐고새승인/관찰준비/Run ID/manifest필수. 기존4장면위치·Radar배치·판정기준불변. 이번서버/Client/RPC/Actor/주행0,방화벽/드라이버/전역변경0,commit/push/Notion0.

[진단과다음실행조건](docs/M3_LANE_SERVER_DIAGNOSIS_2026-10-12.md). 근거 `results/analysis/2026-10-12-lane-server-diagnosis/`. V1·과거actual·미커밋보존,HEAD1a41596742b8e3f911b3768eb3d0894581fc3fce. Baseline/속도제어PAUSED/C1~C3FAIL/C4미검증/overshootOPEN유지. 아래는과거기록이다.



## 2026-10-12 — M4 thin wrapper 첫 최소 구현

서버 충돌 추가 실행 없이 WER/ProcDump 수집 준비안을 작성하고 ROS2 통신 계층으로 개발 우선순위를 전환했다. Windows 작업 Python/WSL Ubuntu22.04에서 ROS2를 발견하지 못해 설치하지 않았다. 기존 자료형의 JSON/String 변환, 별도 simulation clock 결합, 기존 decide/Controller 호출, 오류 정지 고정 및 선택적 rclpy 노드를 새 파일로 구현했다. 신규16+기존 직접 관련14=30PASS/exit0. 실제 DDS·CARLA 통합 NOT_RUN. 첫14PASS 로그와 최종30PASS 로그를 분리 보존했다. startup discovery 대기와 첫 입력 이후 watchdog을 구분하고 합성 SensorEgoProvider 연결 검사를 추가했다. 기존 코어·M3 코드·V1 불변, 기본Baseline/속도제어PAUSED/FAIL 판정 보존. 상세: [M4 결과](M4_ROS2_THIN_WRAPPER_2026-10-12.md), [충돌 수집 준비](CARLA_CRASH_CAPTURE_PREPARATION_2026-10-12.md).


## 2026-10-12 — M4 ROS2 설치 전 읽기 점검

WSL 실제 Ubuntu22.04.5/amd64/Python3.10.12 확인, ROS2/저장소 부재. dpkg 미완료·hold 없음, systemd/udev 후보 버전 차이는 모의 설치로 확인 예정. WSL BasePath 읽기로 D: 실여유181.6GiB 확인(최초 제한 조회 거부 후 읽기 재조회 성공). 기존 M4/Behavior/Controller 핵심30개가 WSL Python3.10에서 PASS/exit0. 코드 변경·sudo·apt update·설치·DDS·CARLA 모두0. 사용자 지시2절에 따라 계획 저장 후 설치 승인 대기. 상세 M4_ROS2_ENVIRONMENT_PLAN_2026-10-12.md 및 해당 results/analysis 원본 테스트 로그 참조.


## 2026-10-12 — 승인된 Humble 설치 및 실제 DDS 검증

WSL ros2-apt-source1.3.0 등록→apt update→모의 설치(삭제0/상한PASS)→다운로드→설치 완료. 저장소 포함 신규301/업데이트4, dpkg audit0. 패키지70,911,610bytes+저장소4,538bytes+목록31.7MB, dpkg 설치 순증309,515,264bytes. 독립2프로세스×5사례 실제DDS PASS, 정상24+오류 준비8=32명령 direct Baseline 일치. INVALID/STALE/누락/실제Publisher 종료 정지, timeout0.244159699s 및 자동재개차단 확인. 프로세스10개 exit0/포트해제. event_sink 선택 로깅과 한정 DDS 하네스만 추가, 관련16오프라인PASS. 최초 PYTHONPATH 오류·결과폴더 CR 정규화·첫 적분 사후검사 가정 오류와 수정 내역 보존. CARLA·실제 차량 연결0, 코어/V1/M3 보존. 상세 M4_ROS2_DDS_ACTUAL_2026-10-12.md 및 결과 원본 참조. 추가 실행 없이 종료.


## 2026-10-12 — M4 ScenarioRunner/OpenSCENARIO 오프라인 연결

공식 v0.9.16/94ff3b8a 소스를 results/dependencies에 분리 확보, 설치0. Town02 실제 D2 run04 frame5455 배치와 기존 경로의 정지lead xosc/JSON, 센서 EgoEstimate/LeadSelection→기존 FOLLOW/Behavior/Baseline proposal 및 소유권/latch/cleanup 계약 추가. 신규10+기존28=38PASS/exit0, WSL 기존 lxml로 공식XSD PASS. 공식 runtime 파서는 Client/World 의존 때문에 NOT_RUN. 초기 존재하지 않는 test_controller 호출29PASS+1ERROR와 CRLF 검사차단 보존, 실제파일명/명령단위 Git 줄바꿈 해석 수정 후 통과. 실제 OSC callback/sensor lease/명령적용/안전감독·World복원 미연결을 명시. CARLA/ROS 실행·설치·commit/push0. 상세 docs/M4_SCENARIO_INTERFACE_OFFLINE_2026-10-12.md. 기존 V1/M3/M4/actual 보존.

같은 작업 최종: 실제 JSON 로더→기존 코어 전달 검사1개 추가, 신규11+기존28=39PASS/exit0. 공식 README의0.9.16 호환 명시와 CARLA_VER의 구형0.9.13/CLI최소0.9.14 불일치를 확인해 Docker/CI 기본값 재사용 금지를 보고서에 기록했다. runtime 호환성은 여전히 미검증이다.


## 2026-10-12 — ScenarioRunner 격리환경·borrowed Ego hook

사용자 승인으로 WSL Python3.10 새 venv m4-scenario-runner-0916에 공식 SR 요구+carla0.9.16+packaging25패키지를 설치했다. 새 venv pip만24.3.1로 변경(초기22.0.2 dry-run 미지원 원본 보존), import/pip check PASS. 기존 M3/ROS2/Windows 환경 미변경. 공식 AssignControllerAction→ActorControl 호출 경로에 ScenarioController/ScenarioSession/BorrowedSensorLease를 연결, 기존 SensorEgoProvider/FOLLOW/Behavior/Baseline 재사용, applied:false. 2origins 가정을 실제4origins 계약으로 바로잡았다. 부분spawn/stop/기록실패 정리 보완. 초기19PASS 후 최종관련50PASS/exit0, 공식 hook+XSD PASS는 World/센서/모델대역이며 full runtime parser NOT_RUN. 정지평가기는 정상접근·연속정지·안전·정리 요구, 접근1m/GTgap3m는 미승인 제안으로 둔다. MLworker 전달·session supervisor·안전명령적용·GT 수집·World복원은 아직 실제 경계에 미연결. CARLA/Client/RPC/추론/주행/commit/push/Notion0. 상세 M4_SCENARIO_HOOK_OFFLINE_2026-10-12.md 및 results/analysis/2026-10-12-m4-scenario-hook/. V1/과거기록/미커밋보존. 추가 실행 없이 종료.


## 2026-10-12 — M4 시스템 실행 연결과 관리자 확인 차단

SR 동일프로세스 session, 별도실제 RF-DETR worker, 단일actuation/GT독립평가, 원본RGB/명령/물리응답구분, 정리/World복원/서버종료준비를 연결. 핵심76 PASS·공식hook/XSD PASS(대역), 실제저장RGB2/2 추론PASS. 동일요청10km/h와간격/정지수치·관찰준비·앱WER/방화벽2개 및 원복승인받음. Windows UAC취소로 관리자스크립트미시작. 설정적용0/서버0/RPC0/주행0; 읽기재확인 원상태. 사용자에게같은창재요청여부질문후추가실행하지않음. 최초시험오류·callback재현실패보존후최소수정. V1·기존원본/미커밋/FAIL보존, commit/push/Notion/설치0. 상세 docs/M4_SYSTEM_INTEGRATION_2026-10-12.md, 근거 results/analysis/2026-10-12-m4-system-integration/.


## 2026-10-12 — M4 실제 실행 보류 확정

사용자가 “이번에는 실행 보류·현재 결과 저장”을 선택했다. 관리자 권한 확인 재요청과 CARLA 실행을 하지 않고 보고서·HANDOFF V2·STATUS·NEXT_ACTIONS에 보류 결정을 추가했다. 이전 승인/관찰 준비는 이후 새 실행에 재사용하지 않는다. 코드·검사·실제 저장 RGB 추론 근거와 과거 문서 원문 유지. 이번 추가 테스트/설정 변경/서버/RPC/주행/commit/push 없음.

## 2026-10-12 21:20 KST — M4 실제시험 재개 준비, UAC 취소 반환

현재 사용자 관찰·앱별 WER/방화벽 두 규칙 변경·원복 승인을 새로 확인했다. 준비 스크립트의 고정01을 명시적 RunId/덤프 경로로 분리하고 이전 사본을 보존, 구문/읽기 Plan PASS. 새02의 RunAs 1회는 Windows 취소 반환으로 관리자 스크립트 미시작/호출 exit1. 같은 창 재요청 없음. 재확인에서 키 없음·두 규칙 원래값·새 폴더 없음·프로세스/포트0, 부분적용0이라 원복 불필요. 서버/Client/RPC/센서/추론/명령/주행0, actual NOT_RUN. 기존76검사 및 저장RGB2장 근거 재사용, 코어/설정 변경·commit/push/Notion0. V1/과거actual/미커밋 보존. 상세 M4_SYSTEM_INTEGRATION_2026-10-12.md 최신구간 및 results/analysis/2026-10-12-m4-system-integration/resume-02/. 추가 실행 없이 종료.
## 2026-10-12 — M4 재개03, 관찰 확인 면제 및 방화벽 준비 오류 원복

새 명시적 승인으로 일반 관찰/준비 질문 없이 진행. 실제 관찰 NOT_CONFIRMED와 같은RunId·지시해시 면제를 분리해 Python/PowerShell 승인경계만 수정, 관련 Python2검사·PS14사례PASS/exit0. 기존76 PASS/RGB2장실제추론 재사용. Apply UAC1회는 허용됐으나 기존 두 규칙의 EdgeTraversalPolicy DeferToUser와 추가주소 조건충돌로 exit1, 앱WER/덤프폴더부분생성. Restore UAC1회/exit0 후독립읽기에서 WER제거·원래규칙/DeferToUser·프로세스/포트0 확인. 실제서버/RPC/센서/추론/명령/주행0, actual NOT_RUN; finalize없음. 추가Edge정책변경은제안만, 동일Apply재요청/추가시험0. V2최상단 운영원칙·결과와STATUS/NEXT/보고서 누적. V1/기존원본·미커밋보존, commit/push/Notion0. 상세 M4_SYSTEM_INTEGRATION_2026-10-12.md 및 results/analysis/2026-10-12-m4-system-integration/resume-03/.
## 2026-10-12 — M4 재개04, 실제 방화벽 준비·원복 통과 / 세션 검사 차단

새승인으로 두기존CARLA규칙 Edge Block→주소/포트 제한·WER실제적용/readback PASS. 부분실패finally/별도복구·동시변경거부5사례대역PASS. 서버PID6600 1회시작, 준비게이트/표시PASS, WSL실제RPC 초기상태조회 후 버전·지도 일치검사 실패. 원값을검사뒤저장하던누락으로 구체항목미확정, 주행/센서/파서/Actor생성0. 별도worker저장RGB warmup SUCCESS/exit0, runtimeexit1. 소유서버exit0/프로세스·포트0이나World복원미확인. 부모/자식supervisor-exit.json충돌별도발견. WindowsRestoreexit0 후원본readback PASS. 원복후finalize NOT_PASSED/exit1(성능FAIL아님). 원본보존 후 snapshot선기록/종료파일분리만수정하고 각각1검사PASS, 추가서버0. V2/상태/보고서누적, V1·기존원본·미커밋/FAIL보존, commit/push/Notion0. 다음은 개별버전·지도값확보의제한연결진단. 근거 resume-04 및 results/m4/m4sr-20261012-stopped-lead-04*.

## 2026-10-12 M4 재개05 — 읽기진단 및 지도 검사 시점 수정

서버1회에서 client/server0.9.16·초기Carla/Maps/Town10HD_Opt 확인. Town02 로딩 전 guard의 MAP_MISMATCH 재현. 원문/부분실패 사전기록과 초기복원/최종지도 검사 분리. 관련10PASS, 최초9PASS/1FAIL은 버전단독 대역에 지도불일치도 넣은 fixture 오류로 입력수정·로그보존. Windows Apply/Restore exit0·독립readbackPASS, 서버/진단/감독exit0·프로세스/포트0. World쓰기/Actor/tick/추론/주행0, 새실행0. 재개04 World복원 NOT_CONFIRMED와 actual NOT_RUN 유지. 상세 docs/M4_SYSTEM_INTEGRATION_2026-10-12.md 상단 및 resume-05 원본. V1·미커밋·과거증거 보존, commit/push/Notion0.


## 2026-10-12 M4 재개06 — 실제 지도/Actor 진입, 준비중단·서버충돌

서버1회/가속주행시도0. Town10HD_Opt→Town02 로딩·Actor/센서생성까지 확인. 첫준비t4.2025186755/frame54625에서 lead수직속도−1.47m/s에 STATIONARY_LEAD_MOVED 중단. GNSS/IMU callback0·실시간앞차인지0·정상FOLLOW NOT_RUN. fullbrake4회 반환. 센서/worker정리후 서버 ACCESS_VIOLATION·exit3와ClientTimeout/exit134, World복원·Actor전체최종조회 미확인. Windows Restore/독립readbackPASS·프로세스/포트0. Unreal자체dump595343bytes 및CrashContext보존. 과거raw/FAIL/재개04미확인 보존. 실행전 새승인예산/worker정리순서만수정, 관련2PASS; 전체회귀재실행0. runtime result미생성은 분석폴더 partial-actual-assessment로만 보충, 원본조작0. 추가실행/튜닝/commit/push/Notion0. 다음은저장근거오프라인분석. 상세 M4_SYSTEM_INTEGRATION 상단.


## 2026-10-13 — M4 재개07 오프라인 안정화·복원 경계

재개06 최초낙하 감독문제 확인 후 물리준비→센서준비 분리, SR Provider 단일Actor정리, 단계별복원영수증/서버불능 미확인 처리. 로컬덤프와PDB일치로 지형렌더링 AnyThreadTask+0x76/thread16828 확인; 최초유발원인은OPEN. 최종Python17PASS/PowerShell3사례·구문PASS, 최초fixture오류도보존. CARLA/RPC/관리자/시스템변경0. 실제FOLLOW NOT_RUN·재개06NOT_PASSED·World복원미확인 유지. [분석/수정/타임라인](M4_SYSTEM_INTEGRATION_2026-10-12.md), 근거 resume-07. V1·과거실험/덤프·미커밋보존, commit/push/Notion0.


## 2026-10-13 — M4 재개08 결과

`m4sr-20261013-brake-only-08` 서버1회/정상주행0/양의throttle0/재시도0. ActorPreparation1.30s내 연속1s PASS, 실제 GNSS/IMU/RGB/Radar2/2 및 live RF-DETR1회 PASS. 센서·워커정리PASS, 즉시Ego잔존경고후 최종Actor목록0 확인. 초기지도복원 load_world 중 재충돌(runtime139/server3)로 World복원 NOT_VERIFIED/전체NOT_PASSED. Windows원복독립PASS·프로세스/포트0. 정상FOLLOW NOT_RUN, M4미완료. 다음은 새 crash/복원호출·Actor확인경계 오프라인검토, 새실행은별도승인. 코어/기준/기존PASS·FAIL보존. 상세는 docs/M4_SYSTEM_INTEGRATION_2026-10-12.md 상단 및 results/analysis/2026-10-12-m4-system-integration/resume-08/actual-assessment.json. 추가실행·튜닝·commit/push/Notion0.

---

관련 Python20PASS/exit0. 최초 fixture1FAIL 및 RGB/BGRA 분석 오류는 보존.


## 2026-10-13 — M4 재개09: Town02 초기 실행 구조 준비 / native 충돌 원인 OPEN

A안 M4Town02 초기설정 사본·엄격한 실제map/WorldID gate 준비. 동일지도 무로딩 복원/다른지도 Legacy 복원 유지, Actor 중간PENDING와 최종잔존 분리. Python17PASS·PS13+26 assertions PASS/exit0(오프라인). 실제지도적용·충돌회피 NOT_RUN/원인OPEN, 서버·RPC·UAC0. 재개06/08 NOT_PASSED/FOLLOW NOT_RUN/M4미완료 유지. [상세](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md), [활성V2](CHATGPT_HANDOFF_V2.md). V1/과거기록/미커밋·raw보존, commit/push/Notion0.



## 2026-10-13 — M4 재개10: UAC 취소로 실제 진단 NOT_RUN

**실제 초기 Town02·동일 World·센서 준비·정리·설정 복원·서버 종료는 이번에 확인하지 못했다.** Windows 권한 요청이 `사용자가 작업을 취소했습니다`로 종료되어 설정 적용 전 차단됐다. 새 계획 Run `m4sr-20261013-town02-brake-only-10`, UAC Apply 요청1회, 상위 실행 exit1/`DIAGNOSTICS_APPLY_FAILED`; 서버·Client/RPC·Actor·센서·추론·정상주행·양의 throttle·자동 재시도 모두0. 서버 exit은 없음(NOT_RUN).

사후 독립 readback PASS: 방화벽 두 규칙의 PersistentStore/ActiveStore 모두 원래 Any·DeferToUser와 일치, CARLA WER 키·이번 덤프폴더 없음, 관련 프로세스·TCP/UDP 포트0. 설정을 적용하지 않았으므로 원복 호출도 NOT_RUN이며, 이를 실제 원복시험 PASS로 부르지 않는다.

실행 전 최소 보완: A~E의 서버 World.id·지도·frame·simulation time 기록과 동일성 검사, 공급한 SR/프로젝트 Client의 지도 변경 API 시도 기록·호출 전 차단, 재개10 저장 RGB 워밍업 생략, 새 승인·Run ID·서버1회 예산 분리. 관련 Python5PASS/exit0 및 PowerShell 구문·승인 분기 PASS. 코어·ActorPreparation·BRAKE_ONLY 최종 경계·센서 기준·Launcher 기본값 불변. 실제 적용효과는 미검증이다.

다음 하나: **새 재개 지시가 있을 때 정식 UAC부터 같은 무가속 M4Town02 진단을 새 기록으로 수행**. 현재 권한창 반복 요청·서버 실행0, 정상 FOLLOW 준비완료 판정 불가. 재개06/08 NOT_PASSED·World복원 NOT_VERIFIED, Unreal 원인 OPEN, M4미완료 유지. V1·과거V2·실제 원본·기존 미커밋 보존, commit/push/Notion0. 근거: `results/analysis/2026-10-12-m4-system-integration/resume-10/`의 `preparation-assessment.json`, `admin-apply-result.json`, `execution-closed.json`, `post-cancel-readback.json`, `boundary-tests.log`, `preservation-check.json`.


## 2026-10-13 — M4 재개11: UAC Apply·Restore PASS / 실행 보조 종료코드 전달 오류 / CARLA NOT_RUN

**이번에는 UAC를 통과했지만 실제 초기 Town02·동일 World 유지·Actor 정리·World 설정복원·서버 정상종료는 확인하지 못했다(NOT_RUN).** 새 `m4sr-20261013-town02-brake-only-11`의 Apply 관리자 프로세스 exit0/설정 적용·내부 readback PASS 후, 상위 스크립트가 미정의 `$LASTEXITCODE`를 읽다가 중단했다. 관리자 작업 실패가 아니라 성공 반환 전달 오류다. 정식 Restore도1회/exit0으로 완료하고 별도 독립 readback PASS를 확인했다. 서버·Client/RPC·Actor·센서·추론·양의throttle·정상FOLLOW·자동재시도0.

새 승인ID/Run/예산 연결만 runtime·supervisor에 추가; 재개10의 World/센서/안정화/제동 로직 및 Launcher 기본값 그대로. 새 승인 분기와 금지 범위 검사 PASS, 기존5PASS는 재실행 없이 재사용. 성공 helper의 명시적 `exit 0` 누락→StrictMode 오류를 작은 별도 PowerShell 대역으로 재현하고 `exit 0` 추가 시 반환 성공을 확인했다. 실제 호출 원본은 보존했으며 수정 대역으로 UAC/서버를 다시 호출하지 않았다.

방화벽 두 규칙은 양 저장소에서 원래 Any·DeferToUser 등 모든 필드 복원, 앱별 WER 키 제거, 관련 프로세스·포트0 독립확인. 새 덤프폴더의 쓰기 확인 파일은 보존. 상위 `execution-closed.json`의 ApplyExit/RestoreExit null은 전달 오류이며 실제 관리자 자식 exit0과 구분한다. 준비 완료 approval·서버 예산·runtime 원본은 생성되지 않았다.

다음 하나: **다음 실행 보조 스크립트에 성공반환 `exit 0`을 적용한 뒤 새 승인·새 기록으로 동일 무가속 진단**. 이번에는 추가 UAC/서버 재시도 없이 종료. 재개06/08 NOT_PASSED·Unreal 원인 OPEN·정상FOLLOW NOT_RUN/M4미완료 유지. V1·과거V2·raw/덤프·미커밋 보존, commit/push/Notion0. 재개10의 OS 취소 메시지는 직접 취소자나 창 표시 여부의 증거가 아니며, 사용자가 창을 놓쳤을 가능성도 미확정이다. 이번 UAC 통과를 모든 원격접속 방식의 호환성 증명으로 해석하지 않는다. 근거 `results/analysis/2026-10-12-m4-system-integration/resume-11/`, 상세 보고서 상단.


## 2026-10-13 — M4 재개12: 종료코드 수정·동일 Town02 World 복원 PASS / 센서 준비·전체 Actor 정리 미완료

**PowerShell 반환 오류는 실제 경로에서 해결됐다. 초기 Town02와 A~E 동일 World, 차량 안정화, settings/weather/view 복원, 서버 정상 종료 및 Windows 원복은 PASS. 실제 센서 준비와 전체 신규 Actor 정리는 미완료여서 전체 NOT_PASSED다.** 정상 FOLLOW NOT_RUN/M4 미완료 유지.

새 `m4sr-20261013-town02-brake-only-12`, Apply1/Restore1 각각exit0·독립readback PASS, 서버1회 PID24488/exit0·supervisor0·프로세스/포트0. Runtime1/상위1은 실제 `DETECTOR:BACKEND_TIMEOUT` 실패 전달이며 이전 미정의 `$LASTEXITCODE` 오류가 아니다. 재시도·양의throttle·정상주행0. 실제map `Carla/Maps/Town02`, A~E 모두 World ID `10247883297819353136`, 프로젝트/SR Client map API 시도·전달0/복원load0.

ActorPreparation1.30s/안정연속1.00s PASS·수평변위0. GNSS/IMU/RGB/Radar 각각2 callback(frame118850/118851), Radar60/67점. 첫 실제RGB 추론이 기존2s 응답제한을 초과해 센서readiness FAIL/4-origin 최종readiness 미확인, 저장RGB warmup0. 워커420은 종료-9/forced_kill, alive=false로 종료됐지만 정상정리FAIL. 센서·명시소유 차량/충돌센서8개는 제거, vehicle/walker/sensor 최종0. 다만 초기없던 **Actor116이 최종목록에 남아 전체 신규Actor잔존0 FAIL**. 타입·소유권 실측 미기록이며 공식 ChangeRoadFriction이 static.trigger.friction을 직접 spawn하는 코드와 관련 가능성만 있다(가설).

중간목록 차량2/센서6은 PENDING으로 보존하고 뒤 최종범주0과 구분했다. settings/weather 일치·view 위치/각오차0·같은World RPC readback은 PASS지만 모든 환경Actor 복원 완료로 확대하지 않는다. 이번 서버 충돌 관측없음·WER덤프0, 재개06/08 NOT_PASSED 및 Unreal 근본원인OPEN 유지.

실제 `resume-12/invoke-admin.ps1` 성공시exit0/실패자식code보존, `run-once.ps1`은 별도 PowerShell 자식의code를 직접수집. 실제helper/parent 대역8PASS 및 새승인분기PASS; 전체회귀·저장RGB재추론0. runtime/supervisor는 새승인·Run/예산 바인딩만 추가, 코어·PI·센서·Launcher기본/공식SR/XOSC/렌더/수치 불변. V1·과거V2·actual/덤프·미커밋 보존, commit/push/Notion0.

다음 하나: **저장 근거로 첫 실제RGB 응답 timeout과 추가Actor116의 생성·정리 소유권을 오프라인 점검**. 한 번 더 실행하거나 timeout/센서기준을 완화하지 않는다. 정상FOLLOW 재개는 아직 보류. raw `results/m4/m4sr-20261013-town02-brake-only-12/` 및 `-checks/`, `-server/`; 파생판정/검사/Windows영수증/보존대조 `results/analysis/2026-10-12-m4-system-integration/resume-12/`. 상세는 기존 M4 시스템통합 보고서 상단.


## 2026-10-13 — M4 재개13 오프라인 원인 분석

READY=predict0회 모델로드, timeout후 부모즉시kill을 코드/source manifest로 확인. 내부지연UNKNOWN, Actor116정체UNKNOWN(공식default friction spawn미등록은 확인). 저장warmup 추가/timeout완화/자동Actor삭제 없이 IPC 단계·종료이유·spawn호출부/타입 계측, 같은World 전체신규Actor잔존 gate 추가. 관련44PASS/exit0. 첫42검사 errors18은 신규close기록pid중복 및 후속파일정리오류, 수정42PASS 후 기록IO실패가자원정리를막지않는2검사추가44PASS; 최초로그보존. actual/UAC0, 기존코어·공식SR·V1/원본·미커밋보존. 세부는 M4_SYSTEM_INTEGRATION_2026-10-12.md 최상단 및 resume-13 파생근거. 새승인전 추가실행없음.


## 2026-10-13 — M4 재개14: 첫 live RGB 성공 / 마찰 Actor 정리 누락 실측 확인

**첫 실제 RGB는 warmup0에서 요청1/frame119734의 predict·응답·부모 검증까지 성공했다(왕복1.385971495s<2s). 이번 timeout은 재현되지 않았으므로 재개12의 초과 단계·원인은 UNKNOWN이다.** **이번 최종 신규잔존 Actor116은 실제 `static.trigger.friction`이며 공식 `ChangeRoadFriction.update()` 직접 생성→Provider 미등록→cleanup 후 잔존을 같은 Run에서 확인했다.** 과거 재개12의 숫자116 정체를 소급 확정하지 않는다.

- 새 `m4sr-20261013-town02-brake-only-14`, 서버1회 PID15728, warmup0/live1/재시도0/FOLLOW0/양의throttle0. Runtime·상위exit1/전체NOT_PASSED는 `ALL_NEW_ACTOR_CLEANUP_NOT_PASSED`이며 추론 실패가 아니다.
- worker420: 모델 import7.435671s/load3.325191s 후 READY(predict0). 첫 live predict1.325228s, 계측 inference구간1.341660s, worker 응답 elapsed1.344163s, 부모1.385971s. 모두 해당 프로세스 monotonic 차이이며 순수 GPU 시간이나 이전 timeout의 소요시간이 아니다. READY→부모 첫요청2.189703s에는 시나리오/Actor 준비가 포함된다.
- GNSS/IMU/RGB/Radar 각각2 callback, frames119733/119734, Radar60/67점, 기존4-origin·front readiness PASS. Actor 안정화1.30s/연속1.00s PASS. 명령경계31회 fullbrake API반환, 실제29회 throttle0/brake1 readback. 정상FOLLOW/센서물리값 전체검증 아님.
- worker는 EOF→wait→exit0/forced=false로 정상종료. kill0. 프로젝트센서6개 및 SR차량2개 최종제거, 초기111개→최종112개(신규116 하나). 생성 직후/정리 직전 SR pool은 [112,113]뿐. 미확인Actor임의삭제0. settings/weather/view PASS와 전체Actor복원 FAIL을 분리한다.
- 초기 Town02, A~E World ID `343718626765867280` 동일, 공급한 프로젝트/SR Client 지도API시도·전달0/복원load0. settings/weather 일치·view오차0. 서버exit0/강제종료false/프로세스·포트0, 이번충돌관측없음/WER덤프0. Apply1/Restore1 각각exit0, 방화벽 Active/Persistent·WER 독립원복PASS.
- 실행 전 최소 보완은 새 승인/Run/예산 연결, 부모 session_id, spawn반환후 frame/time·Provider목록 및 cleanup직전 typed pool 기록/기록실패시cleanup유지다. 관련5검사+추가2대역PASS 및 Python/PowerShell 승인경계PASS; 전체회귀·모델워밍업0. 코어/PI/센서·2초·ActorPreparation·공식SR/XOSC 불변.

다음 하나: **새 지시 후 `scenario_runtime.py`의 `PacedWorld.spawn_actor`/`cleanup_manager_once` 경계에서 확인된 ChangeRoadFriction 생성 핸들의 소유권 등록·한 번 정리만 보완**. 광범위 static삭제/하드코딩116/공식SR수정 금지. 첫 RGB timeout은 미재현·원인OPEN으로 보존하고 이번에 warmup/timeout/정리정책을 변경하지 않는다. 정상FOLLOW NOT_RUN/M4미완료/재개06·08·12 NOT_PASSED/Unreal원인OPEN 유지.

실제 원본 `results/m4/m4sr-20261013-town02-brake-only-14/` 및 `-checks/`, `-server/`; 분석·영수증 `results/analysis/2026-10-12-m4-system-integration/resume-14/actual-assessment.json`. 상세 [M4 보고서](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md). V1·과거V2·원본/덤프·기존미커밋 보존, commit/push/Notion0. 승인된 단일진단 종료, 추가실행 없음.

---



## 2026-10-13 — M4 재개15: 확인된 마찰 Actor 소유권·단일 정리 오프라인 보완

**공식 ChangeRoadFriction이 현재 세션에서 생성한 반환 핸들만 별도 등록하고 manager 정리 시도 이후 한 번 정리하도록 수정했다. 기존 소유권 및 최종 전체 신규Actor 검사는 유지했다. 오프라인25 PASS/exit0, 실제 CARLA 적용은 NOT_RUN이다.** 재개14 actual 전체NOT_PASSED를 소급 변경하지 않는다.

- 변경은 `src/autonomy/adapters/scenario_runtime.py`와 신규 `tests/test_scenario_resume15.py`. `bind_friction_owner`는 고정 공식클래스/소스경로·세션/World·초기Actor목록을 묶는다. `spawn_actor`는 실제 caller code와 인스턴스 클래스가 공식 update와 일치하고 현재세션/World/Actor World 및 Provider 미등록을 확인한 뒤 실제핸들을 `_owned_friction`에 저장한다. ID116/type만으로 소유권을 추정하지 않는다.
- `cleanup_manager_once`는 정리 직전 Provider ID를 보존하고 공식 manager cleanup의 `finally`에서 `cleanup_friction_once`를 호출한다. 정상·일반예외 모두 단일정리를 시도하며 manager timeout이면 추가 Actor RPC를 차단하고 실패를 남긴다. cleanup시 세션/World를 재확인하고 Provider 소유권이 겹치거나 불명확하면 삭제하지 않는다.
- 기존 manager guard + 별도 friction cleanup guard로 재호출/오류 후 재삭제0. 이미 제거된 핸들은 ALREADY_REMOVED, destroy false/예외/소유권불명은 실패. destroy 반환 true도 최종World readback까지 성공으로 세지 않는다. `scenario_lifecycle.py`와 전체신규Actor잔존 gate는 원문불변이다. 새tick/sleep/광범위삭제/공식SR수정0.
- 최종 신규18+관련7=25PASS. 공식 update 메서드만 실제 소스에서 추출해 비활성 대역에 연결했으며 CARLA/SR 전체실행이 아니다. 정상/예외/timeout정리, 초기·타소유Actor보존, 세션/World불일치, API성공후잔존FAIL, 중복destroy방지 및 Runner의 실제 연결 경계를 검사했다. 최초 대역좌표누락·검사선택명오류는 수정하고 실패로그도 보존했다.

다음 하나는 **새 사용자 실행 승인 후 M4Town02 동일World·BRAKE_ONLY 단일 실제진단에서 등록→manager정리→해당핸들destroy 1회→최종전체신규Actor0을 실측**하는 것이다. 새Run/승인·정식Windows준비/원복·기존사전검사 필요. 이번에는 실행승인분기를 추가하지 않았고 서버/Client/RPC/시나리오/추론/UAC/주행0, 정상FOLLOWNOT_RUN/M4미완료다. 첫RGB2초·warmup0·worker종료·ActorPreparation·PI/코어/센서/안전 불변. 재개12timeout과 재개06/08UE원인OPEN, 과거실패원본/V1/과거V2/미커밋보존, commit/push/Notion0.

근거: [M4 보고서](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md), `results/analysis/2026-10-12-m4-system-integration/resume-15/`의 tests-final.log/runtime-change.diff/preservation-check.json.

---



## 2026-10-13 — M4 재개16: 마찰 Actor 단일 정리·전체 World 복원 실제 PASS

**예. 실제 CARLA에서 공식 마찰 Actor를 정확히 한 번 제거했고 전체 신규 Actor 잔존 0, 실제 센서 준비, 동일 World 복원, 서버 정상 종료를 모두 확인했다. 이번 PASS는 BRAKE_ONLY 단일 진단에 한정한다. 정상 FOLLOW는 NOT_RUN이며 M4 전체는 미완료다.**

- 새 Run `m4sr-20261013-town02-brake-only-16`, 서버1회/PID19856, 무가속 시나리오1회. Apply1/Restore1 각 exit0, runtime·supervisor·최상위 exit0. 추가 실행/재시도0.
- 공식 `ChangeRoadFriction.update()`(고정 SR atomic_behaviors.py:309)가 반환한 `static.trigger.friction` Actor116, World`2958089363121415066`를 이번 세션 소유로 등록했다. 초기111개 및 Provider pool112/113에 미포함임을 확인했다. ID는 이번 실제 반환값이며 재개14/12와 같은 객체라는 뜻이 아니다.
- manager START→RETURN→등록 핸들 destroy START 1회→RETURN true→최종 World readback ABSENT. 초기111개→최종111개, 초기 ID/type 집합 일치, 신규잔존0/초기누락0; 차량·보행자·센서도 각각0. 중간120개/PENDING_FINAL_READBACK은 보존하며 최종111개와 구분한다.
- 두 차량 안정화1.30 simulation초/연속1.00초 PASS. GNSS/IMU/RGB/Radar 각2 callback(frames118145/118146), 4-origin·front readiness PASS, Radar60/67점. 실제 RGB 요청1 왕복1.403661279초<2초, predict1.343494804초. warmup0, worker421 EOF→wait→exit0/kill0. 센서 물리값 전부나 정상 FOLLOW 인지성능 검증은 아니다.
- 양의 throttle0: full brake API31회·실제 제어 readback29회 모두 throttle0/brake1. FOLLOW0. 초기 Town02, A~E World`2958089363121415066` 동일, 제공된 프로젝트/SR Client의 load/reload 시도·전달0, 복원load0. settings/weather 일치·view오차0, 서버 종료 전 RPC 확인 PASS.
- 서버 exit0/강제종료false, 관련 프로세스·포트0. 해당 구간 Application Error/WER 기록0, 앱별 새 덤프0으로 이번 충돌 관측 없음. 방화벽2개 ActiveStore/PersistentStore와 WER 독립 원복 확인 PASS.

이번 소스 변경은 새 `m4-resume16`/Run ID/예산 연결(`scenario_runtime.py`, `invoke_m4_scenario_session.ps1`)뿐이다. 재개15 PacedWorld 구현 불변 및 기존25 PASS를 재사용하고 새 Python 승인경계·PowerShell dispatch/parse 검사만 통과했다. 공식SR/XOSC/코어/PI/센서/2초/ActorPreparation 불변. 실제 `result.json`의 외부정리 대기 상태 원문은 그대로 두고 후속 종료영수증을 합친 별도 `actual-assessment.json`으로 제한 PASS를 판정했다.

다음 하나: **새 사용자 승인 후 동일 Town02에서 정지 선행차에 센서 기반 FOLLOW 단일 시험을 검토**한다. 요청상한10km/h(기존 FOLLOW가 추가 제한), 초기gap10±0.5m, 정상접근≥1m, 목표gap3m/최종GT2.5~4.5m, GTgap<2m 안전중단, 센서·GT≤0.2m/s 연속1초, lead준비2초/관측18초, 안전감독 개입은 정상 성공 제외. 이번에는 실행하지 않는다.

재개06·08·12·14 NOT_PASSED 유지. 재개12 RGB timeout 및 재개06·08 Unreal 근본원인 OPEN. V1/과거V2/실행원본·덤프/기존미커밋 보존, commit/push/Notion0. 근거: [M4 보고서](M4_SYSTEM_INTEGRATION_2026-10-12.md), `results/analysis/2026-10-12-m4-system-integration/resume-16/actual-assessment.json`, `results/m4/m4sr-20261013-town02-brake-only-16/`와 `-checks/`, `-server/`.

---



## 2026-10-13 — M4 재개17: FOLLOW 사전조건 미충족으로 실제 실행 차단

**ScenarioRunner 센서 기반 FOLLOW의 정상 접근·정지는 이번에 확인하지 못했다. 실제 실패 주행이 아니라 PREFLIGHT_BLOCKED / 실제 FOLLOW NOT_RUN이다.** 새 사용자 지시의 필수조건 중 정상 명령 readback·불일치 중단과 FOLLOW 활성화 기준 관측창 연결이 현재 코드에서 충족되지 않아, 지시7절의 사전검사 실패 시 주행 금지 조건을 적용했다. UAC/서버/Client·RPC/추론/Actor/실제throttle/정상주행 모두0회, Windows 변경·원복 작업0회다.

- 예정 Run `m4sr-20261013-town02-follow-17`과 이번 지시 해시를 `resume-17/request-scope.json`에 새로 기록했다. 실행허가·준비완료 영수증을 허위로 생성하거나 이전 실행예산을 재사용하지 않았다. 실제dispatch는 하지 않았다.
- **명령확인 조건 FAIL:** `ScenarioActuation.step()`의 `get_control()`과 불일치 중단은 `brake_only` 분기 안에만 있다. 기존 정상경로 대역에 유효센서 입력과 요청 throttle0.2/steer0.1, 불일치 readback throttle0.9/steer0.8을 준비해도 get_control 호출0, 정상명령적용 반환true, abort_reason=null이었다. 실제 CARLA 명령이 어긋났다는 증거가 아니라 확인·중단 경계가 없다는 오프라인 근거다.
- **관측창 원점 조건 FAIL:** 기존 XOSC Act/Storyboard StopTrigger는 각 SimulationTimeCondition(18,greaterThan)이며 공식 timer는 initialise의 GameTime을 기준으로 한다. `ProposalLoop.normal_start`는 최초ready에서 저장될 뿐 종료조건에 사용되지 않는다. 공식 timer 클래스만 실행한 합성 예: timer0초/FOLLOW1.4초→timer18.05초에서 종료조건SUCCESS지만 FOLLOW경과16.65초. 실제 재개17 주행시간 측정값은 아니다. 무조건18초를 더하거나 공식시계를 초기화하지 않았다.
- 이번 실행용 코어/Controller/안전감독/센서/모델/공식SR/XOSC/런타임 소스 변경0. 기존 테스트 대역과 고정 공식timer를 사용한 작은 재현 스크립트만 작성했다. 재현절차 exit0은 두 필수조건 PASS를 뜻하지 않는다. 전체회귀/실제재시도0.

다음 하나는 **FOLLOW 실행경계의 최소 오프라인 보완**이다: 정상 명령의 요청·적용·readback 일치 검사/불일치 즉시기존안전정지, 명시적 FOLLOW_ACTIVE 전이와 해당시각 기준18초 종료 연결을 한 범위로 정리한다. 기존XOSC원본의 독립18초 트리거와 새시계가 중복 종료하지 않도록 실행사본/Adapter의 정확한 수정범위를 먼저 확정해야 한다. 기준완화·PI튜닝·무조건시간연장·GameTime조작은 제안하지 않는다. 이번에는 해당보완과 실제시험을 수행하지 않았다.

재개16 BRAKE_ONLY 제한actualPASS와 과거06/08/12/14 NOT_PASSED 그대로 유지. 정상FOLLOW NOT_RUN/M4미완료/재개12RGBtimeout·Unreal근본원인OPEN. V1·과거V2/문서·미커밋 및 실제원본 보존, commit/push/Notion0. 근거: [M4 보고서](M4_SYSTEM_INTEGRATION_2026-10-12.md), `results/analysis/2026-10-12-m4-system-integration/resume-17/preflight-result.json` 및 `preflight-check.log`.

---



## 2026-10-13 — M4 재개18: FOLLOW 실행경계 오프라인 PASS / actual NOT_RUN

정상명령을 다음 기존 SR frame에서 readback(throttle/brake/steer·flag) 확인한 뒤에만 다음가속/평가를 허용하도록 보완했다. 불일치·예외·stale frame은 즉시제동, 다음tick 제동미확인은 PASS차단. FOLLOW_ACTIVE에서 한 번 시작하는18초 단일 종료owner와 조기정지후보/timeout/abort 분리, 실행XOSC사본의 레거시18초3경로 제거를 구현했다. 신규24+관련60=84PASS/exit0; 공식schema/parser/Act·Event·Story트리 및 manager종료/cleanup 대역PASS. 실제CARLA/Client/RPC/추론/UAC0.

재개16 BRAKE_ONLY actualPASS·재개17 PREFLIGHT_BLOCKED·V1/과거V2·실제원본 유지. 다음은 새승인 후 M4Town02/warmup0/동일World 경로를 새정상FOLLOW ID에 연결하는 사전검사와 단일actual 검토. 기존승인ID별분기 때문에 Legacy 경로로 자동진입하지 않도록 확인 필요. 정상FOLLOW NOT_RUN/M4미완료, RGBtimeout/Unreal근본원인OPEN. 상세 [M4보고서](M4_SYSTEM_INTEGRATION_2026-10-12.md), `results/analysis/2026-10-12-m4-system-integration/resume-18/`.

---



## 2026-10-14 기록 — 재개19(10/13 actual): 정상 readback PASS / FOLLOW NOT_PASSED

새서버1·FOLLOW1, 64개 정상명령 다음frame readback64/64 PASS. FOLLOW_ACTIVE3.20s에 유효선행차 상실로 안전제동·다음tick 확인 후 종료했다. frame114220 추론SUCCESS/최대차량confidence0.071740<기존0.1·Radar70점·선택exists=false. 신뢰도 급락원인OPEN, threshold변경0. GT최고8.736km/h·전진5.025m·최종gap4.966m·정상정지hold0s로 전체NOT_PASSED. 18초만료·정상완료 actual 미도달. Actor111→111/신규0, 같은Town02 World·settings/weather/view복원, 서버exit0, Windows독립원복PASS. 재시도0/M4미완료/ROS2미통합/과거FAIL·RGBtimeout/UE원인OPEN 유지. 상세 [V2](CHATGPT_HANDOFF_V2.md), [M4보고서](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md).

---


## 2026-10-14 — 재개20: 관측 소실 단계 확인 / 운영 코드 변경0

저장 RGB/Radar 분석에서 114220의 큰 차량영역이 suitcase0.556560으로 출력되어 클래스 제외됐고, 남은 차량10개도0.1미만이라 연결0→유효선행차소실→안전중단한 것을 확인했다. 0.071740은 다른 작은 bbox의 차량최댓값이다. Radar70점 중54점은 제외된 큰상자에 기하적으로 겹치지만 실제연결·차량정체성 성공이 아니다. 분류변화의 근본원인UNKNOWN, 임계값불변. 저장출력5프레임재계산·집중7PASS, 실제추론/CARLA/UAC0·운영소스변경0. 다음은 새승인 후 저장RGB 고정조건 검출재현 검토. 재개19 readback64/64·안전제동·정리PASS, 전체FOLLOW NOT_PASSED·18초만료미검증·M4미완료 유지. [상세](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md), [활성V2](CHATGPT_HANDOFF_V2.md).

---


## 2026-10-14 — 재개21: 시험 날씨 계약 미확인 / 재추론 보류

재개19 초기·Actor전·복원날씨는30°/250°/cloud10/fog10으로 M3ClearNoon45°/−1°/cloud5/fog2와 다름. FOLLOW중 실제weather readback미기록으로 맑은주간 일치UNKNOWN/NOT_VERIFIED. XOSC날씨미지정과 공식SR기본날씨 적용경로 확인, 실제적용값/오분류인과관계UNKNOWN. 복원PASS를시험조건PASS로사용하지않음. 조건부 RGB4장추론NOT_RUN, CARLA/UAC0·운영코드수정0. 저장근거정합성exit0. 다음은 별도승인 후 명시적맑은주간 적용·SR초기화후readback게이트 최소보완. 재개19NOT_PASSED/64명령readbackPASS·재개20분석·과거OPEN 유지. [상세](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md), [활성V2](CHATGPT_HANDOFF_V2.md).

---



## 2026-10-14 — M4 재개22 오프라인 완료

M3 실제 성공14필드 ClearNoon 계약·실행XOSC 환경·공식SR 초기처리 완료/readback 게이트 구현. SR 첫 날씨 호출 하나를 Adapter에서 완전한 값으로 변환하며 이후 변경은 WEATHER_NOT_VERIFIED로 가속 차단. 초기 날씨 복원 유지. 신규15/관련48 unittest PASS, 공식 XSD·환경파서/동작 대역 PASS. 실제 CARLA·추론·UAC NOT_RUN. 근거: `results/analysis/2026-10-12-m4-system-integration/resume-22/verification-summary.json` 및 M4 보고서 최상단. 재개19NOT_PASSED/64readback PASS, 재개20분류소실 CONFIRMED, 재개21주행날씨 UNKNOWN 유지.

최초 오류: friction 테스트의 새 gate 연결 누락(ERROR2)을 보존 후 fixture 보완. 최종 소스 연결·공식 환경 완료 플래그·안전제동 검증 완료. 기존 코어/실제 원본/V1 보존. 구현 경로와 검증 명령은 M4 보고서 재개22 구간 참조.


## 2026-10-14 개발 종료 — 재개22까지 누적 Git 체크포인트

마지막 공통 main `1a41596742b8e3f911b3768eb3d0894581fc3fce` 이후 M3 환경B·M4 ROS2/SR·공통 실행도구와 전체 문서·작은 재현 근거를 조사해 저장한다. 상세 분류·원본 보존·복원 조건은 `docs/GIT_CHECKPOINT_2026-10-14.md`와 `docs/checkpoints/2026-10-14/` 참조. push 결과는 후속 영수증으로 별도 확인하며, raw/모델/설치본은 LOCAL_ONLY 또는 EXTERNAL_DEPENDENCY/원격백업 NOT_VERIFIED이다. 과거 문서·실험 원본·V1 그대로 보존, 새 기능·실험·추론·시스템 변경 없음.

최신 개발 상태: 재개22 WeatherGate **오프라인63 PASS / 실제 ClearNoon NOT_RUN**. 재개19 readback64/64 PASS·전체 FOLLOW NOT_PASSED, 재개20 분류소실 CONFIRMED, 재개21 주행날씨 UNKNOWN, RGB timeout·Unreal 근본원인 OPEN. ROS2 DDS 제한 PASS/CARLA–ROS2 통합 미완료, M3 부분완료·속도제어PAUSED/C1~3 FAIL/C4 actual NOT_VERIFIED·환경B NOT_READY 유지. 기본Baseline과 최종A/B·35km/h·90% 목표 불변.

다음 하나: **M4 재개23 — ClearNoon 적용 후 단계별 readback과 초기 날씨 복원을 단일 실제시험으로 검증**. 새 승인 이후에만 진행하며 이번에는 실행하지 않는다.

---



## 2026-10-14 — GitHub 누적 코드·문서 저장 확인 / raw 원격백업 미확인

통합 커밋 `13979d9020ab876ad9f46b040a1918740ea104aa` (`checkpoint: preserve M3/M4 integration through resume22`)을 기존 GitHub main에 정상 fast-forward push했다(exit0). 독립 ls-remote 및 fetch 결과 같은 SHA, 원격 tree5,958파일=선별 집합, 신규5,347/변경15=5,362파일 확인. V1 519,340bytes/SHA256 유지, 기존 V2 원문·작업 원본 보존, 재개19 194개 및 재개06/08 덤프 대조 일치. 미분류0. Git 제외 원본은 삭제하지 않았으며, 프로젝트 LOCAL_ONLY_EVIDENCE **16,309파일/9,053,374,225bytes**(이번 백업 작업의 원본·기록29개 포함). 외부 환경/모델은 별도 목록이고 원격백업 NOT_VERIFIED.

**코드·문서 체크포인트와 GitHub 반영 PASS / 전체 데이터 백업 PARTIAL**이다. 세부 파일 목록·그룹별 수·보존 근거: `docs/GIT_CHECKPOINT_2026-10-14.md`, `docs/checkpoints/2026-10-14/completion-source.json`. 이 완료 기록은 별도 문서 커밋으로 보존하며 최종 ref는 push 후 다시 확인한다. 기능 테스트/실제 실행/추론/UAC/설치/Notion0, 과거 성능 FAIL·NOT_RUN 및 재개22 offline63PASS/actual NOT_RUN 상태 불변.

다음은 **별도 새 승인 이후 M4 재개23 ClearNoon 단계별 readback·초기날씨 복원 단일 actual 검증**. 이번 백업 승인으로 실행하지 않는다.

---



## 2026-10-14 — M4 재개23: WSL 미기동 상태에서 환경 사전검사 차단 / actual NOT_RUN

**ClearNoon 실제 적용·유지·초기 날씨 복원은 아직 확인하지 못했다.** 기존 Windows 진단 도구의 읽기 전용 Plan이 `WINDOWS_WSL_ADDRESS_CHANGED` / exit1로 중단됐다. `Assert-Network`가 기대하는 Windows WSL `172.29.80.1/20` 인터페이스를 찾지 못했으며, 추가 읽기 관측에서 Ubuntu-22.04는 **Stopped**, Windows WSL IPv4 인터페이스0이었다. 오류 이름만으로 실제 주소 변경을 확정하지 않는다(주소 변경 NOT_VERIFIED). 필수 검사 첫 실패 시 진행하지 않는 이번 지시에 따라 재시도·WSL 기동·주소 변경·보호검사 완화 없이 종료했다.

- 새 예정 Run ID `m4sr-20261014-town02-clearnoon-brake-only-23`. 이번 사용자 관찰 준비 답변 확인. 새 기록만 생성, 과거 승인/영수증 재사용0. UAC Apply/Restore0, 서버0, Client/RPC0, 시나리오0, 센서/추론0, FOLLOW0, 양의throttle0, 자동재시도0. 기존 CARLA 관련 프로세스·TCP 연결0. Windows 설정 변경0이므로 원복은 불필요하며 원복 actual PASS로 세지 않는다.
- 직전 백업 확인: 로컬 및 이번 실제 GitHub main 조회 모두 `d5ee2cd3da9906111880d63cc96d5e5c07f30a13`, tree5,961개에 선별 코드·문서와 완료영수증 포함. 시작 작업트리 clean, BLOCKED 파일0. raw 외부백업 NOT_VERIFIED는 기존 의도적 제외 범위이며 코드 백업 미완료가 아니다.
- 재개22 최종7파일 SHA256 일치, 과거63PASS(신규15+관련48)·공식 환경 완료 대역 기록 확인. 이번 기능 회귀검사는 재실행하지 않음. 전체14필드와 M3 두 원본 hash 유지. V1 519,340bytes/`fc18118726a656bd3100cb5d3694be8b72ca5ba8fceceba1870f64bc0a0fde94` 일치, 재개19 원본194개 및 재개06/08 충돌6개 원본·사본 해시 일치.
- 실제 날씨 적용 출처/횟수/14필드 readback, 센서생성전·readiness 중 날씨 유지, ActorPreparation·센서·실시간 추론, friction/전체Actor 정리, 동일World/settings/weather/view 복원, 서버종료: 모두 **NOT_RUN**. 이 결과는 환경 준비 차단이며 날씨 적용 실패 또는 센서/성능 FAIL이 아니다.
- 실행기가 현재 이전 승인ID만 허용한다는 점을 확인했지만 첫 필수 환경검사 차단으로 재개23 dispatch 보완·UAC는 미착수. 운영 코드·설정·공식 SR·원본XOSC·Controller·센서·모델 변경0, commit/push/Notion0. 과거 V2 기록은 아래에 그대로 유지한다.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-23/preflight-assessment.json`, `network-readonly.json`, `preservation-check.json`, `execution-closed.json`. `diagnostics-plan.json`은 실패로 내용이 비어 있으며 정상 Plan 영수증이 아니다.

**다음 하나:** 기존 WSL을 기동한 뒤 현재 Windows↔WSL 주소와 승인·dispatch 연결을 확인하는 사전 준비. 실제 주소가 다르면 기존 주소 제한을 임의로 바꾸지 않고 적용 범위를 먼저 확정한다. 후속 actual은 새 지시/승인 이후 단일 진단으로 진행한다. 재개16 제한PASS, 재개19 FOLLOW NOT_PASSED/readback64PASS, 재개20 분류소실, 재개21 주행날씨UNKNOWN, 재개22 offlinePASS/actualNOT_RUN 및 RGBtimeout/Unreal 원인OPEN 유지.

---



## 2026-10-14 — M4 재개24: WSL 1회 기동·Windows 주소 일치 / NETWORK_NOT_VERIFIED

**Ubuntu-22.04 기동은 exit0/즉시 Running까지 확인했으나, 주소 조회 전에 다시 Stopped여서 전체 PREFLIGHT_BLOCKED이다. 실행 분기는 오프라인 보완 완료이며 CARLA actual은 NOT_RUN.**

- 기동 명령 `wsl.exe -d Ubuntu-22.04 -- /bin/true` 1회. 짧은 명령 종료 후 별도 주소 조회 전에 실행 상태 게이트가 `WSL_NOT_RUNNING_NO_RESTART`로 차단했다. 최초 기동에서 Linux 주소 수집과 세션 유지를 묶지 못한 준비 절차의 한계이며, WSL 고장·비정상 종료로 단정하지 않는다. 종료 원인·정확한 시각은 NOT_VERIFIED. 재기동0.
- Windows `vEthernet (WSL (Hyper-V firewall))`, ifIndex33, Up, `172.29.80.1/20`, 연결 경로 `172.29.80.0/20`/next hop `0.0.0.0`: 과거 Windows 주소와 일치 CONFIRMED. Ubuntu 현재 주소/prefix/기본경로/Windows 경로 및 실제 networking mode는 NOT_VERIFIED. 과거 peer `172.29.86.81`을 현재값으로 사용하지 않음. 전체 주소 변경 NOT_VERIFIED.
- 기존 TCP/UDP 규칙은 PersistentStore/ActiveStore 일치: Enabled/Public/Inbound/Allow, EdgeTraversalPolicy=DeferToUser, 주소·포트 Any인 **원복 상태**. 다음 실행용 제한 `172.29.80.1 ↔ 172.29.86.81`, 2000–2002/Edge Block은 아직 적용되지 않았다. WER 앱별 키 없음. 주소·방화벽·WER 및 Assert-Network 변경0. Plan은 내부 WSL 명령으로 두 번째 기동을 유발할 수 있어 **NOT_RUN**(새 실패 실행 아님).
- 준비 코드: `invoke_m4_scenario_session.ps1`의 승인 분기/예산 경로와 `scenario_runtime.py`의 `validate_approval`/`same_world_session`에 기존 예정 재개23만 연결. BRAKE_ONLY·M4Town02·warmup0·서버1·주행0·양의throttle0을 엄격 검사. WeatherGate/동일World/정상 승인·관리자준비·supervisor 영수증 검사 유지. 이 변경은 과거 승인의 부활이 아니며 새 actual 지시가 필요하다. 새 actual Run ID·승인 파일·관리자 영수증·실제 dispatch 생성0.
- 검증: Python **23 PASS**(신규4 + 기존 재개19 4 + 재개22 15), exit0. PowerShell 실제 검증 구간만 메모리 합성 자료로 검사해 잘못된 필드22개 거부, 두 번째 서버 시작 차단, Town02 INI 선택 PASS. 대역 WeatherGate/BRAKE_ONLY PASS이며 실제 날씨 적용 PASS가 아니다.
- UAC/서버/Client·RPC/ScenarioRunner/추론/센서·Actor/tick/주행 모두0. HEAD `d5ee2cd3da9906111880d63cc96d5e5c07f30a13` 유지, 기존 미커밋 문서5개와 V1·V2 과거 원문·재개23 증거 보존. Controller/센서/모델/원본XOSC/공식SR/평가기준 변경0, commit/push/Notion0. 전체 대용량 원본 재감사는 반복하지 않음.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-24/`의 `wsl-before.json`, `wsl-start-attempt.json`, `wsl-start-result.json`, `wsl-after-start.json`, `network-readonly.json`, `preflight-assessment.json`, 검사 로그 및 `preservation-check.json`.

**다음 하나:** 별도 환경 준비 승인 아래 최초 WSL 기동 명령 안에서 Linux 주소·라우팅·mode를 즉시 수집하고, Windows 독립 조회와 읽기 전용 Plan까지 같은 실행 세션을 유지한다. 새 기동 횟수는 별도로 승인받아야 하며 이번에는 종료한다. 주소 변경이 실제 확인되면 적용 범위를 별도 보고하고 제한을 넓히지 않는다. 네트워크 확인 후에만 새 actual 승인/ID 연결을 확정한다. 현재는 READY_FOR_SEPARATE_ACTUAL_APPROVAL이 아니다.

재개19 FOLLOW NOT_PASSED/readback64 PASS, 재개20 분류소실 CONFIRMED, 재개21 주행날씨 UNKNOWN, 재개22 offline PASS/actual NOT_RUN, 재개23 PREFLIGHT_BLOCKED 및 RGB timeout/Unreal 원인 OPEN 유지.

---



## 2026-10-14 — M4 재개25: 양쪽 주소·라우팅/읽기 전용 Plan PASS, 유지 프로세스 종료코드4 보존

**WSL 단일 기동 세션에서 Ubuntu 주소·라우팅을 확보하고 Windows와 대조했으며, 기존 읽기 전용 Plan 1회도 exit0/PASS했다. 네트워크 사전검사 PASS. 다만 유지 프로세스의 종료 요청 처리 오류(exit4)가 있어 전체 절차의 정상 종료를 PASS로 기록하지 않는다(절차 PARTIAL).**

### 실측 네트워크 및 Plan

- 시작 직전 Ubuntu-22.04 Stopped. 최초 WSL 호출에서 `python3 -u -B hold_session.py`가 Linux 조회 후 foreground(명령이 끝나지 않고 유지되는 실행)로 대기했다. 배포판 기동1회/유지 프로세스1개, 최대수명180초. 주소 수집 후·Plan 직전·직후 모두 Running, Windows 프로세스도 생존하여 Plan 내부의 WSL 명령이 실행 중인 배포판을 재사용했다. 자동재시도0.
- Windows: `vEthernet (WSL (Hyper-V firewall))`, ifIndex33, Up, **172.29.80.1/20**, 연결 경로 `172.29.80.0/20`, next hop `0.0.0.0`.
- Ubuntu: **eth0/UP, 172.29.86.81/20**. default via `172.29.80.1 dev eth0`; 직접 연결 경로 `172.29.80.0/20 dev eth0 src 172.29.86.81`; Windows 대상 route get도 `172.29.80.1 dev eth0 src 172.29.86.81`. 두 주소는 같은 /20 네트워크이며 과거 주소와 일치 CONFIRMED. 현재 주소 변경 없음 확인. 재개23·24 당시 미확인 기록을 소급 변경하지 않는다.
- `wslinfo --networking-mode` 실제값 **nat**. `ip -j -4 address show`, `ip -j -4 route show`, `ip -j -4 route get <실제 default gateway>` 및 mode 명령 모두 exit0. DNS 주소는 사용하지 않음.
- 기존 `prepare_m4_diagnostics.ps1 -Action Plan` **1회/PASS/exit0**, stderr 비어 있음. 실행 전체 인자는 `plan-invocation.json`, 반환 원문은 `plan.stdout.json`. 기존 예정 재개23 Run ID는 Plan의 출력 경로 표시에만 사용했고 새 actual 승인·관리자 준비 영수증을 생성하지 않았다.
- 기존 TCP/UDP 두 규칙: ActiveStore/PersistentStore 일치, Enabled/Public/Inbound/Allow, 주소·포트 Any/Edge DeferToUser인 원복 상태. 조회 전후 동일, 앱별 WER 키 없음. Plan의 `RulesAfter`는 **향후 변경안**이며 이번 적용 결과가 아니다. Assert-Network/IP 상수/방화벽 범위 변경0.

### 유지 프로세스 종료 결과와 최소 보완

- Windows WSL PID15596, 시작 `2026-10-14T04:10:48.8076940Z`; Linux PID304, 시작 `2026-10-14T04:10:52.105678+00:00`, 실제 유지 약7.2896초. Plan 종료 이후 부모가 STOP 요청을 보냈고 자식은 `UNEXPECTED_OWNER_MESSAGE`/**exit4**로 스스로 종료했다. 강제 kill·WSL shutdown0.
- 원인: 이번 분석용 PowerShell `WriteLine('STOP')`는 CRLF(13,10)를 보내지만 Linux는 정확한 `STOP\n`만 허용했다. 동일 송신 API를 사용한 Windows 오프라인 파이프 검사에서 `[83,84,79,80,13,10]` 재현. 원래 수신 바이트 자체는 미기록이나 exit4 분기와 송신 규약 불일치가 확인된다. WSL 충돌/주소 문제로 해석하지 않는다.
- 이번에 작성한 분석용 `check_network_once.ps1`만 `Write("STOP`n")`으로 최소 보완. 수정 전 실행 스크립트는 `check_network_once.executed.ps1`, `hold_session.executed.py`로 보존. 수정 후 파이프 검사 `[83,84,79,80,10]`/exit0. **수정 후 실제 WSL 재실행0/NOT_RUN**, 이번 실제 exit4는 PASS로 바꾸지 않음.
- 독립 최종 목록: Windows PID15596 없음, Ubuntu Stopped. 따라서 이번 Linux 유지 프로세스/Windows 래퍼 잔존 없음. 배포판 강제 종료 없음. 정상 종료코드 PASS와 잔존0을 구분한다.
- 원본 `network-result.json`의 자동 종합값 NETWORK_NOT_VERIFIED는 종료코드4 때문에 발생했다. 원문 보존 후 `final-assessment.json`에서 **주소/라우팅/Plan PASS**와 **유지 프로세스 정상 종료 FAIL**을 분리했다. 전체 정상 준비를 무조건 PASS로 표시하지 않는다.

### 실행 연결·보존·다음 단계

재개24 신규 승인 검증4개만 재실행하여 **4 PASS**, PowerShell 정확한 BRAKE_ONLY 분기/잘못된 입력22개 거부/두 번째 서버 차단/INI PASS. 기존23 PASS 근거 보존. BRAKE_ONLY/M4Town02/동일World/WeatherGate/저장RGB워밍업0/서버1/양의throttle0/FOLLOW0 연결 유지. 운영 소스·설정·기존 테스트 변경0.

CARLA 서버·Client/RPC·ScenarioRunner·추론·센서/Actor·tick·실제 주행·UAC Apply/Restore0, 네트워크·방화벽·WER 설정 변경0, commit/push/Notion0. HEAD `d5ee2cd3da9906111880d63cc96d5e5c07f30a13`와 기존 미커밋 작업 유지. V1·과거 V2·재개23/24 원본 해시 보존; 재개19~22 및 기존 actual 원본을 수정하지 않음. 대용량 원본 전체 재감사는 반복하지 않음.

**다음 하나:** 별도의 새 승인으로 ClearNoon 단일 actual 준비를 진행할 수 있는 네트워크·dispatch 근거는 확보됐다. 실행 당시 주소를 다시 확인하고, 지속 WSL 세션 및 LF 종료 보완을 사용한다. 유지 프로세스 수정의 실제 정상 종료는 아직 미검증이라는 제한을 이월한다. 이번에는 추가 환경 기동/Plan/actual을 하지 않는다. 실제 승인·Run ID/영수증 연결은 다음 새 승인 범위에서 확정하며 기존 재개23 승인으로 실행하지 않는다.

상세 근거: `results/analysis/2026-10-12-m4-system-integration/resume-25/`의 `linux-network.json`, `windows-network.json`, `address-comparison.json`, `state-*.json`, `plan-invocation.json`, `plan.stdout.json`, `plan-exit.json`, `linux-exit.json`, `holder-exit.json`, `final-readonly-state.json`, `stop-protocol-*.json`, `final-assessment.json`, `preservation-check.json`.

재개19 FOLLOW NOT_PASSED/readback64 PASS, 재개20 분류소실 CONFIRMED, 재개21 주행날씨 UNKNOWN, 재개22 WeatherGate offline PASS/actual NOT_RUN, 재개23·24 당시 차단 기록 및 RGB timeout/Unreal 원인 OPEN 유지.

---



## 2026-10-14 — M4 재개26: ClearNoon BRAKE_ONLY actual PASS / Windows 원복 UAC 취소로 전체 FAIL

**WSL 보조 프로세스의 LF STOP 실제 exit0을 확인한 뒤 CARLA에서 ClearNoon 14필드 적용·유지 및 초기 날씨 복원을 확인했다. 무가속 실제 진단은 PASS이나, 종료 후 Windows Restore UAC 요청에 OS가 취소 오류를 반환하여 방화벽·WER가 남아 있다. 전체 절차는 FAIL이며 원복 완료로 표시하지 않는다.**

Run ID: `m4sr-20261014-town02-clearnoon-brake-only-26`, 승인 ID `m4-resume26`. 새 사용자 지시 SHA256 `1ec6288e2a04b32ade50a7753048f51ec6ddfe4690b04c22213a0693cfb11b22` 및 이번 화면 관찰 준비 응답으로 연결. 과거 승인/영수증 재사용0.

실제 무가속 진단의 날씨14필드/유지/초기복원·안정화·센서·동일World·Actor정리·서버exit0 PASS, WSL LF종료/잔존0 PASS. Windows 원복만 FAIL/미완료: UAC 취소 응답으로 제한규칙과 WER 남음. 추가시험 금지, 다음은 별도 원복 전용 승인/수동관리자 실행으로 기존백업 복원 및 독립readback. 상세 HANDOFF V2/M4보고서 및 resume-26/final-assessment.json. 과거판정·미커밋·V1 보존.

---



## 2026-10-14 — M4 재개26 후속: 별도 승인 Windows 원복 완료 / 최신 종료 상태 PASS

사용자의 새 답변 **“원복 전용 UAC 1회 승인”**에 따라 기존 백업으로 원복만 수행했다. 원복 프로세스 PID18240, 시작 **13:51:53 KST**→종료 **13:52:10 KST**, UAC 승인/실제 자식 **exit0**. 13:52:34 KST 독립 readback에서 **Windows 원복 PASS**를 확인했다.

- 기존 scripts/prepare_m4_diagnostics.ps1의 Restore와 재개26 diagnostics-settings/before.json을 그대로 사용. 새 승인ID resume26-restore-recovery-01, 새 UAC 요청1회, 자동재시도0. 기존 실패 영수증을 덮어쓰지 않고 restore-recovery-01/에 요청·PID·종료코드를 분리 기록.
- TCP/UDP 기존2규칙 각각 **PersistentStore/ActiveStore 총4건 모두 초기 백업과 일치**. 주소·포트 Any, EdgeTraversalPolicy DeferToUser 및 기존 Enabled/Public/Inbound/Allow/실행파일·프로토콜 보존. 앱별 LocalDumps/CarlaUE4-Win64-Shipping.exe WER 키 없음. 덤프 폴더·기존 원본 보존.
- 이번 추가 작업에서 CARLA서버·Client/RPC·WSL기동·Plan·시나리오·추론·주행·Apply **모두0회**. WSL은 목록만 조회했고 Ubuntu Stopped. CARLA 프로세스0·관련포트0·원복 자식 잔존0.
- 재개26 당시 WINDOWS_RESTORE FAIL / OVERALL_RESULT FAIL 및 UAC_OR_LAUNCH_FAILED 원본은 그대로 유지한다. **이번 별도 승인 복구 이후 최신 WINDOWS_RESTORE PASS / OVERALL_RESULT PASS**는 기존 ClearNoon BRAKE_ONLY 실제 결과와 이번 원복 완료를 결합한 제한된 종료 판정이다. 이전 취소를 성공으로 소급 변경하지 않는다. 누적 Restore 요청은 취소1 + 새승인성공1 =2회이며 서버/시나리오는 기존1회 그대로다.
- 운영 코드·설정·안전기준 변경0, V1/과거V2/실제 원본·기존 미커밋·HEAD d5ee2cd3da9906111880d63cc96d5e5c07f30a13 보존, commit/push/Notion0. 문서 상단에 이번 결과만 추가. 기존 원복 스크립트를 독립 프로세스로 실행해 Process.ExitCode를 직접 수집했으며 미정의 LASTEXITCODE에 의존하지 않았다.

**현재 남은 Windows 원복 작업 없음.** 다음 하나는 사용자 별도 승인 이후 ClearNoon 정상 FOLLOW 단일 시험 검토다. 이번에는 추가 실행하지 않는다. 정상 FOLLOW NOT_RUN(이번 진단)/재개19 NOT_PASSED, 재개20 분류소실·재개21 과거 주행날씨UNKNOWN·RGB timeout/Unreal 근본원인OPEN 및 M4 전체 미완료는 유지한다.

근거: results/analysis/2026-10-12-m4-system-integration/resume-26/restore-recovery-01/final-assessment.json, 같은 폴더 authorization.json, uac-request-consumed.json, admin-restore-result.json, final-readonly-state.json, preservation-check.json; 원복 영수증 resume-26/diagnostics-settings/restored.json, 독립 조회 resume-26/restored-readback.json. 아래 기록은 이번 원복 이전의 당시 결과이며 원문을 보존한다.

---



## 2026-10-14 — M4 재개27: ClearNoon 정상 FOLLOW 오프라인 사전검토 / BLOCKED

**현재 코드로 새 승인 ID의 정상 FOLLOW를 바로 실행할 준비는 미완료다.** 핵심 WeatherGate·센서·안전제동·명령 readback·FOLLOW_ACTIVE 기준18초 경계는 집중 오프라인 **45 PASS / FAIL0 / ERROR0 / SKIP0 / exit0**, PowerShell 순수 dispatch 선택2건 확인(exit0). 운영 소스·설정 변경0.

- 차단 원인: `scenario_runtime.same_world_session/validate_approval` 및 `invoke_m4_scenario_session.ps1`에서 새 FOLLOW 승인 ID가 동일 World·저장 RGB warmup0·서버1회 전용 예산에 연결되지 않았다. 메모리 대역의 미등록 ID는 일반 검증 후 legacy warmup10 분기/공용 예산을 선택한다. 실제 execute는 호출하지 않았다. 기존 영수증·준비·경로 보호가 모두 우회된다는 뜻은 아니다.
- 재개19 ID/예산 재사용 또는 재개23/26 BRAKE_ONLY를 FOLLOW로 바꾸지 않는다. 다음 새 승인 후 새 ID/Run ID의 엄격한 FOLLOW 조건·전용 예산 및 상위 준비/복원 호출을 최소 연결하고 오프라인 검증해야 한다. 이번에 실제 Run ID/승인 영수증 생성0.
- 재개19 정상 명령 **CRUISE40+FOLLOW24=64/64 readback PASS**, 최종 제동 PASS, 3.20초 인지 소실/전체 FOLLOW NOT_PASSED 유지. 재개26 ClearNoon14·BRAKE_ONLY·Actor/동일 World·서버·WSL PASS와 별도 승인 Windows 복구 PASS는 정상 FOLLOW/오분류 해결을 증명하지 않는다. 18초 종료 actual은 미검증.
- 기존 Restore 유지: 해당 실행 before.json/소유 변경만 원복, 검증된 독립 `-File` 자식의 Process.ExitCode 수집, UAC 실패 시 자동재요청 없음, 독립 readback 필수. 재개26 최초 UAC 취소/Restore FAIL 원본과 별도 복구 성공을 분리 보존. 다음 새 전체 실행 호출에 이 반환값 수집 패턴을 연결한다.
- 읽기 조회: Ubuntu Stopped(exit0), CARLA 프로세스/관련 TCP 연결0, 앱별 WER 키 없음, 기존 TCP/UDP Active/Persistent4건의 원복 상태 유지. WSL 기동 금지로 현재 Ubuntu IP/Plan은 재실행하지 않았으며 다음 승인 후 다시 확인한다. 처음 제한 환경의 조회 접근거부와 이후 호스트 읽기 조회 성공을 모두 보존했다.
- 이번 CARLA·Client/RPC·WSL기동·UAC·SR실행·새추론·주행·시스템변경·Git commit/push·Notion 모두0. V1·과거V2·실제 원본·기존 미커밋 운영 변경·HEAD d5ee2cd3da9906111880d63cc96d5e5c07f30a13 유지.

다음 하나: 별도 승인에서 새 FOLLOW dispatch 최소 연결 및 검사 후 **서버1/주행1/재시도0** 단일 시험. Town02/동일World/load·reload0/dt.05/ClearNoon14/warmup0, 초기gap10±.5m·요청10km/h·목표gap3m·접근≥1m·최종GT2.5–4.5m·gap<2m 중단·센서/GT≤.2m/s 연속1초·lead준비2초·FOLLOW_ACTIVE18초를 유지한다. 정상정지·안전중단·timeout과 모든 정리/원복을 별도 판정한다. 실제 실행 승인은 아직 없다.

근거/상세: `results/analysis/2026-10-12-m4-system-integration/resume-27/README.md`, `assessment.json`, `python-tests.log`, `python-dispatch-finding.json`, `powershell-dispatch-finding.json`, `current-readonly-state-host.json`, `preservation-check.json`. 재개20 분류소실 원인 미확정, 재개21 과거 주행날씨 UNKNOWN, timeout/Unreal 근본원인 OPEN, M4 전체 미완료 유지.

---



## 2026-10-14 — M4 재개28: ClearNoon 정상 FOLLOW 단일 actual PASS / 전체 원복 PASS

새 승인 **m4-resume28**, Run **m4sr-20261014-town02-clearnoon-follow-28**에서 정상 FOLLOW1회, 서버1회, WSL기동1회, UAC Apply1/Restore1, 자동재시도0을 수행했다. 관찰 준비 답변과 자동검토 차단 후 직접 실행 승인 답변을 새로 받았으며 과거 승인/예산을 재사용하지 않았다. 최초 자동검토 거절은 프로세스 시작 전이므로 실제 실행0회였다.

- 승인/dispatch 최소 수정: scenario_runtime의 등록ID/새Run/동일World/FOLLOW 고정조건, invoke_m4_scenario_session의 전용예산·단일서버·단일runtime 연결. 미등록ID legacy fallback 차단. 기존 등록경로/BRAKE_ONLY·코어/모델/센서/기준 유지. Python 최종 **60 PASS/FAIL0/ERROR0/SKIP0/exit0**, PS14금지변경거부·예산2가드·파서5·원복finally·자식종료4대역PASS. 초기PS 테스트 오류2건/수정 로그 보존.
- Network Plan PASS: Windows172.29.80.1/20↔Ubuntu172.29.86.81/20 NAT·경로일치. 초기Town02, A~E World **17474855519469859596** 동일, load/reload0. M3 ClearNoon14필드 적용1회·목표readback355회·초기복원1회PASS. 공식SR환경 완료 후 센서/FOLLOW/정상명령 전 gate 유지.
- ActorPreparation 총1.300000019s/안정1.000000015s PASS. GNSS/IMU/RGB/Radar 각166callback, 실제추론82회·첫/최대1.453432720s≤2s, 저장RGB warmup0.
- 정상 명령 **163/163 readback PASS = CRUISE40+FOLLOW123**, 정상센서origin4/유효lead 유지163개. 기존 stride2의 새추론82+원본재사용81이며 새추론으로 합산하지 않음. 최대age .050000001s. 선택label car161/truck2, 최저선택confidence .164205536, 최소Radar지원29점. raw suitcase26개(선택bbox IoU≥.5인22개/20추론frame, 최고 .129106134)는 남아있었으므로 오분류 해결/조명 인과를 주장하지 않음.
- FOLLOW_ACTIVE112727/sim265.169831→정상정지후보112890/sim273.319831, **8.150000121s**, 최종제동readback112891. 초기GTgap9.997270927m, 정상접근 **6.841645968m**, 마지막 정상GTgap **3.155048609m**, 최종제동확인GTgap **3.150138807m**. GT/센서최고8.736362624/8.704470566km/h.
- 정지21표본 **1.000000015s** 연속유지, 그 구간 센서/GT최대 .177311354/.184770796m/s≤.2, 마지막 정상 .078130333/.076833831m/s. 최종제동후GT .000736416m/s. 충돌0/GT veto0/abort0/readback오류0. 정상정지이지18초만료가 아니며 **18초만료actual은 NOT_EXERCISED** 유지.
- 프로젝트센서/worker→SR→등록friction단일destroy, 신규잔존0·초기/최종Actor111개 ID/type일치. settings/초기weather/view복원PASS, view오차0. worker/runtime/서버/감독exit0·강제종료0·프로세스/포트0. 서버PID3744, worker484, runtime456.
- ApplyPID14564 exit0, RestorePID22760 exit0, 독립 readback에서 기존2규칙 Active/Persistent4건 before일치·앱WER없음. WSL유지PID408/Linux306 LF STOP/exit0, 즉시Running기록 보존 후05:25:13UTC 목록에서Stopped·유지프로세스잔존0 확인. 추가UAC/WSL기동/시험 없음.

독립 종료 증거를 기존 finalize_result에 결합한 새 raw/final-result.json과 분석/final-assessment.json **PASS**. runtime의 당시 pending_evaluation 원본은 외부종료미확인 값 그대로 보존했다. **단일 정지선행차 SR–센서–코어 FOLLOW 기능 PASS이며 ROS2는 이번 제어경로에 없고 M4전체 미완료**다. 재개19 NOT_PASSED/64readbackPASS, 과거날씨UNKNOWN·분류소실CONFIRMED/근본원인UNKNOWN·timeout/Unreal OPEN·재개26최초Restore실패/후속복구PASS를 소급변경하지 않음.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-28/README.md`, `final-assessment.json`, `actual-assessment.json`, `weather-comparison.json`, `recognition-continuity.json`, `actual-evidence-sha256.json`, `preservation-check.json`; 새raw `results/m4/m4sr-20261014-town02-clearnoon-follow-28/`와 -checks/-server. V1원문·과거V2·실제원본/덤프·기존미커밋/HEAD d5ee2cd3da9906111880d63cc96d5e5c07f30a13 보존, commit/push/Notion0.

다음 하나: 이번 제한된 PASS를 기준으로 **ROS2 thin wrapper와 SR 사이의 입력/명령·tick·timeout 소유권 사전검토**를 제안한다. 이번에는 추가구현/실행 없이 종료하며 별도 지시를 기다린다.

---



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


## 2026-10-26 — M4 재개31 오프라인 연결 완료

기본 direct를 유지하고 단일 ScenarioCoreBridge·요청 추적·소유 worker·기존 실패제동/readback을 explicit offline_remote 대역에 연결했다. 85 PASS/exit0, 저장163개 command/target/Controller 상태 동일(각 step/consume1), v1 329표본의 바이트 동일. 실제 DDS/CARLA/WSL/worker/추론/UAC0, commit/push0. .2초 감시 유지; 실제 지연 예산과 steady timer/프로세스 연결은 미검증. 재개28 actual PASS/재개19 NOT_PASSED 및 M4미완료 유지.

다음 하나는 실제 DDS 프로세스·통신 환경 및 지연 예산 검증 범위를 결정하는 것이다. 실제 실행은 별도 승인 대상이다. 상세 `results/analysis/2026-10-12-m4-system-integration/resume-31/README.md`, 활성 HANDOFF V2. 기존 이력은 아래에 보존한다.

---


## 2026-10-26 — M4 재개32 오프라인 Adapter·DDS 시험계획 준비

Scenario rclpy 전송 Adapter와 독립 monotonic .2초 감시를 구현했다. direct 및 실제 runtime 비활성 경계 유지. 기존85+신규최종24 관련 PASS, 새 API 대역 저장163개 명령/목표/Controller 상태 동일, v1 329표본 바이트 동일. 실제 WSL/ROS2/DDS/CARLA/추론/UAC/설치/commit/push0. 현재 WSL·SR venv 호환성과 실제 지연은 미검증, CARLA 통합 BLOCKED.

다음 하나는 별도 승인 후 CARLA 없는 Scenario DDS 환경·시험 감독기 연결 및 A/B/C 검증이다. 최대15독립세션/동시ROS2프로세스2/자동재시도0 계획은 아직 실행 승인이 아니다. 상세 `results/analysis/2026-10-12-m4-system-integration/resume-32/README.md`, `DDS_TEST_PLAN.md`. 재개28 actual PASS/재개19 NOT_PASSED 및 과거 이력 유지.

---



## 2026-10-26 — M4 재개33: 단일 Scenario DDS 감독기 Phase 1 PASS / Phase 2 승인 대기

CARLA 없는 단일 Scenario DDS 스모크 감독기를 구현했다. 신규 `scripts/check_m4_scenario_dds.py`는 새 Run/Session·source SHA·승인 단일사용 기록, 부모 소유 ROS 자식2개, 실제 request/reply HELLO→READY 준비 확인, 저장 정상입력 최대10개, 단일step/consume·Controller상태·원본명령/목표 대조, RTT/stream 간격 분리, 실패 latch·소유 정리·exit/잔존 판정을 제공한다. 실제 두 ROS 프로세스는 아직 실행하지 않았다.

- 기존 `scenario_dds.py`에는 optional startup hook(기본 None), 선택적 메모리 trace와 timeout deadline만 추가했다. Controller/ScenarioCoreBridge/codec/v1/direct/센서/WeatherGate/실제 적용 경로 불변. .2초 기준·.05초 감시 유지, 실제 감지 지연을 별도로 기록한다.
- 기존DDS24+최종신규15 = 고유 관련 **39 PASS**(tests-01 36PASS, tests-05 최종신규15PASS, exit0). child 진입점 대역 검사에서 timeline role 중복 TypeError 1FAIL을 발견해 dictionary 병합으로 수정했다. tests-03 실패 원본 보존; tests-04/05 신규15PASS. 대역 child 연결은 같은 프로세스의 thread2개이며 실제 DDS가 아니다.
- 저장163입력: command/target/Controller상태 및 당시원본 일치, step/consume각1, v1 직렬화329표본 바이트 동일. 실제 새 차량 궤적/성능 결과 아님.
- **PHASE2_USER_APPROVAL_REQUIRED / ACTUAL_SCENARIO_DDS_NOT_RUN**. 현재 WSL·SR venv import는 NOT_VERIFIED. 승인 후 기존 시스템Python/SRvenv를 읽기 위주로 확인하고 설치 없이 검증 가능한 ROS 전용 프로세스를 선택한다. SR venv 불가를 CARLA 통합 PASS로 바꾸지 않는다.
- 요청할 새 범위: Ubuntu-22.04 신규기동≤1, ROS자식2, DDS1세션, 연속저장입력≤10, pacing .05초, 사례40초, 재시도0. CARLA/UAC/설치/시스템설정/차량적용0. A/B/C 전체 계획으로 자동 확대하지 않는다.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-33/README.md`, `PLAN.md`, tests-01~05, `saved-evidence-01.json`, `phase1-assessment.json`, `preservation-check.json`, `diffs/`. V1·과거V2·재개28actual·재개30체크포인트·기존미커밋 보존. HEAD d5ee2cd3da9906111880d63cc96d5e5c07f30a13, commit/push/Notion0. 재개19 NOT_PASSED/재개28 직접FOLLOW PASS·163readback/timeout·Unreal OPEN/M4미완료 유지.

다음 하나: **새 Phase 2 승인을 받은 뒤에만 WSL 환경 확인과 단일 Scenario DDS 스모크 시험**. 승인 전 WSL/실제ROS2/DDS/CARLA/추론/UAC0.

---



## 2026-10-26 — 재개33 Phase 2: 실행 진입점 차단 / 실제 Scenario DDS NOT_RUN

**새 사용자 승인을 받아 WSL을 1회 기동했으나, Linux Python 실행 인자 전달 단계에서 중단됐다. 실제 ROS2 자식·DDS 세션은 시작되지 않았다.** Phase1 PASS를 실제 DDS PASS로 대체하지 않는다.

- 직접 승인: `위 범위의 Phase 2 실행 승인`, question call_1b58862ebf574bbcbbcde80b0294b5b8. 기존 승인 재사용0. Phase1 소스 SHA 동일 확인 후 새 phase2-approval.json 생성.
- 최초 제한 환경의 WSL 상태조회는 E_ACCESSDENIED/exit1. 승인된 접근으로 읽기 조회해 Ubuntu-22.04 Stopped 확인. 이는 기동 실패나 사용자 승인 거부가 아니다. 이후 신규기동 정확히1회, Running 및 foreground 수집 확인.
- Windows 호출 영수증에는 `/bin/bash --noprofile --norc -c ...` 및 올바른 `run_phase2_linux.py` 절대경로가 기록돼 있다. 그러나 Python stderr는 `can't find '__main__' module in '<프로젝트 루트>/'`, 실행 exit1이다. Python이 의도한 파일 대신 디렉터리를 받은 실행 경계 오류는 **CONFIRMED**. wsl.exe/bash -c/ROS setup source/최종 argv 중 어디서 변한 것인지는 **UNKNOWN**이며 이번 재실행·추측 수정 없음.
- `phase2-entered.json`, environment-actual.json, phase2-linux-exit.json, actual-01/manifest.json 없음. **현재 rclpy·SR venv import 확인 NOT_RUN, ROS 참여자식0, DDS0세션, 정상요청0, RTT/stream간격 미측정**. 정상 두 자식 스모크·.2초 actual 검증 전 경계다. 설치 결함 또는 DDS 성능 FAIL로 판정하지 않는다.
- 소유 Windows holder24428 / 환경진입 wsl runner25816. Linux holder316(parent315), STOP의 실제 수신bytes `[83,84,79,80,10]`, OWNER_STOP/exit0/유지0.630715842초. 환경 runner exit1. 최종 독립 조회에서 Ubuntu Stopped, Windows 소유 PID 잔존0. 강제 WSL 종료·타소유 종료0.
- 신규 WSL1회 예산을 사용했으므로 **승인을 종료**했다. phase2-approval.json.used.json에 실제 Run/binding 미생성 및 사전 진입 실패를 명시해 재사용 차단. 재시도0, A/B/C 확대0. CARLA/Client/RPC/ScenarioRunner/추론/차량명령/UAC/설치/시스템설정/commit/push/Notion0.

Phase2에서 추가한 것은 `resume-33/run_phase2.ps1`, `run_phase2_linux.py`, `phase2_probe.py` 실행·검사 보조 파일과 원본 기록이다. 운영 Controller/Adapter/모델/평가기준 수정0. PowerShell AST·Python3.10 구문 및 승인/소스 검사 PASS였지만 **Windows→WSL 실제 argv 전달까지 검증한 것은 아니었다**.

근거: `phase2-invocation.json`, `phase2-stderr.txt`, `phase2-windows-exit.json`, `wsl-01/linux-network.json`, `wsl-01/stop-request.json`, `wsl-01/linux-exit.json`, `wsl-state-final.json`, `windows-owned-processes-final.json`, `phase2-assessment.json`, `phase2-preservation.json`. 과거 Phase1/실패/원본은 아래 또는 기존 파일에 보존한다.

다음 하나: **Windows→WSL→bash/Python 인자 전달 경계의 최소 수정과 비-DDS 검증 계획 확정**. 예를 들어 중첩 `bash -c` 대신 고정 entry shell 파일에서 입력 경로를 source 전에 보존·검증하는 방안을 검토한다. 이것은 미구현 제안이며 원인 확정이나 새 실행 승인이 아니다. 추가 WSL/DDS 실행은 별도 승인 이후만 가능하다. 실제 smoke PASS 전 A/B/C 확대 제안·실행 없음. 재개28 직접FOLLOW PASS/163readback, 재개19 NOT_PASSED, M4미완료 유지.

---



## 2026-10-26 — M4 재개34: Windows–WSL–Python 진입점 보완 / OFFLINE_ENTRY_FIXED

재개33의 중첩 셸 명령에서 추가 외부 셸이 `$1`을 먼저 빈 값으로 바꾸는 메커니즘을 Windows native argv 기록기와 로컬 Bash/Python 대역으로 재현했다. 빈 Python 파일 인자도 프로젝트 디렉터리 `__main__` 오류를 발생시킨다. **대역 재현 CONFIRMED / 재개33 실제 원인 LIKELY, 당시 정확한 B/C/D 변형 단계 UNKNOWN**. 과거 stderr만으로 디렉터리 문자열이 직접 argv로 전달됐다고 확정하지 않는다. 실제 WSL은 호출하지 않았다.

- 신규 진입점4파일: `m4_dds_entry.ps1`, `invoke_m4_scenario_dds.ps1`, `m4_scenario_dds_bootstrap.bash`, `run_m4_scenario_dds_environment.py` (모두 scripts/). `--exec` + 고정 Bash 파일 + 명시적 Python/스크립트/작업폴더/named 인자로 분리. file/path/order/EntrySession/새 승인·해시·예산·소진·중복을 검사한다. 기존 STOP LF/소유 정리/단일 호출 유지. 기존 DDS 감독기·코어·timeout 변경0.
- **오프라인 Python51 PASS(기존39+신규12), PowerShell14 PASS, exit0.** 저장163 명령·목표·전체 Controller 상태/step1/consume1 동일, v1 329표본 바이트 동일. 초기 대역 오류와 수정 원본도 보존. 로컬 MSYS Bash 대역이며 실제 Ubuntu/ROS setup/rclpy 검증이 아니다.
- **실제 WSL/ROS/DDS/CARLA/추론/UAC/설정변경0; Scenario DDS NOT_RUN.** 재개33 승인 소진 유지, 실제 새 승인 영수증 없음. 다음 새 승인 전 실행 금지. 재개28 직접FOLLOW PASS/재개19 실패/M4미완료 유지.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-34/README.md`, `NEXT_ACTUAL_PLAN.md`, tests-03, ps-03, saved-evidence-01, preservation-check.json, diffs/. V1·과거V2·재개33 실패원본·재개28 actual·기존미커밋 보존. HEAD d5ee2cd3da9906111880d63cc96d5e5c07f30a13, commit/push/Notion0.

다음 하나: **새 승인 후 동일 상한 단일 DDS 스모크**(Ubuntu 신규기동≤1, ROS자식2, 1세션, 입력≤10, pacing .05초, 사례40초, 재시도0; CARLA/UAC/설치/시스템설정0). 현재는 오프라인 보완으로 종료하며 실제 환경은 다음 세션에서 확인한다.

---



## 2026-10-26 — M4 재개35: Scenario DDS 단일 actual 스모크 PASS

새 승인으로 재개34 `--exec`/고정 Bootstrap 진입점의 실제 정상 실행과 ROS2 Humble DDS 양방향 통신을 확인했다. Ubuntu22.04.5 신규기동1회, 실제 ROS자식2개, 세션1개, 재개28 저장정상입력10개(frame112727~112736), 재시도0. Python `/usr/bin/python3`3.10.12와 SR venv 모두 제한 import PASS; 실제 ROS참여자는 시스템Python 사용. **CARLA–ROS2 통합은 NOT_RUN, M4 전체 미완료**.

- 실제 HELLO→READY, request/reply10/10, binding/ID/frame/time/source/validity·송수신 원문 일치. 단일 Core의 Controller.step/peer consume 요청당1회. 명령·목표=원본/direct, 전체 Controller상태=direct. 모든 reply는 미적용 proposal, 차량적용0.
- RTT **9.061560~15.499441ms, 평균12.488140ms**. 요청 간격 평균50.091157ms, Core계산 평균3.081611ms, 사례1.791532초. .2초 위반0/guard fault0. timeout·소실 장애 주입/실제 감지지연은 NOT_RUN이며 정상10요청 PASS로 대체하지 않는다.
- Core405/peer406/환경감독/holder 모두 exit0, Linux/Windows 소유 잔존0, 강제정리0. STOP LF 정상수신. WSL Stopped→Running→Stopped 독립 확인. 기존 소스·정책·.2/.05초 기준 변경0, CARLA/추론/UAC/설치/시스템설정/commit/push/Notion0.
- 실제 Python 파일/argv/interpreter·절대root 계약 PASS. Linux getcwd 직접 기록은 없어 NOT_VERIFIED; 별도 기동/재실행 없음. SR venv import PASS를 SR/CARLA통합 PASS로 확대하지 않는다.

새 DDS Run `m4dds-resume33-4356c86dd98648e785ed1709e6a49286`, Session `scenario-smoke-252659e3a00249d39ad13bfe77f68813` (기존 감독기 접두어만 유지, UUID·승인 모두 신규). 승인 소진/재사용 차단. 근거 `results/analysis/2026-10-12-m4-system-integration/resume-35/README.md`, actual-01/, timing-summary.json, assessment.json, execution-closed.json, preservation-check.json. V1·과거V2·재개33 실패·재개28 성공·기존 미커밋 보존, HEAD d5ee2cd3da9906111880d63cc96d5e5c07f30a13.

다음 하나: **A 전체163개 저장 입력 DDS 검증의 별도 실행 범위·승인 검토**. B 실제 관측 간격/C 장애 주입은 후속 별도 범위. 이번1세션 종료, 자동확대0. 재개19 실패/재개28 직접FOLLOW PASS 및 다른 OPEN 상태 유지.

---



## 2026-10-26 — M4 재개36 Phase 1: 전체163개 A 시험 오프라인 준비 PASS / actual NOT_RUN

기존 성공 감독기/Bootstrap 경로에 승인 파일의 명시적 `test_profile=a163`만 추가해 전체163개 A를 준비했다. 기본 SCOPE/smoke10은10 유지. A는 정확한163표본/범위·새 승인·단일사용·소스해시를 요구한다. 환경과 각 ROS자식은 다음 actual에서 `os.getcwd()`를 직접 기록·검사한다. WSL/실제ROS/DDS는 이번에 실행하지 않았다.

- 운영 수정3파일: `scripts/check_m4_scenario_dds.py`(A scope/load/manifest/매요청 상태 대조/완결 trace/분포), `scripts/m4_dds_entry.ps1`(A 승인 범위), `scripts/run_m4_scenario_dds_environment.py`(getcwd gate). 기존 launcher/Bash/src autonomy/codec/Controller/.2초watchdog/.05감시/센서/direct/actuation 변경0.
- **Python46 + PowerShell20 = 고유 관련66 PASS**, exit0. 로컬2thread/명시적API대역으로 실제 child 함수·기존 코어163개 연결, step/consume각1. 저장 command/target 및 직접 상태163개 일치, v1 직렬화329표본 바이트 동일. 추가 감독기 Popen 대역의 returncode 누락1FAIL을 대역만 수정; tests-02/03 원본 및 tests-04 PASS 보존.
- 원본 frame112727~112889, CRUISE40→FOLLOW123, Ego origins4개씩. lead stride 재사용81개 그대로. 재개35 actual 첫10개와 이번 입력/참조상태 동일. Controller 전체 내부 상태의 근거는 direct 재계산이며 과거 raw 상태로 표현하지 않는다.
- **A actual NOT_RUN / PHASE2_NEW_USER_APPROVAL_REQUIRED**. 소규모10개 actual PASS를163개로 확대하지 않는다. 원본 lead검증 시작간격 .2초초과9개/최대.234596751초는 DDS RTT가 아니며 B/C는 별도다. CARLA–ROS2 NOT_RUN/M4미완료 유지.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-36/README.md`, input-expectations.json, tests-01/04, ps-a-01/ps-regression-01, saved-evidence-01, phase1-assessment.json, preservation-check.json, diffs/. V1·과거V2·재개28/35 실제PASS·재개19/33 실패·기존미커밋 보존. commit/push/Notion0.

다음 하나: **별도 새 승인 후 A163 DDS1세션**(Ubuntu 신규기동≤1, ROS자식2, 입력163, 목표pacing.05초, 사례40초, 재시도0, CARLA/차량적용/UAC/설치/전역설정0). 현재는 승인 요청 후 종료하며 실제 실행은 하지 않는다.

---



## 2026-10-26 — M4 재개36 Phase 2: 실제 Scenario DDS 전체 A163 PASS

새 직접 승인으로 Ubuntu22.04 신규기동1회·실제 ROS2 자식2개·DDS1세션에서 재개28 입력 **163/163(frame112727~112889, CRUISE40→FOLLOW123)**을 처리했다. 명령·목표=저장 원본/direct, Controller 전체상태=direct 재계산163개 모두 일치. 역사적 raw의 Controller 상태로 표현하지 않는다. 단일 DDS core의 step163회·consume163회(각 요청당1), ID/frame/time/source/validity·4-origin·LeadSelection 원문 일치, 중복/누락/역행/불일치0. 모든 응답은 미적용 proposal, 실제차량적용0.

- 실제 HELLO→READY PASS. 시스템Python3.10.12/ROS2 Humble/FastDDS, 기존 SR venv 제한 import PASS. 환경감독과 core/peer의 실제 `os.getcwd()` 모두 기대 프로젝트ROOT와 일치. 실행 중 운영 소스 변경0.
- 제출→소비 RTT 평균13.804824ms / p95 14.775594 / p99 15.153449 / 최대21.106045. 요청 시작간격 평균50.094888ms, **실제 DDS publish간격** 평균50.081539 / p95 53.155418 / p99 53.473890 / 최대60.073055ms. Core계산 평균2.638687ms. 사례9.772604449초/상한40초. RTT·간격 .2초초과0/guard fault0, .2/.05초 기준 유지. timeout 장애주입·실제 감지지연은 NOT_RUN/null.
- Core403/peer404/환경감독389/holder306 모두 정상종료 exit0, 강제종료0, Linux/Windows 소유잔존0. STOP LF 정상수신, WSL Stopped→Running→Stopped 독립 확인. 승인소진/재사용거부 PASS, 재시도0. CARLA/Client/RPC/SR actual/차량적용/새추론/UAC/설치/시스템변경/commit/push/Notion0.
- Phase1 소스·입력 manifest/기대값 일치, 기존66 PASS 코드 그대로 사용. 새 기록용 prepare.py의 반환 tuple 처리 실수1건은 실제실행 전에 해당 분석 보조파일만 수정·원본오류 보존. 실제진입/환경/DDS 실패·재시도0. 기존 V1·과거V2·Phase1·재개19 실패·28 성공·33 실패·35 결과·미커밋 보존.

새 Run `m4dds-resume33-b9e4c5334a064fdfa68b7046fc20dbb6`, Session `scenario-smoke-4deec59e61b7450a8a09deb281858d13`(접두어만 기존, UUID·승인 신규). 근거 **`results/analysis/2026-10-12-m4-system-integration/resume-36/phase2/README.md`**, actual-01/, per-request-verification.json, timing-summary.json, assessment.json, execution-closed.json, preservation-check.json. 기존 Phase1 파일은 덮어쓰지 않았다.

**A163만 PASS. B 실제관측간격/C 장애주입/CARLA–ROS2 통합 NOT_RUN, M4전체 미완료.** 다음 하나: B 시험의 별도 범위·승인 검토. 이번 단일 A시험 종료, 자동확대0. 기존 재개19/28 판정과 RGB timeout/Unreal근본원인 등 OPEN 유지.

---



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



## 2026-10-27 — 오늘 개발 종료: B 제한 실제검증·누적 Git/GitHub/Notion 동기화 확인

**B 단일시험 EXPECTED_FAIL_CLOSED·정리 PASS.** 정상4개(frame112727~112730), publish/step5·consume4. 5번은기한전계산됐으나peer STREAM_TIMEOUT으로미소비, 이후158개미발행. 원본163전체재생성공아님. 만료후신규계산/정상소비·자동재개0, WSL Stopped·소유잔존0. 추가B/C/CARLA실행·튜닝없음.

**누적 저장 확인:** 시작로컬/실제원격main `d5ee2cd3da9906111880d63cc96d5e5c07f30a13` → 기술체크포인트 `c8de74bd9f7a5b4c476eeb271dc80673decf73c0`, 선별115파일 정상commit/push·독립원격SHA/파일/V1blob확인PASS. 재개23~39를누적반영했고M3및재개22이전은기존포함내용과대조했다. 정확한시험기간은추정하지않고10/14·10/26·10/27실제기록을사용했다.

**Notion PASS:** 루트·01·04의10/12내용, 02·03의9/11상세/9/13후속내용을각각기준으로누적누락반영. 기존5페이지갱신+M4상세1페이지생성,6개재조회완료. 기존본문전체·참조33개·링크33개보존. 상세 https://app.notion.com/p/4055985bbc7d81ecbdd9c62ad4530565 . 기술링크는검증된c8de74b에고정하며,이번종료문서후속커밋의최종SHA는최종보고/로컬영수증으로분리해자기참조갱신을하지않는다.

raw/RGB/영상/dump/model/env/백업/실행승인영수증·Notion원문은LOCAL_ONLY. 원본유지·분류완료,미분류/검토필요/저장서비스차단0. 로컬raw없이GitHub clone만으로전체회귀/actual재현가능하다고표현하지않는다. OneDrive등외부백업완료미확인. V1바이트·과거V2·FAIL/actual원본보존.

**다음작업하나: 별도지시로 C장애주입시험의오프라인준비.** Cactual·CARLA–ROS2 NOT_RUN, M4전체미완료. 재개36A163은당시소스actual이고재개38보호수정actual로소급하지않는다. M3속도PAUSED/Baseline·C1~3FAIL/C4미검증·환경B CLEAR NOT_READY·Unreal/RGB/overshoot OPEN·35km/h/IN_ODD90%미달성목표유지. 오늘추가개발/실험/자동예약없이종료한다.

근거: `docs/GIT_CHECKPOINT_2026-10-27.md`, `docs/checkpoints/2026-10-27-m4-resume39/SYNC_STATUS.json`, CUMULATIVE_DELTA.md, 로컬 `results/analysis/2026-10-12-m4-system-integration/resume-39/sync/`(technical-github-receipt.json, notion/completion.json, final-receipt.json). 아래의PENDING/과거현재상태는각작성당시이력이다.

---


저장문서초안의“시험기간이전재개23~34”범위추정을정정했다. 실제10/14·10/26기록을포함한누적반영만확인했으며시험기간의정확한날짜·관계는미확정이다. 과거실험판정변경은없다.

## 2026-10-27 — M4 재개40: C 장애 주입 오프라인 준비 / 안전 요구 1 FAIL / 실제 NOT_READY

기존 C01~C13 원본 계획을 통신·계산·시간감시·worker 소유권에 대응시키고, 시험용 wire 소실/보류/복사 변조와 독립 판정기, Windows/Python C 실행 차단을 추가했다. **고유 205검사: 204 PASS / 1 FAIL / ERROR·SKIP0**(Python175 PASS/1 FAIL + PowerShell29 PASS; 중복 실행44회 별도). 기존 저장 command/target/direct전체상태163개 및 v1직렬화329표본 동일. A163/smoke/B대역·재개37 동일2검사·재개38 admission 회귀 PASS.

**새 결함 CONFIRMED:** RequestTracker.consume의 poll 이후 소비 확정 직전에 owner를 정지하고 guard timeout을 latch하면, 재개 후 정상 소비 집계가 2→3으로 증가한다. 뒤의 guard.complete가 예외를 내므로 정상 observe 반환은0, 실제 차량 적용0. 내부 소비 확정/로그의 경쟁이며 실제 DDS 장애나 재개39 근본 원인을 새로 확정한 결과가 아니다. tests-02 최초 FAIL 및 tests-04/05 재현을 보존했다. 운영 src/Controller/codec/안전 기준은 수정하지 않았다.

C01 응답 소실 대역3계산/2소비, B유사 순서5계산/4소비·늦은 응답/재개 차단 PASS. C09 비영exit 감지는 기존 EXIT_FAILED와 구분하고, 계산중close의 CORE_CALL_STILL_RUNNING/NOT_CLOSED 유지. C10은 /clock 정지 대역으로 actual ROS clock readback은 미검증. 이미 진행중인 native publish 취소를 보장하지 않는다.

**PARTIAL / PHASE2_EXECUTION_READY NOT_READY.** 다음 하나는 별도 지시로 소비 확정을 공통 guard와 원자적으로 묶는 최소 오프라인 수정이다. 그 후 C01 실제 child 감독/종료 판정을 준비해야 한다. 이번 승인으로 실제 C를 실행하거나 승인을 재사용하지 않는다. WSL/ROS2/DDS/CARLA/추론/차량적용/UAC/설치/commit/push/Notion 모두0. M4 전체 미완료, C·CARLA–ROS2 actual NOT_RUN.

HEAD는 시작 체크포인트 `987261d0b15b31b66ab7511c5124231ab39844e8` 그대로이며 이번 파일들은 미커밋이다. V1·과거 V2·원본·재개19 FAIL·28 direct FOLLOW PASS·35/36 당시 DDS PASS·37최초FAIL·38수정·39 실제B5/4 PASS를 보존한다. 과거 GitHub/Notion 저장 결과를 다시 실행하지 않았다.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-40/README.md`, `C_CASE_MATRIX.md`, `BOUNDARIES_AND_COVERAGE.md`, `SAFETY_DEFECT.md`, `NEXT_ACTUAL_PLAN.md`, `assessment.json`, `test-summary.json`, `preservation-check.json`. 초기 fixture/호출/집계 오류는 ERROR_HISTORY.md에 분리했다.

---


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



## 2026-10-28 — M4 재개55 Phase1: C7 별도 actual 승인 제안 준비

**READY_FOR_SEPARATE_C7_DDS_APPROVAL.** 재개54 전달 수집본 원본 1256파일과 현재 로컬을 대조해 변경/누락0, 최종54 source 438개 해시 일치. HEAD `987261d0b15b31b66ab7511c5124231ab39844e8`/main, 기존 미커밋 유지. C7 actual entry/새승인·source gate/sealed TestWorld authority/두 자식/HELLO_READY/prefix2/주입·분류·정리의 정적 호출 검토 완료. 운영코드 결함을 새로 확인하지 않았으며 수정0·시험재실행0.

제안범위: `phase_brake_only_c7_v1`, C01→C05→C09-PREPARE→C09-REQUEST→C10→C11→C12,7세션순차/동시1·ROS자식2씩총14·Ubuntu신규≤1·사례40초/배치600초/holder1200초·재시도0. 기존 PREPARE2s/SR cycle.2s/제동확인.2s/guard.05s/strict > 유지. 예상 C09 exit7도 exact주입/owner/정리근거 없으면 실패. 첫예상밖실패·source/binding/정리위반은 나머지 NOT_RUN.

실환경 가용성은 **NOT_RUN**. 새 승인 후 system Python/rclpy/FastDDS·domain142 및 C10 Clock import를 확인해야 한다. 기존 Windows after-smoke는 holder 종료 전이므로 최종WSL상태로 쓰지 않고, 종료 후 별도 wsl --list 읽기 기록이 필요하다. 코드변경 없이 실제 승인 절차에 명시했다. approved:true/actual Run ID/승인소진 영수증 생성0, 자동Phase2 없음.

재개54 고유289 PASS/단독threaded163연속성PASS는 과거오프라인 근거로만 사용; 원본 관측간격 NOT_PASSED 유지. 재개50 actual PASS를 최신소스에 소급하지 않음. 재개52/53실패·54최초오류·19FAIL/28PASS 보존. 새C7actual/CARLA–ROS2 NOT_RUN, M4 INCOMPLETE. WSL/DDS/CARLA/추론/UAC/설치/시스템변경/commit/push/Notion0.

다음 하나: **아래 phase1 계획 범위의 C7 실제 DDS 배치를 새 사용자 승인 대상으로 제안**. 근거 `results/analysis/2026-10-12-m4-system-integration/resume-55/phase1/README.md`, `C7_EXECUTION_PLAN.md`, `ENTRY_AND_CLEANUP_REVIEW.md`, `ENVIRONMENT_GATE.md`, `operational-source-manifest.json`, `collection-comparison.json`, `preservation.json`.

---


## 2026-10-29 — M4 재개55 Phase2: 환경 보조 진입 차단 / C7 0/7

**ENVIRONMENT_BLOCKED / C7 actual NOT_RUN.** 사용자 직접 승인 후 전환 전 기준점을 `results/analysis/2026-10-12-m4-system-integration/resume-55/pre-transition/`에 보존했다. 기존 ZIP+delta27개로197파일 복원, 운영153해시 동일. 이후 기존 실행기1회·Ubuntu 신규1회.

추가 Clock import용 process-local BASH_ENV 보조물의 첫 `$0`/인자수 조건에서 `R55_IMPORT_GATE_UNEXPECTED_ENTRY`, exit64로 중단됐다. 기존 DDS/ROS 설치 실패가 아니며 새 helper 연결 실패다. 실패 hook의 $0/# 미기록으로 정확한 변형 단계 UNKNOWN. Clock/system/SRvenv probe·ROS자식·DDS세션0, C7 수행0/7·미수행7/7. 코드수정/재시도0.

STOP LF holder exit0·소유WindowsPID 잔존0, 초기WSLStopped→종료직후Running→후속Windows목록Stopped. 기존 감독기/runner exit64·외부도구 shell exit1 구분. 강제종료/전체WSLshutdown0, 프로세스환경 원복·전역설정 변경0. 새승인은 단일시도 종료로 소진, 실제batch/RunSession 생성0.

V1·이전본문·52/53FAIL·54최초오류/원본간격NOT_PASSED·19FAIL/28directPASS 보존. M4 INCOMPLETE, CARLA–ROS2 NOT_RUN. 운영코드/테스트/인지/Controller/기준 변경0·기존검사재실행0·CARLA/추론/UAC/설치/Git/Notion0.

다음 하나: 별도 지시에서 추가 BASH_ENV hook 대신 기존 환경검사 `run_m4_scenario_dds_environment.py:main`에 Clock import-only 검사를 직접 연결하는 최소 수정·오프라인 확인. 새 actual 승인 없이 추가실행하지 않는다. 근거 `results/analysis/2026-10-12-m4-system-integration/resume-55/phase2/README.md`, assessment/execution-closed/raw/helper-additions.diff.

---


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
