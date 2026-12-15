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

전체 포함/제외 기준·게시 사본 차이·로컬 자료 의존성은 [Git 인계 검토](docs/GIT_HANDOFF_REVIEW.md)를 따른다. 로컬 상세 결과는 `results/analysis/2026-11-03-r80-github-sync/`에 별도 보존한다. 동기화 완료는 최종 원격 HEAD 대조 기록으로 확인하며 이 사전 요약을 push 성공 영수증으로 사용하지 않는다.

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

**다음 하나: per-run Bash helper를 원본 바이트 그대로 보존하고 WSL 기동 전에 LF/실행 경로·인자를 검증하는 최소 오프라인 보완.** 재개65 실패 원본은 고치지 않는다. 새 실제시험은 새 승인/Run 필요; 기존 승인·runtime claim 미생성을 재시도 근거로 쓰지 않는다.

재개65 기능 profile/제동 우선 수정의 집중52 PASS·운영283해시는 보존한다. 이번 실패는 helper 줄바꿈이며 ROS2 설치·제어 정책·실제 DDS 실패가 아니다. 변경 영향 없는 전체검사/실제 C7 반복 불필요. 실제 정상0/3·제동NOT_EXERCISED·초기2초NOT_RUN, 기존62실패와 M4 INCOMPLETE 유지.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-65/README.md`, `assessment.json`, `implementation.diff`, `test-summary.json`, `preservation.json`, `NEXT_ACTION.md`.

---

## 2026-10-29 — 재개63 이후 다음 작업: 제동 우선 실패 전달·최소 계측 (별도 지시 필요)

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

## 2026-10-29 — M4 재개57: live3 runtime 연결·집중검사 / LIVE3_OFFLINE_PARTIAL

별도 `phase_brake_only_live3_v1` 및 `Live3PhaseRuntime.bind/create_session/session_options` 구현. 현재 src/autonomy+entry/config 해시·Run/Session/World/Ego binding, explicit owner deadline/cleanup budget을 factory에 전달하고 C7권한/40초 재사용 차단. IntegratedRunner에서 새 runtime 선택→기존 sensors/session/단일원격core/Actuation 연결. 공통 DDS service factory만 추출, Controller/phase·codec·센서/인지/안전기준 불변·direct 기본 유지.

**외부 API 대역에서 새 synthetic frame201~203: step/consume/최종fullbrake/readback 각3, END3/ACK9, 양의 API명령0, 정상terminal/단일stop·정리 확인.** IntegratedRunner 구성 검사에서 두 번째 local Controller 생성 금지. 실제 센서/ROS/DDS/CARLA 성공이 아니다. 고유29 최종PASS; 메서드59실행/중복30. 첫29회는2PASS/28환경error event(Temp접근·검사출력경로누락), 환경수정후28PASS/1test기대오류, 해당1수정후PASS. 최초원본 보존, 검사제외/안전기준완화0.

**실제 실행은 아직 차단:** Windows 기존600초 감독은 있으나 SR/core 고정수명으로 전달되지 않음. 실제 live sealed authority·owned core child/Context·실제entry 연결 미완료. 테스트17초/0.7초는 fake-clock fixture이며 production예산 아님. 다음 actual 승인만으로 실행 불가. 다음 하나는 상위 수명→live 권한/child/dispatch의 최소 연결 구현이다. 범위 없는 전체 재검토·289/threaded163/C7 actual 반복은 제안하지 않음.

운영기존3+신규1파일/테스트기존fixture1+신규1. V1·55전환전/56원본346파일해시보존, 과거문서본문 유지. WSL/DDS/CARLA/추론/UAC/설치/시스템변경/Git commit·push/Notion0. actual 승인파일/Run영수증0. 재개56 C7actual7/7,54원본간격NOT_PASSED,52/53FAIL,28directPASS 각당시범위유지. CARLA–ROS2 NOT_RUN / M4 INCOMPLETE.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-57/README.md`, CONNECTION_IMPLEMENTATION, LIFETIME_AND_OWNERSHIP, NEXT_ACTUAL_PROPOSAL, implementation.diff, test-summary, live3-three-cycle-evidence 및 최초검사원본.

---

## 2026-10-29 — M4 재개56: 환경 진입 복구 및 C7 actual 7/7 PASS

**C7_ACTUAL_7_OF_7_PASS.** 누락된 후반부의 새 승인 확인 후 기존10 PASS를 재실행하지 않고 공식 진입기로 단일배치 수행. 운영153 manifest 중 허용된 환경검사1파일 변화만 확인·새해시 고정. BASH_ENV/WSLENV 추가주입0, 실제 시스템Python/Humble/FastDDS/Clock import·cwd PASS. SRvenv import-only PASS도 차량통합 성공으로 확대하지 않음.

C01/C05/C09-PREPARE/C09-REQUEST/C10/C11/C12 순차7/7 PASS, 미실행0. 정상prefix2씩·정확한 주입·late소비차단·command/target/directstate·TestWorld fullbrake/readback·정리 PASS. 총step18/consume14/END14/ACK54. C09두개 IO:DDS_PEER_GRAPH_CHANGED+소유core exit7/주입근거 확인, 원본 EXIT_FAILED·DDS_CLEANUP_NOT_CONFIRMED 보존. 나머지core/peer 정상exit0. 정상prefix14주기최대 80.785ms, localAbort→대역제동확인 3.147~4.196ms. 실제 차량 제동시간이 아니다.

Ubuntu신규1/ROS자식14/동시세션1/재시도0. 감독기·환경·holder exit0/STOP LF/소유잔존0/강제종료0. 초기Stopped→holder종료전Running→종료후Windows조회Stopped; 종료직후상태는 미관측으로 구분. 승인소진, 재사용불가. CARLA/RPC/센서/차량/추론/UAC/설치/시스템변경/Git/Notion0. 실행중소스변경0.

재개55 exit64·0/7·정확한shell인자UNKNOWN 및 기존56오프라인 기록, V1·과거본문·미커밋·raw 보존. 재개54 원본간격NOT_PASSED 유지. **CARLA–ROS2/물리제동 NOT_RUN, M4 INCOMPLETE.** 다음 하나는 새 센서3주기·가속0 통합의 실제 runtime/child 소유권·별도수명 연결 차이 확인이며, TestWorld C7권한을 실제World에 재사용하지 않는다.

근거 `results/analysis/2026-10-12-m4-system-integration/resume-56/actual-01/README.md`, case-summary/timing-and-counts/execution-closed/assessment 및 원본 batch7폴더. 현재 정확한 연결 차이는 CONNECTION_DELTA.md. 추가 actual 없이 종료.

---

## 2026-10-29 — M4 재개56: 환경검사 최소 수정 / 오프라인10 PASS

**OFFLINE_ENV_ENTRY_FIXED / actual NOT_RUN.** 기존 `run_m4_scenario_dds_environment.py:main` 내부에 시스템Python Clock import-only를 연결했다. 결과/오류를 environment-actual.json에 먼저 기록하고 실패하면 DDS supervisor 진입 차단. 공식 Windows/Bash 진입 구조 바이트 동일, 새 BASH_ENV/WSLENV 주입·shell/participant 없음. 재개55 보조실행 경로는 사용하지 않으며 원본 그대로 보존.

관련 Python6+PowerShell4=고유10 PASS, 실행10/실패0/재실행0. 기존289/threaded163/saved163/C7전체 회귀0. 운영 변경 환경검사1파일, 신규 관련테스트1파일. 코어/phase/Controller/인지/시간·안전·판정 기준 불변.

**실행 조건 확인 대기:** 전달된 재개56 지시가4절 "PASS가 나올"에서 끝나 이후 내용을 요청했다. 조건부 actual 승인 의사는 있으나 누락된 후속 조건을 추정하지 않았다. WSL/DDS/CARLA/추론/UAC0, actual 승인파일/Run/소진영수증0. 다음 하나는 나머지 지시 확인 후 해당 새 승인 범위의 조건부 실행 여부 결정이며, 같은 오프라인 검사를 관성적으로 반복하지 않는다.

resume55 세폴더100파일 해시 동일. 이전 exit64/C7 0/7·일부원인UNKNOWN·정리PASS, 54 원본간격NOT_PASSED, M4 INCOMPLETE 보존. V1/과거본문/raw/미커밋 유지. 기록 `results/analysis/2026-10-12-m4-system-integration/resume-56/README.md`, implementation.diff, test-summary.json, assessment.json.

---

## 2026-10-29 — M4 재개55 Phase2: 환경 보조 진입 차단 / C7 0/7

**ENVIRONMENT_BLOCKED / C7 actual NOT_RUN.** 사용자 직접 승인 후 전환 전 기준점을 `results/analysis/2026-10-12-m4-system-integration/resume-55/pre-transition/`에 보존했다. 기존 ZIP+delta27개로197파일 복원, 운영153해시 동일. 이후 기존 실행기1회·Ubuntu 신규1회.

추가 Clock import용 process-local BASH_ENV 보조물의 첫 `$0`/인자수 조건에서 `R55_IMPORT_GATE_UNEXPECTED_ENTRY`, exit64로 중단됐다. 기존 DDS/ROS 설치 실패가 아니며 새 helper 연결 실패다. 실패 hook의 $0/# 미기록으로 정확한 변형 단계 UNKNOWN. Clock/system/SRvenv probe·ROS자식·DDS세션0, C7 수행0/7·미수행7/7. 코드수정/재시도0.

STOP LF holder exit0·소유WindowsPID 잔존0, 초기WSLStopped→종료직후Running→후속Windows목록Stopped. 기존 감독기/runner exit64·외부도구 shell exit1 구분. 강제종료/전체WSLshutdown0, 프로세스환경 원복·전역설정 변경0. 새승인은 단일시도 종료로 소진, 실제batch/RunSession 생성0.

V1·이전본문·52/53FAIL·54최초오류/원본간격NOT_PASSED·19FAIL/28directPASS 보존. M4 INCOMPLETE, CARLA–ROS2 NOT_RUN. 운영코드/테스트/인지/Controller/기준 변경0·기존검사재실행0·CARLA/추론/UAC/설치/Git/Notion0.

다음 하나: 별도 지시에서 추가 BASH_ENV hook 대신 기존 환경검사 `run_m4_scenario_dds_environment.py:main`에 Clock import-only 검사를 직접 연결하는 최소 수정·오프라인 확인. 새 actual 승인 없이 추가실행하지 않는다. 근거 `results/analysis/2026-10-12-m4-system-integration/resume-55/phase2/README.md`, assessment/execution-closed/raw/helper-additions.diff.

---

## 2026-10-28 — M4 재개55 Phase1: C7 별도 actual 승인 제안 준비

**READY_FOR_SEPARATE_C7_DDS_APPROVAL.** 재개54 전달 수집본 원본 1256파일과 현재 로컬을 대조해 변경/누락0, 최종54 source 438개 해시 일치. HEAD `987261d0b15b31b66ab7511c5124231ab39844e8`/main, 기존 미커밋 유지. C7 actual entry/새승인·source gate/sealed TestWorld authority/두 자식/HELLO_READY/prefix2/주입·분류·정리의 정적 호출 검토 완료. 운영코드 결함을 새로 확인하지 않았으며 수정0·시험재실행0.

제안범위: `phase_brake_only_c7_v1`, C01→C05→C09-PREPARE→C09-REQUEST→C10→C11→C12,7세션순차/동시1·ROS자식2씩총14·Ubuntu신규≤1·사례40초/배치600초/holder1200초·재시도0. 기존 PREPARE2s/SR cycle.2s/제동확인.2s/guard.05s/strict > 유지. 예상 C09 exit7도 exact주입/owner/정리근거 없으면 실패. 첫예상밖실패·source/binding/정리위반은 나머지 NOT_RUN.

실환경 가용성은 **NOT_RUN**. 새 승인 후 system Python/rclpy/FastDDS·domain142 및 C10 Clock import를 확인해야 한다. 기존 Windows after-smoke는 holder 종료 전이므로 최종WSL상태로 쓰지 않고, 종료 후 별도 wsl --list 읽기 기록이 필요하다. 코드변경 없이 실제 승인 절차에 명시했다. approved:true/actual Run ID/승인소진 영수증 생성0, 자동Phase2 없음.

재개54 고유289 PASS/단독threaded163연속성PASS는 과거오프라인 근거로만 사용; 원본 관측간격 NOT_PASSED 유지. 재개50 actual PASS를 최신소스에 소급하지 않음. 재개52/53실패·54최초오류·19FAIL/28PASS 보존. 새C7actual/CARLA–ROS2 NOT_RUN, M4 INCOMPLETE. WSL/DDS/CARLA/추론/UAC/설치/시스템변경/commit/push/Notion0.

다음 하나: **아래 phase1 계획 범위의 C7 실제 DDS 배치를 새 사용자 승인 대상으로 제안**. 근거 `results/analysis/2026-10-12-m4-system-integration/resume-55/phase1/README.md`, `C7_EXECUTION_PLAN.md`, `ENTRY_AND_CLEANUP_REVIEW.md`, `ENVIRONMENT_GATE.md`, `operational-source-manifest.json`, `collection-comparison.json`, `preservation.json`.

---

## 2026-10-28 — M4 재개54: END 로컬 완료 기한 분리, C7 오프라인 준비 PASS

**OFFLINE_C7_EXECUTION_READY / actual NOT_RUN / M4 INCOMPLETE.** END 수신은 END_ACK_PENDING이며 ACK_END 인코딩·큐·native publish 반환까지 기존 core CYCLE 기한을 유지한다. 반환 후 동일 binding/epoch/frame/request와 guard를 확인한 원자적 COMPLETE만 이전 기한을 종료한다. SR BEGIN 전→END ACK 소비0.2초 및 최초 localAbort→brake0.2초는 불변. 다음 PARK 전에는 정상 제어 권한이 없으며 기존 시험 authority/case40초의 고정 session 만료와 graph/worker/상위 정리가 유한 대기를 담당한다. PREPARE2초 재사용·새 idle 상수 없음. 실제 CARLA 수명 계약으로 확대하지 않는다.

**Python 고유289 PASS**, 유효 검사 실행379회/중복90회. 별도 loader 오류1슬롯 포함 전체380슬롯; 최초 대역 오류·명령 선택 오류 원본 보존. C7 7사례, 정상3 proposal/full brake/readback/cleanup, saved163 command/target/direct상태 및 wire329 동일, direct/기존BRAKE_ONLY/legacy·admission/consume/제동 회귀 PASS. 합성 시계163 두 경로 PASS. 최종 wall-time threaded163 **단독1회 163완료/489ACK, step·consume각163, 명령·목표·상태/정리 PASS, core/peer exit0**. cycle최대188.000ms, .2초 초과0.

Windows 대역의 **원본 관측 간격 충실도는 NOT_PASSED**(기존 별도 판정 유지). 이는 프로토콜 연속성·정리 PASS와 구분하며 재개50 actual 간격 PASS를 대체하지 않는다. TEST_NORMAL_END generic lateness는 종료 사건의 legacy anchor 표기로 실제 CYCLE 위반이 아니다. 재개52 135/163·53 63/163 FAIL과 OS/Python 지연 원인 UNKNOWN 유지. V1·기존V2바이트·원본·미커밋 보존, 실행 후 소스 변경0.

다음 하나: **변경 영향 C7 실제 DDS 7세션의 별도 승인 검토**. 현재 CARLA/새 C7 actual/물리제동 NOT_RUN, 추가 실행0. WSL/DDS/CARLA/RPC/SR/추론/UAC/설치/시스템변경/commit/push/Notion0. 근거 `results/analysis/2026-10-12-m4-system-integration/resume-54/README.md`, `STATE_CONTRACT.md`, `test-summary.json`, `threaded163-summary.json`, `implementation.diff`, `preservation.json`.

---

## 2026-10-28 — M4 재개53: C7 오프라인 연결, 실제 실행 준비 차단

**ACTUAL_C7_NOT_READY.** `phase_brake_only_c7_v1`을 기존 child/phase/DDS/무가속 Session·Actuation·정리 경계에 연결했다. C01/C05/C09-PREPARE/C09-REQUEST/C10/C11/C12의 실제 프로젝트 child 함수 API 대역7사례 PASS, Windows 진입계약13 PASS. Python 고유262개 최종 261 PASS / 1 FAIL, 실행총289회(중복27회)를 구분한다. 저장163 command/target/direct 상태 및 v1 wire329 동일. 기존 direct/BRAKE_ONLY·정상3 override·deadline/consume 경쟁 기준 유지.

공통 threaded PHASE163은 **63/163 후 core CYCLE_DEADLINE→peer graph loss** 재현 실패(`test-05`). 재개52의135/163 PREPARE 실패에서도 core의 직전 CYCLE deadline이 먼저 만료된 사실을 확인했다. RemotePhase의 END COMPLETE 후 다음 PARK까지 직전 deadline을 유지하는 경계가 공통 원인 경로다. 당시 OS/Python 지연 유발 원인은 UNKNOWN이며, 임계값 연장·기한 재시작·PASS까지 재검사는 하지 않았다. 진단은 REPRODUCED_FAILURE, 실제 C7 승인 요청은 보류한다.

다음 작업 하나: **END→다음 PARK의 core 로컬 lease 책임을 오프라인에서 검토하고, SR 0.2초/제동0.2초를 약화하지 않는 최소 수정안을 별도 지시로 확정한다.** C7 실제 DDS/CARLA는 NOT_RUN, M4 INCOMPLETE. 과거19 FAIL·28 PASS·42~44/49~50 actual·52 실패/단독PASS 보존. WSL/DDS/CARLA/RPC/SR/추론/UAC/설치/시스템변경/commit/push/Notion 0회. 실제 승인·Run 영수증 미발급.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-53/README.md`, `C7_CASE_MATRIX.md`, `test-summary.json`, `c7-final-assessment.json`, `prepare-diagnostic.json`, `implementation.diff`, `preservation.json`. HEAD `987261d0b15b31b66ab7511c5124231ab39844e8` 유지. V1 원문과 기존 V2 본문은 보존한다.

---

## 2026-10-28 — M4 재개52: PHASE_BRAKE_ONLY 오프라인 연결 완료

**OFFLINE_PHASE_BRAKE_ONLY_CONNECTED / actual 활성화 차단 유지.** ScenarioSession·ProposalLoop→기존 phase/DDS Adapter→단일 원격 ScenarioCoreBridge→안전감독→최종 full brake→SR tick→정확한 다음 frame readback→END3 및 정상 terminal/Abort 종료를 외부 API 대역으로 연결했다. 기본 direct·기존 BRAKE_ONLY·legacy 계약은 유지한다. 실제 클래스명은 ProposalLoop이며 재개51의 제안 이름과 구분한다.

명시적 `phase_brake_only_offline_v1`만 선택, 실제 Launcher/execute는 거부. fresh World/Ego/config binding, parent-owned child factory 비활성 조립, 로컬 미사용 Controller 제거, 초기 SR tick/cue 관측, readiness 완료 이후 새 frame, 고정 PREPARE2s/CYCLE.2s/Abort제동확인.2s/guard.05s 유지. 정상 terminal은 가짜 Abort가 아니며 단일 확인 tick/기한이다. native 진행불명·NOT_CLOSED를 성공 처리하지 않는다.

최종 관련 **Python 고유250 PASS + Windows dispatch 거부4 PASS**. 저장163 command/target/direct상태와 v1직렬화329 동일. 정상 새 합성3주기는 positive proposal을 보존하고 final/API throttle0·brake1, step3/consume3/tick3/readback3/END3/ACK9, terminal frame205 확인. 실제 센서·DDS·CARLA 성공이 아니다. test-08 Windows threaded PHASE163의135/163 PREPARE_DEADLINE FAIL 원본 보존; 변경 전·후 단독 대조 각각163/163 PASS이나 최초 지연의 정확한 원인 UNKNOWN. 임계값 완화0.

다음 하나: 재개51의 C01/C05/C09(PREPARE·REQUEST)/C10/C11/C12 변경영향7세션 실행 연결 고정 후 별도 실제 DDS 승인. 현재 actual capability·실환경 child/RPC/물리제동·전체복원 미검증이므로 CARLA actual READY로 확대하지 않는다. 최초 CARLA는 또 다른 승인 후 가속0·새센서3주기·terminal/readback·전체복원1회만 제안한다.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-52/README.md`, `implementation.diff`, `source-functions.json`, `test-summary.json`, `evidence-13-diagnostic-evidence.json`, `CHANGED_C_SCOPE.md`, `preservation.json`. V1·과거V2·19FAIL/28PASS/50actual·미커밋 보존, Git HEAD `987261d0b15b31b66ab7511c5124231ab39844e8` 유지. WSL/DDS/CARLA/RPC/SRactual/추론/차량적용/UAC/설치/시스템변경/commit/push/Notion0. 새 actual 영수증0.

**ACTUAL_PHASE_BRAKE_ONLY_DDS=NOT_RUN, ACTUAL_CARLA_BRAKE_ONLY=NOT_RUN, CARLA_ROS2=NOT_RUN, M4=INCOMPLETE.** 과거 RGB timeout·Unreal 원인 OPEN 유지.

## 2026-10-28 — M4 재개51: 실제 무가속 연결 검토 완료, 운영 구현은 다음 단계

**REVIEW_COMPLETE / LIVE_WIRING_MISSING / actual NOT_RUN.** 실제 SR runtime은 아직 direct 기본 경로이며, phase/DDS 조립은 시험 authority에 한정된다. 기존 BRAKE_ONLY는 DDS observe 이전 종료·정상 ready 거부·다음 frame readback 생략이 있으므로 그대로 새 통합시험으로 사용할 수 없다. 원본 proposal과 최종 full brake를 별도로 결합하는 진단 permit, 실제 World/Actor binding, core 소유 child factory, 초기 batch tick 추적 및 진단 종료 handshake가 필요하다.

권장 구조: 기존 WSL SR 프로세스에 peer Node/IO executor를 넣고 원격 ScenarioCoreBridge만 별도 ROS2 core 프로세스로 둔다. SR가 유일한 phase/tick/최종 apply owner이며 local direct 재계산·자동 fallback은 금지한다. ROS 참여2, 장기 Linux Python은 SR/core/인지/holder4 역할이다. 현재 전체 통합환경 import/실행은 확인하지 않았다.

다음 하나: **scenario_session.py부터 기본 비활성 PHASE_BRAKE_ONLY 오프라인 연결 구현**. 그 후 변경 영향 C01/C05/C09(PREPARE·REQUEST)/C10/C11/C12의 최소7 DDS세션을 별도 승인 대상으로 제안한다. 최초 CARLA는 추가 승인 후 새 센서3주기·가속0·terminal brake/readback·전체복원1회로 한정한다. 코드 누락이 있어 지금 actual READY가 아니다.

저장163주기·489ACK·frame·drift 정의의 정적 대조 및 재개50 source150개 해시 불변 확인(exit0). 신규 동적 안전 PASS가 아니며 전체 회귀는 실행하지 않았다. 88.791ms/89.028ms와 첫0.237ms 차이, TEST_NORMAL_END legacy lateness 해석을 보존하고 nullable 계측 정렬안만 제안했다. 운영 소스·정책·원본 변경0, WSL/DDS/CARLA/RPC/SR/추론/명령/UAC/설치/시스템변경/commit/push/Notion0.

**B 기록 기반 DDS 지속성 PASS / 새 실제 센서·CARLA 통합 지속성 NOT_RUN / 새 경로 실제 제동 확인 NOT_RUN / CARLA–ROS2 NOT_RUN / M4 INCOMPLETE.** 재개19FAIL·28PASS·50PASS 및 과거 OPEN 유지. 실제 승인·Run 영수증 발급/소진 없음.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-51/README.md`, `IMPLEMENTATION_PLAN.md`, `NEXT_TEST_SPEC.md`, `review-evidence.json`, `c-evidence.json`, `source-symbols.json`, `preservation.json`. V1 원문·과거 V2·미커밋 및 actual 원본 보존.

## 2026-10-28 — M4 재개50: phase 전체163주기·원본간격 실제 DDS PASS

**ACTUAL_PHASE163_TIMING_REPLAY_PASS (DDS+TestWorld).** 새 `phase163_original_test_v1`로 Ubuntu신규1·ROS자식2·세션1·재시도0, 사례26.240초. frame112727~112889 CRUISE40/FOLLOW123, command/target 저장값·Controller상태 direct163개 일치. publish/step/consume/정상대역apply·tick·readback/END완료각163, phase왕복489(앱메시지978), HELLO1/READY1, 마지막pending0.

원본lead검증시작162간격→PARK ACK후 저장입력제공 사건으로 명시적 대응. 개별 오차0.232~0.863ms(0~10ms PASS), 첫 실제입력 기준 drift88.791ms; raw 예약기점과 첫기록0.237ms 차이로 raw drift89.028ms도 별도 보존. 모든 입력은 첫 실제입력 기준 고정목표/no-catch-up 만족. 제어RTT최대15.141ms, phase RTT최대13.101ms, cycle최대47.965ms/200ms·최소여유152.035ms, 기한위반0. PREPARE2s·cycle0.2s·회복0.2s/guard0.05s 그대로.

Python고유62 PASS(72실행/10반복), Windows Plan12·판정기6 PASS, 저장163/v1 329동일. 최초 수치표현2FAIL 원본 보존 후 기존B의1ns 표현 규칙 적용. Windows 대역의 간격NOT_PASSED는 actualPASS로 소급 변경하지 않았다. 실행 후 source150해시불변. PhaseContract/Guard/Controller/codec/QoS/큐/direct/legacy 변경0,49profile기본3유지.

소유 자식2/감독기/holder exit0, 강제종료0·잔존0, STOP LF·Ubuntu초기최종Stopped. 최종 제동확인2.975ms는 외부API대역이며 actual브레이크NOT_RUN. 종료 TEST_NORMAL_END의 generic lateness 필드는 legacy anchor산출값으로 timeout지연이 아님; phase별deadline근거로 판정했다. V1·과거본문·raw·미커밋 보존, commit/push/Notion/CARLA/UAC0. 승인소진, 추가실행없음.

**B 기록 기반 DDS 지속성 PASS / 실제센서·CARLA 통합 지속성 NOT_RUN / M4 INCOMPLETE.** 과거legacy B EXPECTED_FAIL_CLOSED 및 재개19FAIL·28PASS 유지. 다음 하나: **CARLA 무가속 통합 연결의 사전검토 및 진입조건 확정**. 재개45 C영향표와49에서 확인한5사례/변경 후 필요한 Cactual을 구분하고, t0기록·종료시 lateness 계측 정의도 정렬 검토한다. 별도 승인 전 actual추가없음.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-50/README.md`, `assessment.json`, `cycles163.json`, `phase489.json`, `timing-statistics.json`, `phase2/batch/PHASE163/`, `preservation-check.json`.

---

## 2026-10-28 — M4 재개49: 제한된 phase 실제 DDS 5사례 PASS

**ACTUAL_PHASE_DDS_5_CASES_PASS.** 새 `phase_dds_test5_v1` 시험 profile·단일사용 권한으로 정상3요청→PARK ACK누락→BEGIN ACK지연→END ACK누락→Abort후ACK를 실제 ROS2 Humble/Fast DDS의 독립 두 프로세스씩 검증했다. 세션5·자식10·WSL신규1·재시도0. CARLA 없는 명시적 TestWorld/API 경로만 활성화하며 direct/legacy 및 CARLA runtime 기본 차단 유지.

정상112727~112729 command/target=저장값, Controller상태=direct, step/consume각3, ACK9·완료3. phase RTT평균12.253ms/최대12.806ms, 제어 RTT평균13.654ms/최대13.738ms, 정상주기44.596~47.498ms(0.2초 위반0). END누락의 계산/소비/대역적용/readback1 유지·완료0. 네 장애는 기대 timeout·정상권한 차단 PASS, 늦은ACK2건 실제 callback 후 소비/기한/정상권한 복구0. 로컬 제동 확인 대역5/5(2.793~3.291ms), 실제 차량 제동은 NOT_RUN.

Python 고유125 PASS(신규11/관련114), Windows Plan9 PASS, 저장163/phase489왕복 대역·v1 329동일. 최초 END누락 대역 호출순서1 FAIL은 원본 보존 후 감독 fixture만 수정했고 최종125 PASS. 실행147회 중 반복22. 실제 실행 이후 소스 변경0, 예산/임계값 변경0.

child10·감독기·holder exit0, 강제종료0·잔존0. STOP LF로 소유 유지프로세스만 종료, Ubuntu 초기/최종Stopped. V1·과거본문·raw·미커밋 보존, commit/push/Notion0. 실제 생성 전 timestamp 별도 계측은 NOT_VERIFIED; phase RTT는 같은 peer의 enqueue→consume. 최악시간/물리정지 보장으로 해석하지 않는다.

ACTUAL_BRAKE_CONFIRMATION / CARLA–ROS2 NOT_RUN, B 전체 정상 지속성 OPEN, M4 INCOMPLETE. 다음 하나: **새 phase 계약의 전체163주기·원본 간격 지속성 실제 DDS 검증 범위 확정**. 재개19/28 및 과거 B/C 판정 유지. 이번 승인 소진, 추가 실행 없음.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-49/README.md`, `TEST_SPEC.md`, `assessment.json`, `actual-summary.json`, `phase2/batch/`, `test-summary.json`, `implementation.diff`, `preservation-check.json`.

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

## 2026-10-28 — M4 재개47: 제동 명령 확인 예산·단일 SR tick·종료 오프라인 연결

**OFFLINE_BRAKE_CONFIRMATION_CONNECTED.** 재부팅 후 HEAD/main·미커밋·재개46 최종11파일 해시 일치 확인. 신규 설계값 `BRAKE_CONFIRMATION_BUDGET_S=0.2`를 최초 SR local Abort에서 단일 확정했다. owner 지연·대기취소·full brake·확인 tick/readback 포함, 재진입/추가Abort/반환/cleanup으로 연장0. 기존 PREPARE2초/정상주기0.2초·direct/legacy·actual 차단 유지.

기존 SR owner가 정확한 중단/World/frame의 제동 확인 tick 최대1회를 발행하고 기존 다음 frame control readback 후 종료한다. 정상 in-flight tick은 반환 확정 전 중첩0·제동 receipt로 재분류0. API/tick 불명·만료·불일치는 NOT_VERIFIED 및 추가확인0; 기존 manager stop/cleanup 연결. 독립 guard 기존1thread/.05초는 회복 만료도 기록하며 apply/tick/cleanup은 하지 않는다. 확인과 cleanup/NOT_CLOSED를 분리하고 속도1m/s 대역에서도 물리정지/FOLLOW 성공으로 세지 않는다.

관련 **고유234 PASS(신규36+기존198)**, 저장163주기 command/target=원본·Controller상태=direct·기존적용/tick/readback163, v1 329바이트동일, legacy56 후 STREAM_TIMEOUT 유지. 최초 오류 원본 및 수정 이유 보존. CARLA0.9.16 tick의 정수0ms가 전역timeout으로 바뀌는 경계를 확인해 남은시간1ms미만 새tick 차단. per-call frame wait 제한은 tick cue RPC/진행중native 취소 또는0.2초물리정지 보장이 아니다. 상위 기존600초감시/종료예산 유지, 전체 native/OS 최악시간 미보장.

ACTUAL_BRAKE_CONFIRMATION/ACTUAL_PHASE_PROTOCOL/CARLA–ROS2 NOT_RUN, B actual OPEN, M4 INCOMPLETE. 재개46 PARTIAL·19 FAIL·28 직접FOLLOW PASS 보존. WSL/DDS/CARLA/추론/UAC/시스템변경/commit/push/Notion0. V1·과거본문·raw·미커밋 보존.

다음 하나: 별도 지시로 **실제 DDS용 phase 메시지·ACK 전송 경계를 기본 비활성 상태에서 준비**. 현재 OfflinePhaseLink는 대역이며 actual factory는 차단한다. 이후 새 승인별 DDS 검증→CARLA 무가속 검증, 정상 FOLLOW는 그 이후다.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-47/README.md`, `assessment.json`, `test-summary.json`, `abort-to-cleanup-events.json`, `implementation.diff`, `preservation-check.json`.

---

## 2026-10-28 — M4 재개46: sr_step_bound_v1 오프라인 정상주기 연결 / PARTIAL

기본 비활성 `scenario_phase.py`를 구현하고 Guard/Tracker/Session/PacedWorld/Actuation 및 센서·인지 대기 취소 경계에 명시적으로 연결했다. 기본 direct·legacy DDS 유지, 실제 rclpy/CARLA 활성화 차단. PREPARE proof조회/PARK ACK/센서·인지 총2초, BEGIN 전부터 consume/apply/tick/readback/END ACK까지 고정0.2초. 중복 ACK/재진입/consume로 갱신하지 않는다. 단일 기존 SR owner·짧은 guard lock·재개38 admission/41 consume 보호 재사용.

신규41 + 관련229 = 고유270 PASS. 실제 기존 함수 연결로 저장163 정상주기 command/target=원본, Controller상태=direct 재계산, 적용·tick·readback 대역163·step/consume각1회. 원본162간격·stride2재사용81 보존. 합성14ms요청+1ms적용+5ms tick·ACK/readback0이며 actual/실시간성 근거 아님. v1 329표본 바이트 동일. legacy 대조군은56개 후 STREAM_TIMEOUT 유지. 최초 테스트/환경 오류 원본 보존, 최종 관련검사 FAIL/ERROR/SKIP0.

**전체 PARTIAL:** 중단→기존 owner full brake API는 연결했지만 제동 확인용 tick/readback의 wall-time 예산이 기존 계획에 없어 사용자 §8에 따라 `BLOCKED_BRAKE_CONFIRMATION_BUDGET_UNDEFINED`. 임의 수치·추가 tick 없음. native RPC/계산 즉시 취소 미보장, 진행불명은 NOT_VERIFIED·계산중 종료는 NOT_CLOSED. 다음 하나: 해당 유한 회복 예산 확정 및 단일 제동 tick/종료 연결. 이후에만 제한된 새 phase DDS 연결을 검토한다.

ACTUAL_PHASE_PROTOCOL NOT_RUN / B actual OPEN / CARLA–ROS2 NOT_RUN / M4 INCOMPLETE. WSL/DDS/CARLA/추론/UAC/시스템변경/commit/push/Notion0. V1·이전 본문·actual/FAIL·미커밋 보존. 근거: `results/analysis/2026-10-12-m4-system-integration/resume-46/README.md`, `assessment.json`, `implementation.diff`, `new-13-evidence.json`, `preservation-check.json`.

---

## 2026-10-28 — M4 재개45: B 시간 계약·SR 실행순서 확정 / 오프라인 비교 완료

**권장안은 명시적 SR 단계 계약 `sr_step_bound_v1`의 다음 오프라인 구현이다.** 현재 .2s는 요청 응답뿐 아니라 직전 유효 소비(peer)/계산 완료·enqueue(core) 이후 정상 결과 지속성도 제한한다. 원본162 관측 간격 중 .2s초과9개·최대234.596751ms. 실제 B5 validation 잔여.819068ms·소비 전 timeout을 재확인했으며 마지막 연산/OS 원인 UNKNOWN, anchor 갱신 결함 근거 없음. 가상 성공 consume/RTT를 만들지 않았다.

공식 SR v0.9.16 고정 commit의 tree→센서/인지/코어/apply→다음tick 순서를 확인했다. 재개28 정상 적용163개는 다음tick 전, 대응 tick RPC 최대5.067553ms. 진행 중 tick과 반환 후 대기를 구분한다. 현재 실제 DDS backend·phase receipt·consume→apply/tick wall 검사 연결은 MISSING이다.

분석 폴더의 비활성 모형: 원본163/162간격 그대로, 합성 요청처리14ms에서 기존정책56개 후 STREAM_TIMEOUT; 제안 단계계약163개 command/target=저장·Controller상태=direct, step/consume각1회, 원본 stride2 재사용81개. World 정지/phase ACK는 합성 가정이며 actual PASS가 아니다. 신규모형/공식순서20 + 기존 admission/consume23 = 고유43 PASS. 최초 신규테스트1 FAIL(이미 exit한 worker에 stop을 기대한 오류) 및 분석기 encoding 오류 원본 보존, 운영소스 수정0.

제안은 PREPARE 총2s와 요청부터 적용/tick/readback까지 고정.2s, 유한 phase ACK·단일 SR permit·기존 owner 제동확인tick을 구분한다. 기존 stream의 anchor/활성구간이 바뀌므로 안전계약 변경이며 자동 채택하지 않는다. guard Abort만으로 제동 성공을 주장하지 않고, sensor/인지 cooperative cancel·최종 적용/tick 게이트·실제 소유권 증명을 선행조건으로 둔다. 모델2s를 무보호 주행허용으로 해석하지 않는다.

다음 작업 하나: 신규 비활성 `src/autonomy/adapters/scenario_phase.py`부터 계약을 구현하고 기존 경계에 명시적으로 연결한다(현재 파일 없음). 변경 후 actual 후보는 C01/05/09/10/11/12 중심이며 모든 C 자동 재실행 계획이 아니다. **B actual OPEN / CARLA–ROS2 NOT_RUN / M4 INCOMPLETE**. 과거 C11 원인 UNKNOWN·준비회복 actual 미관측, 재개19 FAIL·28 PASS 유지.

WSL/DDS/CARLA/RPC/추론/차량/UAC/설치/시스템변경/commit/push/Notion0. V1·이전 문서 본문·실제 원본·기존 미커밋 보존. HEAD `987261d0b15b31b66ab7511c5124231ab39844e8` 유지. 근거: `results/analysis/2026-10-12-m4-system-integration/resume-45/README.md`, `TIME_AND_ORDER.md`, `IMPLEMENTATION_PLAN.md`, `assessment.json`, `preservation-check.json`.

---

## 2026-10-27 — M4 재개44: 준비 graph 진단 보완·C11~C13 실제 PASS

거부 판정과 동일 graph 원목록·missing/unexpected/duplicate·predicate·조회시각·binding·고정startup8초·부모소유영수증 상태를 보존하도록 보완. HELLO 이후 단발 검사의 missing-only는 같은 기한 내 PENDING으로 처리하되 외부/중복/조회오류/binding오류/child종료는 차단. READY predicate 및 ACTIVE graphloss/.2초/.05초/anchor/재개38·41 보호와 전체 운영src 불변. C11 callback hook은 정상prefix2 이후만 arm.

이번 새승인 C11→C12→C13 실제3 PASS: 요청9·계산8·소비/정상반환6. C11 실제callback300.133ms·반환전STREAM_TIMEOUT·소비2; C12 실제core admission전300.117ms·만료신규step0·계산2; C13 malformed 실제수신후 정상reply1회재전송도latched ingress거부. 모두준비PASS·exit0/0·IO/guard/core닫힘·소유잔존0. 양쪽 실제graph는정확한2노드, missing/unexpected/duplicate0·진단오류0. 이번 actual에서 PENDING→READY 회복은미관측(대역근거).

WSL 신규1·3세션·ROS2자식6·재시도0, Stopped→Running→Stopped. 감독/Windows/holder exit0, 강제종료0, 소스해시불변·승인소진. CARLA/RPC/차량/추론/UAC/설치/시스템설정/commit/push/Notion0. 오프라인고유113 PASS, 저장163/direct상태·v1 329표본동일. V1·과거V2·FAIL/raw·기존미커밋보존.

**C01~C13은 각 실행·소스·주입 범위 actual 근거 확보**: C01=재개42, C02~10=재개43, C11~13=재개44. 하나의 최신소스에서전부actual한것아님. 공통startup변경의 C01~10/A/B actual은소급하지않음. 재개43C11거부목록미저장으로당시원인UNKNOWN, C10→C11전환문제재현/해결미확정, 기존FAIL보존.

현재범위직접차단없음. 다음작업하나: **B 정상 지속성을 위한 시간계약·SR 실행순서 검토**. B OPEN / CARLA–ROS2 NOT_RUN / M4 INCOMPLETE 유지. 추가실행없음.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-44/README.md`, `graph-and-fault-evidence.json`, `phase2/batch/`, `cumulative-C-coverage.json`, `preservation-check.json`.

---

## 2026-10-27 — M4 재개43: C02~C10 실제9 PASS / C11 준비 실패로 배치 중단

단일 승인 배치에서 C02~C10 실제 DDS 장애9개 PASS. C11은 HELLO 수신 뒤 `check_smoke_graph`의 DDS_GRAPH_CONFLICT_OR_NOT_READY→core exit1, peer WORKER_EXIT:1. 준비·fault주입·요청·계산·소비0. 거부된 그래프 목록 미저장으로 discovery 지연/잔여/다른노드 중 근본원인 UNKNOWN. 보호 유지, 자동수정·재시도0, C12/C13 NOT_RUN_AFTER_BATCH_ABORT.

총10세션·ROS2자식20·요청/계산26·소비/정상반환19. C03 실제중복callback2회·소비1회, C05 만료후 실제도착/거부, C09 소유core exit7(최초감지는graphloss; worker EXIT_FAILED 유지), C10 실제 /clock 1s→2s 양쪽readback·정지후 독립timeout 확인. 실제중source불변. C01/A/B actual 재실행0.

오프라인 고유137 PASS, 저장163 command/target/direct상태·v1 329표본동일. 운영src·재개38/41 안전코드·Controller·codec·.2s/.05s/anchor/direct 불변. 공통 C 배치/hook/독립판정과 Windows 단일holder 연결만 추가. 최초 오프라인 오류2건 보존. C11/12/13 대역PASS를 actualPASS로 확대하지 않음.

WSL 신규1 Stopped→Running→Stopped, 소유ROS/Windows잔존0·강제종료0·holder STOP LF exit0. C11 exit1/1·감독/상위exit1은 실패로 보존; 모든 실제 IO/guard/core 리소스 종료와 비영worker 상태 구분. CARLA/RPC/추론/차량/UAC/설치/시스템설정/commit/push/Notion0. V1·과거실험·기존미커밋보존.

다음 작업 하나: C11 readiness 거부 직전의 실제 graph 목록·시각 보존 및 기존 startup deadline 내 준비순서 검토. 이번에는 제안만 하며 추가수정/실행 없음. **C 전체 INCOMPLETE / B 정상 지속성 OPEN / CARLA–ROS2 NOT_RUN / M4 INCOMPLETE**.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-43/README.md`, `case-results.json`, `assessment.json`, `phase2/batch/`, `preservation-check.json`.

---

## 2026-10-27 — M4 재개42: C01 실제 응답소실·안전중단·정리 PASS / B 정상 지속성 OPEN

새 승인으로 C01 단일 actual 완료: Run `m4dds-resume42-c01-49511ab5e83a4d6f85e3195abd97dfcd`. 실제 HELLO_READY, frame112727~112729 요청3·계산3·정상소비2. 첫2회 command/target=저장/direct, 3개 Controller상태=direct. 세 번째 응답만 application send→DDS queue 이전에 binding/Request/wire SHA로 한정해 차단; DDS 내부 패킷 유실시험 아님. peer 자체 STREAM_TIMEOUT(deadline10.397731492, latch10.399264866, 지연1.533374ms), 이후 추가발행/소비/자동재개0. RTT 정상2 평균14.239761ms/최대14.657263ms.

WSL 신규1·ROS2자식2·DDS1세션·재시도0. 사례1.923837초, core/peer/감독/유지exit0·강제종료0·소유잔존0·WSL Stopped→Running→Stopped. source/entry/helper hash불변, 새 승인소진. CARLA/RPC/주행/추론/UAC/설치/시스템변경/commit/push/Notion0. 과거실행승인 재사용0.

오프라인 고유108 PASS/FAIL·ERROR·SKIP0; 저장163개 command/target/direct상태·v1 329바이트표본동일. 재개38/41 안전코드·Controller·codec·0.2초/0.05초/`>`/anchor 정책은 바이트 불변. C01만 새계약으로 허용; C02~13은 계속차단. 변경은 scripts/check_m4_scenario_dds.py·m4_scenario_c.py·m4_dds_entry.ps1 및 관련검사. 원본소비경쟁 함수는그대로.

B 원본분석 CONFIRMED: 5번 실제발행간격198.642657ms, 이전소비기준 stream기한이 reply기한보다 먼저옴. reply callback은기한전, validation시남은시간0.819068ms에서소비전timeout. 첫원본0.2초초과구간까지간것아님. callback→validation5.299122ms는확인, 마지막예산소모의세부연산/OS원인UNKNOWN. anchor갱신결함증거없음. **안전중단 가능, 정상 처리 지속성 미해결**. 임계값완화없이 감시목적·시계·실행순서 계약을추후검토해야함.

다음하나: 남은 C02~C13 필수actual의묶음범위확정(실행승인별도). C전체·CARLA–ROS2미완료, M4 INCOMPLETE. HEAD `987261d0b15b31b66ab7511c5124231ab39844e8` 유지. 기존재개40·41미커밋과 V1/과거V2/FAIL/actual원본보존. 근거 `results/analysis/2026-10-12-m4-system-integration/resume-42/README.md`, b-timing-analysis.json, offline-gates.json, actual-readback.json, actual-raw-manifest.json, c-coverage.json, preservation-check.json.

---

## 2026-10-27 — M4 재개41: 소비 확정 경쟁 최소 수정 / OFFLINE_CONSUME_RACE_FIXED

재개40 원본 실패 테스트를 그대로 재현: 수정 전 소비2→3·정상반환0, 1 FAIL/exit1. 수정 후 동일검사 소비2 유지·정상반환0, PASS/exit0. RequestTracker.consume와 SteadyGuard.commit_consume를 기존 guard lock 하나로 연결해 최신 기한·상관관계 검사부터 성공 집계·stream 완료까지 원자적으로 보호했다. timeout/Abort가 먼저면 신규 성공 기록0; 소비가 먼저면 과거 기록은 유지하되 이후 timeout/worker 종료 검사로 정상 반환을 차단한다. Tracker 전용 새 lock/성공 플래그·사후 카운터 취소 없음. decode/통신/Controller/대기는 잠금 밖이다.

최종 고유 **201 PASS / FAIL·ERROR·SKIP0**(신규12+관련187+A대역2). 수정 전 재현 포함 총203 실행/중복2 별도. 저장 command/target/direct전체상태163개 및 v1직렬화329표본 동일. 재개37/38 기한보호, B5계산/4소비, direct, worker소유/NOT_CLOSED 유지. 원본 실패 테스트·C 감독기·진입차단 파일은 바이트 불변. 과거 재개40 204 PASS/1 FAIL을 소급 수정하지 않았다.

운영 변경은 `src/autonomy/adapters/scenario_backend.py`, `scenario_dds.py` 두 파일. 신규 `tests/test_scenario_consume_commit.py`. Controller/ScenarioCoreBridge/codec/인지/0.2초/0.05초/`>` 기준 불변. **PHASE2_EXECUTION_READY NOT_READY**: C01 실제 child 감독·종료 판정 오프라인 연결이 다음 하나다. C 실제·CARLA–ROS2 NOT_RUN, M4 INCOMPLETE. 실제 실행·새 승인·WSL·UAC·설치·commit/push·Notion0. Python 스케줄링의 강제 선점·차량 안전을 보장하지 않는다.

HEAD `987261d0b15b31b66ab7511c5124231ab39844e8` 유지, 기존 미커밋 C 구현·V1·과거 V2·actual/FAIL 원본 보존. 근거: `results/analysis/2026-10-12-m4-system-integration/resume-41/README.md`, `LOCK_AND_STATE.md`, `original-race-comparison.json`, `test-summary.json`, `assessment.json`, `preservation-check.json`. 과거 actual을 이번 수정 코드의 actual 검증으로 표현하지 않는다.

---

## 2026-10-27 — M4 재개40: C 장애 주입 오프라인 준비 / 안전 요구 1 FAIL / 실제 NOT_READY

기존 C01~C13 원본 계획을 통신·계산·시간감시·worker 소유권에 대응시키고, 시험용 wire 소실/보류/복사 변조와 독립 판정기, Windows/Python C 실행 차단을 추가했다. **고유 205검사: 204 PASS / 1 FAIL / ERROR·SKIP0**(Python175 PASS/1 FAIL + PowerShell29 PASS; 중복 실행44회 별도). 기존 저장 command/target/direct전체상태163개 및 v1직렬화329표본 동일. A163/smoke/B대역·재개37 동일2검사·재개38 admission 회귀 PASS.

**새 결함 CONFIRMED:** RequestTracker.consume의 poll 이후 소비 확정 직전에 owner를 정지하고 guard timeout을 latch하면, 재개 후 정상 소비 집계가 2→3으로 증가한다. 뒤의 guard.complete가 예외를 내므로 정상 observe 반환은0, 실제 차량 적용0. 내부 소비 확정/로그의 경쟁이며 실제 DDS 장애나 재개39 근본 원인을 새로 확정한 결과가 아니다. tests-02 최초 FAIL 및 tests-04/05 재현을 보존했다. 운영 src/Controller/codec/안전 기준은 수정하지 않았다.

C01 응답 소실 대역3계산/2소비, B유사 순서5계산/4소비·늦은 응답/재개 차단 PASS. C09 비영exit 감지는 기존 EXIT_FAILED와 구분하고, 계산중close의 CORE_CALL_STILL_RUNNING/NOT_CLOSED 유지. C10은 /clock 정지 대역으로 actual ROS clock readback은 미검증. 이미 진행중인 native publish 취소를 보장하지 않는다.

**PARTIAL / PHASE2_EXECUTION_READY NOT_READY.** 다음 하나는 별도 지시로 소비 확정을 공통 guard와 원자적으로 묶는 최소 오프라인 수정이다. 그 후 C01 실제 child 감독/종료 판정을 준비해야 한다. 이번 승인으로 실제 C를 실행하거나 승인을 재사용하지 않는다. WSL/ROS2/DDS/CARLA/추론/차량적용/UAC/설치/commit/push/Notion 모두0. M4 전체 미완료, C·CARLA–ROS2 actual NOT_RUN.

HEAD는 시작 체크포인트 `987261d0b15b31b66ab7511c5124231ab39844e8` 그대로이며 이번 파일들은 미커밋이다. V1·과거 V2·원본·재개19 FAIL·28 direct FOLLOW PASS·35/36 당시 DDS PASS·37최초FAIL·38수정·39 실제B5/4 PASS를 보존한다. 과거 GitHub/Notion 저장 결과를 다시 실행하지 않았다.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-40/README.md`, `C_CASE_MATRIX.md`, `BOUNDARIES_AND_COVERAGE.md`, `SAFETY_DEFECT.md`, `NEXT_ACTUAL_PLAN.md`, `assessment.json`, `test-summary.json`, `preservation-check.json`. 초기 fixture/호출/집계 오류는 ERROR_HISTORY.md에 분리했다.

---

## 2026-10-27 — 오늘 개발 종료: B 제한 실제검증·누적 Git/GitHub/Notion 동기화 확인

**B 단일시험 EXPECTED_FAIL_CLOSED·정리 PASS.** 정상4개(frame112727~112730), publish/step5·consume4. 5번은기한전계산됐으나peer STREAM_TIMEOUT으로미소비, 이후158개미발행. 원본163전체재생성공아님. 만료후신규계산/정상소비·자동재개0, WSL Stopped·소유잔존0. 추가B/C/CARLA실행·튜닝없음.

**누적 저장 확인:** 시작로컬/실제원격main `d5ee2cd3da9906111880d63cc96d5e5c07f30a13` → 기술체크포인트 `c8de74bd9f7a5b4c476eeb271dc80673decf73c0`, 선별115파일 정상commit/push·독립원격SHA/파일/V1blob확인PASS. 재개23~39를누적반영했고M3및재개22이전은기존포함내용과대조했다. 정확한시험기간은추정하지않고10/14·10/26·10/27실제기록을사용했다.

**Notion PASS:** 루트·01·04의10/12내용, 02·03의9/11상세/9/13후속내용을각각기준으로누적누락반영. 기존5페이지갱신+M4상세1페이지생성,6개재조회완료. 기존본문전체·참조33개·링크33개보존. 상세 https://app.notion.com/p/4055985bbc7d81ecbdd9c62ad4530565 . 기술링크는검증된c8de74b에고정하며,이번종료문서후속커밋의최종SHA는최종보고/로컬영수증으로분리해자기참조갱신을하지않는다.

raw/RGB/영상/dump/model/env/백업/실행승인영수증·Notion원문은LOCAL_ONLY. 원본유지·분류완료,미분류/검토필요/저장서비스차단0. 로컬raw없이GitHub clone만으로전체회귀/actual재현가능하다고표현하지않는다. OneDrive등외부백업완료미확인. V1바이트·과거V2·FAIL/actual원본보존.

**다음작업하나: 별도지시로 C장애주입시험의오프라인준비.** Cactual·CARLA–ROS2 NOT_RUN, M4전체미완료. 재개36A163은당시소스actual이고재개38보호수정actual로소급하지않는다. M3속도PAUSED/Baseline·C1~3FAIL/C4미검증·환경B CLEAR NOT_READY·Unreal/RGB/overshoot OPEN·35km/h/IN_ODD90%미달성목표유지. 오늘추가개발/실험/자동예약없이종료한다.

근거: `docs/GIT_CHECKPOINT_2026-10-27.md`, `docs/checkpoints/2026-10-27-m4-resume39/SYNC_STATUS.json`, CUMULATIVE_DELTA.md, 로컬 `results/analysis/2026-10-12-m4-system-integration/resume-39/sync/`(technical-github-receipt.json, notion/completion.json, final-receipt.json). 아래의PENDING/과거현재상태는각작성당시이력이다.

---

## 2026-10-27 — M4 재개39 Phase2: 실제 B 예상 안전중단 PASS / 누적 저장 진행

실제 Scenario DDS B를새승인으로1회수행했다. **정상응답4개(frame112727~112730), 요청publish5/step5/consume4, EXPECTED_FAIL_CLOSED·cleanup PASS.** 요청5는core-local기한전에계산·응답했으나peer STREAM_TIMEOUT으로정상소비차단. 이후158개미발행(미완료suffix159). 원본163전체재생PASS가아니며 정상prefix·발행간격4개만검증했다.

peer anchor12.414817305→deadline12.614817305→latch12.614851575초. 만료후신규계산/결과소비·자동재개0. RTT4개평균14.063071ms/최대14.585422ms, 발행간격오차최대5.129906ms≤10ms, 누적drift15.043474ms별도. 사례3.723212362초. 실제ROS2자식2개/core·peer exit0/강제종료0/소유잔존0, STOP LF정리와WSL Stopped원복확인. 운영소스변경0, CARLA/추론/차량명령/UAC/설치/시스템변경0.

이번새승인으로Git/GitHub/Notion누적저장을진행한다. 로컬main·실제원격main의시작SHA는둘다`d5ee2cd3da9906111880d63cc96d5e5c07f30a13`(재개22까지체크포인트). 소스·문서누적미반영은재개23~39중심. Notion은페이지내용별마지막반영점이달라9/13~10/12이후누락을각각확인한다. 현재이구간작성시점의commit/push/Notion쓰기완료는아직PENDING이며검증후종료구간에추가한다. 약2주시험기간은사용자설명이며시작·종료일/무변경을추정하지않는다.

**다음하나: C장애주입오프라인준비.** 별도지시전실행0. Cactual·CARLA–ROS2통합NOT_RUN, M4미완료. 재개19FAIL/28직접FOLLOW/35smoke/36A163당시소스PASS·37최초FAIL·38수정·기타OPEN유지. 기존35/36 actual에38보호코드검증을소급하지않는다. 환경B다차선과DDS B는별개다.

근거 `results/analysis/2026-10-12-m4-system-integration/resume-39/phase2/README.md`, assessment/timing-summary/per-request-verification/execution-closed/preservation-check 및실제raw. 경량저장과최종동기화는 `docs/GIT_CHECKPOINT_2026-10-27.md`, `docs/checkpoints/2026-10-27-m4-resume39/` 참조. V1·과거본문·raw·미커밋원본보존.

---

## 2026-10-27 — M4 재개39 Phase1: B 감독기·예상 timeout 판정 오프라인 PASS

`b163_original`을 새 명시 승인계약으로만 연결했다. 원본163입력/162간격·SHA·순서 유지. 누적 목표와 실제 publish를 구분하며 outstanding1, no-catch-up/skip/retry0. 개별간격 허용오차0~10ms·누적drift 별도, 재생오차 시에도 이후 신규요청 차단. B 활성사례25초/전체40초, 기존 watchdog0.2초·주기0.05초·`>` 및 A/smoke 기본값은 불변이다.

기존 Scenario DDS/단일 Core/재개38 admission·Abort 경로를 호출한다. EXPECTED_FAIL_CLOSED / NO_TIMEOUT_VALID / SAFETY_CONTRACT_FAIL / REPLAY_FIDELITY_FAIL 및 cleanup NOT_CLOSED를 분리했다. 지역시계별 deadline·anchor·step/publish/consume 기록; decode 내부 시각은 NOT_VERIFIED. 이번 운영 src/Controller/codec/인지/안전보호 수정0.

관련 고유 **93 PASS(82 Python+11 PowerShell), 최종 FAIL·ERROR·SKIP0**. 원본 가상시계56개 정상 후 STREAM_TIMEOUT·107개 차단·추가step/consume0, 별도 가변지연 대역163개 NO_TIMEOUT_VALID. 저장명령·목표/direct전체상태163개 및 v1직렬화329표본 일치. 기존 재개37 동일2조건/재개38 경쟁11검사 PASS. 초기 새 테스트/trace 연결 오류와 Windows API대역 재생오차 FAIL은 보존했고 기존37/38 fixture는 바꾸지 않았다.

**READY_FOR_SEPARATE_ACTUAL_APPROVAL**: 다음 하나는 새 승인으로 B 원본간격 DDS1세션(WSL≤1, ROS자식2, 입력≤163/간격≤162, ≤40초, 재시도0). 이번 actual WSL/ROS2/DDS/CARLA/추론/UAC/설치/차량명령/commit/push/Notion0. B/C actual 및 CARLA–ROS2 통합 NOT_RUN, M4 미완료. 이전19 FAIL·28/35/36 PASS·37 최초2 FAIL·38보완·기타OPEN 유지.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-39/README.md`, VERDICTS.md, assessment.json, tests-08~13, b-events-13.json, saved-regression.json, source-manifest.json, diffs/, preservation-check.json. V1 원문·과거문서·actual·미커밋 보존.

---

## 2026-10-26 — M4 재개38: deadline 계산 진입 경계 수정 / 오프라인 PASS

재개37의 동일한 두 테스트를 수정 전 다시 실행해 **2 FAIL(exit1)**을 보존하고, 운영 코드 수정 후 **2 PASS(exit0)**를 확인했다. 이번 관련 고유 검사 **107 PASS / FAIL·ERROR·SKIP 0**. 실제 WSL/ROS2/DDS/CARLA/추론/UAC 실행0, commit/push/Notion0.

`ScenarioDdsCore`와 `ScenarioCoreEndpoint`가 동일 SteadyGuard를 사용한다. decode 이후 outstanding 요청을 확인하고, `ScenarioCoreBridge.observe`의 상태 변경 전과 `SensorFollowControl.step`의 Controller 호출 직전에서 짧은 동일 잠금으로 최신 deadline/Abort를 검사해 계산 진입을 확정한다. Controller·Behavior 계산식/direct 기본 경로·codec·.2초/.05초/`>` 비교는 유지. 추가 두 파일은 위 검사 연결만 변경했다. STREAM_TIMEOUT 기록 deadline이 pending 도착시각이 아닌 실제 stream anchor를 가리키도록 진단값도 바로잡았다.

입장 거부 요청은 코어/Controller 상태 불변. 이미 시작한 observe의 부분 상태, deadline 전에 승인된 step의 만료 후 상태 변화는 보존하며 응답 발행/소비는 차단한다. Python 스케줄러의 강제 선점·취소 보장은 아니다. 종료 경쟁에서 계산 중이면 기존 `CORE_CALL_STILL_RUNNING/NOT_CLOSED`를 유지하며 정리 PASS로 위장하지 않는다.

저장163개 명령·목표/전체 direct Controller 상태 및 v1 329표본 바이트 일치. A163 실제 child 루프도 명시적 ROS API 대역/로컬 스레드로 검증했다(actual 아님). B 원본162간격은56개 정상 prefix 후 STREAM_TIMEOUT, 나머지107개 차단·추가step/consume0. 발행간격과 응답 완료 anchor 기준 경과시간은 구별한다.

**안전 결함의 오프라인 수정 PASS / 실제 B 준비 NOT_READY**: 기존 B 실행 차단은 유지했으며 B 전용 감독 branch·예상 timeout 평가 연결은 아직 미완료다. 다음 하나는 별도 지시로 그 오프라인 준비를 완료하는 것. 그 뒤 새 실제시험 승인을 받아야 한다. B/C DDS 및 CARLA–ROS2 NOT_RUN, M4 미완료. 재개19 FAIL·28/35/36 actual PASS·기타 OPEN 유지.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-38/README.md`, assessment.json, tests-01/07, tests-03/04/06/08, admission-events-08.json, a163-driver/, saved-regression.json, b-replay-summary.json, diffs/, preservation-check.json. V1·과거 V2·actual·미커밋 원본 보존.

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

## 2026-10-26 — M4 재개36 Phase 2: 실제 Scenario DDS 전체 A163 PASS

새 직접 승인으로 Ubuntu22.04 신규기동1회·실제 ROS2 자식2개·DDS1세션에서 재개28 입력 **163/163(frame112727~112889, CRUISE40→FOLLOW123)**을 처리했다. 명령·목표=저장 원본/direct, Controller 전체상태=direct 재계산163개 모두 일치. 역사적 raw의 Controller 상태로 표현하지 않는다. 단일 DDS core의 step163회·consume163회(각 요청당1), ID/frame/time/source/validity·4-origin·LeadSelection 원문 일치, 중복/누락/역행/불일치0. 모든 응답은 미적용 proposal, 실제차량적용0.

- 실제 HELLO→READY PASS. 시스템Python3.10.12/ROS2 Humble/FastDDS, 기존 SR venv 제한 import PASS. 환경감독과 core/peer의 실제 `os.getcwd()` 모두 기대 프로젝트ROOT와 일치. 실행 중 운영 소스 변경0.
- 제출→소비 RTT 평균13.804824ms / p95 14.775594 / p99 15.153449 / 최대21.106045. 요청 시작간격 평균50.094888ms, **실제 DDS publish간격** 평균50.081539 / p95 53.155418 / p99 53.473890 / 최대60.073055ms. Core계산 평균2.638687ms. 사례9.772604449초/상한40초. RTT·간격 .2초초과0/guard fault0, .2/.05초 기준 유지. timeout 장애주입·실제 감지지연은 NOT_RUN/null.
- Core403/peer404/환경감독389/holder306 모두 정상종료 exit0, 강제종료0, Linux/Windows 소유잔존0. STOP LF 정상수신, WSL Stopped→Running→Stopped 독립 확인. 승인소진/재사용거부 PASS, 재시도0. CARLA/Client/RPC/SR actual/차량적용/새추론/UAC/설치/시스템변경/commit/push/Notion0.
- Phase1 소스·입력 manifest/기대값 일치, 기존66 PASS 코드 그대로 사용. 새 기록용 prepare.py의 반환 tuple 처리 실수1건은 실제실행 전에 해당 분석 보조파일만 수정·원본오류 보존. 실제진입/환경/DDS 실패·재시도0. 기존 V1·과거V2·Phase1·재개19 실패·28 성공·33 실패·35 결과·미커밋 보존.

새 Run `m4dds-resume33-b9e4c5334a064fdfa68b7046fc20dbb6`, Session `scenario-smoke-4deec59e61b7450a8a09deb281858d13`(접두어만 기존, UUID·승인 신규). 근거 **`results/analysis/2026-10-12-m4-system-integration/resume-36/phase2/README.md`**, actual-01/, per-request-verification.json, timing-summary.json, assessment.json, execution-closed.json, preservation-check.json. 기존 Phase1 파일은 덮어쓰지 않았다.

**A163만 PASS. B 실제관측간격/C 장애주입/CARLA–ROS2 통합 NOT_RUN, M4전체 미완료.** 다음 하나: B 시험의 별도 범위·승인 검토. 이번 단일 A시험 종료, 자동확대0. 기존 재개19/28 판정과 RGB timeout/Unreal근본원인 등 OPEN 유지.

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

## 2026-10-26 — M4 재개35: Scenario DDS 단일 actual 스모크 PASS

새 승인으로 재개34 `--exec`/고정 Bootstrap 진입점의 실제 정상 실행과 ROS2 Humble DDS 양방향 통신을 확인했다. Ubuntu22.04.5 신규기동1회, 실제 ROS자식2개, 세션1개, 재개28 저장정상입력10개(frame112727~112736), 재시도0. Python `/usr/bin/python3`3.10.12와 SR venv 모두 제한 import PASS; 실제 ROS참여자는 시스템Python 사용. **CARLA–ROS2 통합은 NOT_RUN, M4 전체 미완료**.

- 실제 HELLO→READY, request/reply10/10, binding/ID/frame/time/source/validity·송수신 원문 일치. 단일 Core의 Controller.step/peer consume 요청당1회. 명령·목표=원본/direct, 전체 Controller상태=direct. 모든 reply는 미적용 proposal, 차량적용0.
- RTT **9.061560~15.499441ms, 평균12.488140ms**. 요청 간격 평균50.091157ms, Core계산 평균3.081611ms, 사례1.791532초. .2초 위반0/guard fault0. timeout·소실 장애 주입/실제 감지지연은 NOT_RUN이며 정상10요청 PASS로 대체하지 않는다.
- Core405/peer406/환경감독/holder 모두 exit0, Linux/Windows 소유 잔존0, 강제정리0. STOP LF 정상수신. WSL Stopped→Running→Stopped 독립 확인. 기존 소스·정책·.2/.05초 기준 변경0, CARLA/추론/UAC/설치/시스템설정/commit/push/Notion0.
- 실제 Python 파일/argv/interpreter·절대root 계약 PASS. Linux getcwd 직접 기록은 없어 NOT_VERIFIED; 별도 기동/재실행 없음. SR venv import PASS를 SR/CARLA통합 PASS로 확대하지 않는다.

새 DDS Run `m4dds-resume33-4356c86dd98648e785ed1709e6a49286`, Session `scenario-smoke-252659e3a00249d39ad13bfe77f68813` (기존 감독기 접두어만 유지, UUID·승인 모두 신규). 승인 소진/재사용 차단. 근거 `results/analysis/2026-10-12-m4-system-integration/resume-35/README.md`, actual-01/, timing-summary.json, assessment.json, execution-closed.json, preservation-check.json. V1·과거V2·재개33 실패·재개28 성공·기존 미커밋 보존, HEAD d5ee2cd3da9906111880d63cc96d5e5c07f30a13.

다음 하나: **A 전체163개 저장 입력 DDS 검증의 별도 실행 범위·승인 검토**. B 실제 관측 간격/C 장애 주입은 후속 별도 범위. 이번1세션 종료, 자동확대0. 재개19 실패/재개28 직접FOLLOW PASS 및 다른 OPEN 상태 유지.

---

## 2026-10-26 — M4 재개34: Windows–WSL–Python 진입점 보완 / OFFLINE_ENTRY_FIXED

재개33의 중첩 셸 명령에서 추가 외부 셸이 `$1`을 먼저 빈 값으로 바꾸는 메커니즘을 Windows native argv 기록기와 로컬 Bash/Python 대역으로 재현했다. 빈 Python 파일 인자도 프로젝트 디렉터리 `__main__` 오류를 발생시킨다. **대역 재현 CONFIRMED / 재개33 실제 원인 LIKELY, 당시 정확한 B/C/D 변형 단계 UNKNOWN**. 과거 stderr만으로 디렉터리 문자열이 직접 argv로 전달됐다고 확정하지 않는다. 실제 WSL은 호출하지 않았다.

- 신규 진입점4파일: `m4_dds_entry.ps1`, `invoke_m4_scenario_dds.ps1`, `m4_scenario_dds_bootstrap.bash`, `run_m4_scenario_dds_environment.py` (모두 scripts/). `--exec` + 고정 Bash 파일 + 명시적 Python/스크립트/작업폴더/named 인자로 분리. file/path/order/EntrySession/새 승인·해시·예산·소진·중복을 검사한다. 기존 STOP LF/소유 정리/단일 호출 유지. 기존 DDS 감독기·코어·timeout 변경0.
- **오프라인 Python51 PASS(기존39+신규12), PowerShell14 PASS, exit0.** 저장163 명령·목표·전체 Controller 상태/step1/consume1 동일, v1 329표본 바이트 동일. 초기 대역 오류와 수정 원본도 보존. 로컬 MSYS Bash 대역이며 실제 Ubuntu/ROS setup/rclpy 검증이 아니다.
- **실제 WSL/ROS/DDS/CARLA/추론/UAC/설정변경0; Scenario DDS NOT_RUN.** 재개33 승인 소진 유지, 실제 새 승인 영수증 없음. 다음 새 승인 전 실행 금지. 재개28 직접FOLLOW PASS/재개19 실패/M4미완료 유지.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-34/README.md`, `NEXT_ACTUAL_PLAN.md`, tests-03, ps-03, saved-evidence-01, preservation-check.json, diffs/. V1·과거V2·재개33 실패원본·재개28 actual·기존미커밋 보존. HEAD d5ee2cd3da9906111880d63cc96d5e5c07f30a13, commit/push/Notion0.

다음 하나: **새 승인 후 동일 상한 단일 DDS 스모크**(Ubuntu 신규기동≤1, ROS자식2, 1세션, 입력≤10, pacing .05초, 사례40초, 재시도0; CARLA/UAC/설치/시스템설정0). 현재는 오프라인 보완으로 종료하며 실제 환경은 다음 세션에서 확인한다.

---

## 2026-10-26 — M4 재개33 Phase 2 실행 진입점 차단 / DDS NOT_RUN

새 사용자 승인 후 Ubuntu-22.04 신규기동1회·Running 확인. Windows→WSL/bash/Python 전달 중 의도한 파일 대신 프로젝트 디렉터리가 Python에 전달돼 `__main__` 오류/exit1로 중단됐다. 정확한 인자 변형 단계 UNKNOWN. 실제 환경 import 검사·ROS 참여자식·DDS세션·요청 모두0/NOT_RUN. 재시도하지 않았다.

기존 foreground 유지 프로세스는 STOP LF를 정확히 수신해 exit0, 최종 WSL Stopped 및 소유 Windows PID24428/25816 잔존0. 운영 소스·시스템설정 변경0, CARLA/UAC/설치/commit/push/Notion0. 현재 승인 종료·재사용 차단. Phase1 고유39PASS/저장163재현/v1 329바이트 동일과 재개28 actual·재개19 실패 보존.

다음 하나: **Windows→WSL→bash/Python 인자 전달 경계 최소 수정·검증 계획**. 추가 WSL/DDS는 새 승인 대상. 실제 smoke PASS 전 A/B/C 확대 없음. 상세 `results/analysis/2026-10-12-m4-system-integration/resume-33/PHASE2_RESULT.md`, `phase2-assessment.json`.

---

## 2026-10-26 — M4 재개33 Phase 1 완료 / 실제 DDS 새 승인 대기

Scenario 전용 단일 DDS 감독기·준비 handshake·두 자식 소유권·단일사용 승인·RTT/timeout/정리 기록을 구현했다. 관련 고유39 PASS(기존24+최종신규15), 저장163 command/target/Controller상태 및 v1 329표본 동일. 최초 로깅 오류1FAIL 원본 보존 후 수정·검사 완료. 실제 WSL/ROS2/DDS0, CARLA/차량적용/UAC/설치/commit/push/Notion0.

다음 하나: **Phase 2 새 승인 후 Ubuntu 신규기동≤1·ROS자식2·DDS1세션·저장요청≤10·재시도0의 환경확인 및 스모크 시험**. 현재 환경 NOT_VERIFIED, 실제 DDS NOT_RUN, CARLA통합 BLOCKED. 상세 resume-33/README.md와 PLAN.md, 활성 HANDOFF V2. 과거 결과/소스/원본을 그대로 보존한다.

---

## 2026-10-26 — M4 재개32 오프라인 Adapter·DDS 시험계획 준비

Scenario rclpy 전송 Adapter와 독립 monotonic .2초 감시를 구현했다. direct 및 실제 runtime 비활성 경계 유지. 기존85+신규최종24 관련 PASS, 새 API 대역 저장163개 명령/목표/Controller 상태 동일, v1 329표본 바이트 동일. 실제 WSL/ROS2/DDS/CARLA/추론/UAC/설치/commit/push0. 현재 WSL·SR venv 호환성과 실제 지연은 미검증, CARLA 통합 BLOCKED.

다음 하나는 별도 승인 후 CARLA 없는 Scenario DDS 환경·시험 감독기 연결 및 A/B/C 검증이다. 최대15독립세션/동시ROS2프로세스2/자동재시도0 계획은 아직 실행 승인이 아니다. 상세 `results/analysis/2026-10-12-m4-system-integration/resume-32/README.md`, `DDS_TEST_PLAN.md`. 재개28 actual PASS/재개19 NOT_PASSED 및 과거 이력 유지.

---

## 2026-10-26 — M4 재개31 오프라인 연결 완료

기본 direct를 유지하고 단일 ScenarioCoreBridge·요청 추적·소유 worker·기존 실패제동/readback을 explicit offline_remote 대역에 연결했다. 85 PASS/exit0, 저장163개 command/target/Controller 상태 동일(각 step/consume1), v1 329표본의 바이트 동일. 실제 DDS/CARLA/WSL/worker/추론/UAC0, commit/push0. .2초 감시 유지; 실제 지연 예산과 steady timer/프로세스 연결은 미검증. 재개28 actual PASS/재개19 NOT_PASSED 및 M4미완료 유지.

다음 하나는 실제 DDS 프로세스·통신 환경 및 지연 예산 검증 범위를 결정하는 것이다. 실제 실행은 별도 승인 대상이다. 상세 `results/analysis/2026-10-12-m4-system-integration/resume-31/README.md`, 활성 HANDOFF V2. 기존 이력은 아래에 보존한다.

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

## 2026-10-14 — M4 재개29: 소유권 사전검토 완료, ROS2–CARLA actual NOT_READY

B안(센서입력 DDS 왕복 → 단일 기존 ScenarioCoreBridge → SR의 기존 안전감독·ScenarioActuation)을 다음 구현안으로 선택. 이번 운영코드 변경·실제실행0. 재개28의163/163 직접 FOLLOW PASS와 기존 합성 DDS5사례 PASS는 분리 보존.

메시지의 EgoEstimate/LeadSelection 근거·World/ego/request 식별, 단일 backend 선택, SR reply watchdog/worker cleanup이 MISSING. 현재 thin 기본값도 SR 요청10km/h·MKZ기하·종점처리와 다르므로 그대로 적용 불가. 저장 입력처리 간격 .2초 초과9개/최대.234596751s로 기존 ROS watchdog과의 시간 제약 확인. 임계값 변경 없이 다음 구현의 실패차단 검증 대상으로 남김.

오프라인 기존27+특성확인3 **30 PASS/FAIL0/ERROR0/SKIP0/exit0**. 실제 DDS/WSL/CARLA/UAC/추론0, commit/push/Notion0. 다음 작업은 별도 승인 후 B안 통신·단일코어 경계의 오프라인 구현 하나. 실제 통합 승인 및 준비 완료 아님.

상세: `results/analysis/2026-10-12-m4-system-integration/resume-29/README.md`. V1·기존V2·실제결과·미커밋 보존, M4전체미완료·과거FAIL/OPEN 불변.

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

## 2026-10-14 — M4 재개26 후속: 별도 승인 Windows 원복 완료 / 최신 종료 상태 PASS

별도 새 승인으로 원복 전용 UAC1회/exit0. 기존 TCP/UDP2규칙의 Active/Persistent4건 초기백업 일치, 주소·포트Any/EdgeDeferToUser 복원, 앱WER키 없음을 독립 readback 확인. UbuntuStopped, CARLA프로세스·포트0. 이번 CARLA/WSL/시나리오/추론/주행/Apply0, 운영소스변경0.

이전 취소/전체FAIL 원본 보존. **복구 이후 최신 WINDOWS_RESTORE·OVERALL_RESULT PASS**(기존ClearNoon BRAKE_ONLY+이번원복 범위). 정상FOLLOW 성공이 아니며 과거NOT_PASSED/미완료/원인OPEN 유지. 다음 하나: 별도승인 이후 ClearNoon 정상FOLLOW 단일시험 검토. 자동추가실행 없음. 상세 HANDOFF V2/M4보고서 및 resume-26/restore-recovery-01/final-assessment.json.

---

## 2026-10-14 — M4 재개26: ClearNoon BRAKE_ONLY actual PASS / Windows 원복 UAC 취소로 전체 FAIL

**WSL 보조 프로세스의 LF STOP 실제 exit0을 확인한 뒤 CARLA에서 ClearNoon 14필드 적용·유지 및 초기 날씨 복원을 확인했다. 무가속 실제 진단은 PASS이나, 종료 후 Windows Restore UAC 요청에 OS가 취소 오류를 반환하여 방화벽·WER가 남아 있다. 전체 절차는 FAIL이며 원복 완료로 표시하지 않는다.**

Run ID: `m4sr-20261014-town02-clearnoon-brake-only-26`, 승인 ID `m4-resume26`. 새 사용자 지시 SHA256 `1ec6288e2a04b32ade50a7753048f51ec6ddfe4690b04c22213a0693cfb11b22` 및 이번 화면 관찰 준비 응답으로 연결. 과거 승인/영수증 재사용0.

실제 무가속 진단의 날씨14필드/유지/초기복원·안정화·센서·동일World·Actor정리·서버exit0 PASS, WSL LF종료/잔존0 PASS. Windows 원복만 FAIL/미완료: UAC 취소 응답으로 제한규칙과 WER 남음. 추가시험 금지, 다음은 별도 원복 전용 승인/수동관리자 실행으로 기존백업 복원 및 독립readback. 상세 HANDOFF V2/M4보고서 및 resume-26/final-assessment.json. 과거판정·미커밋·V1 보존.

---

## 2026-10-14 — M4 재개25: 양쪽 주소·라우팅/읽기 전용 Plan PASS, 유지 프로세스 종료코드4 보존

네트워크 사전검사 **PASS**: Ubuntu 단일 기동/세션 유지 중 Windows `172.29.80.1/20` ↔ Ubuntu eth0 `172.29.86.81/20`, default gateway `172.29.80.1`, 동일 `172.29.80.0/20`, 실제 nat 확인. 과거 주소와 일치. 읽기 전용 Plan1회 exit0, 기존 보호검사 불변·방화벽/WER 변경0.

종료 단계에 분석용 유지 프로세스 STOP 줄바꿈(CRLF/LF) 불일치로 실제 exit4. 원본 보존, 프로세스 잔존0·최종 Ubuntu Stopped. 송신 LF 수정은 오프라인 파이프 exit0으로 확인했지만 실제 재실행0. **네트워크 PASS와 전체 정상 종료 미완료(PARTIAL)를 분리**한다.

승인·dispatch 신규검사4 PASS/PowerShell PASS, 재개24 기존23 PASS 보존. 운영 소스/config 변경0, CARLA/UAC/추론/주행0, HEAD/V1/기존 미커밋/과거 기록 보존. 다음은 별도 새 actual 승인에서 지속 WSL·주소 재확인·종료 LF 보완을 반영한 ClearNoon 단일 준비. 이번 추가 실행 없음. 상세: M4보고서/HANDOFF V2 및 `results/analysis/2026-10-12-m4-system-integration/resume-25/final-assessment.json`.

---

## 2026-10-14 — M4 재개24: WSL 1회 기동·Windows 주소 일치 / NETWORK_NOT_VERIFIED

WSL 기동1회 exit0/Running 확인 후 주소 수집 전에 Stopped. Windows `172.29.80.1/20` 일치, Ubuntu 주소·라우팅·mode 및 주소 변경 NOT_VERIFIED. Plan은 재기동 방지를 위해 NOT_RUN. 기존 방화벽 두 규칙의 Active/Persistent 원복 상태 일치·변경0. 전체 **PREFLIGHT_BLOCKED / NETWORK_NOT_VERIFIED**.

재개23 BRAKE_ONLY 승인·dispatch 준비만 최소 보완, Python23 PASS + PowerShell 잘못된 입력22개 거부/단일 서버 예산/INI PASS. actual 승인·영수증 생성0, CARLA/UAC/추론/주행0. V1·과거 V2·기존 미커밋·원본 보존, HEAD 유지/commit·push0.

다음: 별도 승인 후 한 번의 WSL 기동 안에서 Linux 조회와 Windows/Plan 확인을 묶어 주소 대조 완료. 현재 actual 진행 불가. 상세는 HANDOFF V2/M4보고서 최상단 및 `results/analysis/2026-10-12-m4-system-integration/resume-24/preflight-assessment.json`. 과거 실제 PASS/FAIL/UNKNOWN 상태 불변.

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

## 2026-10-14 — GitHub 누적 코드·문서 저장 확인 / raw 원격백업 미확인

통합 커밋 `13979d9020ab876ad9f46b040a1918740ea104aa` (`checkpoint: preserve M3/M4 integration through resume22`)을 기존 GitHub main에 정상 fast-forward push했다(exit0). 독립 ls-remote 및 fetch 결과 같은 SHA, 원격 tree5,958파일=선별 집합, 신규5,347/변경15=5,362파일 확인. V1 519,340bytes/SHA256 유지, 기존 V2 원문·작업 원본 보존, 재개19 194개 및 재개06/08 덤프 대조 일치. 미분류0. Git 제외 원본은 삭제하지 않았으며, 프로젝트 LOCAL_ONLY_EVIDENCE **16,309파일/9,053,374,225bytes**(이번 백업 작업의 원본·기록29개 포함). 외부 환경/모델은 별도 목록이고 원격백업 NOT_VERIFIED.

**코드·문서 체크포인트와 GitHub 반영 PASS / 전체 데이터 백업 PARTIAL**이다. 세부 파일 목록·그룹별 수·보존 근거: `docs/GIT_CHECKPOINT_2026-10-14.md`, `docs/checkpoints/2026-10-14/completion-source.json`. 이 완료 기록은 별도 문서 커밋으로 보존하며 최종 ref는 push 후 다시 확인한다. 기능 테스트/실제 실행/추론/UAC/설치/Notion0, 과거 성능 FAIL·NOT_RUN 및 재개22 offline63PASS/actual NOT_RUN 상태 불변.

다음은 **별도 새 승인 이후 M4 재개23 ClearNoon 단계별 readback·초기날씨 복원 단일 actual 검증**. 이번 백업 승인으로 실행하지 않는다.

---

## 2026-10-14 개발 종료 — 재개22까지 누적 Git 체크포인트

마지막 공통 main `1a41596742b8e3f911b3768eb3d0894581fc3fce` 이후 M3 환경B·M4 ROS2/SR·공통 실행도구와 전체 문서·작은 재현 근거를 조사해 저장한다. 상세 분류·원본 보존·복원 조건은 `docs/GIT_CHECKPOINT_2026-10-14.md`와 `docs/checkpoints/2026-10-14/` 참조. push 결과는 후속 영수증으로 별도 확인하며, raw/모델/설치본은 LOCAL_ONLY 또는 EXTERNAL_DEPENDENCY/원격백업 NOT_VERIFIED이다. 과거 문서·실험 원본·V1 그대로 보존, 새 기능·실험·추론·시스템 변경 없음.

최신 개발 상태: 재개22 WeatherGate **오프라인63 PASS / 실제 ClearNoon NOT_RUN**. 재개19 readback64/64 PASS·전체 FOLLOW NOT_PASSED, 재개20 분류소실 CONFIRMED, 재개21 주행날씨 UNKNOWN, RGB timeout·Unreal 근본원인 OPEN. ROS2 DDS 제한 PASS/CARLA–ROS2 통합 미완료, M3 부분완료·속도제어PAUSED/C1~3 FAIL/C4 actual NOT_VERIFIED·환경B NOT_READY 유지. 기본Baseline과 최종A/B·35km/h·90% 목표 불변.

다음 하나: **M4 재개23 — ClearNoon 적용 후 단계별 readback과 초기 날씨 복원을 단일 실제시험으로 검증**. 새 승인 이후에만 진행하며 이번에는 실행하지 않는다.

---

## 2026-10-14 — M4 재개22 오프라인 완료

M3 실제 성공14필드 ClearNoon 계약·실행XOSC 환경·공식SR 초기처리 완료/readback 게이트 구현. SR 첫 날씨 호출 하나를 Adapter에서 완전한 값으로 변환하며 이후 변경은 WEATHER_NOT_VERIFIED로 가속 차단. 초기 날씨 복원 유지. 신규15/관련48 unittest PASS, 공식 XSD·환경파서/동작 대역 PASS. 실제 CARLA·추론·UAC NOT_RUN. 근거: `results/analysis/2026-10-12-m4-system-integration/resume-22/verification-summary.json` 및 M4 보고서 최상단. 재개19NOT_PASSED/64readback PASS, 재개20분류소실 CONFIRMED, 재개21주행날씨 UNKNOWN 유지.

다음 하나: **별도 새 실행 승인 후** 기존 M4Town02 단일 시험에서 환경처리 완료·SR 적용후/센서전/FOLLOW전 14필드 readback 및 원래 날씨 복원을 실측한다. 승인 scope를 넘어 정상 FOLLOW를 열지 않는다. 불일치 시 즉시 차단·정리하며 과거 승인 재사용/자동실행 없음.

---

## 2026-10-14 — 재개21 이후 다음 하나

**새 승인 후 M4의 명시적 맑은 주간 날씨 적용·readback 준비 게이트 최소 보완.** SR초기 Environment 처리 뒤, 첫 평가RGB/FOLLOW 허용 전에 실제 전체weather를 확인해야 한다. 서버시작직후 설정만으로는 SR기본Action 재덮기 가능성을 막지 못한다. 초기원래값/시험적용값/종료복원값을 별도로 기록하고, 미기록/불일치는fullbrake에서 차단한다. 이번에는 구현·CARLA·추론·UAC없음. 재개20 저장RGB재추론 권장은 이번 사용자조건(맑은주간 확인)이 충족되지 않아보류됐다.

재개19 주행중 weather 수치UNKNOWN, 초기·복원은M3ClearNoon과6항목차이. 사진으로야간판정/조명원인확정 금지. 전체FOLLOW NOT_PASSED·readback64/64·안전제동/복원PASS·재개20분류소실근거보존. [보고서](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md), [V2](CHATGPT_HANDOFF_V2.md).

---

## 2026-10-14 — 재개20 이후 다음 하나

**별도 승인 후 저장 RGB 114216/218/219/220만 사용한 고정 조건 검출 재현 검사.** 원본/가중치/버전/전처리/임계값을 유지하고 실제 tensor hash·범위 및 차량 영역 클래스 점수를 기록한다. 당시 기록을 대체하지 않으며 이번에는 추론을 실행하지 않았다. 큰차량영역이 suitcase로 분류된 직접 출력은확인됐지만 왜 점수가 바뀌었는지는미확정이다. 운영코드수정·임계값완화·이전lead유지·Radar단독FOLLOW·GT대체·자동actual재시도 금지. actual 전 인지개선 근거와 실패frame 상태/trace 기록계획을 마련한다.

재개19 정상64명령/readback64/64·안전제동PASS와 전체FOLLOW NOT_PASSED 유지. 18초만료 actual미검증·M4미완료·과거timeout/Unreal근본원인OPEN. [분석](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md), [활성V2](CHATGPT_HANDOFF_V2.md).

---

## 2026-10-14 — 재개19 이후 다음 하나

**저장 frame114218→114220의 RGB 차량 신뢰도 급락·Radar 연결·선행차 소실 처리 경계를 오프라인 분석.** 실제 추론은SUCCESS였지만 confidence0.582010→0.071740, 기존연결0.1을넘는후보0으로 정상FOLLOW가3.20s에중단됐다. 실패원본·같은실행RGB·Radar·명령보존. 임계값완화/모델추론/새주행을 자동실행하지 않는다. 다음사용자지시를 기다린다.

재개19 정상명령64/64readback·Actor/World/서버/Windows정리PASS와 정상FOLLOW NOT_PASSED를 분리한다. 18초만료·정상정지 actual 미검증. 재개16PASS/17BLOCKED/18오프라인PASS, M4미완료, 재개12timeout·06/08충돌근본원인OPEN 유지. [근거](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md), [활성V2](CHATGPT_HANDOFF_V2.md).

---

## 2026-10-13 — 재개18 이후 다음 하나

**새 실제시험 승인 후 Town02 정지선행차 FOLLOW 단일시험 준비.** readback·FOLLOW_ACTIVE18초 경계는84오프라인PASS/공식parser·manager대역PASS이나 actual 미검증이다. 새Run/승인/진단영수증을 만들고 기존 M4Town02·동일World·warmup0 경로를 새정상FOLLOW허가에 명시적으로 연결해 사전검사한다(현재 이전BRAKE_ONLY ID별분기 존재; Legacy/warmup10 자동진입금지). 다음 실제tick readback·최종제동확인·정상접근/정지·정리/복원을 동일실행에서 평가한다. 이번 실제 실행0, 과거승인재사용금지. 재개16actualPASS/17BLOCKED·정상FOLLOW NOT_RUN/M4미완료 유지. [보고서](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md), [활성V2](CHATGPT_HANDOFF_V2.md).

---

## 2026-10-13 — 재개17 이후 다음 하나

**정상 FOLLOW 실행경계의 최소 오프라인 보완:** 요청·적용·readback 일치검사와 불일치시기존안전정지, 명시적 FOLLOW_ACTIVE와 그시각 기준18초 종료를 연결한다. 기존XOSC의 독립18초 종료와 충돌하지 않도록 원본보존·실행사본/Adapter의 정확한수정범위부터 확인한다. PI/센서/안전수치변경·무조건시간연장·GameTime조작 금지. 관련대역검사 후 별도actual지시가 필요하며 이번승인으로 자동재실행하지 않는다.

재개17은 PREFLIGHT_BLOCKED, 서버/UAC/FOLLOW0. 재개16무가속actualPASS 유지, 정상FOLLOW NOT_RUN/M4미완료. [근거](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md), [활성V2](CHATGPT_HANDOFF_V2.md).

---

## 2026-10-13 — 재개16 이후 다음 하나

**별도 새 승인 후 동일M4Town02 정지 선행차의 센서 기반 FOLLOW 단일시험을 검토한다.** 재개16에서 무가속 준비·마찰단일정리·전체신규Actor0·World/Windows복원·서버exit0을 확인했으나 정상FOLLOW는 NOT_RUN이다. 이번 실행승인/영수증/예산 재사용 금지.

제안조건: 요청10km/h 상한/기존FOLLOW 제한, 초기gap10±0.5m, 정상접근≥1m, 목표3m/최종GT2.5~4.5m, GTgap<2m 중단, 센서·GT≤0.2m/s 연속1초, lead준비2초/관측18초. 기존센서·안정화·단일tick·동일World·마찰소유권 및 최종잔존/서버/Windows원복 gate 유지. 안전감독 개입은 정상성공 제외. 실제가속과 실행예산은 새 사용자 승인에서 명시. 첫liveRGBtimeout 및 UE근본원인은OPEN, 과거실패원본보존. 이번 추가실행0. [보고서](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md), [V2](CHATGPT_HANDOFF_V2.md).

---

## 2026-10-13 — 재개15 이후 다음 하나

별도 사용자 실행지시 후 새Run/승인/정식Windows준비 및 기존사전검사를 거쳐 **M4Town02 동일World BRAKE_ONLY 단일진단**을 검토한다. 공식마찰Action의 이번반환핸들 등록→manager정리→destroy단1회→최종전체신규Actor0을 확인한다. 기존2초/warmup0/ActorPreparation/가속차단 유지, 실패시재시도0. 현재25오프라인PASS지만 actual 정리효과는 NOT_RUN, 재개14NOT_PASSED/FOLLOWNOT_RUN/M4미완료 유지. 실제 실행승인분기 추가0. [보고서](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md), [V2](CHATGPT_HANDOFF_V2.md).

---

## 2026-10-13 — 재개14 이후 다음 하나

새 지시 후 `scenario_runtime.py`의 `PacedWorld.spawn_actor`/`cleanup_manager_once`에서 **공식 ChangeRoadFriction의 확인된 생성 핸들 소유권 등록·단일 정리**를 최소 구현하고 오프라인검사한다. 기존 unknown 차단·최종전체Actor검사 유지, 공식SR수정/전체static삭제/ID116하드코딩 금지. 이번에는 구현·추가actual0.

첫 실제RGB는 warmup0에서도 왕복1.385971s 성공해 timeout미재현/과거원인UNKNOWN. 이번friction116의 등록누락·잔존이 실제확정됐고 전체NOT_PASSED다. 서버exit0/같은World설정복원/Windows원복PASS와 전체ActorFAIL을 구분한다. 정상FOLLOW는 계속NOT_RUN; 다음 actual은 정리보완·별도승인후 검토. [최신 보고서](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md), [활성V2](CHATGPT_HANDOFF_V2.md).

---

## 2026-10-13 — 재개13 이후 다음 하나

새 사용자 지시에 따라 **M4Town02 동일World·BRAKE_ONLY 계측 진단**을 검토한다. 현재 actual 승인 없음. 최초live 요청의 부모/워커 단계 시각과 spawn 호출부·반환ID/type·최종잔존을 수집한다. warmup을 자동추가하거나2초를완화하지 않으며 미확인Actor자동삭제/FOLLOW0을 유지한다. 확인된 핸들의 단일 정리는 실제 생성 소유권 근거 확보 후 후속 변경으로 검토한다.

관련44오프라인PASS는 실제 timeout/정리 해결 근거가 아니다. 재개12 전체NOT_PASSED, 정상FOLLOWNOT_RUN, Unreal원인OPEN 유지. [최신 결과](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md), [활성V2](CHATGPT_HANDOFF_V2.md).

---

## 2026-10-13 — M4 재개12: 종료코드 수정·동일 Town02 World 복원 PASS / 센서 준비·전체 Actor 정리 미완료

다음 하나: **첫 실제RGB timeout과 추가Actor116 소유권을 저장근거로 오프라인 점검**. 새서버/정상FOLLOW 재개는 이번범위 밖이며 자동추가실행 없음.

**PowerShell 반환 오류는 실제 경로에서 해결됐다. 초기 Town02와 A~E 동일 World, 차량 안정화, settings/weather/view 복원, 서버 정상 종료 및 Windows 원복은 PASS. 실제 센서 준비와 전체 신규 Actor 정리는 미완료여서 전체 NOT_PASSED다.** 정상 FOLLOW NOT_RUN/M4 미완료 유지.

새 `m4sr-20261013-town02-brake-only-12`, Apply1/Restore1 각각exit0·독립readback PASS, 서버1회 PID24488/exit0·supervisor0·프로세스/포트0. Runtime1/상위1은 실제 `DETECTOR:BACKEND_TIMEOUT` 실패 전달이며 이전 미정의 `$LASTEXITCODE` 오류가 아니다. 재시도·양의throttle·정상주행0. 실제map `Carla/Maps/Town02`, A~E 모두 World ID `10247883297819353136`, 프로젝트/SR Client map API 시도·전달0/복원load0.

ActorPreparation1.30s/안정연속1.00s PASS·수평변위0. GNSS/IMU/RGB/Radar 각각2 callback(frame118850/118851), Radar60/67점. 첫 실제RGB 추론이 기존2s 응답제한을 초과해 센서readiness FAIL/4-origin 최종readiness 미확인, 저장RGB warmup0. 워커420은 종료-9/forced_kill, alive=false로 종료됐지만 정상정리FAIL. 센서·명시소유 차량/충돌센서8개는 제거, vehicle/walker/sensor 최종0. 다만 초기없던 **Actor116이 최종목록에 남아 전체 신규Actor잔존0 FAIL**. 타입·소유권 실측 미기록이며 공식 ChangeRoadFriction이 static.trigger.friction을 직접 spawn하는 코드와 관련 가능성만 있다(가설).

중간목록 차량2/센서6은 PENDING으로 보존하고 뒤 최종범주0과 구분했다. settings/weather 일치·view 위치/각오차0·같은World RPC readback은 PASS지만 모든 환경Actor 복원 완료로 확대하지 않는다. 이번 서버 충돌 관측없음·WER덤프0, 재개06/08 NOT_PASSED 및 Unreal 근본원인OPEN 유지.

실제 `resume-12/invoke-admin.ps1` 성공시exit0/실패자식code보존, `run-once.ps1`은 별도 PowerShell 자식의code를 직접수집. 실제helper/parent 대역8PASS 및 새승인분기PASS; 전체회귀·저장RGB재추론0. runtime/supervisor는 새승인·Run/예산 바인딩만 추가, 코어·PI·센서·Launcher기본/공식SR/XOSC/렌더/수치 불변. V1·과거V2·actual/덤프·미커밋 보존, commit/push/Notion0.

다음 하나: **저장 근거로 첫 실제RGB 응답 timeout과 추가Actor116의 생성·정리 소유권을 오프라인 점검**. 한 번 더 실행하거나 timeout/센서기준을 완화하지 않는다. 정상FOLLOW 재개는 아직 보류. raw `results/m4/m4sr-20261013-town02-brake-only-12/` 및 `-checks/`, `-server/`; 파생판정/검사/Windows영수증/보존대조 `results/analysis/2026-10-12-m4-system-integration/resume-12/`. 상세는 기존 M4 시스템통합 보고서 상단.

---

## 2026-10-13 — M4 재개11: UAC Apply·Restore PASS / 실행 보조 종료코드 전달 오류 / CARLA NOT_RUN

다음 하나: 성공 helper의 명시적 `exit 0` 반환을 적용한 후, 새 승인·Run으로 같은 무가속 진단. 이번 자동 재시도 없음.

**이번에는 UAC를 통과했지만 실제 초기 Town02·동일 World 유지·Actor 정리·World 설정복원·서버 정상종료는 확인하지 못했다(NOT_RUN).** 새 `m4sr-20261013-town02-brake-only-11`의 Apply 관리자 프로세스 exit0/설정 적용·내부 readback PASS 후, 상위 스크립트가 미정의 `$LASTEXITCODE`를 읽다가 중단했다. 관리자 작업 실패가 아니라 성공 반환 전달 오류다. 정식 Restore도1회/exit0으로 완료하고 별도 독립 readback PASS를 확인했다. 서버·Client/RPC·Actor·센서·추론·양의throttle·정상FOLLOW·자동재시도0.

새 승인ID/Run/예산 연결만 runtime·supervisor에 추가; 재개10의 World/센서/안정화/제동 로직 및 Launcher 기본값 그대로. 새 승인 분기와 금지 범위 검사 PASS, 기존5PASS는 재실행 없이 재사용. 성공 helper의 명시적 `exit 0` 누락→StrictMode 오류를 작은 별도 PowerShell 대역으로 재현하고 `exit 0` 추가 시 반환 성공을 확인했다. 실제 호출 원본은 보존했으며 수정 대역으로 UAC/서버를 다시 호출하지 않았다.

방화벽 두 규칙은 양 저장소에서 원래 Any·DeferToUser 등 모든 필드 복원, 앱별 WER 키 제거, 관련 프로세스·포트0 독립확인. 새 덤프폴더의 쓰기 확인 파일은 보존. 상위 `execution-closed.json`의 ApplyExit/RestoreExit null은 전달 오류이며 실제 관리자 자식 exit0과 구분한다. 준비 완료 approval·서버 예산·runtime 원본은 생성되지 않았다.

다음 하나: **다음 실행 보조 스크립트에 성공반환 `exit 0`을 적용한 뒤 새 승인·새 기록으로 동일 무가속 진단**. 이번에는 추가 UAC/서버 재시도 없이 종료. 재개06/08 NOT_PASSED·Unreal 원인 OPEN·정상FOLLOW NOT_RUN/M4미완료 유지. V1·과거V2·raw/덤프·미커밋 보존, commit/push/Notion0. 재개10의 OS 취소 메시지는 직접 취소자나 창 표시 여부의 증거가 아니며, 사용자가 창을 놓쳤을 가능성도 미확정이다. 이번 UAC 통과를 모든 원격접속 방식의 호환성 증명으로 해석하지 않는다. 근거 `results/analysis/2026-10-12-m4-system-integration/resume-11/`, 상세 보고서 상단.

---

## 2026-10-13 — M4 재개10: UAC 취소로 실제 진단 NOT_RUN

다음 작업은 새 사용자 재개 지시 후 **정식 UAC → 새 M4Town02 무가속 단일진단 → 동일 World A~E/Actor/설정/서버/Windows 독립 판정**이다. 이번 UAC는 OS 취소로 종료됐으며 반복 호출하지 않았다. 서버 예산 미소비0이어도 자동 재실행하지 않는다. 정상 FOLLOW 준비는 실제 진단 성공 전 NOT_READY다.

**실제 초기 Town02·동일 World·센서 준비·정리·설정 복원·서버 종료는 이번에 확인하지 못했다.** Windows 권한 요청이 `사용자가 작업을 취소했습니다`로 종료되어 설정 적용 전 차단됐다. 새 계획 Run `m4sr-20261013-town02-brake-only-10`, UAC Apply 요청1회, 상위 실행 exit1/`DIAGNOSTICS_APPLY_FAILED`; 서버·Client/RPC·Actor·센서·추론·정상주행·양의 throttle·자동 재시도 모두0. 서버 exit은 없음(NOT_RUN).

사후 독립 readback PASS: 방화벽 두 규칙의 PersistentStore/ActiveStore 모두 원래 Any·DeferToUser와 일치, CARLA WER 키·이번 덤프폴더 없음, 관련 프로세스·TCP/UDP 포트0. 설정을 적용하지 않았으므로 원복 호출도 NOT_RUN이며, 이를 실제 원복시험 PASS로 부르지 않는다.

실행 전 최소 보완: A~E의 서버 World.id·지도·frame·simulation time 기록과 동일성 검사, 공급한 SR/프로젝트 Client의 지도 변경 API 시도 기록·호출 전 차단, 재개10 저장 RGB 워밍업 생략, 새 승인·Run ID·서버1회 예산 분리. 관련 Python5PASS/exit0 및 PowerShell 구문·승인 분기 PASS. 코어·ActorPreparation·BRAKE_ONLY 최종 경계·센서 기준·Launcher 기본값 불변. 실제 적용효과는 미검증이다.

다음 하나: **새 재개 지시가 있을 때 정식 UAC부터 같은 무가속 M4Town02 진단을 새 기록으로 수행**. 현재 권한창 반복 요청·서버 실행0, 정상 FOLLOW 준비완료 판정 불가. 재개06/08 NOT_PASSED·World복원 NOT_VERIFIED, Unreal 원인 OPEN, M4미완료 유지. V1·과거V2·실제 원본·기존 미커밋 보존, commit/push/Notion0. 근거: `results/analysis/2026-10-12-m4-system-integration/resume-10/`의 `preparation-assessment.json`, `admin-apply-result.json`, `execution-closed.json`, `post-cancel-readback.json`, `boundary-tests.log`, `preservation-check.json`.

---

## 2026-10-13 — M4 재개09: Town02 초기 실행 구조 준비 / native 충돌 원인 OPEN

다음 하나는 **별도 새 승인 후 M4Town02 초기지도→무가속 Actor·센서준비→정리·동일World 설정복원 단일진단**. 첫 실제map이Town02여야 진행하고 다르면중단/자동mapfallback금지. 초기/시나리오/종료WorldID동일·추가지도로딩0, 최종Actor0·snapshot복원·서버정상종료·Windows원복을 각각 확인. 기존08승인ID/예산은재사용하지않고 다음지시에맞게갱신. C종료대체미채택, 정상FOLLOW재개승인아님. 이번오프라인완료후추가실행0. [계획·근거](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md).

---

## 2026-10-13 — M4 재개08 결과

`m4sr-20261013-brake-only-08` 서버1회/정상주행0/양의throttle0/재시도0. ActorPreparation1.30s내 연속1s PASS, 실제 GNSS/IMU/RGB/Radar2/2 및 live RF-DETR1회 PASS. 센서·워커정리PASS, 즉시Ego잔존경고후 최종Actor목록0 확인. 초기지도복원 load_world 중 재충돌(runtime139/server3)로 World복원 NOT_VERIFIED/전체NOT_PASSED. Windows원복독립PASS·프로세스/포트0. 정상FOLLOW NOT_RUN, M4미완료. 다음은 새 crash/복원호출·Actor확인경계 오프라인검토, 새실행은별도승인. 코어/기준/기존PASS·FAIL보존. 상세는 docs/M4_SYSTEM_INTEGRATION_2026-10-12.md 상단 및 results/analysis/2026-10-12-m4-system-integration/resume-08/actual-assessment.json. 추가실행·튜닝·commit/push/Notion0.

---

## 2026-10-13 최신 — 다음 하나는 무가속 준비·복원 단일진단 범위 검토

재개07 오프라인 준비/정리경계 수정 및 관련17PASS/상위3사례PASS. 새 actual 승인 없음. 지형렌더링 함수 내 ACCESS_VIOLATION까지 확인했지만 유발원인은 OPEN이며 정상 FOLLOW 재개준비 완료로 판정하지 않는다. 다음은 양의throttle차단 Actor안정화→센서준비→정리/초기World복원을 한 세션에서 확인할 진단의 승인범위 검토다. 새설정/실행부 추가·서버시작은 현재지시 밖이다. 실행시에는 각 START/RETURN, Actor재조회, World재조회비교가 필요하며 crash/복원미확인에서 중단한다. 기존 보호·센서/PI/평가기준을 바꾸지 않는다. [근거](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md).

---

## 2026-10-12 최신 — M4 초기 안정화·정리/복원 장애의 오프라인 원인 분석

다음 작업 하나: 재개06 저장 원본과 같은 서버PID의 Unreal 미니덤프로 초기 Actor 안정화 및 정리/복원 장애를 분석한다. 수직낙하 중 lead정지 감독이 시작됐다는 근거는 확인됐으나, 이후 ACCESS_VIOLATION을 유발한 함수는 미확정이다. `scenario_runtime._prepare_ego_vehicles`의 초기화 경계와 `execute`의 cleanup/World복원 단계부터 확인하며 기존 안전기준을 완화하지 않는다. 추가서버/실주행/튜닝 자동실행 없음. 새 승인 전에 서버정상종료·World복원 가능성을 회복해야 한다. 이번 Town02/Actor생성 실측과 센서FOLLOW 미실행을 구분한다. [보고서](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md).

---

## 2026-10-12 최신 — 다음은 새 승인 후 동일 Town02 단일시험

재개05 원인 확인 완료: 버전0.9.16 일치, 초기지도 Town10HD_Opt를 공식 Town02 로딩 전에 검사했던 순서 문제. 관련10 PASS이나 수정후 actual 지도 로딩/World복원/주행 NOT_RUN. 다음 새 승인 범위에서 초기 World snapshot 보존→공식 XOSC 지도 로딩→Town02/버전/빈Actor 엄격검사→기존 센서·안전 게이트→같은 정지lead 단일시험→전체정리·초기World복원·서버종료·Windows원복을 검증한다. 자동 후속실행 없음, 준비·관찰 재질문은 최신 사용자 지침을 따른다. 재개04 World복원 미확인과 모든 과거 FAIL 유지. [근거](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md).

---

## 2026-10-12 최신 — M4 초기 버전·지도 불일치 항목 확인

다음 작업 하나: 제한된 실제 연결 진단에서 client_version/server_version/map 원값을 먼저 저장하고, 기존 Town02 준비 경로에 어떤 최소 연결 수정이 필요한지 확인한다. 재개04는 방화벽 준비/복원이 실제 통과했으므로 이를 다시 설계하지 않는다. 원값 미보존 상태에서 지도 불일치나 버전 문제를 단정하거나 검사 완화/서버 재시작을 하지 않는다. 종료파일 충돌 및 초기 상태 기록 순서는 이미 최소수정·관련검사PASS, 실제 수정반영 실행은 NOT_RUN이다.

새 실행 범위 지시 이후 일반적인 준비/관찰 질문 없이 알림·정식권한·기술적게이트로 진행한다. 사용자 실제 관찰 NOT_CONFIRMED. 이번 서버1/주행0으로 종료했고 Windows 원복 실검증 완료. [원본/보고서](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md).

---

## 2026-10-12 최신 — CARLA 두 규칙의 준비 호환성 수정 한 가지

다음은 기존 정확한 CARLA 두 규칙의 `EdgeTraversalPolicy: DeferToUser → Block` 임시 변경과 종료 시 `DeferToUser` 복원 범위를 확정하는 것이다. 주소/포트 제한과의 실제 충돌 근거는 재개03에 보존했다. 그 속성을 포함한 사전검사·백업·읽기검증·복원 순서를 준비 스크립트에 반영해야 한다. 현재 스크립트로 같은 Apply를 반복하지 않는다. 이번에는 추가 정책 변경/새 서버 실행을 하지 않는다.

실행 승인 범위 안의 대화상 준비·관찰 여부는 재질문하지 않는다. 실제 관찰은 NOT_CONFIRMED로 남기고 알림 후 정식 OS·도구 절차와 기술적 게이트를 따른다. 재개03 Apply1/Restore1, 원복 실확인, 서버0/주행0/actual NOT_RUN. 새 시험은 새 Run ID와 승인 범위에 따른다. [보고서](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md).

---

## 2026-10-12 21:20 KST 최신 — 관리자 확인 취소 후 추가 실행 없이 종료

다음 작업 하나: 사용자 재지시 이후 Windows 관리자 확인을 완료할 수 있는지 확인하고, 기존 같은 정지lead 단일시험을 재개한다. 이번 Run ID `m4sr-20261012-stopped-lead-02`는 UAC 취소 반환으로 종료됐으며 설정·서버·주행 적용0. 현재는 새 권한창/서버/추가 검사를 시작하지 않는다. 과거 승인이나 준비 영수증을 재사용하지 않는다. 기존 구현·핵심76 PASS·저장RGB2장 실제추론 근거를 유지하며 전체 재검증/추가 기능 개발은 필요하지 않다. [보고서](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md), `results/analysis/2026-10-12-m4-system-integration/resume-02/`.

---

## 2026-10-12 최신 결정 — 사용자 요청으로 실제 실행 보류

사용자가 **“이번에는 실행 보류·현재 결과 저장”**을 선택했다. 관리자 권한 확인창을 다시 열지 않고 CARLA 서버·Client/RPC·주행을 수행하지 않는다. 기존 승인·관찰 준비 답변은 보류 이후의 새 실행에 재사용하지 않는다. 추후 실제 실행은 새 재개 지시와 관찰 준비 확인 이후에 검토한다.

완료된 코드·핵심76 PASS·저장RGB2장 실제 추론 결과를 보존한다. 실제 CARLA 통합/정상 정지는 NOT_RUN이다. 직전 읽기 확인에서 WER/방화벽 변경 없음, 서버·관련포트0이며 이번 답변 이후 설정·코드 변경과 추가 시험도 없다. 아래의 권한창 재요청 대기 문구는 과거 상태다.

---

## 2026-10-12 최신 — 같은 M4 정지lead 단일시험의 관리자 확인

1. Windows가 취소한 CARLA 전용 진단/접속설정 권한확인창을 다시 열지 사용자 답변을 받는다. 내용/원복/수치/관찰준비는 이미 이번에 승인됐지만 UAC취소를 우회하거나 반복호출하지 않는다.
2. 허용된 재요청에서 설정적용·읽기검증 성공시 같은코드로 새준비영수증→동일Town02 정지lead1회→정리/복원/서버종료→최종판정→승인된설정원복. 현재서버예산소비0. 기본 `trial-approved.json`은 diagnostics_ready:false다.
3. 설정실패면 그지점에서차단한다. 별도실행/시나리오/PI/DDS개발로확대하지않는다. 실제정지성공·M4전체PASS 미확인.

[현재 구현과 검사](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md). 아래 과거 대기조건과 승인은 새 실행에 그대로 재사용하지 않는다.

---

## 2026-10-12 최신 — 동일 정지lead 실제시험을 위한 잔여 준비

현재 공식 Ego hook 오프라인50 PASS/환경 import PASS. 실제 주행 진입점은 NOT_READY이며 추가 실행은 승인되지 않았다.

1. 새 승인 범위에서 기존 CARLA 덤프 준비·서버 보호 검사 및 관찰 준비 확인. 미확인 자식 PID 보호 해제 금지.
2. 하나의 동일 세션에 M3 추론 worker 전달/종료, SR World 준비 후 session 등록, 단일tick·NO_CATCH_UP, 실제 센서 readiness/원본보존을 연결한다. 새로운 시나리오나 범용 IPC 개발은 하지 않는다.
3. 독립 안전감독→명령적용 한 곳, GT 정지평가·차체/충돌·World/Actor/서버 복원을 준비하고 접근1m/최종gap3m 제안을 시험 전에 확인한다. 현재 actuation:false 유지.
4. 공식 runtime 파서/실제센서/안전 게이트가 통과한 경우에만 같은 Town02 정지lead 단일 실제시험을 검토한다. 초기정지/시간종료를 PASS로 세지 않고 재실행은 자동으로 하지 않는다.

[환경·코드·세부 게이트](docs/M4_SCENARIO_HOOK_OFFLINE_2026-10-12.md). DDS 추가기능/속도제어/Radar/차선변경 실행으로 확대하지 않는다. 아래 과거 계획과 승인은 재사용하지 않는다.

---

## 2026-10-12 최신 — M4 ScenarioRunner 최소 오프라인 인터페이스

**신규·관련39검사 PASS/exit0 + 공식 OpenSCENARIO1.0 XSD PASS. 실제 ScenarioRunner/CARLA 실행은 NOT_RUN이다.** 공식 `v0.9.16` 태그/커밋 `94ff3b8af752bad2b9d464ad5105868906aa34c0`을 `results/dependencies/scenario_runner-v0.9.16/`에 분리 확보했다. 해당 이름 브랜치는 없으므로 릴리스 태그로 고정했다. 패키지 설치0. 기존 M3 인지 환경 numpy2.2.6과 SR 요구1.24.4가 달라 격리환경이 필요하며 runtime import 호환성은 미검증이다.

Town02 road12/lane−1, MKZ2020 두 대와 기존90m 경로를 재사용한 `config/scenarios/m4_town02_stationary_lead.xosc`/JSON을 추가했다. 실제 D2 run04 frame5455의 x/y/yaw·범퍼간격9.99727m를 근거로 삼았고, 새 시험은 **처음부터 정지한 lead**라 과거 감속 lead PASS와 다르다.18초 종료는 성공 판정이 아니다.

`adapters/scenario_bridge.py`는 센서 READY EgoEstimate/LeadSelection→기존 SensorFollowControl/Behavior/Baseline Controller→명령 proposal을 구현했다. GT·stale·invalid·누락·비연속tick 실패와 자동재개 차단, 소유센서 정리 계약을 검사했다. World/차량/tick은 SR 단독 소유, 명령 `applied=False`. **이 버전은 --agent와 --openscenario 병용 불가**: external_control 경계를 사용하며 실제 OSC callback/borrowed-Ego 센서 lease/안전감독·복원 연결은 NOT_READY다. 기존 M3 runner와 SR을 동시에 시작하면 안 된다.

공식XSD를 기존 WSL lxml로 검사했으며 Client/World를 요구하는 공식 runtime 파서는 미실행이다. 최초 테스트 모듈명 오류와 Windows/WSL 줄바꿈 검사의 차단은 기록을 남기고 검사 호출만 수정했다. [상세 결과/다음 실제시험 조건](docs/M4_SCENARIO_INTERFACE_OFFLINE_2026-10-12.md), 원본 `results/analysis/2026-10-12-m4-scenario-offline/`.

다음 작업은 별도 지시에 따른 격리 SR 환경 및 센서/OSC hook·안전/정리 연결이다. 이후 서버 정상화·새 실행승인과 관찰준비를 받은 단일 정지lead 시험을 제안한다. 이번 CARLA/Client/RPC/센서생성/추론/주행/설치/commit/push/Notion0. 기존 DDS5사례PASS, M3 환경B 미커밋, Radar 인프라실패/검출미평가, CLEAR/EXECUTE NOT_READY, 속도제어PAUSED·C1~C3FAIL·C4미검증·overshootOPEN 유지. V1과 아래 과거 기록을 보존한다.

---

## 2026-10-12 최신 — M4 Humble 설치 및 실제 DDS 통신 PASS

**실제 통신 계층 검증 완료. M4 전체/CARLA 통합은 미완료다.** 승인된 WSL Ubuntu22.04.5에 공식 ros2-apt-source와 Humble ros-base/rclpy/std_msgs/Fast DDS 및 의존성을 설치했다. 저장소 포함 신규301개·기존4개(libc6/libssl3/libexpat1/libsqlite3-0) 최소 업데이트·삭제0, systemd/udev 변경0. ROS 패키지 다운로드70,911,610bytes+저장소4,538bytes+apt 목록31.7MB(반올림), 패키지 설치 순증309,515,264bytes(dpkg 기준)로 승인 상한 이내. Windows/다른 WSL/쉘 시작 파일 변경0.

**실제 DDS:** 사례마다 독립 프로세스2개·새 session/Controller, 정상24개와 오류 준비8개를 합해 32개 명령이 기존 direct Baseline과 완전 일치했다. 합성 GNSS/IMU→SensorEgoProvider→실제 rclpy/Fast DDS→기존 Behavior/Controller→실제 DDS 결과 수신이다. World38/38·Clock37/37 원문/순서 보존. INVALID·STALE·Clock 누락·Publisher 종료 모두 기대한 정지 판정. 누락 후 정상 자료를 재전송해도 자동 재개하지 않았다. Publisher 종료 사례의 마지막 정상 출력→timeout0.244159699초, 이후 가속0/전제동/invalid·적분0 유지. 단일 실측이며 최대 지연/차량 안전 보장은 아니다.

모든 소유 프로세스10개 exit0, 사후 PID/관련 UDP listener0. 첫 ROS 경로 덮어쓰기 오류는 호출 수정으로 해결하고 원본 보존(재설치0). 첫 출력이 step 전 적분0이라는 사후검사의 잘못된 가정도 새 Baseline 재계산 대조로 바로잡고 최초 실패를 보존했다. 실제 DDS suite는1회,5사례PASS. 기존 Node 관련 오프라인16PASS/exit0.

**코드:** `scripts/check_m4_dds.py` 추가, `ros2_node.py`에 선택적 수신/출력 event_sink 로깅만 연결. 기존 코어/ros2_thin/ros2_contract·M3·기본 Baseline·watchdog 임계값 불변. 실제 actuator 경로 없음, M3 신호/곡률/종점/안전감독의 ROS 통합은 아직 미완료다.

**다음:** 별도 지시로 ScenarioRunner/OpenSCENARIO 최소 실행 구조 확인→CARLA 비의존 코어/시나리오 인터페이스→서버 안정성 확보와 별도 승인 실제 통합→환경A/B 잔여 기능. 이번 추가 기능/실험은 하지 않는다. CARLA 서버/Client/RPC·Radar·주행0, commit/push/Notion0. V1·기존 미커밋·actual 원본 보존, HEAD1a41596742b8e3f911b3768eb3d0894581fc3fce. 속도제어PAUSED/C1~C3FAIL/C4actual미검증/overshootOPEN, 최종A/B·35km/h·90% 유지.

[실제 설치·DDS 결과](docs/M4_ROS2_DDS_ACTUAL_2026-10-12.md). 근거 `results/analysis/2026-10-12-m4-dds-actual/`. 아래는 과거 시점의 대기/NOT_RUN 기록이며 삭제하거나 소급 수정하지 않는다.

---

## 2026-10-12 최신 — M4 Humble 환경 점검 완료 / 설치 승인 대기

실제 WSL Ubuntu22.04.5 LTS·amd64·Python3.10.12를 확인했다. /opt/ros·ros2·rclpy·설치 ROS 패키지와 ROS apt 저장소는 없다. Ubuntu universe 및 UTF-8는 이미 준비돼 있고 dpkg audit/hold 이상은 없었다. systemd/udev 설치3.17과 캐시 후보3.22 차이는 설치 전 모의 의존성 검사 대상으로 남긴다. WSL 저장 위치 D:/WSL/Ubuntu-22.04, 호스트 D: 여유 약181.6GiB.

**호환성:** 동일 핵심30개를 WSL Python3.10에서 새로 실행해 30PASS/FAIL·ERROR·SKIP0/exit0. ROS/DDS 실제 시험은 NOT_RUN이며 이전 오프라인 코드를 실제 통신 PASS로 승격하지 않는다. 소스·테스트 변경0.

**다음은 사용자 설치 승인이다.** WSL 안의 공식 ros2-apt-source 등록, apt 목록 갱신, ros-humble-ros-base/rclpy/std_msgs/Fast DDS 및 필수 의존성 설치·최소 버전 정합 업데이트를 요청한다. 모의 계산에서 삭제·무관한 변경·대규모 충돌이면 중단한다. 다운로드1GiB/추가설치3GiB는 제안 상한이며 정확한 크기는 승인 후 메타데이터 확인 때 산정한다. 전체 upgrade/Desktop/Windows 변경은 하지 않는다.

승인되면 같은 작업에서 두 독립 프로세스의 정상20개 이상·INVALID/STALE/누락·publisher 종료·timeout·자동 재개 방지를 실제 rclpy/DDS로 확인한다. 기존 monotonic watchdog과 simulation freshness를 구분하고 실제 actuator는 연결하지 않는다. 이번 sudo/설치/저장소 등록/apt update/CARLA·DDS 실행0, commit/push/Notion0. V1·기존 M3/M4·과거 결과 보존. 설치 문제 반복 시 OPEN으로 남기고 다음 CARLA 비의존 ScenarioRunner 인터페이스 작업을 제안한다.

[설치 승인 범위와 DDS 시험 계획](docs/M4_ROS2_ENVIRONMENT_PLAN_2026-10-12.md). 근거 `results/analysis/2026-10-12-m4-ros2-environment/`. 아래는 과거 기록이며 새 설치 승인으로 재사용하지 않는다.

---

## 2026-10-12 최신 — M4 ROS2 Thin Wrapper 최소 구현 / 실제 ROS 실행 대기

**우선순위 전환:** CARLA 장애는 덤프 수집 준비로 한정하고 M4 통신 계층을 구현했다. Windows 작업 Python과 WSL Ubuntu22.04에서 사용 가능한 ROS2를 찾지 못했다. 설치·레지스트리 변경·CARLA 서버/Client/RPC는 수행하지 않았다.

`ros2_contract.py`의 엄격한 변환, `adapters/ros2_thin.py`의 frame/time 결합·통신 소실 정지, `adapters/ros2_node.py`의 선택적 publish/subscribe 노드를 추가했다. EgoState를 기존 WorldState 관측·경로와 함께 전달하고 기존 decide/Baseline Controller.step을 호출한다. GT·기본 MOCK 거부, synthetic 세션 분리, 오류는 invalid/full brake와 원인을 유지하며 자동 재개하지 않는다. 관측 부재를 CLEAR로 채우지 않는다.

**검증:** 신규16+기존 Behavior11+Controller 핵심3=30 PASS, FAIL/ERROR/SKIP0, exit0. 합성 GNSS/IMU→기존 SensorEgoProvider→메시지 변환→기존 코어 출력과 Node callback/publish 대역 연결 확인. 실제 ROS2/DDS 왕복 NOT_RUN, CARLA–ROS2 통합 NOT_RUN, M4 전체 미완료다. M3 신호 GREEN2·안전감독·곡률/종점 cap은 이 최소 Node에 이식하지 않았으며 실제 차량 적용 경로는 열지 않았다. 이후 연결 시 기존 감독/속도제약과 수신측 watchdog을 유지해야 한다.

**CARLA:** 호출스택용 앱별 WER LocalDumps 설정안을 작성했다. ProcDump는 확인한 경로에 없고 WER 적용도 별도 권한 승인 전이다. 수집 설정/덤프 획득 NOT_RUN, 추가 PID 역할/충돌 유발 원인 UNKNOWN 및 보호 차단 유지. Radar 실패로 해석하지 않는다.

**다음 우선순위:** ROS2 최소 환경 범위 승인·준비 → CARLA 없는 실제 합성 메시지 왕복/오류 정지 → ScenarioRunner/OpenSCENARIO 연결 준비. 서버 수집 준비 정상화 후 별도 승인 정지 Radar, 실제 관측/안전 근거 이후 환경 B 차선변경. 이번 작업은 여기서 종료하며 추가 설치·실험을 시작하지 않는다.

[M4 구현·검증·재개 절차](docs/M4_ROS2_THIN_WRAPPER_2026-10-12.md), [덤프 수집 준비](docs/CARLA_CRASH_CAPTURE_PREPARATION_2026-10-12.md). 근거 `results/analysis/2026-10-12-m4-ros2-thin-wrapper/`. V1 원문·기존 미커밋 M3·actual 원본 보존, HEAD1a41596742b8e3f911b3768eb3d0894581fc3fce, commit/push/Notion0. 속도제어 PAUSED/C1~C3 FAIL/C4 actual 미검증/overshootOPEN, A/B·35km/h·90% 목표 불변. 아래는 이전 시점 기록이며 과거 승인을 재사용하지 않는다.

---

## 2026-10-12 최신 — 환경 B 서버 종료 진단 / 재실행 보류

**추가PID12804 역할미확정,서버PID12884의fatal app exit확인,근본원인UNKNOWN.** Windows Application Error1000/WER1001에서같은서버PID·생성시각·경로/Report ID,오류모듈ucrtbase.dll10.0.26100.9444/offset0xa527e,예외c0000409·데이터7을확인했다. 코드7은FAST_FAIL_FATAL_APP_EXIT분류와일치하지만호출스택이없어유발CARLA함수·GPU/메모리/네트워크원인은미확정이다. WER Report.wer는확보,이벤트의임시덤프/메타데이터는조회시없었다.

추가PID는부모12884/생성16:51:41.082만확인,경로null/명령줄미기록. 정상자식오탐으로확인되지않아기존UNEXPECTED_RELATED_PROCESS차단유지. 원서버Application Error기록16:51:41.162는차단관찰16:51:41.600보다앞선다. observer는종료를호출하지않으므로검사가서버를죽였다는근거없음. 비로컬TCP소유PID12884/연결1건은확인됐으나원인·위협여부미확정.

최근정상3세션과executable경로/작업폴더/서버인자(실행별로그경로제외)동일. Launcher/준비도구도실패당시동일. 별도Unreal.log부재는정상세션에도있었음. 이번은observer의CARLA명령줄·null조회상태기록만추가,판정/차단조건불변. 관련기존66+신규2=**68PASS,exit0**,저장실패6표본차단재현.

**정지Radar 즉시재개NOT_READY.** 예외직전로그/호출스택확보방법·접속범위와새실행범위를먼저확정해야한다. 기존승인은종료됐고새승인/관찰준비/Run ID/manifest필수. 기존4장면위치·Radar배치·판정기준불변. 이번서버/Client/RPC/Actor/주행0,방화벽/드라이버/전역변경0,commit/push/Notion0.

[진단과다음실행조건](docs/M3_LANE_SERVER_DIAGNOSIS_2026-10-12.md). 근거 `results/analysis/2026-10-12-lane-server-diagnosis/`. V1·과거actual·미커밋보존,HEAD1a41596742b8e3f911b3768eb3d0894581fc3fce. Baseline/속도제어PAUSED/C1~C3FAIL/C4미검증/overshootOPEN유지. 아래는과거기록이다.

---

## 2026-10-12 최신 — 환경 B 정지 Radar actual 시도 / 준비 중 서버 비정상 종료

**BLOCKED_PRECHECK(인프라 실패), Radar 관측 NOT_RUN.** 이번 사용자 준비 답변 후 서버1회 시작(PID12884,16:49:58 KST), 약103초 관찰에 추가 동명 프로세스PID12804가 나타나 `UNEXPECTED_RELATED_PROCESS` 차단. 서버는16:51:45경 exit−1073740791(0xC0000409), supervisor/preparation exit1로 종료됐다. 추가프로세스의역할·비로컬TCP연결1건과종료의인과관계는미확정이다.

우리Client/RPC·Town06전환·Runner·Actor/Radar생성·주행·차선변경0, 재시작0. A빈공간/B전방/C측면/D후방모두NOT_RUN, 수신률N/A, RISK/UNKNOWN/검출판정NOT_EVALUATED. 센서실패나성공으로판정하지않는다. 화면Show단계도도달하지않았다.

사후관련프로세스0/포트0, Actor미생성으로cleanup/World복원NOT_EXERCISED. **포트해제확인과정상서버종료는별개이며정상종료PASS아니다.** 원본로그·실패보존,226개실행소스hash변경0. 기존핵심오프라인29PASS/과거PIhash검사1FAIL도보존한다.

**다음:** 저장된시작·OS·종료근거의좁은진단과로컬접속범위/서버안정성확인계획. 이번에는추가실행·네트워크설정변경없이종료. 새정지관측은별도승인대상이고실제차선변경/CLEAR허용은NOT_READY유지.

[실제 시도 결과 및 준비 기록](docs/M3_LANE_RADAR_STATIC_ACTUAL_2026-10-12.md), 근거 `results/m3/m3lane-20261012-radar-static-01-checks/final-assessment.json`. V1/과거actual/기존미커밋보존,HEAD1a41596742b8e3f911b3768eb3d0894581fc3fce,commit/push/Notion0. 속도제어PAUSED,C1~C3성능FAIL,C4actual미검증,overshootOPEN. 아래는과거시점기록이다.

---

## 2026-10-12 최신 — 환경 B 실제 Radar 정지 관측시험 준비 / 이번 관찰 준비 답변 대기

**PREPARED, actual NOT_RUN.** 사용자가 정지관측1세션을 승인했고, 새 화면 관찰 준비 답변 이후에만 서버 시작하도록 조건을 정했다. 이번 답변은 아직 확인되지 않아 서버/Client/RPC/주행/차선변경0이다. 과거 준비 답변을 재사용하지 않았다.

한 Ego/full brake와 Radar2개를 유지하고 A빈공간→B전방s80→C측면s60→D후방s40 표적을 하나씩 관측하는 얇은 실행 진입점·소유 표적 Adapter를 추가했다. 장면당 준비20+관측60frame, 총320frame; GT는 독립평가·정지감독 전용이다. 기존 session/launcher/창표시/cleanup을 별도 정지 scope로 재사용하며 서버/Runner각1회 한도다. CLEAR와 실제 차선변경 허용은 계속NOT_READY.

핵심최종29 PASS/exit0. 기존session 포함 초기47검사는46PASS/1FAIL/exit1: 실패는10/11 과거PI소스hash와 현재4파일의불일치이며 이번시작대비4파일변경0을확인했다. 원검사·FAIL보존, 전체PASS로표현하지않는다. 실제data/수신률/FRONT·SIDE·REAR검출/정리·서버종료는모두NOT_RUN.

예정Run `m3lane-20261012-radar-static-01`, checks에226실행파일manifest·UserReady=false 준비서식 저장. 실제시작예산0, raw/server미생성. **다음은이번관찰준비답변→기존사전검사→정지1세션→정리/서버종료확인**이다. 새주행·반복시험·튜닝은하지않는다.

상세: [정지시험 준비·검사·남은 조건](docs/M3_LANE_RADAR_STATIC_ACTUAL_2026-10-12.md). V1/과거actual/기존미커밋보존, HEAD1a41596742b8e3f911b3768eb3d0894581fc3fce. commit/push/Notion0, 속도제어PAUSED·C1~C3 FAIL·C4 actual미검증·overshootOPEN 유지. 아래는과거시점기록이다.

---

## 2026-10-12 최신 — 환경 B 센서 위험 관측·Adapter 오프라인 연결

**구현 완료 범위:** 실제 CARLA Radar 측정 형식의 callback→수집→관측 생성→차선변경 차단→기존 Behavior/Baseline Controller 연결. 합성/대역 검증 **80 PASS, FAIL/ERROR/SKIP0, exit0**. 신규12+기존 차선변경12+직접 관련56. 실제 센서 생성/수신·CARLA 서버/Client/RPC/주행은 NOT_RUN이다.

- Town06 road40/lane−3→−4는 **차량 기준 오른쪽3.5m**다. 기존 전방30° Radar 및 과거 좌측−45° 배치로 측후방을 충족하지 못한다. 새 설정은 오른쪽 차체 밖(0,1.018360,.8)m에 yaw+45°/+135°, 수평120°/수직10°/range60m Radar2개. 기존 정적 차체 설정 사용, 이번 실제 재측정/센서 설치 없음. 초기27개 점의 명목 시야는27/27이나 실제 가시성·점밀도·가림 보증이 아니다.
- `lane_change_sensors.py`가 raw sensor identity/frame/time·고정 mount·동일 frame 센서 EgoState·age를 보존하고 FRONT/SIDE/REAR의 목표차선 반사체 위험을 생성한다. source/ID/시간/FOV 위반은INVALID, age>.1초는STALE, 빈 검출/누락/가림/다른차선/불명확함은UNKNOWN. 반사체를 차량으로 확정하지 않으며 **CLEAR는 생성하지 않는다**.
- 원시 radial velocity를 차선방향 속도로 바꾸지 않는다. 차량 `longitudinal_relative_speed_mps`/`ttc_s`는None. 3개 연속 단일반사점의 변화율·점 도달시간은 불확실한 진단값으로 별도 기록하고 위험/허용 판단에는 사용하지 않는다. 후방 반사체 자체가 RISK이므로 속도 추정이 없어도 차단한다.
- `LaneChangeSensorAdapter`는 기존 M2ControlAdapter의 GNSS/IMU·단일tick·cleanup을 재사용한다. 실제 구성은 RISK_ONLY_COLLECTION, MOCK 입력 거부, full brake 전용이다. 기존 `assess_safety`에 SENSOR_RISK_ONLY 차단 연결만 추가했으며 실제 CLEAR/EXECUTE 허용은 계속 **NOT_READY**다. 이동 중 위험의 경로방향 유지 제동은 보존했고 실제 안전성은 미검증이다.
- 첫 검사 fixture의 .15 vs3*.05 시각 차이로1FAIL, import된 기존 테스트12개 중복 수집이 있었다. fixture/수집만 수정, freshness 완화 없음. 초기 로그와 수정 결과 모두 보존했다.

**다음:** 별도 승인 후 ego road40/lane−3/s60 정지 상태에서 센서 수신→lane−4 앞s80/옆s60/뒤s40 표적을 각각 관측한다. 빈 공간UNKNOWN, 지정 표적RISK, 누락/가림차단을 먼저 확인한다. 후방 접근의 차량속도/TTC와 자유공간·이동 중 전체시야는 추가 근거가 필요하다. 정지 수집용 설정/Adapter API는 준비됐지만 session/launcher에 연결하는 얇은 실행 진입점과 실제 종료 검증이 남아 있다. 센서 검증만으로10km/h 차선변경을 허용하지 않는다.

기존 경로·설정·Baseline/신호/Urban/종점 소스·V1·실제 원본과 미커밋 작업 보존. HEAD1a41596742b8e3f911b3768eb3d0894581fc3fce, 이번commit/push/Notion수정 없음. 속도제어PAUSED, C1~C3 actualFAIL/C4 actualNOT_VERIFIED, overshoot/anti-windupOPEN, 최종A/B·35km/h·90% 목표 유지.

상세: [센서 관측 및 Adapter 구현·검증·정지 시험계획](docs/M3_LANE_SENSOR_ADAPTER_OFFLINE_2026-10-12.md). 근거 `results/analysis/2026-10-12-lane-sensors-offline/`. 아래는 과거 시점 기록이며 실행 승인으로 재사용하지 않는다.

---

## 2026-10-12 최신 — M3 체크포인트 저장 완료 / 환경 B 첫 오프라인 구현

**저장 완료:** 코드 `e99788835ff2b39ba2391293acfcf555d6285eb7`, 문서 `3fab800880613b4078c5a4f3629f2e76c90996cc`, V1 바이트 보존 보완 `1a41596742b8e3f911b3768eb3d0894581fc3fce`. 기존 GitHub main에 일반 push 완료, 실제 원격 main과 마지막 HEAD 일치 확인. Notion 기존 프로젝트 루트·목표·다음 단계 3페이지 최신화 및 재조회 확인. raw/영상/weights/환경/임시물과 무관한 이력은 로컬 보존이며 GitHub 백업 범위가 아니다. V1 519340bytes/SHA256 `fc18118726a656bd3100cb5d3694be8b72ca5ba8fceceba1870f64bc0a0fde94` 유지, 최종 Git blob도 원문 동일.

**환경 B 새 작업:** Town06 road40 / section0 / lane−3→−4, 같은 방향 점선 허용 구간 s40→170m. 5차 연결 경로(횡이동70→120, 안정화120→145), 초기 목표10km/h. Route·Behavior·Baseline Controller와 SensorEgoProvider 출력 계약을 재사용했다. 로컬 OpenDRIVE/Map 대조10점 통과, 좌표 최대오차0.000016002m. 새 기능12+기존 관련50=62 오프라인 PASS/exit0. 기본 임시폴더27ERROR는 원본 보존 후 프로젝트 내부 경로에서 동일 검사를 통과했다. 기하/합성 입력 결과이며 실제 폐루프 주행 성공이 아니다.

**아직 NOT_READY:** 목표차선 앞/옆/뒤의 검증된 센서 여유 판정 producer가 없어 실제 차선변경은 기본 차단된다. 명시적 MOCK 안전 입력만 오프라인 실행 허용. UNKNOWN/INVALID/STALE/위험은 차단하고 이동 중 위험은 경로 방향을 유지하며 제동·중단한다. 자동 복귀 없음. 현재 COMPLETE는 차선 안정화이며 실제 종점/cleanup 성공을 뜻하지 않는다. actual Adapter·센서 범위/가림·접근속도/시간범위·실제 추종과 긴급제동 검증이 다음 최소 작업이다.

**속도제어 PAUSED 유지:** C1/C2/C3 actual 성능 FAIL, C4 offline 완료·actual NOT_VERIFIED, overshoot 및 anti-windup OPEN, 기본 Baseline. M0/M1/M2 정의된 범위 완료, M3 부분 완료, M4/M5 미완료. 기존 Urban/Endpoint actual PASS 보존. 최종 환경A/B·35km/h·정상 IN_ODD90% 목표 유지.

새 다차선 코드와 이 최종 기록은 위 체크포인트 이후 **미커밋 작업으로 분리**했다. 이번 서버·Client·RPC·실제 주행·센서 배치·튜닝은 실행하지 않았다. 다음 실제 실행은 별도 승인과 센서/Adapter 선행조건 확인 뒤 계획한다.

상세: [다차선 구현·계약·검증·다음 계획](docs/M3_LANE_CHANGE_OFFLINE_2026-10-12.md), [저장 체크포인트](docs/M3_CHECKPOINT_2026-10-12.md). 아래는 과거 시점 기록이며 실행 승인으로 재사용하지 않는다.

---

## 2026-10-12 최신 — 속도제어 보류 / 환경 B 개발로 우선순위 전환

사용자 결정: C4 actual 비교와 추가 속도제어 개발은 **PAUSED**, 완료가 아니다. C1/C2/C3 실제 성능FAIL, C4 오프라인92PASS·actual NOT_VERIFIED, overshoot OPEN, 기본Baseline 유지. 최종35km/h·대표환경A/B·정상IN_ODD 성공률90% 목표 유지. M0/M1/M2는 정의된 범위 완료, M3부분완료, M4 ROS2/ScenarioRunner·M5반복평가 미완료다.

기존 Urban ego-only 신호/회전 및10/10 Endpoint 실제PASS를 보존한다. 다음은 **환경B 인접 같은방향 차선변경 경로·측후방 관측 유효성 기반 허용/거부의 최소 오프라인 구현**이다. 측후방 관측 미구현이면 NOT_READY로 actual 차선변경을 차단한다. 이번CARLA 서버/Client/RPC/실제주행·센서실배치·튜닝은 승인되지 않았다.

코드 체크포인트 `e99788835ff2b39ba2391293acfcf555d6285eb7`: 관련56개 소스/설정/테스트 선별커밋. HEAD 아카이브와 선별파일로 만든 별도 복원 작업사본에서 핵심62PASS/exit0, 커밋 내용과 검사사본 일치 확인. C4를 정식 성능PASS로 승격하지 않았다. 경량근거 `docs/checkpoints/M3_CHECKPOINT_2026-10-12.json`. GitHub main 사전조회는 기존HEAD8f9914a와일치했으며 아래 문서커밋 후 정상push 결과를 별도 기록한다. raw/영상/모델/환경/임시물은 로컬보존이며GitHub백업범위가 아니다. 새다차선코드는 이체크포인트와분리한다.

아래는 이전시점의계획·상태이며C4 actual 실행승인으로재사용하지않는다.

---

## 2026-10-12 최신 — Candidate 4 출력 감쇠 구현·오프라인 검증 완료

**M3 부분 완료. Candidate4 `near_target_rise_throttle`는 명시적 출력 정책으로 구현·오프라인 PASS, actual NOT_RUN/성능 NOT_VERIFIED. 기본 Baseline과 C1/C2/C3 실제 성능 FAIL 유지.**

- Baseline 적분/P/I 이후 T=T0×(1−w), brake 그대로. q=clip(1−e/.5,0,1), g=q²(3−2q), r=max(필터 상승률,0), w=.5×g×r/(r+2). timestamp 기반 필터τ=.1초. 초기 계수 한 세트이며 감쇠는 최대50%, 목표에서 먼 구간0. 기존 적분정책과 조합하지 않음.
- 신규10+관련82=92 PASS, FAIL/ERROR/SKIP0, exit0. 저장6개 주행의3,339명령/stamp/기존 내부상태와 metrics 정확 재현. 실제 Runner 생성/step/기록/평가 및 session 게이트는 합성 입력·프로세스 대역으로만 확인.
- C3 입력 고정 재계산:4.50초 Baseline throttle .462183→C4 .404793(원본C3 .442325);8.50초 Baseline .055438→C4 .039175. 원본C3는 brake .046707이므로 정책간 적분 차이를 구분해야 한다. C4 brake는 동일 입력 Baseline과559행 모두 동일. 새 차량 궤적/최고속도/도달/MAE 예측 아님.
- **미해결 위험:** 감쇠 후 출력은 기존 anti-windup에 반영되지 않는다. 감쇠 중 적분 증가19행/15초와 합성 장기 입력I상한2 도달 확인. 수치 경계·기존 저장 계약은 유지했으나 실제 효과 상쇄·회복 후 초과 위험은 미검증. 새로운 적분 정책·Kp/Ki 수정 없음.
- 초기 잡음 테스트의 큰 속도 점프 혼입1FAIL은 입력 분리로 수정. 이후 기존 테스트 cp949 디코딩10ERROR는 실행 프로세스 `-X utf8`로 동일92개 재검사 통과. 과거 로그·오류·기준을 보존했고 테스트 제외/전역설정 변경 없음.
- 다음: 새 승인·관찰 준비 후 기존 도구로20km/h 새Baseline1회→게이트→C4 1회. 설정/Runner/평가 연결 준비됐으나 실제 승인 미부여. 최고≤21·초과≤1초·도달≤5초·추종8개/진동/안전/종점 기준 유지. 최종35 목표,25→30→35 미검증.

상세: [Candidate4 구현·검증·실행 준비](docs/M3_PI_CANDIDATE4_OFFLINE_2026-10-12.md), 근거 `results/analysis/2026-10-12-pi-candidate4-offline/`. V1 원문·아래 V2 과거 기록·기존 미커밋/actual 원본 보존. HEAD8f9914a86d1f831563b457260b7f434609dbcb03,원격main NOT_VERIFIED. CARLA 서버/Client/RPC·튜닝·추가구현·commit/push 없이 이번 작업 종료. 아래는 이전 시점 기록이다.

---

## 2026-10-12 최신 — PI 이득·출력·차량 응답 통합 진단 완료 / 오늘 작업 종료

**M3 부분 완료, Baseline 기본값 및 C1/C2/C3 실제 성능 FAIL 유지. 이번은 저장 로그 분석만 수행했으며 Candidate4 구현·이득/설정/평가기준 변경·CARLA 서버/Client/RPC·추가 실험·튜닝·commit/push 없음.**

- 3개 비교 쌍의6개 주행을 첫 정상 throttle simulation time으로 정렬. 3,339개 명령/stamp와 C2/C3 기록 trace 정확 재현. 분석 정합성 확인이며 새 actual PASS가 아니다.
- C3 첫GT20 도달4.50초: 센서19.122803/GT20.015473km/h, P+.134016+I항.308309=throttle.442325. I상태1.712827, 다음50ms GT가속+5.936889m/s². 8.50초 최고21.954086에서 I1.363088, P−.292063+I항.245356=brake.046707; 이 명령은 최고속도 관측 뒤 적용된다.
- Baseline은15초 brake0인데도 반복 진동한다. 도달 후 출력포화는모두0이며 출력0경계는 코드상 연속. 양의 적분잔량·관측의 구간 평균 성격·비균일한 차량응답을 함께 고려해야 한다. 변속/엔진 상태의 실제 원인과 순수 지연시간은 미확정.
- **다음 개선 방향 하나: 센서 상승률에 따른 제한된 양의 출력 감쇠.** PI 계산 후 throttle을 직접·일시적으로 줄이고 적분은 보존하는 최소 설계다. 아직 구현/계수선정/성능검증 전. 초기 먼 구간·감속 회복에서는 부드럽게 해제하고, 적분 제한과의 정합성·잡음·도달지연 부작용을 확인해야 한다. 관측 전 급가속은 예측하지 못하므로21상한 개선도 가설이다.
- 다음 승인 시 위 방향의 최소 오프라인 구현→별도 승인 후 기존20km/h 기준 그대로 새 비교시험. 또 다른 적분정책을 자동 추가하지 않는다. 최종35km/h 목표 유지,25→30→35 확장은 미검증/보류.

상세: [통합 진단 및 한 가지 개선안](docs/M3_PI_INTEGRATED_RESPONSE_DIAGNOSIS_2026-10-12.md), 근거 `results/analysis/2026-10-12-pi-integrated-response/`. V1 원문·과거 실행원본·기존 미커밋 변경 보존. HEAD8f9914a86d1f831563b457260b7f434609dbcb03, 원격main NOT_VERIFIED. **오늘은 이 보고서와 상태 저장으로 종료하며 추가 구현·실행 없음.** 아래는 이전 시점의 기록이다.

---

## 2026-10-12 최신 — Candidate 3 실제 비교 완료 / 성능 FAIL

**M3 부분 완료 유지. 새 Baseline1회→게이트PASS→새C3 1회: 비교 유효성PASS, 두주행 기능·안전·종점·정리PASS, C3제어성능FAIL.** Run ID `m3pi-20261012-candidate3-baseline-01` / `m3pi-20261012-candidate3-candidate-01`, 서버2회·재시도0·실행중코드/계수/기준수정0.

- 시간창GT최고22.165569→21.954086km/h,센서22.120976→21.933110:21상한FAIL. GT초과3.50→3.05초:1초FAIL. GT도달4.50→4.50초(센서4.55):5초PASS.
- 추종8개모두악화. 시간창GT MAE/RMSE1.454916/1.554276→1.632211/1.753673km/h,후기창도악화. 직접가속/제동0→8회(1초최대2로해당기준PASS),센서경계통과13→12회(≤2 FAIL),불필요제동0.
- 첫억제1.40초·센서18.454836km/h,w=.054456. 첫GT초과4.50초I1.712827/throttle.442325,센서초과4.55초I1.590135/throttle.142454. GT최고8.50초I1.363088/brake.046707. 도달후미달7.00→7.45초,1초정착미확인.
- collision/INVALID/ABORT/SAFETY_STOP0,종점거리약.248262/.249044m·양속도0·21관측1초이상정지,cleanup·복원·Runner/서버exit0·포트해제PASS. 새실제명령549+559=1108개정확재현(C3 trace실제기록,Baseline I재구성). 과거82오프라인PASS/1682재현과별도결과다.
- **다음결정: 적분정책추가중단, PI이득·출력변환·차량동역학응답종합분석으로전환.** 새Candidate4·튜닝·추가실행없음. C3미채택,기본Baseline,과거C1/C2 FAIL유지.25→30→35확장보류·미검증. 이번승인실행은완료됐고다음실행은새승인필요.

상세: [실제 비교 결과](docs/M3_PI_CANDIDATE3_ACTUAL_2026-10-12.md), `results/m3/m3pi-20261012-candidate3-pair-01-checks/comparison.json` 및final-assessment/preservation-after.json. V1원문·기존미커밋·과거원본보존,316소스/설정/테스트불변,HEAD8f9914a86d1f831563b457260b7f434609dbcb03유지,원격main NOT_VERIFIED,commit/push없음. 아래는이전시점기록이다.

---

## 2026-10-12 최신 — Candidate 3 최소 구현·핵심 오프라인 검증 완료

**현재 M3 부분 완료. Candidate 3 `near_target_approach_rise`는 구현·오프라인 PASS, actual NOT_RUN/성능 NOT_VERIFIED. 기본정책은 Baseline이며 C1/C2 과거 실제 성능 FAIL을 유지한다.**

- C2 초기5초 양의 유입 억제 .308173m, 잔량/trial 감소 .378197m. 고정 입력에서 먼 구간 억제만 제거하면 명령 차이 적분 +.152517초이며 전체 억제 제거 차이의65.53%다. 실제 도달 지연의 인과 비율은 아니다. GT 차분도 초기 높은 상승률을 보였다.
- C3는 `q=clip(1-e/delta,0,1)`, `g=q*q*(3-2*q)`, `w3=g*w2`. 기존 δ=.5m/s/Tp=.2s/τa=.1s/τI=.75s 유지, 추가 상태·튜닝계수 없음. 20목표에서18.2 이하 억제0,18.2~20 연속 활성화. 초기 회복을 돕는 대신 최고속도 초과를 악화시킬 위험도 남는다.
- Controller·직선 plan/후보 평가 식별·session candidate3 선택 연결, 별도 `config/m3_pi_straight_candidate3.json`. Kp/Ki·안전·신호·센서·종료·평가기준과 기존3정책 보존.
- 핵심82 PASS(신규8+관련74), FAIL/ERROR/SKIP0, exit0. 최초 신규 session 테스트대역 파일 누락으로1FAIL 후 대역을 보완했으며 원본로그 보존. 실제 CARLA 실행 없음.
- 새 Baseline549+C2563=1112명령 우선 재현, C1570 포함 총1682개 명령·timestamp·I·trace 정확 일치. 원본metric3개와 최신comparison도 동일. 저장 입력 C3 명령 재계산은 실제 성능 예측이 아니다.
- 다음: 새 승인 후 fresh Baseline1회와 조건부C3 1회의20km/h 비교. 21상한/1초초과/5초도달/8추종/진동/안전 기준 유지. 결과가 같은 문제를 보이면 적분 변형 반복보다 PI이득·출력변환·차량응답을 함께 검토한다.25→30→35는 미검증, 단계별 기준·승인 필요.

상세: [집중 분석·구현·검증 및 다음 실행계획](docs/M3_PI_CANDIDATE3_OFFLINE_2026-10-12.md). 근거 `results/analysis/2026-10-12-pi-candidate3-offline/`. V1 원문, 기존 미커밋 내용·과거 실제 원본 보존. HEAD8f9914a86d1f831563b457260b7f434609dbcb03, 원격main NOT_VERIFIED, commit/push 없음. 아래는 이전 시점 기록이다.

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

상세: [실제 비교 보고서](docs/M3_PI_CANDIDATE2_ACTUAL_2026-10-11.md), `results/m3/m3pi-20261011-candidate2-pair-01-checks/comparison.json`, `final-assessment.json`, `preservation-after.json`. 아래 과거 기록의 ‘actual 미검증/승인 대기’는 작성 당시 상태이며 현재 판정은 이 최신 항목을 따른다.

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

다음 제안 하나: 추천 정책의 opt-in 오프라인 구현·국소 회귀를 승인받는다. 완료 후 별도 actual 승인과20km/h 동일조건 비교가 필요하며 기존 실행예산은 재사용하지 않는다.

---

# 2026-10-11 최신 — 직선 PI 실제 비교 확보 / 후보 성능 FAIL

**VALID_COMPARISON / Baseline·Candidate FUNCTIONAL_PASS / CANDIDATE_FAIL / SERVER_EXIT_PASS.** 실행 보조 연결을 수정하고 유효한 baseline-05/candidate-05 한 쌍을 확보했다. 종료 조건 A에 따라 추가 실행 없이 종료한다.

15초 GT 최고속도 22.165569→21.827316km/h, GT >20 지속시간 3.500000→1.450000초로 줄었고 최초 목표 도달은 모두4.5초다. 목표 도달 이후 공간·시간×센서·GT×MAE·RMSE 8개 비교는 모두 악화됐다. 15초 GT 추종 MAE1.454916→1.895795 / RMSE1.554276→2.096513km/h, 의미 있는 가속·제동 전환0→5, 센서 목표 경계 통과13→6이다. 후보는 최고21km/h·시간창초과1초·경계2회 기준 일부와 추종8개 기준에 실패했다. 기본 Controller Baseline/후보 미채택 유지, 한 쌍으로 통계적 강건성 주장 없음.

서버3/4회, Runner2/4회(Baseline1/Candidate1), 확인된 인프라 재시도1, 성능 재시도0, 강제종료0. 첫 baseline-04는 새 창 helper의 로컬/UTC 시각 비교 오류로 주행 전 차단됐다. 정확한 소유권 확인과 WM_CLOSE로 정상 종료한 뒤 UTC 비교를 수정하고18PASS/0FAIL/0ERROR/0SKIP·exit0을 확인했다. 두 실제 주행은 동일 frozen312소스를 사용했다. 각 Runner/서버/supervisor exit0, 마지막 관련 프로세스·포트0.

두 실행 collision/controlINVALID/ABORT/SAFETY_STOP 각0, 명령 Baseline549/549/549·Candidate570/570/570, 차체최소여유 각1.076416m. 종점 센서/GT거리 약0.248262/0.248739m, 속도0/0m/s를21표본1.000000015초 유지, cleanup/복원PASS. 실제 주행화면·sparseRGB·로그 연결 보존, 전체영상이라고 주장하지 않는다.

추가: scripts/invoke_m3_pi_session.ps1, scripts/m3_pi_session.py, scripts/m3_pi_window.ps1, tests/test_m3_pi_session.py. 기존308소스·설정·평가기·테스트 불변. 초기 import ERROR와 exit전달 FAIL, 첫actual 창오류 원본·수정 전 소스·재시도 결정을 보존했다. 상태문서5개는 종료 시 누적, 과거 원문 바이트 보존. HEAD main/8f9914a86d1f831563b457260b7f434609dbcb03 유지; remote main NOT_VERIFIED. Git변경명령·설치·보안변경·튜닝·Notion 없음.

과거 Urban Baseline Endpoint PASS, Candidate Urban 기능PASS/공식성능NOT_EVALUATED/종합D 및 pair-01/02/03 차단 원본은 그대로다. Overshoot·ROI OPEN, Curve Lead RESEARCH/PAUSED, M3 전체·M4/M5 미완료 유지.

보고서: docs/M3_PI_STRAIGHT_SESSION_REPAIR_ACTUAL_2026-10-11.md. 근거: results/m3/m3pi-20261011-straight-pair-04-checks/ 및 baseline-05/candidate-05 raw·checks·server, results/analysis/2026-10-11-pi-session-repair/. 최종 보존 대조: 해당 analysis의 preservation-after.json.

다음 행동 하나: 저장된 두 직선 로그로 목표 도달 이후 추종오차·가속/제동 전환의 원인을 오프라인 분석할지 검토한다. 아직 제안이며 튜닝·추가 actual을 자동 진행하지 않는다.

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

다음 한 가지 승인 요청: 검증된 호출 템플릿 그대로 새 Baseline 최대 1회 → 안전·자료·종점·정리 게이트 통과 시 새 Candidate 최대 1회. 현재 actual 권한 없음. 검사 뒤 즉석 보조 코드나 직접 & observer 호출로 변경하지 않는다.

---

# 2026-10-11 최신 — 준비 관찰기 반영 actual pair-02 / 호출 오류로 BLOCKED_PRECHECK

**서버 1회 / 준비 관찰기 LIVE 1회(exit 1) / 실제 Client·RPC·Runner·actor·tick·Baseline/Candidate 주행 각각 0회.** 검증된 scripts/observe_m3_pi_preparation.ps1을 사용했으나 Write-M3NewJson 함수를 찾지 못하는 오류로 중단했다. Codex가 검증된 독립 pwsh -File 대신 현재 PowerShell 안에서 & script.ps1으로 호출한 차이를 확인했다. 파일 해시뿐 아니라 실제 호출 문맥까지 일치시키지 못한 실행 연결 문제다. 호출 범위와 오류의 인과관계, 저장 실패 이전의 최초 예외는 추가 오프라인 재현이 필요하다. RPC timeout/서버 기동 실패/PI 오류로 분류하지 않는다.

준비 조건을 우회하거나 수정·재시도하지 않았다. 소유 서버 PID 14512 / Supervisor 25348, 생성 UTC 11:42:03.2519712Z. 실패 후 최초 기록된 LISTEN은 11:42:43.1833061Z(생성 후 약 39.9313초)이며 실제 포트 개방 순간을 의미하지 않는다. 240초 준비 관찰 미완료, 실제 지도·차체·센서 READY·주행 기능 NOT_EXERCISED. 원본 준비 폴더에 관측 JSON이 없으며 stderr와 외부 종료 코드 1을 보존했다.

WM_CLOSE 1회 / 강제종료 0 / 자동재시도 0. 서버 exit 0, Supervisor exit 0, 종료 후 관련 프로세스 0·포트 0 확인. **실험 유효성 BLOCKED_PRECHECK / 기능 NOT_EXERCISED / 후보 성능 NOT_RUN / 서버 SERVER_EXIT_PASS.** Candidate는 NOT_RUN_BASELINE_GATE_FAILED다. 속도·도달시간·오차·진동·종점 및 세 평가창의 실제 자료가 없어 평가기/비교 그래프를 생성하지 않았다.

시작 main/8f9914a86d1f831563b457260b7f434609dbcb03, modified 12/untracked 127/staged 0/lock 0. 최종 검증 소스·설정·스크립트·테스트 306개 일치와 새 helper manifest를 확인했다. 기존 제어·설정·평가기·launcher 변경 없음. 이전 91개/553개 PASS와 과거 actual 원본은 보존하고 이번 LIVE 호출 성공으로 확대하지 않는다. 최종 보존 대조는 새 pair-02-checks/preservation-after.json에 있다.

Controller 기본 Baseline/후보 미채택, 기존 Urban Baseline Endpoint actual PASS, Candidate Urban 기능 PASS/성능 NOT_EVALUATED/종합 D 유지. Overshoot·ROI OPEN, Curve Lead RESEARCH/PAUSED, M3 전체·M4/M5 미완료, 원격 main NOT_VERIFIED, OneDrive Cloud OUT_OF_SCOPE. Git 변경 명령·설치·튜닝·Notion 갱신 없음.

보고서: `docs/M3_PI_STRAIGHT_ACTUAL_PAIR_RETRY_2026-10-11.md`. 근거: `results/m3/m3pi-20261011-straight-pair-02-checks/`, `m3pi-20261011-straight-baseline-02-checks/`, `m3pi-20261011-straight-baseline-02-server/`, `m3pi-20261011-straight-candidate-02-checks/`. 아래 과거 원문은 전체 바이트를 유지한다.

다음 한 가지 승인 요청: 실제 준비 관찰기 호출 경계(& 방식과 독립 -File 방식)의 오프라인 재현·최소 수정·통합검증. Live OS 입력은 테스트 대역을 사용하고 실패 receipt 저장도 검사한다. 이번 남은 actual 횟수는 재사용하지 않는다. 새로운 실제 실행 승인을 먼저 요청하지 않는다.

---

# 2026-10-11 최신 — 준비 관찰기 정규화 수정 / A OFFLINE PREPARATION OBSERVER FIX VERIFIED

저장 OS State=2(System.Int64)를 문자열 Listen과 비교한 원본 오류를 재현했다. 실제 TCP enum 메타데이터로 정규화하는 재사용 코드 `scripts/observe_m3_pi_preparation.ps1`와 신규 검사 `tests/test_m3_pi_preparation.ps1`를 추가했다. 과거 results 안의 start_session.ps1/os_check.ps1은 수정하지 않았다. 원본값과 정규화 결과를 함께 남기고 포트·PID·프로세스 신원·fatal/crash·240/300초 정책을 유지한다.

최종 신규 고유 66개 + 관련 연결 회귀 고유 25개 = 91개 PASS, FAIL/ERROR/SKIP 각 0, 두 프로세스 exit 0. 기존 launcher 1개 스크립트의 assertion 26개 PASS/exit 0은 합계에 더하지 않는다. 초기 재현 추출/테스트 ID/명령 경로 오류 로그도 보존했다. 이전 553개 PASS는 역사적 결과이며 이번에 재실행하지 않았다.

저장 19개 생명주기 관측을 검사했고 실제 공유 루프·CLI Replay는 startup 관측 13개에서 서버 생성 후 244.2390523초에 SERVER_PROCESS_READY_FOR_RPC_PROBE/exit 0을 반환했다. 최초 기록된 LISTEN은 생성 후 20.9641708초이며 정확한 포트 개방 순간으로 해석하지 않는다. PORT_LISTEN_CONFIRMED와 준비 완료, 실제 RPC_VERIFIED는 별개다. 이번 RpcStatus는 NOT_VERIFIED다.

이번 서버 시작·실제 Client·RPC·actor·tick·주행 각각 0회. 이전 파일럿 BLOCKED_PRECHECK/NOT_RUN과 관찰기 exit 1, 서버 정상 종료 원본을 보존한다. 기존 Endpoint actual PASS, Candidate Urban 기능 PASS/성능 NOT_EVALUATED/종합 D, 이전 RPC PASS 및 이전 실패는 변경하지 않는다. Controller 기본 Baseline/후보 미채택, Overshoot·ROI OPEN, Curve Lead RESEARCH/PAUSED, M3 전체·M4/M5 미완료 유지. 원격 main NOT_VERIFIED.

보고서: `docs/M3_PI_STRAIGHT_PREPARATION_OBSERVER_OFFLINE_2026-10-11.md`. 근거: `results/analysis/2026-10-11-pi-preparation-observer-offline/`. 시작 HEAD main/8f9914a86d1f831563b457260b7f434609dbcb03, modified 12/untracked 124/staged 0/lock 0. 최종 변경·해시 대조는 해당 근거의 preservation-after.json에 기록한다. 아래 과거 원문은 바이트 단위로 보존한다.

다음 한 가지 승인 요청: 수정된 준비 관찰기를 사용한 새 Baseline 최대 1회 → 안전·자료·정리 게이트 통과 시 Candidate 최대 1회. 실행 전 새 관찰기·실행 보조 코드·Runner·설정·평가기 포함 manifest를 다시 고정하고 사용자 화면 관찰 준비를 새로 확인한다. 과거 start_session.ps1을 재사용하지 않으며 새 관찰기의 exit 0 및 새 상태 문자열을 확인한 뒤 별도 RPC/센서 게이트를 거친다. 이번 승인은 오프라인까지만이며 실제 실행 권한은 없다.

---

# 2026-10-11 최신 — 연결 수정 반영 파일럿: 준비 관찰 보조 코드 오류 / BLOCKED_PRECHECK·NOT_RUN

**서버1회 / Baseline0회 / Candidate0회 / 실제Client·RPC·actor·tick·주행 각각0. 자동재시도0.** 이번 actual 승인을 받고 새 소스304개 manifest와 환경을 대조한 뒤 Baseline용 서버를 시작했지만, Codex가 이번에 작성한 준비 관찰 보조 스크립트의 자료형 비교 오류로 실행 전 중단했다. 직접 원인은 CONFIRMED_EXECUTION_HELPER_PORT_STATE_SERIALIZATION_MISMATCH다.

포트는 실제로 생성 후20.964초부터 PID27432 소유 LISTEN이었다. OS JSON의 State=숫자2를 관찰기가 문자열 Listen과 비교해 ready=False로 잘못 처리했다. “포트가 열리지 않았다”는 진행 안내는 오류였으며 사용자에게 정정했다. 새 CARLA RPC timeout이나 Runner/PI 실패가 아니다. 저장 원본·열거형 확인으로 원인을 검증했고 실패 코드를 고쳐 재시도하거나 과거 판정을 PASS로 바꾸지 않았다.

준비 관찰은 300초 한도 도달로 exit1. 기존 WM_CLOSE 정상 종료1회 후 서버 exit0 / Supervisor exit0 / 관련 프로세스0 / 포트해제를 확인했다. 강제종료0. 실제 지도·차체·센서READY·제어·평가창·종점은 NOT_EXERCISED이며 서버 정상 종료를 기능 PASS로 대신하지 않는다. Candidate는 CANDIDATE_NOT_RUN_BASELINE_GATE_FAILED, 후보 성능 NOT_RUN. 속도·추종 수치나 비교 그래프는 자료가 없어 생성하지 않았다.

기존 생산 소스·설정·테스트304개, 기준·평가기 해시 유지. 과거553개 PASS는 저장 검증이며 이번 신규 PowerShell 관찰기까지 검증했다는 뜻이 아니다. 이전10/11 RPC PASS·E/NOT_RUN·오프라인A,10/10 RPC timeout,Endpoint PASS,Candidate Urban 기능PASS/성능NOT_EVALUATED/종합D 보존. 과거 RPC timeout 직접원인 NOT_CONFIRMED. Controller기본Baseline/후보미채택, Overshoot·ROI OPEN, Curve Lead RESEARCH/PAUSED, M3전체·M4/M5미완료, 원격main NOT_VERIFIED 유지.

보고서: `docs/M3_PI_STRAIGHT_ACTUAL_PAIR_2026-10-11.md`. 근거: `results/m3/m3pi-20261011-straight-pair-01-checks/` 및 `straight-baseline-01-checks/`, `straight-baseline-01-server/`, `straight-candidate-01-checks/`. 시작 main/8f9914a86d1f831563b457260b7f434609dbcb03, modified12/untracked123/staged0/lock0. 과거 원문은 아래에 그대로 보존한다.

다음 작업 하나: 새 준비 관찰 보조 코드의 State 숫자/문자열 판정 오류를 오프라인 수정하고 저장 OS 자료로 회귀검증할지 승인받는다. 추가 actual은 별도 승인 전 금지다.

---

# 2026-10-11 최신 — 직선 PI 연결 인자 오프라인 검증 A / actual NOT_RUN

**A — OFFLINE CONNECTION WIRING VERIFIED.** 새 승인 범위인 오프라인 수정·회귀검증만 수행했다. `--host`, `--port`, `--connect-timeout` 전체 지정/전체 생략을 지원하고, 같은 설정을 pre snapshot → 상속된 Adapter.connect → post snapshot에 전달한다. 공용 SessionObserver에 port/RPC timeout opt-in만 추가했다. 옵션 생략 시 기존 localhost:2000, snapshot 상한30초 / connect10초, 호출 순서와 예외 처리 유지. CarlaAdapter.connect·Controller·JSON·신호·센서·tick·cleanup 시간제한은 불변이다.

기존 직선35 PASS 후 신규25 검사에서 테스트의 잘못된 로그 키 참조로 ERROR1/exit1을 발견했다. `motion_target`을 실제 `target`으로 고친 뒤 신규25 PASS/exit0, 기존 회귀528 PASS/exit0. 고유 **553 PASS / FAIL0 / ERROR0 / SKIP0**이며 35개 중복 및 반복 실행을 합산하지 않았다. 첫 오류 로그 보존. Baseline 저장167개 명령/timestamp 재현 PASS, 두 JSON 차이는 적분정책 하나, 기준·평가기 SHA256 불변이다. 이번 결과는 합성 입력/외부 경계 대역의 오프라인 검증이며 속도 개선이나 실서버 연결 성공이 아니다.

생산 코드 수정은 `scripts/run_m3_pi_straight.py`, `src/autonomy/adapters/m1_session_adapter.py` 두 파일, 신규 테스트는 `tests/test_m3_pi_connection.py`다. 명시적 모드의 요청값·전달값·관측 적용값·adapter 보고 endpoint를 구분하고 실제 네트워크 검증은 NOT_VERIFIED로 둔다. pre 실패의 post 미실행 사유와 connect/prepare/주행/cleanup/저장/post 예외를 보존하며 주소 우회 재시도는 없다.

서버/실제Client/실제RPC/actor/tick/주행 각각0. Git stage/commit/push 등·설치·튜닝·추론·Notion·OneDrive 설정 변경0. HEAD main/8f9914a86d1f831563b457260b7f434609dbcb03, 원격main NOT_VERIFIED 유지. 과거10/11 RPC PASS와 E·NOT_RUN,10/10 timeout,Endpoint actual PASS,Candidate Urban 기능PASS/성능NOT_EVALUATED/종합D 보존. 기본Baseline/후보미채택, Overshoot·ROI OPEN, Curve Lead RESEARCH/PAUSED, M3전체·M4·M5미완료 유지.

보고서: `docs/M3_PI_STRAIGHT_CONNECTION_OFFLINE_2026-10-11.md`. 새근거: `results/analysis/2026-10-11-pi-straight-connection-offline/`의 before/backup/시험로그/verification-summary/preservation-after/output-manifest. 기존 원문은 아래에 그대로 보존한다.

다음 승인 요청: 새 연결 설정을 적용한 Baseline 최대1회 → 안전·자료·정리 게이트 통과 시 Candidate 최대1회. 승인 후 변경 소스를 반영한 manifest를 새로 고정하고, 관찰 준비도 새로 확인한다. 이전 actual 승인을 재사용하지 않는다.

---

# 2026-10-11 최신 — 직선 actual 승인 후 정적 사전검사 차단 / E·NOT_RUN

**E — BLOCKED_PRECHECK / NOT_RUN.** 사용자가 Baseline1회→유효성/안전/정리 게이트 통과 시 Candidate1회, 서버최대2개를 새로 승인했으나, 시작 전 연결 계약 대조에서 차단했다. 이번 서버/Client/RPC/runner/actor/tick/실제주행은 각각0회다. Candidate는 CANDIDATE_NOT_RUN_BASELINE_GATE_FAILED이며 이유는 Baseline 실행 전 공통사전검사 차단이다. 실제 안전·기능 FAIL이나 새RPC timeout으로 분류하지 않는다.

승인 조건은 Windows호스트의 127.0.0.1:2000/timeout30초다. 실제 runner의 pre/post snapshot은 localhost 고정(50/126행), adapter는 a.connect() 무인자(53행)여서 상속된 CarlaAdapter.connect의 localhost:2000/10초를 사용한다. CLI는 config/output/actual-authorized만 있고 JSON에 연결키가 없으며 미정의키를 거부한다. 기존 보조 실행기도 이를 바꾸지 않는다. localhost와127.0.0.1의 동등성을 가정하거나 factory/monkey patch로 몰래 변경하지 않았다.

사용자 승인문3절의 “코드·설정 변경이 필요한 경우, 승인 없이 수정하지 말고 BLOCKED_PRECHECK로 보고” 조건을 적용했다. 서버OS/240초관측/LIVE_PRECHECK·센서READY·화면준비·actual은 진행하지 않았다. 사용자 관찰준비도 요청하지 않았다. 실제 성능자료가 없어 그래프/속도/오차/종점 성공을 만들지 않았다.

최종 오프라인 tests-04-final/result.json에 기록된 source/config/script/test303개와 현재 SHA256은 전부 일치한다. 과거35PASS/exit0는 저장결과 확인이며 이번재실행이 아니다. 두 JSON의 값 차이는 controller_integral_policy 하나다. 기준파일SHA bbad24ab2ce7c10f1e18209a46d4fa58489802ed824f411292f96cf84752535c, 평가기SHA 51b740f2034dc2e4d6132da5f5f99484e3760e7d16d4e10fe8d142bee9f90d92 유지.

10/11 RPC_READ_ONLY_PASS/SERVER_EXIT_PASS는 유지하며 근본원인은 NOT_CONFIRMED다. 과거10/10 직선실패원본, Baseline Endpoint PASS, Candidate Urban 기능PASS/공식성능NOT_EVALUATED/종합D 보존. 기본Controller Baseline/후보미채택, Overshoot·ROI OPEN, Curve Lead RESEARCH/PAUSED, M3전체·M4·M5미완료, 원격main NOT_VERIFIED, OneDrive클라우드 OUT_OF_SCOPE 유지.

시작HEAD main/8f9914a86d1f831563b457260b7f434609dbcb03, modified11/untracked120/staged0/lock0. Git가시639파일·소스303개·선정증거192개 대조와 문서5개 이전바이트 보존을 수행한다. 새근거는 results/m3/m3pi-20261011-straight-pilot-checks/에만 기록하며 actual/server폴더는 만들지 않았다. 코드/설정/기존테스트 변경0, 설치/튜닝/Git변경명령/Notion0.

[연결 차단 근거·미실행 항목·파일 보존·최소 수정안](docs/M3_PI_STRAIGHT_ACTUAL_PILOT_2026-10-11.md)

**다음 행동 하나:** 직선 runner에 명시적 host/port/connect timeout 전달과 전후 snapshot 동일host 사용을 위한 최소 오프라인 수정·회귀검증만 승인할지 검토한다. 공용 기본값·cleanup/tick timeout·제어/센서/평가기준을 유지하는 구체안은 보고서7절에 있다. 현재 미승인으로 수정하지 않았으며, 수정 후 actual도 새 소스해시와 함께 다시 확인받는다. 추가실행 없이 멈춘다.

---

# 2026-10-11 최신 — 단일 버전 RPC A: 읽기 전용 PASS / 서버 정상 종료

**RPC_READ_ONLY_PASS / SERVER_EXIT_PASS.** 새 사용자 승인에 따라 m3rpc-20261011-version-only-01 전용 서버1회·Client1회·get_server_version1회만 수행했다. 차량/센서생성0, tick0, 실제주행0, 자동재시도0. 과거 RPC timeout 직접 원인은 NOT_CONFIRMED, 재발방지 NOT_VERIFIED이며 이번 조건의 연결 확인과 구분한다.

Windows호스트 D:/CARLA/client-check/Scripts/python.exe, Python3.12.14 64bit, 실제 carla 경로 D:/CARLA/client-check/Lib/site-packages/carla/__init__.py. 기존 Default launcher/CaptureLogs 고정, 서버·검사 동일호스트 실행문맥, 127.0.0.1:2000/timeout30초. 서버PID17376/생성UTC03:49:32.2885748, Supervisor24172, 생성후241.505906초에 요청하여 client/server0.9.16 응답. 포트2000 최초관측은 생성후11.589752초이며 정확한 Listen 전환시각은 아니다. OS타임라인48개·fatal/GPU패턴0·기존CrashContext메타정보동일.

원본 monotonic 응답시간0.0초는 GetTickCount64 해상도15.625ms의 한계이며 지연0을 뜻하지 않는다. UTC기록간격3.001ms에는 파일쓰기/처리가 포함되므로 순수RPC시간으로 제시하지 않는다. 수치보정을 위해 재호출하지 않았다. 과거 실패와 주소·실행문맥·대기조건이 동시에 달라 직접 원인을 확정하지 않았다. 공용소스·설정·제어정책 변경0.

소유신원 재확인 뒤 WM_CLOSE1회, 서버EXIT_OBSERVED/ExitCode0, Supervisor/Client프로세스exit0, 03:53:37.3051100UTC 관련프로세스0/포트2000–2002해제 확인. 강제종료0. 지도조회/변경·world API·actor·TrafficManager·실제주행은 하지 않았다. RPC PASS를 센서READY/Endpoint/PI성능 PASS로 확대하지 않는다.

Baseline Endpoint actual PASS, Candidate Urban 기능PASS/공식성능NOT_EVALUATED/종합D, 기존직선파일럿BLOCKED_PRECHECK/NOT_RUN 및 Baseline·Candidate actual각0회 유지. 기본Controller Baseline/후보미채택, Overshoot·신호ROI OPEN ISSUE, Curve Lead RESEARCH/PAUSED, M3전체·M4·M5미완료. GitHub원격main NOT_VERIFIED, OneDrive클라우드 OUT_OF_SCOPE.

시작HEAD main/8f9914a86d1f831563b457260b7f434609dbcb03, modified11/untracked119/staged0/lock0. 기존Git가시638개·source/config/script/test303개·선정증거143개를 시작해시와 대조한다. 문서5개의 이전바이트를 보존하며 새 결과만 누적한다. 실제시험원본/과거PASS·FAIL은 변경하지 않는다. 새진단 전용스크립트는 results/diagnostics/m3rpc-20261011-version-only-01-checks/ 안에만 있으며 기존테스트재실행·설치·튜닝·Git stage/commit/push·Notion0.

[단일 요청·실행환경·시각·원인등급·종료·보존 결과](docs/M3_PI_STRAIGHT_RPC_DIAGNOSTIC_RESULT_2026-10-11.md)

**다음 행동 하나:** 새 공통 사전검사와 직선 Baseline1회→안전/자료조건 충족 시 Candidate1회의 최대한쌍 actual 파일럿을 별도로 승인할지 검토한다. 실제지도/차체/physics/센서READY/초기조건/관찰준비/단일tick/정리 검증과 기존고정평가기준을 유지해야 한다. 이번승인으로 주행을 시작하지 않으며 자동후속작업 없이 멈춘다.

---

# 2026-10-10 최신 — 직선 PI RPC 기존 기록 분석·진단계획만 완료

**PLAN_ONLY / NOT_EXECUTED. RPC 장애 NOT_RESOLVED / NOT_VERIFIED, 직접 원인 NOT_CONFIRMED.** 이번 사용자 승인은 저장 기록·현재 소스 조사와 계획 문서 작성뿐이다. 서버 시작·CARLA import·Client 생성·RPC·actual·모델 추론·테스트 재실행은 각각 0회다. 코드·설정·환경·Git 이력 변경 없이 문서와 보존 감사만 작성했다.

직전 Endpoint 재검증은 사용자가 다시 보낸 임시폴더/Endpoint 오프라인 승인에 따른 별도 작업이었다. 동일29개=28PASS/1SKIP, Endpoint포함72개=71PASS/1SKIP, FAIL/ERROR0, exit0 기록을 유지하며 이번에 재실행하지 않았다. 해당 재검증은 RPC 연결을 확인한 일이 아니며 별도 새 RPC 진단 결과는 확인되지 않았다. 과거 실제 실행 승인/관찰 준비 답변은 재사용하지 않는다.

실패 파일럿은 첫 get_server_version(localhost:2000)에서 timeout30000ms/검사exit1. 지도 조회·spawn·tick·두 주행 이전이며 서버PID8984의 WM_CLOSE/exit0/포트해제는 별도 성공이다. B의 서버/검사 실행 문맥 차이와 서버 준비/응답성이 원인 후보지만 확정하지 않았다. A/B는 Windows Python3.12.14 64bit·동일실행파일을 사용했고 로그 수집 옵션은 달랐다. A의 저장 성공precheck 첫server_version은 생성후234.077초, B는 요청 시작시각/간격 미기록이다. A의 서버 최초 요청시각 또는 필수 준비시간을 뜻하지 않는다.

권장 후속 범위는 새 소유서버 최대1회 → Windows호스트 D:/CARLA/client-check/Scripts/python.exe, 127.0.0.1:2000, timeout30초, get_server_version1회 → 신원 재확인/WM_CLOSE 정상종료·포트해제다. 기존 launcher/옵션을 보존하고 생성후240초/준비한도300초의 수동 OS관측 계획을 제안한다. 기존 snapshot 검사기는 world/map까지 호출하므로 사용하지 않는다. 재연결/지도/actor/tick/주행은 제외하며 현재 미승인이다. RPC결과와 서버정리를 나눠 기록하고 종료미검증은 SERVER_EXIT_FAILURE가 우선한다.

Baseline Endpoint actual PASS, Candidate Urban 기능PASS/성능NOT_EVALUATED/종합D, 직선파일럿BLOCKED_PRECHECK/두actual0회, 기본Controller Baseline/후보미채택, Overshoot·ROI OPEN, Curve Lead RESEARCH/PAUSED, M3전체·M4·M5 미완료를 유지한다. 원격main NOT_VERIFIED, OneDrive OUT_OF_SCOPE, 설치/튜닝/commit/push/Notion0.

시작HEAD main/8f9914a86d1f831563b457260b7f434609dbcb03, modified11/untracked118/staged0/lock0. 기존Git가시637파일·소스303개·선정증거143개를 시작해시와 대조하며 누적문서4개의 이전바이트를 보존한다. 감사근거는 results/analysis/2026-10-10-rpc-diagnostic-plan-01/preservation-after.json이다. 과거PASS/FAIL/result는 수정하지 않는다.

[실패단계·A/B/C 비교·단일 진단절차·판정·Git 보존 계획](docs/M3_PI_STRAIGHT_RPC_DIAGNOSTIC_PLAN_2026-10-10.md)

**다음 행동 하나:** 보고서를 검토한 뒤 새서버최대1회+버전RPC1회+정상종료만 승인할지 결정한다. 승인 전 자동 시작하지 않으며 이번 계획은 구현/연결 성공 기록이 아니다.

---

# 2026-10-10 최신 — Endpoint 현재 구현 오프라인 재검증 완료

사용자가 재요청한 범위는 임시폴더 ERROR12 재확인과 Endpoint 종료 조건 분리의 오프라인 구현·검증까지다. 현재 종료 분리는 이미 구현돼 있어 재구현/되돌리기 없이 새 검사만 수행했다. **동일29개=28PASS/FAIL0/ERROR0/SKIP1, Endpoint 포함72개=71PASS/FAIL0/ERROR0/SKIP1, 각각 exit0.** 29개 ID가 원 로그와 완전 일치하며 과거ERROR12 전부 이번PASS다. 29개는72개에 포함된다. SKIP1은 이전과 같은 명시적 설치 지도 검사다.

프로젝트 내부 새 격리 TEMP/TMP/TMPDIR를 검사 프로세스에만 지정했다. 과거 실패 temp 경로는 없어 정확한 ACL 원인은 여전히 미확정이며 시스템 기본 temp를 복구했다고 주장하지 않는다. Windows 권한·전역환경·OneDrive 설정 변경0. CARLA/ROS2/모델 import를 차단했고 시도0, **이번 서버/Client/주행/추론0**이다.

기본 b_stop은 기존 B RED 종료와 fallback을 보존한다. endpoint는 명시적 전용 설정이며 B 정지만으로 성공하지 않는다. fresh GREEN2/신호 통과 뒤 정상 종점 제동, 센서·GT 각각평면/잔여거리≤0.5m, 속도≤0.2m/s, 연속시각≥1s, 차체·명령 적용·정리/복원을 모두 요구한다. 관련Endpoint22개 테스트PASS. GT 제어 대체, gain/감속/HSV/freshness 변경0. 기능 source/config/test303개 모두 작업 전과 동일하며 새 설계 변경은 없다.

기존10/10 Baseline Endpoint actual PASS와 후보Urban 기능PASS/성능NOT_EVALUATED/종합D,10/2제한PASS·01FAIL,10/3DEMO를 보존한다. 직선PI의RPC precheck BLOCKED/두 주행0회도 그대로이며 이번 재검증으로 해결되지 않았다. 기본Controller는Baseline,overshoot/ROI OPEN,curve lead RESEARCH/PAUSED,M3전체/M4/M5미완료다.

HEAD main `8f9914a86d1f831563b457260b7f434609dbcb03`, 시작modified11/untracked117/staged0/lock0. 원격main NOT_VERIFIED/OneDrive OUT_OF_SCOPE,commit/push/설치/튜닝/Notion0. 기존636개파일·별도증거82개와 과거FAIL/원테스트10개 해시를 대조한다. 문서4개는 이전바이트를 보존해 누적하고 기능파일은 수정하지 않았다.

보고서: [Endpoint 재검증](docs/M3_URBAN_ENDPOINT_OFFLINE_RECHECK_2026-10-10.md). 새 검사근거: `results/resume/2026-10-10-endpoint-offline-recheck-02/`의 `same-29/result.json`, `endpoint-72/result.json`, `contract-review.json`, `preservation-after.json`.

**지금 사용자 행동 하나:** 재검증 보고서와 추가actual 단일 시나리오 계획을 검토한다. 기존Endpoint actual이 존재하므로 추가 실행은 별도회귀이며 최초검증으로 되돌리지 않는다. RPC연결·실제지도·센서·차체·새세션/화면 확인은 별도승인 뒤 진행할 선행조건이다. 이번 요청은 RPC진단이나 actual승인이 아니며 자동 후속작업 없이 멈춘다.

---

# 2026-10-10 직선 PI 파일럿 사전검사 중단 — BLOCKED_PRECHECK / NOT_RUN

이번 최대 Baseline 1회 + Candidate 1회 승인은 공통 검사에서 중단했다. **Baseline 실제 주행 0회 / Candidate 실제 주행 0회**다. 준비용 전용 CARLA 서버 1회 시작 후 첫 `get_server_version()`에서 30초 RPC timeout(exit 1)이 발생했다. 차량·센서 생성/지도 변경/world.tick/runner/양의 throttle은 0회다. Candidate는 `NOT_RUN_BASELINE_GATE_FAILED`, 후보 성능은 NOT_RUN이다. 원인은 NOT_CONFIRMED이며 서버와 검사기의 실행 환경 차이를 우선 진단해야 한다.

303개 소스·설정·테스트 SHA256이 최종 오프라인 검사와 일치하고 설정 차이는 적분 정책 하나다. 기존 528개 고유 테스트 범위/최종35 PASS/저장167명령 회귀는 이전 오프라인 근거이며 이번 재실행이 아니다. 실제 차체·physics·센서 READY·초기조건과 고정 평가창은 미검증/미실행으로 유지한다.

서버 PID8984를 실행파일·생성시각·포트 소유권으로 확인하고 WM_CLOSE 1회로 정상 종료했다. 서버 exit0, 관련 프로세스0/포트 해제 확인. 강제종료·재시도·추가 주행 없음. `src/scripts/config/tests` 변경0, 기존 근거/미커밋 작업/과거 판정 보존. HEAD main `8f9914a86d1f831563b457260b7f434609dbcb03`; 원격 main NOT_VERIFIED, OneDrive OUT_OF_SCOPE.

10/10 Baseline Endpoint PASS와 후보 Urban 기능 PASS/공식 성능 NOT_EVALUATED/종합D를 유지한다. 기본 Controller는 Baseline, Overshoot/신호 ROI OPEN, 곡선 lead RESEARCH/PAUSED, M3 전체·M4·M5 미완료다. 속도·추종·제동 개선 효과에 대한 새 실측 결론은 없다.

**다음 행동 하나:** 차량 주행 없이 새 소유 서버1회 + 동일 호스트 실행 환경에서 읽기 전용 localhost RPC 진단1회 + 정상 종료만 승인할지 검토한다. 자동 반복·설치·제어 수정은 포함하지 않는다. 진단 뒤 직선 주행 재개는 별도 확인한다. 현재 승인으로 자동 재개하지 않는다.

상세: [신규 보고서](docs/M3_PI_STRAIGHT_PILOT_2026-10-10.md). 증거: `results/m3/m3pi-20261010-straight-pilot-checks/final-assessment.json`, `preservation-after.json`; 형식은 새 직선 파일럿 판정이며 과거 Urban 재판정이 아니다.

---

# 2026-10-10 최신 — 직선 PI 비교시험 오프라인 구현·검증 완료 / actual NOT_RUN

Town02 road12/lane-1/section0/junction-1, 정규 s25→145의 241점·120.005856088m 경로를 로컬 carla.Map으로 검사했다. 해당 road 신호 항목0, dense 0.25m 연결·전체 차체 계획 검사 최소여유1.075906274m, 지도경사0, 기존 곡률 cap20km/h 유지. 40.1m 측정 종료 뒤79.905856088m가 남고 기존 endpoint cap 시작은109.467790245m다. 실제 actor·stop waypoint·차량 물리·센서 준비는 LIVE_PRECHECK_REQUIRED다.

기존 Controller/Behavior/Localization/ROI/HSV/GREEN2/freshness/Urban runner/성공설정 수정0. 시험 전용 source5·script2·config4·test/support5를 추가했다. 같은 runner/공용 Controller에서 controller_integral_policy의 baseline 또는 release_positive_on_target만 선택한다. GT는 평가·중단 감독에만 쓴다. source/route/criteria/실제 물리/초기 상태의 쌍 조건을 검사하며 Controller를 독립 초기화한다.

측정 원점은 첫 정상 양의 throttle 적용 cycle의 센서 진행량/시뮬레이션 timestamp다. 상대0~40.1m 공간창, 고정0~15초 보조창/10~15초 후기창을 분리했다. ZOH 시간 가중 오차·초과시간·도달·명령 전환, 새 Baseline 대비8개 추종 비교를 구현했다. 21km/h는 후보 성능 기준이며 Baseline 중단/clamp가 아니다. 미도달은 성능 FAIL, 교란/누락은 조건 미성립으로 구분한다. 종점 정상정지와 finally 안전제동·cleanup을 분리하고 partial/pending을 보존한다.

관련 회귀527개 고유ID PASS/FAIL0/ERROR0/SKIP0/exit0, 중복8 ID는 한 번만 실행. 마지막 시험 전용 기록 보강 후 신규35PASS/exit0. 최종 범위는 기존493+신규35=528개 고유ID이며 재검사를 중복 합산하지 않는다. Baseline 기존 첫171행 중167명령/stamp 회귀 일치, 실제 SensorEgoProvider→Controller와 GT 분리 검사. 합성2개462행씩의 저장→평가기 연결에서 미도달을 의도대로 FAIL 처리. 이 합성 결과는 실제 주행/성능 PASS가 아니다. 프로세스 전용 내부 TEMP 사용, Client 생성 시도0/실제연결0/actual0/추론0/설치0/튜닝0/stage·commit·push0/Notion0.

기존 A 분석B·초기13=GREEN1 3+UNKNOWN10·35355 이전119명령 동일, Baseline Endpoint actual PASS, 후보 Urban 기능PASS/공식 성능NOT_EVALUATED/종합D 유지. 후보 기본값 미채택, overshoot와 ROI 관측 OPEN ISSUE, curve lead RESEARCH/PAUSED, M3전체/M4/M5 미완료. 35km/h와 IN_ODD90%는 미달성 최종목표, 대표환경 A/B2개, 본 반복 횟수는 파일럿 이후 확정이다.

시작HEAD main/8f9914a86d1f831563b457260b7f434609dbcb03, modified11/untracked99/staged0/lock0. 재사용300파일 사본·SHA와 이전 복구manifest를 이용하고 대용량raw 전체를 재복사/재해시하지 않았다. 원격main NOT_VERIFIED, OneDrive OUT_OF_SCOPE. 이번 폴더의 단계별 완료·최종 보존receipt와 각 테스트 ID/소스 해시를 보존한다.

**다음 승인 한 가지:** 새 기준(15초 보조창·시간 가중 오차·0.01 유의 명령)을 검토한 뒤 **새 직선 Baseline1→후보1의 최대 한 쌍 actual 파일럿**. 각 독립 세션/초기화/출력경로/종료증거, Baseline 안전·자료 실패면 후보NOT_RUN, 자동 보충0/튜닝0/Urban 자동실행0. 지금은 미승인이므로 실제 실행하지 않는다.

[파일별 구현·계산식·지도·회귀·파일럿 계획](docs/M3_PI_STRAIGHT_OFFLINE_2026-10-10.md)

---

# 2026-10-10 최신 — 초기 A 신호 오프라인 분석 복구·완료 / 원인 분석 B

사용자가 전원 종료를 알린 뒤 기존 분석 파일 57개와 입력·소스·기존 근거 1,103개를 확인했다. 누락·예상 밖 변경·손상 발견 0, JSON 19개 파싱 및 그림 4개/자산 20개 읽기 검증 완료. 기존 명령 재구성·픽셀 계산·그래프를 다시 실행하지 않았다. 저장되지 않았던 최종 보고서와 다음 실험 설계안, 이번 상태 기록·종료 감사를 새로 완성했다. 21:10:56 KST 새 환경 확인에서 Python/CARLA 프로세스와 TCP/UDP 2000–2002 점유 0. 과거 서버 receipt를 전원 종료 증거로 사용하지 않았고 OneDrive 동기화는 NOT_VERIFIED다.

**원인 분석 B — 부분 확인.** 초기 안전정지 13개는 GREEN1 확인 대기 3개(35245/35262/35280), 유효 RGB UNKNOWN 10개(35257–61/35275–79)다. 모두 fresh/valid, A XODR467/actor33, 목표0·throttle0/brake1. RGB source는12개이며, source35277을 두 번 소비해 control35279의 age는0.10초다. 같은 frame BGRA가 있는 UNKNOWN 4개 source/5개 제어 표본에서는 ROI 내부 녹색 지지 부족을 재현했다. source35274는1/112<1%,35275–77은ROI 안0/밖7개 녹색 픽셀로 ROI 아래의 전구를 놓쳤다. 첫 UNKNOWN source35256–60의 픽셀이 없고 정확한 카메라 pitch/roll·독립 GT 신호 위상도 없어 배경 원인은 미확정이다. threshold/ROI/GREEN2 정책을 변경하지 않았다.

저장 입력의 신호→판단→제어 재구성은 Baseline1691행/Candidate1956행의16개필드와 일치했다(STARTUP 제외 Controller3639호출). 후보 입력→Baseline 명령의 첫 차이는35355, 그 이전119호출은 동일하며 초기13표본은 모두 그 이전이다. 따라서 초기 안전정지를 후보 적분 해제의 직접 결과로 볼 근거가 없다. 이는 저장 궤적을 고정한 명령 비교이며 새로운 실제 궤적 예측이 아니다.

첫 정상 throttle 뒤0.45초에 연속 비교 구간이 끊겼다. 안전정지 명령 ZOH합0.65초와 실제 도달시간 차이1.45초를 동일시하지 않는다. **기존 actual 기능 PASS / 공식 성능 NOT_EVALUATED / 종합 D 유지.** GT최고21.668653km/h>21, 도달5.95초, MAE1.914301/RMSE2.119610km/h를 보존한다. 분석 B와 actual D를 구별한다. Baseline 기본값·후보 미채택·overshoot OPEN·곡선 lead RESEARCH/PAUSED·M3전체/M4/M5 미완료, 기존 PASS/FAIL 원본을 유지한다.

다음 실험의 **미승인 설계 제안**은 신호 없는 직선의 Baseline/Candidate 속도시험과 기존 Urban Endpoint 기능 회귀를 분리하는 것이다. 새 대표 평가환경을 추가하지 않는다. 정확한 직선 위치는 미검증이며, 새 시나리오·설정 구현과 actual 실행은 하지 않았다. 다음 승인 요청 하나는 이 전용 시험의 오프라인 시나리오·설정·검증 구현이며 Controller/Behavior/HSV 정책 수정·튜닝·CARLA 접속/주행은 제외한다.

이번 전체 분석 및 복구의 신규 CARLA/Client/tick/actual·추론·설치·기능 코드/설정 변경·튜닝·commit/push·Notion은0이다. 복구 검사는 새 결과 경로에 기록했다. 과거 분석도구 진단 실패 로그3개와 차트 생성 실패 로그1개도 그대로 보존했고, 이를 전원 종료 손상이나 actual 실패로 재분류하지 않았다.

[13표본 전체·복구 근거·그림·비교실험 설계·보존 감사](docs/M3_URBAN_PI_INITIAL_A_SIGNAL_SAFETY_STOP_ANALYSIS_2026-10-10.md)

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

[고정기준·실제시간순서·정량비교·그래프·보존·다음행동](docs/M3_URBAN_PI_INTEGRAL_RELEASE_ACTUAL_2026-10-10.md)

---

# 2026-10-10 최신 — 후보 1 PI 적분 해제 오프라인 검증 완료 / actual 승인 대기

**A — OFFLINE CANDIDATE VERIFIED.** Controller 기본은 기존 Baseline이며 명시적 `release_positive_on_target`에서만 error≤0/양의 저장적분을 현재 PI 계산 전에0으로 해제한다. Kp/Ki·±2·포화저장·조향·센서·신호·속도프로파일·경로·Endpoint·cleanup은 유지했다. 새 Endpoint 설정은 정책 한 키만 다르고 기존 성공 설정/기존 테스트 원문은 변경하지 않았다. runner는 선택 정책을 config 보조 기록/result/control row에 남긴다.

기본 Controller가 과거 세 실행의3341명령과 stamp를 **차이0으로 정확히 재현**한 뒤 후보 명령을 비교했다. 각 실행의 센서 목표초과36표본에서 throttle36→0, 원본 peak4673/29855/59014의 throttle0.033736361/brake0 → 후보0/0.326263639. 최초 목표 도달 전 명령 동일. 각87명령 변화(초기80/첫 신호 감속7); 목표미달50표본의 throttle 최대0.36 감소, 목표미달 후보brake0. 10/10 곡률176/Endpoint128/SAFETY_STOP24표본의 명령 차이0, 정지요구 해제15회 명령 동일. 과거 속도 궤적은 고정입력이므로 새 최고속도·overshoot 개선·후보 Endpoint actual은 **NOT_VERIFIED**다.

최종 관련28모듈 **465PASS/0FAIL/0ERROR/0SKIP, exit0**(신규27/기존438). 최초검사는462메서드/461PASS/1SKIP와 로컬Map setUpClass ERROR1,exit1이었다. 분석용 carla import 전면차단이 원인으로, 기존 테스트를 제외하지 않고 로컬Map만 허용·Client생성차단한 새 검사에서 모두 통과했다. Client생성시도0/실제연결0. 프로젝트내 프로세스 전용TEMP 사용, 시스템/전역환경 변경0. 첫FAIL기록 보존.

초기 가속↔제동 직접전환0→5(1초최대2), 합성 target±0.01m/s 교대20입력에서19전환(작은출력≤0.00559). 보상제거 후 가속저하·경계진동·음의적분 잔류는 actual에서 확인할 위험이며 추가 gain/필터/히스테리시스 변경은 하지 않았다.

10/10 Endpoint **수정 전 Baseline actual PASS**,10/2제한PASS,10/3DEMO,과거FAIL을 보존한다. 실제22.040094km/h overshoot OPEN,curve lead RESEARCH/PAUSED,M3전체/M4/M5미완료 유지. 이번 CARLA서버/Client연결/tick/주행·추론·설치·튜닝·commit/push·Notion0. 기존 로컬지도 API 검사와 actual을 구분한다.

시작HEAD8f9914a86d1f831563b457260b7f434609dbcb03,modified10/untracked94/staged0/lock0,실제GitHub main NOT_VERIFIED. 시작890파일SHA256·Controller/기존수정runner/문서원문 사본을 새 `results/analysis/2026-10-10-pi-integral-release-offline/`에 보존했다. 기능2파일과문서6파일의의도한누적외기존자료보존은 preservation-after.json에 기록한다. 이전 실제/분석 산출물은 덮어쓰지 않는다.

**다음 행동 하나:** 동일Town02/20km/h/ego-only/자연신호/기존Endpoint에 후보1만 켠 actual1회 승인 여부 검토. 과거10/10을보존Baseline으로비교하며 별도Baseline재실행/자동재시도는 제안하지 않는다. GT/센서peak≤21.0,GT>20 ZOH≤1s,도달≤5s,기존tracking악화없음,불필요제동0/진동기준,신호·차체·Endpoint·cleanup기준을 실행 전에 고정하는 상세계획을 작성했다. 이것은 최종성능요구 변경이나 actual 승인 획득이 아니다.

[구현·검사·명령 비교·위험·단일 actual 제안](docs/M3_URBAN_PI_INTEGRAL_RELEASE_OFFLINE_2026-10-10.md)

---

## 2026-10-10 — 다음 한 가지: 양의 적분 잔량 해제 정책의 오프라인 구현 승인 여부

저장 로그 분석은 완료했다. peak target20에서 I항이 음의P항을 상쇄해 양의throttle을 만든 사실을 명령재구성으로 확인했다. 무한windup/잘못된22km/h target 문제는 아니다. [분석 보고서](docs/M3_URBAN_SPEED_OVERSHOOT_ANALYSIS_2026-10-10.md)에 원본 비교·A/B/C 그래프·원인 등급과 위험을 기록했다.

지금 사용자 행동1개: **후보1의 오프라인 구현 범위를 검토하고 승인 여부를 결정한다.** 대상은 `Controller.step()`의 양의적분 해제 조건 하나, 전용단위시험과 기존Urban/Endpoint/M1/M2 회귀, 저장입력의 명령차이 분석이다. 제안조건은 유효한 비정지 입력에서 e=target−sensor≤0이면 양의저장적분을0으로 해제한 후 기존식을 계산한다. gain·음의적분·포화/stop/invalid·조향·신호·센서·경로는 유지한다. 효과가 입증된 것으로 표현하지 않는다.

보고서의 최고≤21km/h/초과ZOH≤1s/도달≤5s 및 기존안전계약은 검토용 파일럿 제안이며 확정 목표 변경이 아니다. 실제 비교는 별도 승인 후 Baseline1+Candidate1 쌍을 제안했을 뿐 이번에 실행하지 않는다. Endpoint 단일PASS/overshootOPEN/UNKNOWN19/curve leadPAUSED 유지.

다음 작업 시작 문장: “Overshoot 분석의 후보1에 한해 양의 적분 잔량 해제 정책의 오프라인 구현·검증을 승인한다. gain·센서·신호·경로는 유지하고 기존 회귀와 명령 차이를 확인해 줘. CARLA 실제 실행·추가 튜닝·commit/push는 하지 마.”

아래는 과거 요청과 당시 권한이며 새 실행 승인으로 재사용하지 않는다.

---

## 2026-10-10 — 다음 한 가지:20km/h overshoot 저장 로그 원인 분석 범위 검토

Endpoint 실제1회는 **PASS**로 종료했다. A/B RED대기·GREEN2·좌회전·B통과·종점 양쪽속도0/1초 정지·cleanup·server exit0 확인. 같은 승인을 추가 actual에 재사용하지 않는다. 최종 sensor/GT 종점거리0.249176072m, 명령1691회 모두 완료. [정확한 범위와 원본 근거](docs/M3_URBAN_ENDPOINT_ACTUAL_2026-10-10.md).

다음 제안은 기존20km/h 요청 대비GT22.040094010km/h overshoot의 **저장 로그 기반 진단** 하나다. target/sensor/GT 속도, PI 출력, throttle/brake와 지연을 대조해 확인된 사실과 원인 가설을 분리한다. 이번 실제검증 승인에는 다음 구현·gain튜닝·추가actual이 포함되지 않는다. B UNKNOWN19/SAFETY_STOP24도 숨기지 않으며 curve lead는RESEARCH/PAUSED 유지.

지금 행동1개: 저장 로그만 사용하는 overshoot 원인 분석 범위를 검토한다.

다음 작업 시작 문장: “Endpoint actual 결과를 확인했다. 기존20km/h overshoot의 저장 로그 기반 원인 분석만 진행해 줘. 코드·gain·설정 변경과 추가 actual은 하지 마.”

아래는 이전 요청과 당시 권한이며 현재 작업 승인으로 재사용하지 않는다.

---

## 2026-10-10 — 현재 다음 행동: Endpoint actual 단일 실행계획 검토

승인된 오프라인 작업은 완료했다. 임시폴더 재검사28PASS/1SKIP, 구현/회귀71PASS/1SKIP, 각각exit0. 이번 승인으로 CARLA actual은 실행하지 않는다.

다음 제안은 기존 Town02 route·ego-only·20km/h·dt0.05·N0/기존seed·자연신호로 Endpoint 설정을 사용하는 **1회 실행**이다. A RED/GREEN2→좌회전→B RED 대기/GREEN2→B 통과→종점 정지→정리/복원/서버 종료를 확인한다. 사전에 종점 주변 지도/차체 corridor, 새 소스 manifest, 위치평가0.5m, 양쪽 속도0.2m/s·1s, 전용 session/단일tick/벽시계 중단·종료 절차를 확인한다. 부적합하면 NOT_RUN 또는 실제 원인에 따른 FAIL이며 자동 재실행하지 않는다.

PASS는 위 sequence와 Endpoint 조건·collision/control INVALID/ABORT/적색위반0·명령 적용·정리/복원·server exit0 근거를 모두 확보해야 한다. 기존120초 시뮬레이션 한도 내 B가 통과되지 않으면 timeout FAIL이다. 원본 result를 고치지 않고 별도 assessment로 판정한다. [상세 실행계획과 기준](docs/M3_URBAN_ENDPOINT_OFFLINE_2026-10-10.md).

지금 사용자 행동1개: 실제1회 실행계획을 검토한다. 구현/회귀는 더 이상 승인 대기가 아니며 완료됐고, actual·설치·튜닝·commit/push는 미승인이다.

다음 요청 예시: “Endpoint actual 단일 실행계획을 검토했다. 실행 전 지도·종점·전용 session·저장경로·중단 및 정리 조건을 확인하고, 조건이 충족되면 기존20km/h ego-only Endpoint를1회 검증해 줘. 자동 재시도·튜닝·설치·commit/push는 하지 마.”

---

## 2026-10-10 — 현재 다음 결정: endpoint 오프라인 구현 범위 승인 여부

권장 작업 하나는 **B 정상정지와 목적지 도착 종료 조건을 분리**하는 것이다. `run_m3_urban_ego.py:execute`의 종료정책/판정/결과와 별도 endpoint config·회귀 테스트가 대상이다. 기존 목적지 감속과 bounded PI 제어는 재사용하며 성공 config,route,HSV,activation,freshness0.25s,distinct GREEN2,gain을 유지한다.

선행조건: 이번 재개 검사29개 중12개가 기본 임시폴더 접근ERROR로 미완료였다. 승인 후 프로젝트 내부 임시 경로를 쓰는 별도 한정 검사로 재확인한다. 아직 재실행하지 않았다. 기존 결과16PASS/12ERROR/1SKIP(exit1)은 보존한다.

오프라인 완료는 기존 B-stop 동작 보존·endpoint 모드의 B RED 조기성공 금지·신호통과/종점거리/연속정지·실패/cleanup 회귀 통과다. actual 완료는 별도 승인된 실행 증거로만 판정한다. 센서/GT≤0.2m/s ≥1s를 재사용하고 종점 위치허용치 제안은 상세 문서에서 검토한다. actual·모델추론·튜닝·설치·연구재개·commit/push는 다음 오프라인 승인에 포함하지 않는다.

전체 순서 제안: endpoint → overshoot 원인 분석/개선 → 유효한 곡선 lead 관측을 선행한 Urban 통합. ROS2/SR 호환성은 첫 주 검토, 최소 실행은 별도 승인 후 조기 점검. 남은 Core와 두 환경 통합은 계약/기능별 actual/파일럿/본 평가 순서다. **로드맵은 미승인 계획**이며 최종 목표2환경·90%·반복수파일럿후확정은 유지한다.

지금 행동1개: [재개 보고서의 endpoint 오프라인 범위](docs/DEVELOPMENT_RESUME_2026-10-10.md)를 검토하고 승인 여부를 결정한다.

다음 요청: “10/10 로드맵의 endpoint 종료 경로 분리 오프라인 구현을 승인한다. 먼저 프로젝트 내부 임시 경로로 ERROR12를 재확인하고, 기존 B-stop 동작과 성공 설정을 보존해 구현·검증해 줘. CARLA actual·설치·튜닝·commit/push는 시작하지 마.”

아래는 과거 작업 요청이며 현재 실행 권한이 아니다.

---

## 2026-10-06 — 전체 개발 이력 Work 인계 패키지

새 Work가 처음부터 현재까지 이어 읽도록 `results/work_handoff/20261006_project_history/`와 `results/work_handoff/20261006_CARLA_PROJECT_FULL_HANDOFF.zip`을 구성했다. 루트 `00_READ_ME_FIRST.md` → guide01–06 → 필요한 원문 순서다. 확보된9/10~10/6 사용자/공개 답변·진행1563메시지와 첨부55개, 전체 main80commit bundle, 현재 코드/config/tests/docs·미커밋 차이, 실행 텍스트 근거·발표v1/v2를 포함한다.9/10이전 대화 원문은 복원했다고 주장하지 않고 초기 문서·Git으로 보완한다. 전체 raw픽셀/영상·환경·weights는 제외 목록과 로컬 위치를 남겼다.

공식 Urban ego-only-02 LIMITED ACTUAL PASS와10/3 VIDEO_CAPTURE_REPRODUCTION을 구분하고 과거FAIL·curve lead RESEARCH/PAUSED·overshoot OPEN ISSUE를 유지한다. 최신 발표는10/5 v2/19장/10월8일이며35km/h·3환경·100회+·99%는 향후목표다. OBS파일/화질 NOT_VERIFIED, PPT Gate Pending 유지. 새 기능개발·actual·모델추론·튜닝·설치·commit/push·Notion0, staged0. 이번 검사는 인계파일 복사/링크/해시/ZIP 및 Git bundle의 보존 검사다.

포함파일·출처·제외목록·검증결과는 패키지 inventory에 있다. 초기 작업사본의 해당4문서도 history/document_snapshots_before_handoff에 보존한다. 과거 명령은 새 실행승인이 아니며 OneDrive는 OUT_OF_SCOPE다.

지금 행동1개: 새 Work에 전체인계 ZIP을 첨부하고 시작문장을 보낸다. 다음 Work는 최신 상태를 먼저 확인한 뒤 사용자가 지정하는 후속 작업만 수행한다.

## 2026-10-05 — 현재 다음 행동: 교수님 공지 반영 v2 인계

기존ZIP 대신 `results/presentation_handoff/20261005_carla_plan_v2_handoff.zip`을 Design House 작업에 첨부한다. `00_brief/REVISION_NOTES.md`와 Draft Brief를 읽고10/8준비요구를반영한다. 실제 팀장/기능책임·팀원재현·ROS2/SR기본실행·baseline최종선정은준비잔여이며 문서개정으로완료처리하지않는다. 교수공지의도구나열만으로추가설치를시작하지않는다.

다음 작업 시작 문장: “교수님 공지를 반영한 v2 ZIP을 기준으로 Brief를 검토해 줘. 10월8일 준비사항과 미확정 항목을 유지하고, 아직 PPTX 제작은 시작하지 마.”

## 2026-10-05 — 이전 다음 행동: Design House 인계

`results/presentation_handoff/20261005_carla_plan_handoff.zip`을 PPT Design House 작업에 첨부한다. 먼저 `00_brief/ppt_production_brief.md`의 Draft와 미확정/충돌 항목을 확인하고 Brief Gate를 검토한다. S1–S4 미승인 제안이나 최신 인계 요청을 PPT 제작 승인으로 바꾸지 않는다. 명세서/소스 패키징은 완료됐으며 새 CARLA·기능개발·설치·자동전송은 하지 않는다.

다음 작업 시작 문장: “인계 ZIP을 기준으로 Brief의 미확정 항목과 사실·범위 충돌부터 검토해 줘. 아직 PPTX 제작은 시작하지 마.”

## 2026-10-05 — 이전 다음 행동: S1–S4 검토

검토 초점: S3의 필요성 문구와 S4의 지원 예정 범위/제외 범위. 이번 승인 대상은 첫 네 장의 발표 설계이며 기능 구현 승인이 아니다.

사용자가 채팅의 S1–S4 설계안을 검토한다. 승인 후 편집 가능한 PPTX 중간본 제작으로 진행하며 S5 이후를 임의 완성하지 않는다. 발표 계획은 Notion 10/5 v4와 최신 요청문을 따르되 구현·실제 검증 상태와 분리한다. 팀명/나머지 두 명 역할, Town/경로와 세부 ODD 경계는 미확정. 영상 파일 자체는 검증 전이다. 추가 CARLA/설치/튜닝은 이번 발표 설계에 포함하지 않는다.

## 2026-10-02 — Urban ego-only 최종 validation: LIMITED ACTUAL PASS

m3urban-20261002-ego-only-02 = **URBAN EGO-ONLY LIMITED ACTUAL PASS**. Source4613276a88ec9794520aaa08860a603aaa9d2f43, actual 전후source/config/test282파일SHA256변경0. 직선→A RED12.10s정지/GREEN2재출발→90°좌회전·road8진출→B pre-observation/cache→activation에서source5191/age.050000000745s 정상소비→B RED1.000000015s정지. 여유1.997490m,최종sensor/GT0. collision/controlINVALID/ABORT0,command825/825/825,serverexit0/포트해제.

B boundary는 OFFLINE FIX VERIFIED에서 이번limitedactual의실제동작확인으로진전. original ego-only-01 **FAIL preserved**. endpoint **NOT_EXERCISED**(B RED가정상종료조건). GT최고22.040094km/h overshoot **OPEN ISSUE/not tuned**,B UNKNOWN8cycle/SAFETY_STOP·FPS NOT_MEASURED 유지. curve lead **RESEARCH/PAUSED**,M3전체/production/30km/h/다중seed·날씨·교통검증아님. 상세 [최종 actual 보고서](docs/M3_URBAN_EGO_ONLY_CORRECTED_ACTUAL_2026-10-02.md).

Urban ego-only 기능개발은 여기서 종료. 추가actual/튜닝/endpoint시험/연구재개를자동진행하지않고,별도사용자결정에따라프로젝트전체최종정리·평가표·발표/보고서준비로전환한다. 기존 NOT_RUN/승인대기 구간은 당시 기록이며 현재 실행 승인으로 재사용하지 않는다.

## Urban ego-only corrected-actual checkpoint

Original ego-only-01 FAIL; B boundary OFFLINE FIX VERIFIED; corrected actual NOT_RUN. Actual13918 RGB absent/B pre-observation visibility unverified,90-degree completion/B handling/endpoint unverified. Straight overshoot22.040094km/h OPEN, curve lead RESEARCH/PAUSED, M3 not complete. Selected closure snapshot14core tests PASS/47imports/3config loads. No actual/inference/tuning. See docs/M3_URBAN_LIVE_CHECKPOINT.md. Separate approval required before corrected fresh actual1.

## 2026-10-02 — B pre-observation boundary OFFLINE FIX VERIFIED / actual0

원본 ego-only-01 FAIL 보존. A retire후 다음B 관측/cache를 activation과 분리; control activation83.139991892/freshness.25/HSV/Controller/route/profile 불변. 도시전용 static+actor identity와 produced/insertion/consume monotonic 추가. 실제front_s/time 합성regression 수정전ABORT→수정후source13918 age.050000000745 소비, safety경계 유지. 활성화시 YELLOW제약은 계산하지만 cap이request보다커 mode즉시STOP_SIGNAL은 아님; 가까운위치STOP_SIGNAL 별도확인. 28PASS/1지도SKIP/exit0. 실제saved timeline1회구조replay:13918원RGB없어 픽셀재분류NOT_RUN,13919YELLOW를과거입력으로삽입하지않음. actual/추론/튜닝/commit/push/Notion0,staged0. 상세 docs/M3_URBAN_B_BOUNDARY_2026-10-02.md. 다음은사용자검토/별도actual승인대기. overshoot22.040km/h OPEN/90도완주미검증/curvelead연구PAUSED 유지.

## 2026-10-02 — ego-only 도시주행 오프라인 READY / 연구 PAUSED

연구 checkpoint 0d5dee73e12009b3255bcfd6e84f3e332c3d849d를 origin/main에 push/localremote동일/staged0 확인. 78파일 선별, 별도 snapshot15검사와 WSL12모듈 import/config PASS; raw 약1.65GB와 handoff/unrelated 제외. curve lead perception=RESEARCH/PAUSED, control_valid=False, oracle C, production FOLLOW 연결아님. 연구의 과거 next-action은 현재 승인아님.

새 ego-only config/adapter/control/runner 및 session-local2신호 binding, junction188 전체차체 corridor, 기존profile·panel 연결. lead_enabled=False/lead=None, detector/좌측센서0, B2B 쌍 수집 계약상 전방Radar만 유지(제어입력아님). road5→road224 좌회전→road8/213점109.14m,20km/h/회전약10.25km/h. A stop52.318m/B104.267m, B activate83.140m; 실제 RGB/동적회전검증은 NOT_RUN. Windows 신규14+관련10=24PASS(exit0), local carla.Map만 사용/서버RPC0. URBAN_EGO_ONLY_LIVE_READY는 별도 승인된 첫 actual 준비 의미. 코드 미commit/미push, gain/모델/센서연구확장0. 문서 docs/M3_URBAN_EGO_ONLY_2026-10-02.md에 재개 명령/창·종료절차/미검증범위. 사용자 화면준비+freshactual1회 별도승인 전 대기.

## 2026-10-01 — evaluator-only 차폭 대조 C

동일164/200표본에서 정확한 bbox 폭 가정: gap MAE 0.104490→0.125980m, rear-center lateral MAE 0.082967→0.100005m. 현재 두 면 없는36시각은 미평가. frame1513 lateral오차0.308793m 잔존, frame1771은0.525397m로 악화. GT로 선택/heading/표면을 바꾸지 않은 ORACLE_WIDTH_DIAGNOSTIC이며 sensor-only 성능과 구분한다. 사용자 중단 조건에 따라 RGB 폭 관측/형상 유지 NOT_RUN. 다음 우선순위 하나는 rear/side 면 선택과 공통 heading의 독립 일관성 근거. 폭/mask/예측시간 튜닝으로 자동 진행하지 않는다. WSL4PASS/exit0, actual/추론/live/commit/push/Notion0, staged0. 기존 baseline·false validity·공식valid0/선택0 보존. 상세 docs/M3_URBAN_ORACLE_WIDTH_2026-10-01.md.

## 2026-10-01 — 자유 rear-center/lateral 상태 오프라인 B

새 m3_urban_lateral 구현·정상200시각 한 번 replay. rear165/side부분23/예측11/모호1, 숫자199이나 width/identity 전부미식별/control_valid=False. 실측gapMAE.104034/max.317219m, rear lateral max오차.515493m. 동일선택면105대조 MAE .087913→.087777로 거의동일; 중심·폭 gauge해결아님. 기존150/200·baseline보존. WSL11PASS, actual/추론/live/commit/push/Notion0/staged0. 다음필요정보하나:rear좌우끝점/전체폭의독립센서근거. 자동후속실행없음. docs/M3_URBAN_LATERAL_2026-10-01.md와handoff에실패·표·비용기록.

## 2026-10-01 — 시간 연속 표면 수집 COMPLETE / 분석 B

m3urban-20261001-temporal-surface-01 fresh1회. ego고정/NPC약7.066m이동, 관측400ticks/20s, 정상RGB400+startup2장, 누락0/same-frame200쌍각방향. 후면근거150/200시각, front70/left103, 예측16영상은실측제외. 실측MAE .047029/.153884m, 좌측max+.354364m; lateral최대.380789m와명목중심가정편향미해결. causal4+수집10검사PASS. cleanup/복원/postPASS,serverexit0/포트해제. control_valid=False/velocityNone/공식valid0·확정선택0. 다음한가지:저장rear/side시간정보로차체lateral상태식별가능성검토(미승인후속자동실행없음). docs/M3_URBAN_TEMPORAL_2026-10-01.md. commit/push/Notion0.

## 2026-10-01 — 원 Radar 표면 측정 제한된 A

새raw→surface fitting:10장면중8조건부gap,2미출력;MAE .047497m/max .071284m(출력8개). rear-center route가정·평면/mesh·identity미검증으로 control_valid=False/공식valid0·선택0 유지. WSL신규13PASS. 다음정보는시간연속rear/side대응;자동후속실행없음. docs/M3_URBAN_SURFACE_2026-10-01.md. actual/추론/commit/push0.

## 2026-10-01 — 영상 결합 임시 관측: B

실제20영상/188후보 replay 완료. 후보 임시14/미결정3/없음171, source7/3/10. 공식valid0/대상확정0, control_valid=False. 일부극단 개선, 최대abs3.403951m로 gap불충분. 다음 필요한 정보는 차량 후면/방향 영상대응 하나; 추가작업 승인대기. actual/추론/commit/push0. 상세 docs/M3_URBAN_IMAGE_OBSERVATION_2026-10-01.md.

# 2026-10-01 자동 RGB 영역·자세 비교 완료

기존OpenCV없어설치없이SciPy watershed 한방법사용. 대표4장전체후보→유용성확인후나머지16장1회(188후보/136unique ROI). difficult8790 후보8 가까운15.415m coverage30.2–41.5%,먼20.278m74.8–99.0%로저장자세구분에제한적도움(A). mask오분류/높이·폭·도로면가정남음,후면모두REAR_NOT_IDENTIFIED. 기존gap범위/공식유효구간0·확정선택0유지. WSL6PASS. actual/추론/격자재검색/live/commit/push/Notion0. 다음필요기능하나:자동영역의부분누락·배경혼입품질/신뢰도표현. docs/M3_URBAN_IMAGE_REGION_2026-10-01.md와handoff에수치·이미지경로기록. 아래과거기록보존.

---

# 2026-10-01 공통 차체 자세 오프라인 비교 완료

대표4개→같은고정방법나머지16개1회.188후보중17후보에서공통자세발견,원외곽보다직접투영탐색범위가좁음.그러나difficult8790부분bbox에4.862916m차두실행가능자세존재,8810은한격자해만찾아참조미포함(Case C).연속영역/부분집합미탐색으로원외곽보존,공식유효구간0/확정선택0유지.수치what-if만5선택/5모호/10무효;10scene모두어느한방향witness있음. WSL22PASS. actual/추론/튜닝/제어/commit/push/Notion0.다음정보한가지:영상전체차체윤곽·가시후면의위치대응.상세·극단자세수치는docs/M3_URBAN_COMMON_POSE_2026-10-01.md와handoff최상단.과거서버exit0미충족불변.

---

# 2026-10-01 도시 점군·조건부 간격 replay — B

도시전용 point-envelope 및 rear-center 조건부구간 구현/replay완료. 정상20영상(5배치/10시각) 전체188후보,추론/actual0. 계산17구간은근사참조모두포함하지만폭7.624–12.537m로너무넓어VALID0. sensor-only확정선택0(모호10/invalid10). WSL신규15+관련14=29PASS. 기존baseline/직선기본/160후보/원본보존,02서버exit0미충족유지. 다음한작업:저장자료의정확한차체가능pose제약으로외곽근사보수성과관측부족분리. live/actual준비완료아님. 상세 docs/M3_URBAN_POINT_INTERVAL_2026-10-01.md 및핵심표/가정/실패사례는CHATGPT_HANDOFF.md. commit/push/Notion0.

---

# 2026-10-01 split-static-02 최신 결과

Town02 baseline 연결 수정 및 핵심11/11 PASS. 승인된 fresh session1회, 고정 정지배치5/5 수집, 원본30장/오프라인512 추론30회 완료. 회전 구간 left support20–70점으로 방향분할 센서의 제한된 유용성 확인. 그러나 배경 혼입으로 회전 surface/interval은 INVALID 유지, 속도·tracking·도시주행 NOT_RUN. cleanup/복원/post actor0 PASS, 서버는 WM_CLOSE 후 exit−1073741510(0xC000013A), exit0 미충족; 포트해제/강제종료0. 전체 정상 lifecycle PASS 아님. 원본01 FAIL과160°후보 보존. 다음 한 작업: 저장 자료 기반 보수적 간격구간의 배경 혼입·single-body 가정 검증. 추가 actual은 승인 전 금지. 상세 docs/M3_URBAN_SPLIT_STATIC_02_2026-10-01.md 및 CHATGPT_HANDOFF.md. 아래는 당시 기록.

---

# 2026-10-01 방향분할 정지 수집 — FAIL / 성능 미평가

전방기존+좌측yaw−45° RGB90°/Radar80°3500pps 후보 및 독립 collector 추가,관련51PASS. fresh session1회는 초기map Town10HD_Opt→Town02 baseline 준비누락으로 preflight FAIL. 배치/actor/수집/추론0,센서성능 NOT_EVALUATED. PID4044 WM_CLOSE후종료/ports해제,exit−1073741510(정상exit0아님),강제종료0. 원본FAIL보존. 다음한작업:기존Town02 baseline준비연결과잘못된초기map경계offline검증. 재actual별도승인. 상세: docs/M3_URBAN_SPLIT_STATIC_2026-10-01.md

---

# 2026-10-01 최신 다음 행동

곡선 측정의 rear-surface/center 불확실성을 해결할 최소 범위를 정한다. 후보160° 센서와 순수 계산14개는 offline 검증됐지만 회전 진입/중간 속도는 UNOBSERVABLE이며 bumper gap은 미식별이다. actual 준비 완료 아님. 두 signal binding/live urban adapter/TM도 남는다. 추가 actual 승인 전 실행하지 않는다.

상세: docs/M3_URBAN_MEASUREMENT_2026-10-01.md

---

# 연속 시내주행 후보 — 부분 오프라인 준비 (2026-10-01)

기존 RED512 시연 LIMITED ACTUAL PASS 및 main 6cc37db18153d567f232840220f7b2f2a9b4cacc 유지. Town02 road5/lane1 → junction188 road224/lane1 좌회전 → road8/lane1, 신호 XODR467→461 후보를 로컬 Map으로 생성/검증. 213점/109.140m, 최소반경8.107m. 신규 신호 전환·곡률 speed profile·실제 제한 표시·offline apply_control/writer 경계 구현; 관련55/55 PASS. actual/Client RPC/추론/설치/commit/push/Notion0. 기존 코드/gain/추정기/config 불변.

20km/h actual 준비는 아직 미완료: Radar±15° 대비 gap8m 후면중심 최대44.827°로 회전 앞차 측정 문제, 두 signal stop/lamp binding 미확인, live junction-body/TM adapter 미구현. 현재 후보는 실행용 완성 시나리오가 아니다. [상세](docs/M3_URBAN_FOUNDATION_2026-10-01.md).

다음 행동 하나: 선택 좌회전의 앞차 센서 측정 가능 범위와 curved gap/relative-speed 계약을 확정한다. 새 actual은 별도 승인 전 금지.

---

# 다음 행동: 시연 관찰 확인 — 2026-10-01

`m3combined-20261001-red512-view-01` fresh actual1회. 창표시확인후기존512실행,정상RED정지6.20s/정지선여유1.997512m,앞차522/522,collision/INVALID0,복원/postactor0/serverexit0/ports해제. 사용자실제관찰구간확인은미수신. 기존제한적PASS유지/M3전체완료아님. 추가자동실행없음. [상세](docs/M3_RED512_VIEW_2026-10-01.md).

---
이하과거기록:

# RED512 checkpoint — 2026-10-01

다음 행동 하나: checkpoint 검토 후 후속 범위를 별도 승인한다. 승인된 GREEN384 및 RED512 LIMITED ACTUAL PASS를 분리 보존. 공용384 유지, 명시적512는 이번 RED 구성에만 검증됨. M2 COMPLETE/앞차·신호 기존 제한적 완료 유지, M3 전체·production 미검증. 별도 Git snapshot 핵심52/52 PASS, 추가 actual/추론/튜닝0. [checkpoint·재개법](docs/M3_RED512_CHECKPOINT_2026-10-01.md).

---
이하 과거 기록이며 당시 next-action은 현재 승인이 아님:

# 다음 행동 — 2026-09-30

**이번512 RED+움직이는 앞차 LIMITED ACTUAL PASS 검토 및 선별checkpoint 승인 여부 결정.** 추가actual/튜닝/commit·push 자동진행없음. 기본384유지. [보고서](docs/M3_COMBINED_RED_512_2026-09-30.md).

---
이하 과거 next-action은 현재 승인이 아님:

# 다음 행동 — critical lead-loss 최소 진단 범위 검토

저장된 frame10419의 candidate별 탈락근거가 누락된 범위를 확인하고 **진단기록만 최소 보완할지 승인**한다. 이번RED actual은1회FAIL로종료. Support/경로/freshness튜닝·추가actual 자동진행금지. [상세](docs/M3_COMBINED_RED_ACTUAL_2026-09-30.md).

---
# 다음 행동 — RED 후보의 조건부 actual 승인 검토

road15내 두단계lead이동/ego freshRED출발 후보와 실제관측·시간모델 한계를 검토하여, 현재config로 actual최대1회를 별도승인할지 결정한다. 이번작업은offline까지만이며자동실행금지. [근거](docs/M3_COMBINED_RED_PLAN_2026-09-30.md).

---
# 다음 행동 — RED 단일 시나리오 준비 범위 승인

road15 내부의 lead 정지선 이후 선행 이동, 인지용 corridor 보완, 자연주기·ego release 시간창의 최소 오프라인 준비 범위를 검토/승인한다. Junction 진입 및 actual은 별도 승인 전 수행하지 않는다. [필요 조건](docs/M3_COMBINED_RED_PLAN_2026-09-30.md).

---
# 다음 행동 — RED 지배 시나리오 범위 확정

**앞차의 이전 GREEN 교차로 선행 통과가 필요한지 검토하여, RED가 실제 지배하는 단일 시나리오의 승인 범위를 확정한다.** 현재 두차량모두정지선앞 배치는 FOLLOW가 먼저제한하므로 그대로RED검증추천불가. 오늘은 [설계메모](docs/M3_COMBINED_RED_PLAN_2026-09-30.md)까지만완료, 새actual/구현승인아님.

---
아래는 과거 next-action이며 현재 실행승인 아님:

# 다음행동 하나 — 2026-09-30

**앞차+신호 제한된 동시 통합 PASS와 정지기준·미검증 범위를 검토한 뒤 관련 변경의 선별 checkpoint 범위를 승인한다.** 이번actual1회완료, 추가actual/튜닝/새기능/commit자동진행없음. [상세](docs/M3_COMBINED_CORRECTED_2026-09-30.md).

---
아래는 당시 next-action 기록:

# 다음 행동 하나 — 2026-09-29

**새 통합 runner의 `apply()`를 기존 `apply_control()` 계약에 맞추고, 첫 정상 control cycle을 실행하는 최소 offline regression으로 검증한다.** 현재 FAIL 소스는 수정하지 않고 보존했다. 이번 actual1회 소진, 추가실행 자동진행 금지. [원인/범위](docs/M3_COMBINED_LEAD_SIGNAL_2026-09-29.md).

---
아래는 과거 next-action이며 현재 승인 아님:

# 다음 행동 — checkpoint 이후

**선별 checkpoint 결과를 확인하고 다음 M3 검증 범위를 결정한다.** 추가actual·튜닝·새기능은 자동진행하지 않는다. [보존 범위/실행법](docs/M3_SIGNAL_CHECKPOINT_2026-09-29.md).

---
아래는 이전 기록이며 과거 next-action은 현재 승인 아님:

# 다음 행동 — 2026-09-29

**제한된 RGB RED stop/GREEN restart actual PASS 결과와 변경 범위를 검토하고, 승인 후 선별 checkpoint한다.** 이번 actual1회 소진, 추가실행/commit/push 자동진행 없음. [근거](docs/M3_SIGNAL_CONTROL_2026-09-29.md).

---
Historical records — 아래 next-action은 현재 승인 아님:

# 다음 행동 — 2026-09-29

**B2B 기반 실제 신호 RGB 및 임시 HSV를 TrafficSignalObservation에 연결하는 최소 RED stop/GREEN restart 준비 범위를 검토한다.** 현재 정지수집·ROI·같은runHSV검증까지 PASS이며 actual closed-loop는 NOT_RUN. 승인 actual1회 소진, 추가실행 자동진행 없음. [근거](docs/M3_SIGNAL_B2B_NATURAL_2026-09-29.md).

---
Historical records — 아래 next-action은 현재 승인 아님:

# 다음 행동 — 2026-09-29

**B2B 기반 known-good Front RGB 경로에 필요한 최소 신호 통합 seam을 검토한다.** 이번 stationary10s actual PASS 구성을 유지하며, SignalRecoveryAdapter의 신호 옵션 OFF를 재현으로 취급하지 않는다. 추가 actual/장소·renderer 탐색은 자동 실행하지 않는다. PID17084 정상종료/ports0, 과거8144 종료완료. [근거](docs/M3_RGB_EMPTY_ROAD_POSITIVE_2026-09-29.md).

---
Historical records — 아래 next-action은 현재 승인이 아님:

# 다음 행동 — 2026-09-29

정상 종료 요청 후 남은 전용 **PID8144의 종료 방식 승인 여부를 결정**한다. 20:55:07 KST 현재 ports2000–2002도8144소유. 강제종료는 이번 승인에서 제외됐으며 실행하지 않았다. 종료/ports해제 전 새서버금지, 이번 actual예산2/2소진. 종료후의 기술 후보는 과거성공empty-road RGB stationary positive control이며 현재자동승인아님. [근거](docs/M3_SIGNAL_ROAD15_CANONICAL_RGB_2026-09-29.md).

---
Historical records — 아래 next-action은 현재 승인이 아님:

# 다음 행동 — 2026-09-28

대체 road15/lane1 route의 canonical s 직렬화 왕복 경계를 offline에서 최소 보완하고 full route preflight를 실행 전 통과시킨다. 이번 actual2회 소진, 추가실행 자동진행 없음. RGB 운용복구/HSV/RED-GREEN closed-loop는 미완료. [근거](docs/M3_SIGNAL_RGB_RECOVERY_RECORD_ONLY_2026-09-28.md).

---
Historical records — 아래 next-action은 현재 승인이 아님:

# 다음 행동 — 2026-09-28

현재 Shipping 패키지에서 active RHI를 입증할 읽기 전용 확인 방법을 확정한다. 이번 attempt는 RHI 미확인으로 prepare 전 BLOCKED; 추가 actual/시험2/Full Shadow 자동 실행 금지. RGB 복구 구성은 아직 실제 검증되지 않았다. [근거](docs/M3_SIGNAL_RGB_RECOVERY_2026-09-28.md).

---
Historical records — 아래 next-action은 당시 기록이며 현재 실행 승인 아님:

# 다음 행동 — 2026-09-28

RGB 생성/render-resource 초기화 경로의 read-only 비교와 다음 단일변수 isolation 범위를 검토한다. 자동 actual/Full Shadow 금지.

---
Historical records:

# 다음 행동 — 2026-09-28

Telemetry offline fix 검토 후 동일조건 RGB spawn/no-listen actual1 재검증 승인 여부 결정. 자동실행 없음.

---
Historical records:

# 다음 행동 — 2026-09-28

Telemetry callable/property normalization과 실제 binding 형태 JSON regression만 최소 수정하는 범위를 검토한다. Actual 자동재시도 금지. [보고서](docs/M3_SIGNAL_RGB_NO_LISTEN_2026-09-28.md).

---
Historical records:

# 다음 행동 — 2026-09-28

RGB-absence PASS를 검토하고 RGB spawn/no-listen 단일변수 isolation의 별도 승인 여부를 결정한다. Full Shadow 자동실행 금지. [보고서](docs/M3_SIGNAL_RGB_ABSENCE_2026-09-28.md).

---
Historical records:

# Signal Shadow03 — 2026-09-28

Shadow03 첫RGB수신경계의 신규RenderThreadcrash 결과를 검토하고 다음 단일변수 isolation 범위를 결정한다. Actual 자동재시도/RED-GREEN제어를 하지 않는다. [report](docs/M3_SIGNAL_SHADOW03_2026-09-28.md).

---
Historical records:

# Signal output ownership — 2026-09-28

Sensor-output ownership fix를 검토하고 동일조건 Full Signal RGB Shadow actual1회 재검증 승인 여부를 결정한다. 자동실행하지 않는다. [report](docs/M3_SIGNAL_OUTPUT_OWNERSHIP_FIX_2026-09-28.md).

---
Historical records:

# Full Signal Shadow 02 — 2026-09-28

Signal harness의 sensor tap 전용 신규 하위디렉터리 분리와 실제 ControlTap 생성 offline regression을 최소 수정안으로 검토한다. 자동 actual 재시도하지 않는다. [report](docs/M3_SIGNAL_SHADOW02_2026-09-28.md).

---
Historical records:

# Signal prepare isolation A — 2026-09-28

Candidate A 결과를 검토하고 settling-follow 생략을 유지한 Full Signal RGB Shadow의 별도1회 승인/범위를 결정한다. 자동실행하지 않는다. [report](docs/M3_SIGNAL_PREPARE03_ISOLATION_A_2026-09-28.md).

---
Historical records:

# Prepare02 actual result — 2026-09-28

새 crash stack과 RPC 경계를 읽기 전용 대조하여 다음 단일변수 prepare 격리안을 결정한다. Actual 재시도/FullShadow는자동실행하지않는다.

---
Historical records:

# Static target structure fix — 2026-09-28

동일조건 prepare-only actual1회 재검증 승인을 검토한다. 이번오프라인수정에서actual재시도는없었다. Full RGB Shadow는아직미준비.

---
Historical records:

# Prepare-only smoke 결과 — 2026-09-28

정적target JSON/native 비교 최소 수정과 round-trip regression 범위를 검토한다. 수정/실제prepare-only 재시도는 이번 실패 후 수행하지 않았다.

---
Historical records:

# Next action — prepare RPC/server failure diagnosis

저장 evidence에서 spectator RPC timeout / server exit3를 진단한다. 재실행·ROI/HSV tuning은 하지 않는다.

---
Previous records preserved:

# 다음 행동 — 단일 신호 Front RGB Shadow 범위 확정

정적route/정지선/lamp ROI와평가용RED·YELLOW·GREEN label image를확보할최소Shadow범위를확정한다. 현재actualclosed-loop는준비미완료이며승인전CARLA실행없음.

---
아래는 이전 기록이다.

# 다음 행동 — Front RGB 신호 최소 오프라인 기반

기존 signal/type/Behavior/Route/RGB 경로를 재사용해 단일 relevant signal의 image-derived state 오프라인 기반을 준비한다. CARLA actual은별도승인전실행하지않는다.

---
이전 기록:

# 다음 행동 — D2 PASS 및 앞차 기능 1차 완료 범위 검토

기존≤0.2m/s 정지기준의 정상FOLLOW hold2.85s PASS를 검토하고 M3 앞차 기능의 제한된 1차 완료 범위를 확정한다. Normal exact0은 미도달이다. 추가튜닝·actual·신호구현을자동시작하지않는다.

---
아래는 이전 기록이다.

# 다음 행동 — retry03 실패와 timing 결과 검토

Early consume이 작동했으나6tick stale로중단된 retry03의 timing 결과를 검토하고 후속변경 여부를 결정한다. Freshness0.25s 유지,추가수정·actual재시도·새기능을자동시작하지않는다.

---
아래는 이전 기록이다.

# 다음 행동 — D2 최소 handoff 수정의 실제 재검증 승인 검토

저장 로그에 근거한 tick 전 완료 결과 소비 수정과 오프라인 결과를 검토하고 동일 D2 actual1회 승인 여부를 결정한다. 성공 보장 없음, freshness0.25s 유지. 자동 재주행·scheduler 변경·새 기능 없음.

---
아래는 이전 기록이다.

# 다음 행동 — D2 실제 관측 전달 지연 원인 검토

저장된 corrected D2 frame1630 RGB 전달 지연과 control-side assembly/소비 및 catch-up 진행 경로를 진단한다. Inclusive0.25s 유지,추가완화·튜닝·actual retry·새기능은 자동 시작하지 않는다. 정상stopped-lead response는NOT_VERIFIED다.

---
아래는 이전 기록이다.

# 다음 행동 — corrected D2 actual1회 승인 검토

Freshness 경계 최소수정 결과를 검토한 뒤 동일시나리오 corrected D2 actual1회 진행 여부를 결정한다. 원FAIL유지,성공보장없음,실제지연은안전ABORT. 추가offline설계·튜닝·재주행을자동시작하지않는다.

---
아래는 이전 기록이다.

# 다음 행동 — D2 freshness 경계와 관측 전달 지연 진단

저장된 D2 frame3226–3231의 callback/publication/control consumption 시점과0.25초 freshness 경계를 읽기 전용으로 진단한다. 새기능·threshold완화·gain튜닝·actual retry는 자동 진행하지 않는다. D2는FAIL/ABORTED로보존하며 기존sustained FOLLOW PASS를유지한다.

---
아래는 이전 기록이다.

# 다음 행동 — 센서 기반 앞차 정지 대응 범위 검토

지속FOLLOW actual1회(연속5.40초) 결과 검토 후 **앞차 정지에 대한 sensor-based 감속·정지 검증의 최소 범위**를 결정한다. 이번 시나리오 종료 정지는 lead-stop Behavior 검증이 아니다. 추가 구현/실행은 아직 하지 않는다. 여러seed/반복 재현성은 M5로 미루며 gain튜닝·추가FOLLOW run을 자동 진행하지 않는다.

---
아래는 이전 기록이다.

# 다음 행동 — FOLLOW 지속·반복검증 범위 결정

기존 gain을 유지한 FOLLOW 지속·반복검증의 최소 범위를 결정한다. 이번 first integration은 PASS지만 FOLLOW37주기뿐이며 자동 추가실행·튜닝하지 않는다.

---
아래는 이전기록이다.

# 다음 행동 — 최소 FOLLOW 연결과 안전 경계

사용자 검토 후 sensor-only LeadVehicleObservation을 기존 FOLLOW에 최소 연결하고 control freshness/loss 안전 경계를 검증한다. 이번 실제 FOLLOW는 NOT_RUN.

---
아래는 이전 기록이다.

# 다음 행동 — 최소support6 corrected B4G 1회 검증

**승인 후 최소Radar support≥6만runtime에연결하고 corrected actual B4G sensor-only lead Shadow를정확히1회검증한다.** Runtime최소연결·회귀·preflight는아직미수행이며이번에는저장79frameoffline비교만했다. 추가coherence/중복제거/lanefilter/FOLLOW를함께넣지않는다. [근거](docs/M3_B4G_MIN_SUPPORT_2026-09-23.md).

---
아래는 완료된 이전 다음 행동이다.

# 다음 행동 — 최소 Radar support/coherence gate 검토

**저장된 B4G evidence에서 minimum Radar support/coherence gate 하나를 검토한다.** Nearhit도기존lane corridor안이므로lane폭축소나추가조건을넣지않았다. 이번gate는아직구현하지않았으며correctedactual/FOLLOW는보류한다. [근거](docs/M3_B4G_POINT_LANE_REPLAY_2026-09-23.md).

---
아래는 완료된 이전 다음 행동이다.

# 다음 행동 — 혼합 Radar 지지 후보 구분 기준 검토

**저장된 frame7289에서 낮은-IoU 후보에 혼입된 Radar 지지를 sensor-only로 구분할 최소 선택 기준 하나를 검토한다.** Duplicate suppression만으로큰gap이상치가해소되지않아corrected actual/FOLLOW는보류한다. [근거](docs/M3_B4G_DUPLICATE_REPLAY_2026-09-23.md).

---
아래는 완료된 이전 다음 행동이다.

# 다음 행동 — sensor-only lead 선택 이상치 검토

**저장된 B4G frame7289의 혼합 Radar 지지를 허용한 후보 선택·route relevance의 최소 보완안을 검토한다.** Actual1회 결과를 보존했으며 자동 수정·재주행은 하지 않는다. FOLLOW closed-loop 진입은 보류한다. [원인과 근거](docs/M3_B4G_SENSOR_ONLY_LEAD_2026-09-23.md).

---
아래는 완료된 이전 다음 행동이다.

# 다음 행동 — LeadVehicleObservation 최소 연결

**GT를 판단 입력에서 제외하고 P10 gap + median relative speed를 LeadVehicleObservation에 최소 연결한다.** 이번 actual79frame 비교는 PASS이나 GT-best bbox는 평가 전용이다. Sensor-only in-path 선택과 source/frame/validity/freshness 경계를 유지한다. 이번 작업에서 FOLLOW 구현·실제 제어·추가run은 하지 않았다. [근거](docs/M3_B4F_ACTUAL_GAP_RELATIVE_SPEED_2026-09-23.md).

---
아래는 완료된 이전 다음 행동이다.

# 다음 행동 — actual relative-speed Shadow 1회 검토

**승인 후 gap=P10 / relative-speed=median으로 actual single-lead relative-speed Shadow 1회를 수행한다.** 같은 frame ego/lead GT velocity 벡터와 ego axis를 평가 전용으로 기록해 순간 종방향 상대속도와 직접 비교한다. 추가 offline milestone·FOLLOW는 시작하지 않는다. [임시 선택과 한계](docs/M3_B4E_RELATIVE_SPEED_2026-09-23.md).

---
아래는 완료된 이전 다음 행동이다.

# 다음 행동 — 저장된 Radar radial velocity의 relative-speed 해석 검토

**P10을임시Shadow후보로두고동일frame Radar radial velocity와GT속도로부호·투영관계를검토한다.** B4Dcorrected8s/79framePASS,minimum이상치보존,P10은production검증아님. 이번에는상대속도변환/FOLLOW/추가actual에착수하지않았다. [근거](docs/M3_B4D_CORRECTED_GAP_2026-09-23.md).

---
아래는완료된이전다음행동이다.

# 다음 행동 — B4D safety supervisor 조건 검토

**추가한6m/s상한이기존정상속도과도응답을차단한harness조건을검토한다.** Actual1회FAIL/45frame부분GT분석보존, 자동수정·재실행·relative-speed/FOLLOW확장없음. [직접원인과근거](docs/M3_B4D_ACTUAL_GAP_2026-09-23.md).

---
아래는이전다음행동기록이다.

# 다음 행동 — same-frame GT gap 기록을 포함한 actual gap Shadow 계획 검토

**평가 전용 same-frame GT bumper gap 기록을 최소 추가하는 actual single-lead gap Shadow 계획을 검토한다.** B4C는79frame의 sensor clearance를 계산했으나 GT0/79여서 temporary estimator를 선정하지 않았다. 추가 historical 복원/복잡한 offline milestone 없이 다음 승인 범위에서 GT와 네 후보 비교를 함께 확보하는 안이다. 이번 작업에서 adapter 수정·actual 실행은 하지 않았다. [근거](docs/M3_B4C_GAP_CALIBRATION_2026-09-23.md).

---
아래는 완료된 이전 다음 행동 기록이다.

# 다음 행동 — 저장된 association point의 최소 gap 추정 방식 검토

**B4B 저장 point를 사용해 lead 거리 대표값 선택과 혼입 처리의 최소 방식을 검토한다.** Actual association은79frame 반복관측PASS지만 lead-matched bbox 내부824점 중822ambiguous이며 depth최대59.8m다. 그대로production gap/FOLLOW에입력하지않는다. 추가CARLA/새confidence/calibration/Behavior를자동진행하지않는다. [결과](docs/M3_B4B_ACTUAL_ASSOCIATION_2026-09-23.md).

---
아래는 완료된 이전 다음 행동 기록이다.

# 다음 행동 — actual single-lead Radar-camera Shadow 1회

**최소 association 결과를 검토한 뒤, 기존 fresh-session single-lead 조건에서 `--association`을 켜 actual Radar-camera Shadow 1회를 수행한다.** 이번 actual은 NOT_RUN이며 자동 실행하지 않는다. 원 Camera frame 대응 Radar point가 실제 vehicle bbox 안에 투영되는지와 UNIQUE/AMBIGUOUS/누락 수를 확인한다. 임시0.10은 association 입력에만 적용하고 raw0.05·제어·센서 조건은 유지한다. 신규36/M3관련552/Windows·WSL각950 PASS. [구현과 근거](docs/M3_B4A_MINIMAL_ASSOCIATION_2026-09-23.md).

---
아래는 완료된 다음 행동 기록이다.

# 다음 행동 — 임시 Shadow confidence 추천 검토

**임시 Shadow confidence threshold0.10 추천을 검토한다.** 저장된single-lead79frame에서세IoU의baseline matchable frame집합을유지하며candidate69.385%감소. Production threshold로확정하지않았고, Radar-camera association은설계/오프라인입력검토자료만확보했다. 자동설정변경·새inference·CARLA·association구현·commit/push·Notion없음. [분석결과](docs/M3_B3B5_DETECTOR_CONFIDENCE_CALIBRATION_2026-09-23.md).

---
아래는 완료된 다음 행동 기록이다.

# 다음 행동 — M3-B3B5 offline confidence calibration

**B3B4 immutable 79frame/4795candidate로 IoU0.3/0.5/0.7별 confidence sweep와 frame-level lead retention을 분석한다.** Temporary Shadow threshold 제안 또는 INSUFFICIENT_EVIDENCE로 구분하며 production threshold는 확정하지 않는다. CARLA/API/새 inference/association/Behavior/Notion은 하지 않는다.

---
아래는 완료된 다음 행동 기록이다.

# 다음 행동 — B3B4 corrected re-audit 검토

**corrected re-audit를 검토하고 B3B4 checkpoint 보존 범위를 결정한다.** Original FAIL 보존 / corrected infrastructure PASS / 새 cleanup actual NOT_RUN을 구분한다. 재주행·추가모델·FP calibration·Radar association·FOLLOW·commit/push·Notion은 자동 진행하지 않는다. [재감사 결과](docs/M3_B3B4_CLEANUP_REAUDIT_2026-09-23.md).

---
아래는 이전 다음 행동 기록으로 보존한다.

# 다음 행동 — B3B4 lead cleanup 판정 의미 검토

**B3B4 원본FAIL과 independent actor0 증거를 검토하고, cached actor-description 조회 대신 생존 상태를 확인하는 cleanup 판정의 최소 offline 보완 범위를 결정한다.** 실제Shadow1회/positive79frame을 확보했으나 전체FAIL은 유지한다. 자동수정·재주행·confidence calibration·Radar association·FOLLOW·추가설치·commit/push·Notion은 진행하지 않는다. [결과와 근거](docs/M3_B3B4_SINGLE_LEAD_SHADOW_2026-09-23.md).

---
아래는 완료/차단 이전의 다음 행동 기록이다.

# 다음 행동 — unified single-lead Shadow runner offline 연결

**B3B3 추천 계약을 검토한 뒤 unified environment preflight + single-lead Shadow runner의 최소 offline 연결을 구현한다.** Perception venv에 carla0.9.16 추가는 설치 계획만 작성했으므로 별도 승인 전 설치하지 않는다. A안/lead exact-ID allowlist/static RGB warm-up/동일frame GT평가/결과writer와8초 관측범위를 먼저 고정한다. Actual single-lead Shadow는 계속NOT_RUN이며 offline 회귀 및 별도 actual 승인 전 CARLA를 실행하지 않는다. [연결 설계와 필수 선행사항](docs/M3_B3B3_SINGLE_LEAD_SHADOW_RUNNER_PREFLIGHT_2026-09-23.md).

---
아래는 B3B3 설계 전의 다음 행동 기록이다.

# 다음 행동 — single-lead detector Shadow actual runner 연결 설계

**A안 기반 single-lead detector Shadow actual runner의 최소 연결·실행 전 계약을 설계하고 승인받는다.** 격리 perception venv의 runner+단일 worker를 우선 추천하며 accepted RGB handoff, warm-up 입력/횟수, drain timeout, bounded retention/persistence, simulation clock publication 및 CARLA 의존성을 먼저 확정한다. 실제 환경 연결·설치·주행은 아직 시작하지 않는다.

B3B2 신규41/관련446/Windows·WSL전체각811 PASS. Actual single-lead vehicle detection Shadow=NOT_RUN. B1의 paired Radar payload는 즉시 제거되므로 향후 association에는 원 Camera frame F에 대응하는 bounded history가 필요하다. 최신 Radar 대체·association/gap/speed/Behavior 구현은 포함하지 않는다. [오프라인 결과와 미결정 사항](docs/M3_B3B2_DETECTOR_SCHEDULER_OFFLINE_2026-09-23.md).

---
아래는 B3B2 구현 전의 다음 행동 기록이다.

# 다음 행동 — single-lead Shadow의 detector 처리 정책 검토

**single-lead Shadow에 사용할 detector 처리 주기와 최신 frame 처리 정책을 승인한다.** 추천 검토안은 warm-up 완료 후 detector10Hz + latest-frame(최신1장만 대기)이며 아직 구현하지 않았다. 단독 stored-image 평균24.200ms/P95 50.042ms/max58.044ms 결과이므로 CARLA 동시20Hz를 보장하지 않는다.

RF-DETR Nano offline benchmark PASS, CUDA/B3A변환22/22·신규22/관련424/Win·WSL770 PASS. Primary candidate는 유지하되 production 확정 아님. collection confidence0.05와 production NOT_DEFINED를 구분하며 positive/negative Shadow calibration이 필요하다. CARLA vehicle detection accuracy NOT_VERIFIED. 이번 이후 설치/actual scene/association/Behavior/스케줄러로 자동 진행하지 않는다. [측정과 위험](docs/M3_B3B1_RFDETR_NANO_BENCHMARK_2026-09-22.md).

---
아래는 B3B1 실행 전의 다음 행동 기록이다.

# 다음 행동 — RF-DETR Nano 설치 범위 검토 및 승인

**Primary RF-DETR Nano와 WSL2 Python3.10 별도 inference 환경의 설치 범위를 검토한다.** 정확한 weights/license/의존성·CUDA 조합·용량·자동다운로드 경계를 확인한 뒤 승인된 설치와 offline smoke로 넘어간다. Fallback은 weights 이용조건 확인을 전제로 한 torchvision SSDLite320이다. [B3B0 비교와 측정 계획](docs/M3_B3B0_DETECTOR_SELECTION_2026-09-22.md).

이번에는 공식 자료 조사·설계만 했다. 설치/weights 다운로드/inference/CARLA/새 테스트0. Actual vehicle detector inference=NOT_IMPLEMENTED/NOT_RUN. Camera20Hz와 detector rate, production confidence/latency 기준은 별도 benchmark 후 결정한다. association/Behavior 자동 진행 없음.

---
아래는 B3B0 후보 선택 전의 다음 행동 기록이다.

# 다음 행동 — 실제 차량 detector 후보 선택을 위한 요구사항 확정

**Lightweight pretrained 차량 detector 후보를 비교하고 하나를 선택하기 위한 요구사항을 확정한다.** 대상 class, 라이선스/의존성, CPU/GPU·허용 지연, 입력크기/원영상 좌표 역변환, 실패/timeout 정책과 평가자료 범위를 먼저 정한다. 이번에는 모델을 선택·설치·다운로드·추론하지 않았다. 실제 confidence threshold는 모델+CARLA lead Shadow 평가 후 정하며 unittest0.5를 production 기준으로 쓰지 않는다.

B3A 신규55/관련369/Windows·WSL전체각748 PASS. Actual vehicle detector inference=NOT_IMPLEMENTED/NOT_RUN이며 Radar association/gap/speed/Behavior/live 연결은 자동 진행하지 않는다. [오프라인 결과와 미결정 사항](docs/M3_B3A_VEHICLE_DETECTION_INTERFACE_OFFLINE_2026-09-22.md).

---
아래는 B3A 착수 전의 다음 행동 기록이다.

# 다음 행동 — 저장된 Front RGB 기반 차량 후보 검출 Shadow 인터페이스

**다음 Perception 단계의 첫 구현 작업은 저장된 Front RGB를 입력으로 하는 최소 차량 후보 검출 Shadow 인터페이스의 오프라인 구현이다.** 착수 시 모델/알고리즘·설치 범위를 먼저 확정한다. 이번 B2D에서는 시작하지 않았으며 Radar association/gap/longitudinal conversion/Behavior를 자동 포함하지 않는다.

B2D 신규39/관련330/Windows·WSL전체각693 PASS. 저장된 실제457 Radar packet으로 startup 전환 정책을 검증했으므로 이를 다시 보기 위한 actual bring-up 반복은 제안하지 않는다. Actual Radar longitudinal relative-speed accuracy=NOT_VERIFIED, live startup boundary 통합=NOT_RUN. [결과와 남은 경계](docs/M3_B2D_RADAR_STARTUP_VALIDITY_2026-09-22.md).

---
아래는 B2D 착수 전의 다음 행동 기록이다.

# 다음 행동 — Radar startup velocity validity 계약 설계

**Radar raw 보존과 velocity-derived observation의 startup validity를 분리하는 오프라인 계약을 설계·검토한다.** B2C에서 첫 packet만 큰 속도인 사실은 확인했지만 위치 초기화 원인은 미확정이다. C안(velocity만 startup-invalid)이 추천 후보이며 N값/해제조건은 아직 정하지 않았다. 추가actual run·필터·detector/association 구현은 시작하지 않는다. [분석 및 후속 정책 비교](docs/M3_B2C_RADAR_VELOCITY_REVIEW_2026-09-22.md).

---
아래는 B2C 분석 전의 다음 행동 기록이다.

# 다음 행동 — 실제 raw Radar velocity 의미 검토

**저장된 첫 packet velocity 과도값과 이후 radial velocity의 부호·좌표 의미를 오프라인으로 검토한다.** actual raw Shadow bring-up은1회PASS했지만 첫 frame의 큰 finite velocity를 포함하여 raw를 longitudinal speed나 Behavior 입력으로 해석하는 단계는 미검증이다. 추가run/필터/association/detector 구현으로 자동 진행하지 않는다. [실제 결과와 남은 경계](docs/M3_B2B_GEOMETRY_BRINGUP_2026-09-22.md).

---
아래는 actual bring-up 전의 다음 작업 기록이다.

# 다음 행동 — 새 Radar 계약 검토 및 actual bring-up1회 승인 여부 결정

**Radar geometry 계약 수정과 오프라인 결과를 검토하여 동일 B2B actual bring-up1회 승인 여부를 결정한다.** 신규23/관련307/Windows·WSL654 PASS지만 실제 Front 수집 완료는 NOT_VERIFIED다. 두 과거 BLOCKED는 유지하며 승인 전 추가 실행·detector/association/Behavior 진행 없음. [수정 계약과 근거](docs/M3_B2B_RADAR_DEPTH_CONTRACT_2026-09-22.md).

---
아래는 계약 수정 전의 다음 작업 기록이다.

# 다음 행동 — Radar depth/range validation contract 의미 검토

**CARLA Radar의 radial depth와 configured range 의미를 검토하여 validation contract의 최소 수정안을 결정한다.** 진단 재실행1회는 static frame14316 depth60.1226119995m > range60m에서 BLOCKED, 실제 제어0회다. raw tuple·PARTIAL을 확보했고 actor/world복원·server exit0을 확인했다. 아직 validator 수정이나 추가 재실행은 진행하지 않는다. [실제 진단 결과](docs/M3_B2B_DIAGNOSTIC_RERUN_2026-09-22.md).

---
아래는 진단 재실행 전의 다음 작업 기록이다.

# 다음 행동 — 동일 B2B 진단 재실행1회 승인 여부 결정

**오프라인 보완 결과를 검토한 뒤 동일 B2B empty-road 진단 재실행1회 승인 여부를 결정한다.** 신규33/Windows·WSL전체631 PASS이나 actual raw collection NOT_VERIFIED. 기존 검사·사양·queue·window 유지로 재차 BLOCKED될 가능성이 있으며, 재발 시 offending field/value를 보존할 준비만 검증했다. 사용자 승인 전 CARLA 실행·detector/association 진행 없음. [복구 보고](docs/M3_B2B_RECOVERY_2026-09-22.md).

---
아래는 B2B-R 오프라인 보완 전의 다음 작업 기록이다.

# 다음 행동 — B2B Radar 거부/종료 실패의 오프라인 보완 범위 검토

**거부된 Radar 값의 원인별 진단과 failed-ingress 종료/후처리 보존 경계를 오프라인으로 보완할 범위를 검토한다.** 첫 실제 시도는 static prepare에서 INVALID_RADAR_DETECTION으로 BLOCKED, 실제 제어0회다. 거부값 세부사항 미기록, collector finish 미완료, final=null 후처리 오류를 보존했다. 코드 수정·재시도·detector/association은 자동 진행하지 않는다. [B2B 결과](docs/M3_B2B_RAW_BRINGUP_2026-09-22.md).

---
아래는 B2B 실제 시도 전의 다음 작업 기록이다.

# 다음 행동 — 첫 actual empty-road Front 센서 수집 운영 계약 검토

**M3-B2A 오프라인 결과를 검토하고, 첫 empty-road Front RGB/Radar bring-up의 운영 계약과 adapter 연결 범위를 확정한다.** mount/spec, count/byte/history/timeout cap, 선택 저장 window·deadline, tick publication, 실제 stop/partial-start cleanup, raw writer·전체 예산 연결이 남았다. 신규66/관련255/Windows·WSL전체575 PASS이며 실제 수집 NOT_RUN, actual timing tolerance NOT_YET_DEFINED다. 실제 actor 생성·CARLA 실행은 아직 시작하지 않는다. [B2A 결과와 미결정 사항](docs/M3_B2A_SENSOR_INGRESS_DRAIN_OFFLINE_2026-09-22.md).

---
아래는 B2A 구현 전의 다음 작업 기록이다.

# 다음 행동 — M3-B2 callback/ingress/drain 오프라인 경계

**B2 연결 사전 계약을 검토한 뒤, callback bridge + bounded ingress + shutdown/drain coordinator의 순수 Python 오프라인 기반을 구현·검증한다.** B1 두 checkpoint는 push 완료. 실제 Front RGB/Radar 수집 NOT_RUN, actual timing tolerance NOT_YET_DEFINED다. 실제 센서 생성·runner 실행은 아직 시작하지 않는다. [B2 설계·남은 운영 결정](docs/M3_B2_ACTUAL_SENSOR_CONNECTION_PREFLIGHT_2026-09-22.md).

---
아래는 B2 사전 계약 검토 전의 다음 작업 기록이다.

# 다음 행동 — M3-B2 실제 Front 센서 연결 사전 계약 검토

**M3-B1 오프라인 결과를 검토한 뒤, M3-B2 Front RGB/Radar actual attachment의 장착·수집/저장 window·callback/drain 종료 순서를 확정한다.** 신규61/관련255/Windows·WSL전체509 PASS이며 실제 센서 수집/인지 NOT_RUN, 실제 timing tolerance NOT_YET_DEFINED다. B0와 B1 결과는 사용자 승인되었으며 B1 코드·문서 checkpoint를 분리 보존한다. [B1 결과 및 남은 결정](docs/M3_B1_SHADOW_COLLECTOR_OFFLINE_2026-09-22.md). 아직 actor 생성이나 실제 CARLA 실행을 시작하지 않는다.

---
아래는 B1 구현 전의 다음 작업 기록이다.

# 다음 행동 — M3-B 전방 Shadow raw collector 오프라인 기반

**M3-B0 추천 설계를 검토한 뒤, Front RGB/Radar raw packet·정적 장착 metadata·원 frame/timestamp를 보존하는 독립 Shadow collector의 오프라인 기반을 구현한다.** 아직 구현/actor 추가는 시작하지 않았다. 기존 M2 current-frame 수집기와 Camera history를 분리하고 bounded queue·capture window·원본/평가 경계를 먼저 다룬다. mount/spec은 조건부 추천, 실제 Camera/Radar tolerance는 NOT_YET_DEFINED다. [B0 설계와 미결정 항목](docs/M3_B0_FRONT_SENSOR_SHADOW_DESIGN_2026-09-22.md).

---
아래는 B0 설계 검토 전의 다음 작업 기록이다.

# 다음 행동 — M3-B 전방 Shadow 계약 검토

**M3-A 결과를 검토한 뒤, M3-B Front RGB + Front Radar Shadow의 입력·기록·평가 계약을 확정한다.** M3-A 신규50/관련187/Windows·WSL전체448 PASS이며 실제 RGB/Radar Perception은 NOT_RUN / NOT_IMPLEMENTED다. 센서 장착/coverage, 필수 source, association/geometry, callback 시간 처리와 Shadow 지표를 먼저 정한다. 실제 센서·CARLA·모델 설치는 아직 진행하지 않는다. [오프라인 결과와 미결정 항목](docs/M3_A_OFFLINE_2026-09-21.md).

---
아래는 M3-A 구현 전의 다음 작업 기록이다.

# 다음 행동 — M3-A 관측 계약의 오프라인 기반 (설계 변경 후, 구현 승인 전)

**다음 실제 구현 작업 하나: M3-A의 lane-relative Observation/WorldState 계약과 부재·실패·시간·출처·앞뒤 간격/속도 부호의 오프라인 테스트 기반을 구현한다.** 이번에는 [RGB + Multi-Radar / Route-driven lane-change 설계](docs/M3_SCOPE_MULTI_RADAR_2026-09-21.md)만 갱신했으며 실제 구현은 후속 승인 전이다. 센서 생성·모델 설치·CARLA·M3-B 이후 실행을 먼저 시작하지 않는다. M2 COMPLETE 및 Town04 mild curve 실제1회 PASS는 유지한다.

---
아래는 직전 설계 검토 시점의 기록이다.

# 다음 행동 — M3 최소 범위 설계 검토 (curve checkpoint 후)

**M3 신호·전방차량 Perception/Behavior 최소 범위 설계.** 이번 작업은 승인된 curve 코드/결과 checkpoint 보존까지만 수행했다. M2 COMPLETE 유지, Town04 완만한 곡선 실제1회 PASS. M3 구현·추가curve/N1/roundabout 실행은 시작하지 않는다. [checkpoint](docs/CURVE_CHECKPOINT_2026-09-21.md).

---
아래는 작성 당시의 다음 작업 기록이다.

# 다음 행동 — 별도 Curve Smoke 실제1회 PASS 검토 (2026-09-21)

**Town04 단일 곡선 PASS 결과와 canonical preflight 변경사항을 검토한다.** [결과](docs/CURVE_SMOKE_RETRY_2026-09-21.md). M2 COMPLETE 유지. 기존 Controller/Route tuning 없이 실제1회 PASS했으며 추가curve/N1/M3/commit/push는 자동 진행하지 않는다.

---
아래는 당시 다음 작업 기록으로 보존한다.

# 다음 행동 — 별도 Curve Smoke 준비 실패 검토 (2026-09-21)

**Town04 차로 중심선의 CARLA 왕복조회와 기존 0.15m 준비 검사 불일치 결과를 검토한다.** 자동 수정·재시도는 하지 않는다. M2 COMPLETE는 유지하며 Controller/Route tuning이 필요하다는 주행 증거는 없다. [결과](docs/CURVE_SMOKE_RESULT_2026-09-21.md).

---
아래 M3 계획은 유지하되 이번 별도 시험 결과 검토를 먼저 한다.

# 다음 작업 — M3 설계 검토 (2026-09-21)

**M3 신호·전방차량 Perception/Behavior 최소 범위 설계.**

M2는 사용자 승인으로 현재 정의 범위 COMPLETE다. 이번에는 기록·checkpoint만 마감하며 Camera/LiDAR 구현이나 CARLA 주행을 시작하지 않는다. 선택확장을 M2 필수시험으로 다시 늘리지 않는다. [M2 공식 요약](docs/M2_COMPLETE_2026-09-21.md).

---
아래는 당시 다음 작업 기록이며 소급 변경하지 않는다.

# 다음 행동 — M2 최종 완료 여부 검토 (2026-09-21)

**C6 결과를 검토하고 현재 정의 범위에서 M2 최종 완료 여부를 결정한다.**

[검증 보고](docs/M2_C6_SENSOR_LOSS_2026-09-21.md): 실제 GNSS packet loss→INVALID/ABORT 및 live final capture accounting PASS. runtime ABORTED와 시험 PASS를 구분한다. 전용 서버는 종료됐다. 추가 실험·M3·commit/push·Notion을 자동 진행하지 않는다. 별도 Ctrl+C는NOT_RUN/optional,N1편차optional,곡선범위밖이라는 최신 사용자 결정을 적용하며 아래 과거 제안은 보존한다.

---
아래는 당시 다음 작업 기록으로 보존한다.

# 다음 행동 — M2 완료 기준 검토 (2026-09-21)

**M2 완료 기준 검토 및 추가 검증 필요 여부 결정.**

C5 세 seed 3/3 PASS와 최초 audit FAIL 이력은 보존한다. 새 live final capture counter의 실제 CARLA 검증은 NOT_RUN이다. 센서 이상 시 안전 중단, Ctrl+C/lifecycle, 새 counter 검증의 필요 범위를 우선 검토하고 N1 편차·곡선을 임의로 필수화하지 않는다. 이는 검토 후보이며 실제 시험 승인이 아니다. [checkpoint 및 후보 분류](docs/M2_C5_CHECKPOINT_2026-09-21.md).

---
아래는 당시 다음 작업 기록으로 보존한다.

# 다음 행동 — C5 완료 기준점 범위 검토

**C5 final-capture 재감사와 세 seed 3/3 PASS 결과를 검토한 뒤, checkpoint에 포함할 코드·테스트·경량 증거 범위를 결정한다.**

원본 R3 runtime PASS / 최초 audit FAIL / corrected re-audit PASS를 함께 보존한다. 새 final counter는 offline 검증357/357까지이며 실제 CARLA NOT_RUN. 자동 commit/push·추가 주행·Notion 수정은 하지 않는다. [보고서](docs/M2_C5_FINAL_CAPTURE_REAUDIT_2026-09-17.md).

---
아래는 당시 기록을 보존한다.

# 다음 행동 — R3 final-drain 감사 의미 검토

**R3 종료 frame의 정상 PNG와 `capture_bytes` 차이를 검토하고, cycle/final byte 집계와 final-drain 판정의 최소 보완 범위를 정한다. 실제 재주행하지 않는다.**

R3 runtime PASS / 사후 감사 FAIL 원본을 유지하며 전체 C5 3/3 확정은 보류한다. 상세: [R3 보고서](docs/M2_C5_R3_ISOLATED_2026-09-17.md). 전용 서버는 정상 종료됐다. 자동 수정·주행·commit/push·Notion은 하지 않는다.

---
아래는 당시 기록을 보존한다.

# 다음 행동 — C5 서버 상태 읽기 전용 진단

C4 종료false/null과 C5 두 차례 준비true/.05의 차이를 기존 기록·프로세스 정보로 읽기 전용 진단한다. 설정 덮어쓰기나 R2 재시도는 하지 않는다. 15:35 재확인에서도 조건은 미해소다.

---
아래는 당시 기록을 보존한다.

# C5 재개 전 읽기 전용 상태 변화 확인 — 2026-09-17

C4 종료false/null과 C5 준비true/.05 사이 world settings 변경 원인을 읽기 전용으로 확인한다. 원인·소유상태 검토 전 설정 덮어쓰기나 R2 재시도는 하지 않는다.

---
아래는 당시 기록을 보존한다.

# C5 N1 서로 다른 seed 반복검증 — 2026-09-17

checkpoint 보존 후 R2 seed3042를 1회 실행하고, 모든 기준 PASS 시에만 R3 seed4042를 1회 실행한다. 추가 시험은 하지 않는다.

---
아래는 당시 기록을 보존한다.

# 다음 시작 행동 — N1 첫 실행 결과 검토 (2026-09-17)

**N1 첫 실행 결과와 명령 변동·정지 추정 속도 흔들림을 검토하고 반복검증 범위를 결정한다. 자동 추가 주행은 하지 않는다.**

docs/M2_C4_N1_FIRST_RUN_2026-09-17.md를 먼저 읽는다. 요청된 N1 주행 기준 PASS,별도 보조audit FAIL은 승인된 profile 코드 변경을 과거 원본보호로 비교한 범위 문제로 확인했다. 원본audit과독립검토를함께보존한다. N1반복·편차·N2·fault·Ctrl+C는미실행,새변경/결과는미commit·미push다.

---
아래는당시다음행동을그대로보존한다.

# 다음 기술 작업 — N1 단일 센서 폐루프 검증 (2026-09-17)

**N1 synthetic noise 조건에서 정상 offset0 sensor closed-loop 1회. 현재 NOT_RUN.**

C2 N0 정상3/3 및 C3 ±0.5m2/2 중간 milestone은 보존했다. 현재 M2 실행 진입점/Entry 검사/센서 adapter는 N0 고정이므로,N1 실행 전 최소 연결 변경 범위·고정profile/seed·회귀·중단 조건을 검토한다. 기존 N0 명령에 없는 CLI 인자를 추가한 것처럼 안내하거나 N1 시험으로 부르지 않는다. 이번 문서 정리에서 N1 구현·실행은 하지 않았다.

팀원은 [README](README.md) → [START_HERE](docs/00_START_HERE.md) → [구조](docs/01_PROJECT_OVERVIEW.md) → [발전 과정](docs/02_PROGRESS_TIMELINE.md) → [현재 상태](docs/03_CURRENT_STATUS.md)를 먼저 읽는다.

---
아래는 당시 다음 행동을 그대로 보존한다.

# 다음 시작 행동 — C3 편차 복구 결과 검토 (2026-09-17)

**C3 ±0.5m 2/2 결과를 검토하고 N1 진입 전 위험과 다음 검증 범위를 결정한다. 승인 없는 추가 실제 주행은 하지 않는다.**

docs/M2_C3_N0_OFFSET_VALIDATION_2026-09-17.md를 확인한다. C2 checkpoint1940813 push완료,C3 최소 offset 연결·테스트·결과는 미commit. N0 좌우 각각1회PASS이며 M2전체 완료가 아니다. N1 잡음·heading robustness·실제 fault/Ctrl+C·곡선 위험이 남아 있다.

---
아래는 당시 다음 행동을 그대로 보존한다.

# 다음 시작 행동 — N0 3/3 결과 검토 (2026-09-17)

**N0 3/3 결과를 검토하고 다음 센서 폐루프 검증 범위 하나를 결정한다. 자동 추가 주행은 하지 않는다.**

기존retry02 + R2/R3 각각1회 모두PASS. 동일checkpoint77c3523,조건/코드불변. Sensor/GT각1.0000000149011612초,세run저장·cleanup·복원PASS. 이번결과미commit/미push. 센서폐루프±편차/N1/fault/Ctrl+C/곡선은미검증이다. docs/M2_C2_N0_REPEATED_VALIDATION_2026-09-17.md부터검토한다.

---
아래는 당시 다음 행동을 그대로 보존한다.

# 다음 시작 행동 — retry02 결과 검토 (2026-09-17)

**retry02 결과를 검토하고 동일 N0 조건 반복 검증의 범위를 결정한다. 자동 추가 주행은 하지 않는다.**

checkpoint77c3523push완료,actualretry02한번RETRY_PASS. sensor/GT각1.0000000149011612s,427cycle,PNG223,저장·cleanup·복원PASS. 새결과는미commit/미push. 동일코드반복/N1/편차/Ctrl+C/fault확장NOT_RUN. docs/M2_C1_RETRY02_2026-09-17.md부터확인한다.

---
아래는 당시 다음 행동을 그대로 보존한다.

# 다음 시작 행동 — elapsed-time 통합 결과 검토 (2026-09-17)

**elapsed-time 통합 결과를 검토한 뒤 동일 N0 조건의 실제 C1 retry 1회 범위를 승인한다. 승인 전 실제 주행은 하지 않는다.**

sensor/GT 독립 elapsed≥1초 연결 및 Windows/WSL322/322 PASS. retry01은20샘플·0.950000014초이므로 새 기준 FAIL, 원본 보존. 새 코드의 실제 추가 cycle/촬영 종료/정리·복원은 미실행. 기존 서버 감시 로그에 종료 관측이 추가됐으므로 승인된 실제 retry 전 서버 준비 상태 확인도 필요하다. docs/M2_C1_STOP_DURATION_INTEGRATION_2026-09-17.md 참조.

---
아래는 당시 다음 행동을 그대로 보존한다.

# 다음 시작 행동 — elapsed-time 후보 연결 범위 검토 (2026-09-17)

**elapsed-time 후보를 M2-C의 센서 종료 및 독립 GT 평가에 연결하는 최소 변경 범위를 검토한다. 실제 재주행은 아직 하지 않는다.**

수치 비교/StopDuration 후보/후처리/Windows·WSL310개 검증은 PASS. 기존 live 종료는 아직20샘플 기준이다. 연결 시 센서 timestamp 차이≥1.0s, 조건 이탈 reset, sample count 진단, GT 타이머 분리를 유지할 것. M1 과거 결과/평가를 변경하지 않는다. retry01은0.950000014s로 연속1초 PASS로 올릴 수 없으며 후속 raw도 없다. 이번 단계의 새 actual run은0회다. docs/M2_C1_VALIDATION_SEMANTICS_2026-09-17.md 참조.

---
아래는 당시 다음 행동을 그대로 보존한다.

# 다음 시작 행동 — retry 사후 판정 검토 (2026-09-17)

**사후 수치 비교 오류와20주기정지/연속1초실측의 판정 차이를 검토한다. 추가 주행이나 코드 수정은 아직 수행하지 않는다.**

retry01 실제 주행은 raw FIRST_RUN_PASS/exit0이나 보조 분석의 exact float 비교 오류와 연속1초 실측 미확인으로 종합 검증은 미완료다. 수치 차이는 최대2.78e-16, 기존 판정 항목은 동일. 기존20cycle 계약은 통과했고 정지 샘플 timestamp span은0.95s다. 기준을 임의 변경하거나 FAIL 원본을 덮어쓰지 않는다. docs/M2_C1_RETRY01_2026-09-17.md 및 retry-assessment.json을 먼저 검토할 것. 실제 추가 retry/반복/±편차/N1/fault는 NOT_RUN.

---
아래는 당시 다음 행동을 그대로 보존한다.

# 다음 시작 행동 — recovery 검토 후 동일 N0 retry (2026-09-17 최종 후속)

**M2-C1 최초 FAIL의 termination/evidence 복구 결과를 검토한 뒤, 동일 N0 조건의 C1 retry 1회를 수행한다.**

이번 작업에서 실제 retry는 NOT_RUN. probe/recovery8개/Windows290개/WSL290개 모두 PASS하고 원본472파일 해시가 일치했다. 실제 재주행은 별도 승인 후 진행하며, 실제 촬영 callback queue drain·종료/cleanup·복원·최상위 저장을 확인해야 한다. 오프라인 PNG 예산 확인은 원본의 종료 프레임까지인223장에 대한 분석이며 실제 새 촬영 결과가 아니다. 상세는 recovery 보고서 최종 후속 절과 results/m2/m2c1-recovery-20260917-03/recovery-result.json.

---
아래는 당시 다음 행동을 그대로 보존한다.

# 다음 시작 행동 — 추가 replay 검증 보조 코드 확인 (2026-09-17 후속)

**추가 replay 보조 검증의 직렬화 비교 오류와 미검증 assertion부터 재개한다. 실제 C1 retry는 아직 수행하지 않는다.**

기존5실패/recovery8개/Windows290개/WSL290개는 모두 PASS. 기본 raw replay도 PASS했다. 추가 offline-isolation-probe.py의35행에서 메모리 tuple과 JSON list를 직접 비교해 중단됐다. 실행 코드의 실패로 단정하지 않으며 촬영 종료·top-level persistence의 뒤따르는 probe 확인은 미완료다. 보조 비교만 검토한 뒤 별도 output으로 미검증 항목을 확인할 것. 현재 원본472개 해시 일치, production 코드 불변. 상세는 recovery 보고서 후속 절을 참조한다.

---
아래는 당시 다음 행동을 그대로 보존한다.

# 다음 시작 행동 — recovery 미완료 지점 재개 (2026-09-17 종료 인계)

**현재 recovery 실패/미검증 지점부터 재개한다. 실제 C1 retry는 아직 수행하지 않는다.**

먼저 새 Windows 회귀5실패(종점 경계 target의 정확한0 기대1건, JSON tuple/list 비교4건)를 검토한다. 오늘은 자동 수정/재시험을 하지 않았다. WSL 전체 회귀와 최초 C1 raw offline replay는 아직 NOT_RUN이다. 모든 기준·기존 실패원본을 유지한다.

상세: docs/M2_C1_RECOVERY_2026-09-17.md. 실제 CARLA 재시도·N1/N2·튜닝으로 넘어가지 않는다.

---
아래는 당시 다음 행동을 보존한다.

# 다음 행동 — C1 최초 실패의 최소 수정안 검토 (2026-09-17)

실제 시험1회는 FAIL이며 자동 수정/재시도를 하지 않았다. C0 센서 Controller는 종점 정지했지만 새 C1 종료·기록 경로의 projection hint 누락으로 종료하지 못했다. 촬영예산 초과와 사후 SIGINT의 outer결과 저장 누락도 보존한다.

**다음 작업1개:** 센서 종료/실제 target 로그에 순차 hint를 공유하고 GT평가에는 독립 hint를 유지하는 최소 변경안과 사후 검사 중단에도 결과 저장을 보장하는 회귀 시험안을 검토한다. 현재 코드를 즉시 바꾸거나 CARLA 재실행하지 않는다.

다음 작업 시작 문장: “C1 첫 실패 원본을 기준으로 projection hint와 사후 결과 저장의 최소 수정안·다중 구간 회귀 시험안을 정리해 줘. 아직 실제 주행은 하지 마.”

---
아래는 과거 다음 행동을 보존한다.

# 현재 다음 행동 — M2-C0 최종 WSL 회귀 확인 (2026-09-17)

**다음 작업1개:** 승인서비스가 사용 가능할 때 현재 코드를 변경하지 않고 WSL 전체268개 회귀만 실행한다. 최종 Windows268 PASS, WSL은 직전267 PASS이며 마지막 요약 명칭 보완+신규1개를 포함한 실행은 capacity 차단으로 NOT_RUN이다.

그 후 실제 sensor closed-loop 승인 범위를 따로 검토한다. C0는 후보 명령과 ABORT latch 구현만 끝났고 CARLA adapter 접합·실제 제동/정리·완주 검증은 아직 없다. 최초 실제 조건 N0만 허용하며 N1은 N0 반복 검증 후 별도 승인, N2는 제외한다. 고정 Entry/Completion 숫자와 M1 Controller/Route는 유지한다.

다음 작업 시작 문장: “M2-C0 현재 코드를 변경하지 말고, 승인서비스로 차단됐던 WSL 전체268개 오프라인 회귀만 재개해 줘. CARLA 접속·주행·commit/push는 하지 마.”

---
아래는 이전 시점의 다음 행동을 보존한다.

# 현재 다음 행동 — M2-C 조건부 진입 준비 검토 (2026-09-17 M2-B2 후속)

**다음 작업1개:** [M2-B2 CONDITIONAL 보고](docs/M2_B2_ROBUSTNESS_2026-09-17.md)를 기준으로 **2D speed baseline 선택 및 READY/invalid/abort를 강제하는 M2-C 최소 진입점 변경안**을 검토한다. 현재3D provider와 기존M1 경로를 무단 변경하거나 센서 폐루프를 시작하지 않는다.

N0/N1 holdout은 사후2D 기준PASS이나 실제2D provider 미구현, 첫invalid 제동/ABORT 실제 미검증이다. N2는 현 단순 차분으로 NO-GO. `config/m2_entry_gates_v1.json` 고정값은 유지하며 Entry와 실제 Completion을 혼동하지 않는다. 센서제어 실제 시험은 후속 승인 범위에서만 수행한다.

Git 기준점은 M2-B `0d1e94d`(push완료). 이번B2 source/test/docs/config와 기존unrelated 변경은 모두 로컬에 보존되어 있다. 다음 commit은 B2 범위 별도검토가 필요하다.

다음 작업 시작 문장: “M2-B2의 고정 Gate와 CONDITIONAL 결과를 기준으로 2D baseline 및 M2-C READY/invalid/abort 진입점의 최소 변경안을 정리해 줘. 아직 실제 센서 폐루프는 실행하지 마.”

---
아래는 이전 시점의 다음 행동을 보존한다.

# 현재 다음 행동 — M2-C 진입 전 성능 Gate·운영조건 결정 (2026-09-16 M2-B 후속)

**다음 작업1개:** [M2-B 실제 Shadow 보고](docs/M2_B_SHADOW_2026-09-16.md)의 무잡음 위치·속도·heading·시간 분포와 감속 max오차를 검토해 M2-C Performance Gate, 센서노이즈/속도정의, 별도검증 데이터·중단조건을 결정한다. 아직 sensor-derived EgoState로 제어하지 않는다.

정상 Shadow1회는 기존 M1 GT가 제어한 결과다. M2-B 완료를 센서 자율주행 완료로 쓰지 않는다. 3D/2D baseline은 자동변경하지 않았고 실제 허용수치·반복수도 미정이다. 결정 후 폐루프 최종 시험 전에 freeze하고 개발용Shadow자료와 다른 데이터로 검증한다. M2-C의 명시적 Route+fixed target 경로, READY전제어금지, 오류중단, GT감독 개입시ABORTED 구분을 계획에 포함한다.

이번 M2-B 새 변경사항은 로컬에만 있고 commit/push하지 않았다. 기준점 main은 M2-A `9e6b800`이며 기존M1결과/과거진단/실패기록을 유지한다.

다음 작업 시작 문장: “M2-B Shadow 실측을 기준으로 M2-C의 성능 Gate와 센서 운영조건·독립 검증 범위를 제안해 줘. 아직 센서 폐루프 주행은 하지 마.”

---
아래는 이전 시점의 다음 행동을 그대로 보존한다.

# 현재 다음 행동 — M2-A 이후 최초 실제 입력 검증 범위 정리 (2026-09-16 후속)

**다음 작업 1개:** [M2-A 결과](docs/M2_A_OFFLINE_2026-09-16.md)를 기준으로 정적 지도 API의 좌표 변환 교차검증과 첫 GNSS/IMU capture/Shadow 준비안을 정리한다. M2-A에서 실제 CARLA 센서를 실행하거나 폐루프를 시작하지 않았다.

준비안에는 설치된 map의 정적 georeference/고정 좌표 검증, timestamp/frame 주기와 장착 조건, READY 이전 제어 금지, sensor/GT 기록 분리, 운영 timing 값과 종료/정리 범위를 포함한다. 성능 임계값은 첫 Shadow 분석 후 최종 시험 전에 freeze하며 동일 개발 데이터를 최종 합격 증거로 쓰지 않는다. 반복 수는 아직 미정이다.

다음 작업 시작 문장: “M2-A 오프라인 PASS를 기준으로 정적 지도 변환 확인과 첫 센서 capture/Shadow의 최소 실행 범위를 정리해 줘. 실제 실행은 아직 하지 마.”

---
## 아래는 M2 범위 확정 전 다음 행동


# 현재 다음 행동 — M2 센서 입력 계약 및 최소 검증 기준 확정 (2026-09-16)

**가장 가까운 작업 1개:** [M2 센서 계약 초안](docs/M2_SENSOR_CONTRACT_PLAN.md)을 검토해, 최소 센서 구성·GT/지도 허용 경계·시간/좌표 계약·측정 지표와 합격 기준을 확정한다. 센서 설치나 코드 구현부터 시작하지 않는다.

다음 설계 검토에서 결정할 내용:

1. 현재 EgoState의 위치·속도·방향과 향후 신호/앞차 관측에 필요한 센서 정보. GNSS+IMU, RGB, LiDAR를 후보로 비교하되 조합과 도입 순서는 아직 선택하지 않는다.
2. 정적 Route/지도·좌표 기준·초기 정렬의 허용 범위와 동적 GT의 평가 전용 경계.
3. 측정 시각/frame/source/validity와 파생 상태 출처, 지연·누락·역순 입력·대상 없음 처리. 현재 Controller 계약을 임의 완화하지 않는다.
4. 센서 원시값 확보 → 정답과 독립 비교 → 최소 센서 기반 폐루프 검증의 완료 조건. 오차·지연·반복 횟수는 근거를 갖춰 사전에 정한다.
5. 실제 시험 전 안전한 중단·자기 actor 정리·복원·기록과 단일 tick 주체 확인. 향후 구현·시험은 그 범위를 정한 후 진행한다.

설계 결과물은 계약 결정표와 최소 검증 기준이다. 현재 문서의 필드 이름·알고리즘·10회 반복 예시는 구현 승인이나 최종 요구사항이 아니다.

보존할 기준: M0/M1 사실·실패 기록·known-good 커밋·현재 Controller/Route/평가와 합격 수치. M1 재실행이나 ROS2 선행 설치를 이번 다음 행동에 포함하지 않는다.

새 단계 순서는 [M2~M5 로드맵](docs/ROADMAP_SENSOR_FIRST_2026-09-16.md)을 따른다. 아래는 면담 전의 다음 행동 기록이다.

---

# 2026-09-15까지의 다음 행동 — 과거 원문 보존


# 현재 다음 행동 — 조교님께 M1 결과와 범위 확인 (2026-09-15)

[최종 검증 보고](docs/M1_FINAL_VALIDATION_2026-09-15.md)와 [발표 자료](docs/evidence/m1-final-2026-09-15/README.md)를 조교님께 보여 주고, 다음 통합 우선순위를 확인한다.

M1 정의 범위 검증 완료: 정상3/3·초기 ±0.5m 편차2/2·실제 Ctrl+C1/1 PASS. Town02 약90m 거의 직선 경로·20km/h·Ground Truth·capture=true 범위이며 전체 자율주행 프로젝트 완료가 아니다. 곡선·신호·앞차·ROS2·OpenSCENARIO는 미검증이다.

## 다음 작업 시작 문장
“보존한 M1 결과와 한계를 기준으로 조교님 논의 내용을 정리하고 다음 단계의 최소 범위를 제안해 줘. 구현·설치는 아직 시작하지 마.”

아래는 당시 계획이며 완료된 ±편차/Ctrl+C를 자동 재실행하지 않는다.

# 지금 할 행동 — Ctrl+C 보완 결과 검토 후 수동 실제 재시험 준비

docs/M1_CTRLC_CAPTURE_FIX_2026-09-15.md의 신규19/19·전체85/85 오프라인 PASS와 변경 범위를 확인한다. 실제 재시험은 아직 하지 않았다. 다음 최소 작업은 새 output을 사용하는 수동 Ctrl+C 명령·절차 준비다. 기존 manual-20260915-ctrlc-01 FAIL과 모든 증거를 보존하며 자동 재실행하지 않는다. 정상3/3·양방향 편차의 기존 성공을 새 코드의 실제 검증으로 소급하지 않는다.

다음 작업 시작 문장: “Ctrl+C 촬영 일관성 보완의 오프라인 PASS 결과를 바탕으로 수동 실제 재시험 명령과 절차만 정리해 줘. CARLA 직접 실행·코드 수정·commit/push는 하지 마.”

# 과거 행동 — 승인 검토 서비스 복구 후 -0.5m 시험 재개

17:38 후속: 서버읽기준비는PASS했지만주행명령의승인검토가용량오류로차단됐다. 실제주행0/NOT_RUN. 이번initial JSON은과거관측으로보존하며다음재개시새현재관측파일명으로검사한다. 같은요청내추가시도없음.

사용자 승인된 -0.5m 시험은 서버 읽기 명령 실행 전에 자동 승인 검토 서비스 모델 용량 오류로 차단됐다. 코드/설정 불변 확인은 완료, 실제 서버조회/주행은 NOT_RUN이다. 서비스 복구 후 같은 범위로 재개하며 검사 우회·강제설정·Ctrl+C 자동 진행은 하지 않는다. 이번에는 재시도 없이 중지했다. 상세 docs/M1_OFFSET_MINUS05_PREPARATION_BLOCKED_2026-09-15.md.

# 과거 행동 — -0.5m 초기 편차1회 범위 확인

+0.5m 시험은 현재코드로1회PASS(1.75초내영역진입,19.35초유지,완주/기존기준충족)했다. 다음 후보는 동일20km/h/경로/capture=true에서 -0.5m편차1회다. 이번승인은+0.5m뿐이므로 추가시험하지않았다. 내부기준과기존합격수치를유지한다. 상세 docs/M1_OFFSET_PLUS05_2026-09-15_RESULT.md. 이후실제Ctrl+C/최종증거마감이남는다.

# 과거 행동 — +0.5m 초기 편차1회 범위 확인

N1/N2/N3 정상3/3이 동일 코드·기존 합격 기준을 충족했다. 다음 후보는 기존 경로/20km/h/capture=true를 유지한 +0.5m 편차1회다. 내부 기준은5초이내 횡오차≤0.25m 진입 및1초유지, 완주와 기존 속도·종점·충돌·정리 기준도 충족하는 것이다. 이번 승인은 N3뿐이므로 편차시험은 실행하지 않았다. 이후 -0.5m/실제Ctrl+C/증거마감이 남아 M1전체미완료다. 상세 docs/M1_N3_2026-09-15_RESULT.md.

# 과거 행동 — 동일 코드·조건 N3 정상1회

N2 새 서버 재시도 PASS로 정상2/3 완료. 다음 후보는 동일 코드/20km/h/기존경로/편차0/capture=true N3 정상1회다. 실행 전 서버 실제 설정을 확인하고 예상과 다르면 강제 적용/재시도 없이 중지한다. 이번에는 N2만 수행하여 N3는 NOT_RUN이다. 이전 N1~N2 사이 설정 변화 원인은 별도 미확정으로 보존하며, PID23936 종료는 사용자 직접 종료로 정정했다. 상세 docs/M1_N2_RETRY1_2026-09-15_RESULT.md.

# 과거 행동 — 설정 변화 구간의 다른 실행·서버 종료 경위 확인

읽기 진단으로 N1 종료 false/N2 시작 true는 확인했으나 변경 주체는 미확정이다. 현재는 서버 종료 기록과 API timeout으로 실제 settings도 읽지 못한다. 다음은 N1~N2 사이 다른 CARLA 실행/지도 조작 및 이후 서버 종료 경위를 확인해 단독 사용 상태를 확정하는 일이다. 코드나 설정을 임의로 고치거나 N2를 재시도하지 않는다. 상세 docs/M1_N2_SETTINGS_DIAGNOSIS_2026-09-15.md.

# 과거 행동 — N2 준비 당시 서버 설정 차이의 읽기 전용 진단

N2는 Town02 확인 후 서버 synchronous_mode=true로 기존 준비 검사에서 차단되었다. N1 종료 시 false였던 설정이 달라진 원인은 미확정이며 Controller/Route 주행 실패가 아니다. 코드/설정 변경이나 재실행 대신 기존 기록으로 변경 원인부터 확인하는 것이 다음 후보다. 이번에는 실패 후 중지했고 진단/복구/재시도를 더 하지 않았다. 상세 docs/M1_N2_2026-09-15_RESULT.md.

다음 작업 시작 문장: “N1 종료 후 N2 준비까지 서버 설정이 바뀐 원인을 기존 기록으로 읽기 전용 진단해 줘. 코드·설정 변경과 CARLA 재실행은 하지 마.”

# 과거 행동 — 동일 조건 N2 정상 1회

N1 final-20260915-N1이 촬영/저장/정리/복원까지 PASS했다. 현재 정상1/3 PASS이며 M1 전체 완료가 아니다. 다음 후보는 코드·경로·20km/h·편차0·capture=true를 유지한 N2 정상1회다. 이번에는 N1만 승인되어 N2는 실행하지 않았다. 이후 N3 → ±0.5m 각1회 → 실제 Ctrl+C 및 증거 마감을 순차 검증하며 실패하면 이후 시험을 중지한다. 상세 docs/M1_N1_2026-09-15_RESULT.md.

다음 작업 시작 문장: “N1 PASS 코드와 촬영 조건을 유지하고 N2 정상 주행 1회만 수행해 줘. 실패 시 수정이나 재시도 없이 중지해 줘.”

# 과거 행동 — 오프라인 66/66 PASS 기준 N1 재개 범위 확인

테스트 stat 대역만 보완하여 단독1/1 및 관련66/66 PASS. production code/평가/합격 기준 변경 없음. 이번 승인에는 CARLA/N1 실행이 없으므로 실제 검증은 시작하지 않았다. 다음은 현재 고정 코드로 최종 정상 N1의 승인 범위를 확인하는 일이다. 상세 docs/M1_FINAL_ENTRY_OFFLINE_2026-09-15.md 후속 절 참조.

# 과거 행동 — 오프라인 용량 초과 테스트 대역 보완 검토

최종 진입점 보완 후 관련66개 시험에서1개 오류가 발생하여 실제 검증을 시작하지 않았다. Path.stat 전체 Mock 대신 디렉터리 stat 정보를 보존하고 대상 PNG 크기만 대체하는 최소 테스트 수정이 필요하다. 현재 코드 수정/재시험을 더 수행하지 않았으며 Controller/Route/runner/평가/기준은 유지한다. 상세 docs/M1_FINAL_ENTRY_OFFLINE_2026-09-15.md. 회귀 전체 PASS 전 N1 금지.

## 다음 작업 시작 문장

“용량 초과 회귀 테스트의 stat 대역만 최소 보완하고 관련 오프라인 테스트를 실행해 줘. CARLA는 아직 실행하지 마.”

# 과거 행동 — 최종 검증용 직접 진입점 최소 준비안 확인

직접 복구 PASS 이후 남은 검증은 정상3회·편차±0.5m 각1회·실제 수동 중단1회 및 증거 마감이다. 현재 복구 진입점은 capture=false/offset0/정상 판정 고정이므로 즉시 최종6회를 실행할 수 없다. 직접 경로를 유지하면서 촬영·편차 인수/중단 별도 판정/촬영 증거 검사를 연결하는 최소 변경안과 회귀 시험 범위를 먼저 확정한다. 이번에는 문서만 정리했으며 코드 수정/테스트/WSL/CARLA/서버 조회·조작 없음. 상세 docs/M1_REMAINING_AFTER_DIRECT_RECOVERY.md.

## 다음 작업 시작 문장

“직접 실행 구조를 유지하면서 최종 M1 검증에 필요한 진입점 최소 변경안과 오프라인 회귀 시험안을 구체화해 줘. 아직 코드 수정이나 CARLA 실행은 하지 마.”

# 과거 행동 — 직접 복구 PASS 결과 확인

direct-recovery-20260914-01이 실제20km/h/capture=false/동일 경로에서 PASS했다. Town02 API 로드1회 및 확인 후 기준 저장, 주행·충돌 상태·저장·정리·복원 확인까지 성공했다. 최종 N1로 계산하지 않으며 추가 실행은 승인하지 않은 상태다. 다음에는 이 최소 경로를 기준으로 남은 M1 검증 범위만 정리한다. 실행 관리 계층을 자동 재도입하거나 추가 서버 조작/시험을 수행하지 않는다. 상세 docs/M1_DIRECT_RECOVERY_2026-09-14.md.

## 다음 작업 시작 문장

“직접 복구 PASS 결과를 기준으로 남은 M1 검증 범위를 정리해 줘. 아직 코드 수정이나 CARLA 실행은 하지 마.”

# 과거 행동 — 준비 명령 변수 충돌 확인

준비 명령 $mode가 기존 스크립트의 Mode 매개변수와 충돌해 N1 전에 중지했다. 프로젝트 코드 수정 없이 진단용 변수명을 고유하게 바꿔야 하지만 이번에는 재시도하지 않았다. 현재 서버 신원/지도는 확인되지 않았다. 실제 재개에는 별도 요청이 필요하며 현재40파일 코드 기준은 M1_TOWN02_API_PREP_EVIDENCE.json이다.

# 과거 행동 — Town02 준비 구현 결과 확인

Town02 조건부 API 로드와 새 지도 확인 후 기준 상태 저장을 구현했고 오프라인119개/Powershell120+23검사가 통과했다. 실제 서버 상태/지도 로드/N1은 이번에 확인하지 않았다. 후속 준비 해시는 docs/M1_TOWN02_API_PREP_EVIDENCE.json의 new_baseline_sha256(40파일)을 사용한다. 이전 기준을 덮어쓰지 않는다.

## 다음 작업 시작 문장

“Town02 준비 구현 결과를 기준으로 기존 서버 재사용과 N1 정상1회의 승인 범위를 정리해 줘. 아직 서버 조작·CARLA 접속·N1은 하지 마.”

# 과거 행동 — 실제 시작 지도 불일치 검토

새 서버PID27484, Windows→WSL→CARLA API 연결은 성공했으나 실제 Town10HD_Opt로 N1 주행 전 중지했다. 서버/포트 부재 문제가 아니며 버전0.9.16도 일치한다. Town02 시작 인수와 실제 지도 불일치의 원인을 기존 시작 기록·엔진 로그·호출 코드를 읽어 분석하는 것이 다음 후보이다. 지도변경/재시작/추가 접속/재시도는 자동 수행하지 않는다.

## 다음 작업 시작 문장

“Town02 시작 인수와 실제 Town10HD_Opt 지도가 다른 이유를 기존 기록·로그·코드로 분석해 줘. 서버 조작·CARLA 접속·코드/설정 변경·N1 재시도는 하지 마.”

# 과거 행동 — 기존 서버 부재 확인

기존 시작 기록의 PID2008이 없어 재사용 N1 준비를 중지했다. 기존 서버 재사용 승인으로 새 서버를 시작하지 않는다. 다음 후보는 새 Town02 서버 시작1회에 필요한 승인 범위 정리이며, 실제 시작 전 다른 서버/포트 점유를 새로 확인해야 한다. N1 NOT_RUN.

## 다음 작업 시작 문장

“기존 서버가 없는 상황에서 새 Town02 서버 시작1회와 N1 정상1회를 위한 승인 범위를 정리해 줘. 아직 서버 시작이나 CARLA 접속은 하지 마.”

# 과거 행동 — 준비 명령 오류 확인

진단 명령에만 추가된 -S 옵션 때문에 carla 메타데이터 조회가 실패해 N1 미실행으로 중지했다. 프로젝트 코드 수정/재설치는 필요하다고 확인되지 않았다. 재개 시 운영 스크립트와 동일한 -B -X utf8 옵션(-S 없음)을 사용하며 실패 시 중지 조건을 유지한다. 이번에는 수정 재시도하지 않았다.

## 다음 작업 시작 문장

“진단 명령의 -S를 제외하고 실제 운영과 동일한 옵션으로 기존 서버 재사용 N1을 재개해 줘. 준비 통과 시 정상1회만 수행하고, 서버 없음·불일치·실패 시 멈춰 줘. 서버 시작·종료·재시작·코드/설정 변경·설치·commit/push는 하지 마.”

# 과거 행동 — 서버 신원 비교 결과 확인

기존 기록과 현재 PID2008·생성 시각·실행 경로·포트2000 소유자가 일치했다(22:03:40 KST). 서버는 조작하지 않았다. 실제 지도/API/주행은 미검증이며 N1은 NOT_RUN이다. 다음 실제 실행은 별도 승인 후, 최신 신원·공간·코드 기준을 다시 확인하고 정상1회만 수행하는 범위다. 서버 없음/불일치/실패 시 자동 시작·재시도 없이 중지한다.

## 다음 작업 시작 문장

“기록과 일치하는 기존 서버 재사용으로 N1 정상1회를 진행해 줘. 준비 통과 시에만 주행하고, 서버 없음·불일치·실패 시 추가 시도 없이 멈춰 줘. 성공 후 Town02를 유지하고, 새 서버 시작·종료·재시작·코드/설정 변경·설치·commit/push는 하지 마.”

# 과거 행동 — 호출 사전 점검 결과 확인

PowerShell 7→기존 WSL의 환경·인수 전달·공간·40파일 코드 기준 확인 통과. 서버 현재 상태는 미조회이며 N1은 NOT_RUN이다. 관리 스크립트에 준비 전용 모드가 없으므로 -Run을 준비 점검으로 사용하지 않는다.

## 다음 작업 시작 문장

“기존 시작 기록과 현재 Windows 서버의 PID·생성 시각·실행 경로·포트 소유자를 읽기 전용으로 비교해 줘. 서버 시작·종료·재시작·CARLA 접속·N1 재시도·코드/설정 변경은 하지 마.”

# 과거 행동 — WSLInterop 진단 결과 확인

등록부재상태에서Windows프로그램실행이거부됨을확인했다. 같은N1재시도대신등록복구·유지방안과Windows측신원확인분리안의최소변경/검증범위를비교한다. 현재적용/재실행승인없음.

## 다음 작업 시작 문장

“WSLInterop 등록 문제의 복구안과 Windows 측 서버 확인 분리안을 비교하고 최소 변경안을 제안해 줘. 아직 코드·설정 변경·설치·서버 조작·N1 재시도는 하지 마.”

# 지금 할 행동 — 동일 연동 오류 원인 검토

서버실행중/셸경유에서도Exec format오류. 같은N1명령재시도보다현재WSL→Windows실행조건의읽기진단또는최소경계변경안검토가다음이다. 현재PID2008은마지막관찰이며자동조작/추가시도없음.

## 다음 작업 시작 문장

“같은 N1을 다시 실행하지 말고, 실제 세션에서 powershell.exe가 실행되지 않는 원인을 읽기 전용으로 진단해 줘. 서버 조작·코드/설정 변경·설치는 하지 마.”

# 지금 할 행동 — WSL 실행 조건 차이 검토

기존서버재사용세션에서powershell.exe Exec format 오류로중지. 단순출력성공과실제파일실행실패의차이를함께검토하는읽기진단이후보다. N1자동재시도없음.

## 다음 작업 시작 문장

“성공했던 단순 호출과 실패한 세션 호출의 WSL 실행 조건을 묶어서 읽기 전용으로 진단해 줘. 서버 조작·CARLA 접속·코드/설정 변경·설치·N1 재시도는 하지 마.”

# 지금 할 행동 — 기존 서버 재사용 범위 확인

docs/M1_N1_EXISTING_SERVER_RESUME_SCOPE.md를 확인한다. 기록과일치하는전용서버만재사용/서버없으면중지/새시작·종료·재시작제외/정상1회범위다. 아직서버조회·접속·실행하지않음.

## 다음 작업 시작 문장

“기존 서버가 기록과 일치하면 재사용하는 범위로 N1 재개를 승인할게. 새 서버 시작·종료·재시작은 하지 말고, 준비 통과 시 정상 주행1회만 수행해 줘. 실패하거나 서버가 없으면 추가 시도 없이 보고하고, 성공 후 Town02 열람을 유지해 줘. 코드 수정·설정 변경·설치·commit/push는 하지 마.”

# 지금 할 행동 — 시각 수정 검증 결과 확인

Python3.10 포함105개 통과. 실제N1 미실행. 다음은 기존서버 처리/재사용 조건 및 새 코드해시 기준으로 N1 재개 범위를 정하는 일이다. 현재 서버조회/접속/재실행 승인없음.

## 다음 작업 시작 문장

“수정 결과를 바탕으로 기존 서버 처리와 N1 재개 범위를 정리해 줘. 아직 서버 조작·CARLA 접속·N1 재시도는 하지 마.”

# 지금 할 행동 — 시각 처리2파일 수정안 확인

docs/M1_TIMESTAMP_FIX_PLAN.md의 정밀도 보존 비교와 T01~T12를 확인한다. 후속 구현은2파일 변경과 기존 WSL Python3.10의 CARLA 없는 단위시험으로 한정하고, N1/기존 서버 조작을 포함하지 않는다.

## 다음 작업 시작 문장

“시각 처리 수정안의2파일만 구현하고 기존 WSL Python3.10으로 CARLA 없는 회귀 시험을 진행해 줘. 서버 조작·CARLA 접속·N1 재시도·설치·설정 변경·commit/push는 하지 마.”

# 지금 할 행동 — N1 시각 형식 차단 결과 확인

서버PID22860이 마지막 확인에서 살아 있으며 새 서버 시작은 보류한다. Python3.10과 Windows7자리 소수초를 처리하는 최소 수정안·회귀 시험 검토가 다음 후보다. 현재 코드수정/재실행 승인 없음.

## 다음 작업 시작 문장

“서버 생성 시각 처리 오류의 최소 수정안과 Python3.10 회귀 시험안을 정리해 줘. CARLA 조작·코드 수정·N1 재시도는 하지 마.”

# 지금 할 행동 — 호출 방식 진단 결과 확인

현재 프로젝트의 Python subprocess 방식은 정상 실행됐다. 다음 승인 준비에서는 실패했던 wsl --exec basename 대신 검증된 방식으로 읽기 점검한다. 현재 N1 재시도 금지 유지, 별도 재개 요청 전에는 실행하지 않는다.

## 다음 작업 시작 문장

“확인된 호출 방식으로 기존 N1 준비를 재개해 줘. 기존 서버·포트 점유 시 멈추고, 준비 통과 시 서버 시작1회·정상 주행1회만 수행해 줘. 실패 시 추가 시도·코드 수정·설정 변경·설치·commit/push는 하지 마.”

# 지금 할 행동 — N1 연동 준비 차단 결과 확인

WSL 시작과 환경 확인은 통과했지만 직접 powershell.exe 실행이 실패해 중지했다. 다음 후보는 WSL에서 Windows 명령을 실행하는 경로/진입 방식의 읽기 전용 비교이며 N1 자동 재개는 하지 않는다.

## 다음 작업 시작 문장

“WSL→PowerShell 실행 경로 문제를 읽기 전용으로 진단해 줘. 기존 배포판에서 경로/호출 방식만 비교하고, CARLA 실행·설정 변경·설치·코드 수정·N1 재시도는 하지 마.”

# 지금 할 행동 — WSL 읽기 진단 결과 확인

같은 WSL 목록 조회가 샌드박스 밖에서 성공했다. 설치/설정 변경 근거 없음. 현재 N1 재시도 금지 유지. 재개를 원하면 기존 N1 범위와 허용된 도구 실행 권한을 명시한다.

## 다음 작업 시작 문장

“WSL 조회 권한 진단을 확인했어. 허용된 실행 권한으로 기존 N1 범위의 준비를 재개해 줘. 기존 서버/포트 점유 시 중지하고, 준비 통과 시 서버 시작1회·정상 주행1회만 수행해 줘. 실패 시 추가 시도·설정 변경·설치·코드 수정·commit/push는 하지 마.”

# 지금 할 행동 — N1 준비 차단 결과 확인

WSL 목록 조회 E_ACCESSDENIED로 중지했다. N1 주행은 미실행이며 기존 코드/환경을 변경하지 않았다. 다음 후보는 실행 도구 권한 제한과 WSL 자체 문제를 구분하는 읽기 전용 진단이다. 자동 재시도하지 않는다.

## 다음 작업 시작 문장

“WSL E_ACCESSDENIED의 원인을 읽기 전용으로 진단해 줘. 필요한 조회 권한 범위를 확인하되 WSL/CARLA 시작·설정 변경·설치·N1 재시도는 하지 마.”

# 지금 할 행동 — N1 실행 범위 확인

docs/M1_N1_APPROVAL_SCOPE.md의 시작 최대1회/주행 최대1회/기존 서버 무조작/실패 시 중지/Town02 열람 유지 범위를 확인한다. 실제 실행은 승인 후에만 진행한다.

## 다음 작업 시작 문장

“정리한 N1 범위대로 WSL과 새 Town02 서버 시작1회, 준비 통과 시 최종 정상 첫1회를 승인할게. 기존 서버/포트 점유가 있으면 건드리지 말고 멈춰 줘. 촬영·정리·복원·기록 후 Town02 열람 유지, 실패 시 추가 시도 없이 보고해 줘. 코드 수정·설치·설정 변경·추가 시험·재시작·commit/push는 하지 마.”

# 지금 할 행동 — Town02 준비 구현 결과 확인

docs/M1_TOWN02_PREFLIGHT_RESULT.md를 확인한다. 다음 실측 전에 기존 서버 처리, 전용 서버 시작/소유권/주소/지도/공간 확인과 최종 정상 첫1회 범위를 명시한다. 아직 실측 실행 승인 없음. 자동6회·지도 재로드·서버 재시작 없음.

## 다음 작업 시작 문장

“Town02 준비 구현 결과를 바탕으로 실제 서버 시작과 최종 정상 첫1회의 승인 범위를 정리해 줘. 아직 CARLA 실행이나 접속은 하지 마.”

# 지금 할 행동 — Town02 준비 구현 범위 확인

docs/M1_TOWN02_PREFLIGHT_PLAN.md의 신규5파일과 P01~P12 검증 범위를 확인한다. 다음 권장 단위는 CARLA 없는 준비 코드 구현/검증이며 실제 서버 실행 승인은 별개다.

## 다음 작업 시작 문장

“Town02 실행 전 준비안의 신규5파일과 CARLA 없는 검증만 구현해 줘. 기존 Controller·경로·평가 수치는 유지하고, CARLA 실행·접속·설치·commit/push는 하지 마.”

# 지금 할 행동 — Town02 전용 운영 계획 검토

docs/M1_TOWN02_OPERATION_PLAN.md의 전용 세션 시작/종료 계약과 남은 검증 범위를 확인한다. 다음 최소 작업은 CARLA 없는 실행 절차 준비: 기존 서버 처리 경계, Town02 시작 방법, 종료 목표, 수동 중단 전달 방법, 촬영/예산, 운영 스크립트 변경 필요 목록 구체화다. 실행이나 코드 수정 승인을 포함하지 않는다. 과거 C helper를 그대로 재실행하지 않는다.

## 다음 작업 시작 문장

“Town02 전용 운영 계획대로 실행 전 준비 범위를 구체화해 줘. 필요한 운영 스크립트 변경과 검증 항목을 먼저 보여주고, 아직 코드 수정이나 CARLA 실행은 하지 마.”

# 지금 학생이 할 행동 1개 — 다음 종료 방침과 D0 확인

[복원 분석·최소 진단안](docs/M1_MAP_RESTORE_ANALYSIS.md)을 확인한다. Town02 전용 세션 정책은 아직 제안이며 적용하지 않았다. 새 CARLA 시험보다 D0 기존 로그 보강을 먼저 권장한다.

## 다음 작업 시작 문장

“D0만 진행해 줘. C 종료 시각 주변의 기존 CARLA 로그·crash 자료·Windows 오류 기록을 제한된 범위에서 읽어 확인해 줘. CARLA 실행·접속·추가 시험·코드 수정·설치·commit/push는 하지 마.”

# 과거 행동 — C 결과와 지도 복원 실패 확인

[C 결과](docs/M1_C_2026-09-14_RESULT.md)를 확인한다. 주행·촬영은 PASS지만 원래 지도 복원 시 서버exit3으로 최초 세션은 FAIL, 재시작 후 상태 복구는 별도 RECOVERED다. 최종 반복 시험으로 넘어가지 않는다.

## 다음 작업 시작 문장

“C의 지도 복원 중 서버 종료를 기존 증거로 분석하고, 다음 세션 종료 방침과 필요한 최소 진단을 제안해 줘. 추가 CARLA 시험·코드 수정·설치·commit/push는 하지 마.”

# 과거 행동 — C 전 보강 결과 확인

[구현·회귀 시험 결과](docs/M1_PRE_C_FIX_RESULT.md)를 확인한다.63개 PASS는 CARLA 없는 시험이며 실제 주행 성적은 아니다. B/C는 아직 실행하지 않았다.

## 다음 작업 시작 문장

“보강 결과를 확인했어. B의 환경·공간·코드 기준과 지도/시점 복원 방침을 읽기 전용으로 확인해 줘. CARLA 실행·설정 변경·설치·commit/push는 하지 마.”

# 과거 행동 — C 전 최소 수정·회귀 시험안 확인

[구체안](docs/M1_PRE_C_FIX_PLAN.md)의 수정3파일·신규 시험2파일과 판정표를 확인한다. 이번에는 계획만 작성했다.

## 다음 작업 시작 문장

“C 전 최소 수정안과 회귀 테스트 구현을 진행해 줘. Controller·경로·합격 수치는 유지하고, CARLA 실행·설치·commit/push는 하지 마.”

# 과거 행동 — A 결과의 보완 항목 확인

[A 결과](docs/M1_RESUME_A_RESULT.md)의 C 전 항목을 확인한다.34개 단위 시험은 통과했으나 실행기 예외/종료 판정은 직접 시험되지 않았다. 코드 수정과 B/C 실행은 아직 보류한다.

## 다음 작업 시작 문장

“A 결과의 C 전 항목에 대해 최소 수정안과 회귀 테스트안을 구체화해 줘. 아직 코드 수정·CARLA 실행·설치·commit/push는 하지 마.”

# 과거 행동 — M1 재개 A 범위 확인

[재개 범위](docs/M1_RESUME_SCOPE.md)의 A(기존34개 단위 시험·runner/CLI 변경 검토·누락 검증 목록)를 확인한다. 코드 수정·CARLA 실행은 아직 보류한다.

## 다음 작업 시작 문장

“M1 재개 A 범위만 진행해 줘. 기존 단위 테스트를 실행하고 미검증 변경과 보완 필요 항목을 확인해 줘. 코드 수정·CARLA 실행·설치·commit/push는 하지 마.”

# 과거 행동 — 복원된 M1 개발 이력 확인

[M1 개발 이력 복원](docs/M1_DEVELOPMENT_RECONSTRUCTION_2026-09-14.md)을 읽고 수정 이유·실측·미확인 범위를 확인한다. 현재는 최소 본체 및 개발1회 PASS까지이며 최종 M1 완료가 아니다. 이력 검토 동안 코드 수정·추가 CARLA 시험·commit/push는 보류한다.

## 다음 작업 시작 문장

“복원된 M1 개발 이력을 확인했어. 미검증 코드와 최종 시험에서 남은 항목을 기준으로 재개 범위를 먼저 정리해 줘. 아직 코드 수정·CARLA 실행·commit/push는 하지 마.”

후속 재개 검토 대상: 현재34개 단위 시험 실행 여부, 마지막 runner/CLI 변경 확인, 고정 코드의 정상3회·편차2회·중단1회, 성공한 같은 run의 렌더링 증거, 최초 지도 복원 방침. 지금 수행하라는 승인이나 자동 후속 작업이 아니다. 아래는 과거 행동 기록이다.

# 과거 행동 — M1 구체화 계획 확인

docs/M1_MINIMUM_PLAN.md의 최소 구현 범위와 v1 합격 목표를 확인한다. 구현을 시작하면 먼저 실제 경로/차로 폭/신호 부재를 검증하고 설정을 고정한다. 현재 계획 요청만 수행했으며 새로운 구현/실행은 미착수다.

## 다음 작업 시작 문장

“M1 계획대로 기존 D1 환경에서 최소 구현과 검증을 시작해 줘. ROS2·ScenarioRunner 설치나 시스템 설정 변경은 하지 마.”

# 과거 행동 — 열린 CARLA 화면 확인

사용자 열람용 CARLA 창(PID10672, Town10HD_Opt)을 열어 두었다. 화면 확인 후 M1 최소 범위 구체화로 이어간다. 다음 실행 전에 기존 서버를 확인하고 중복 실행하지 않는다. 현재는 도시 렌더링 열람이며 직접 경로 추종 실행은 아니다.

# 다음 개발 행동 — M1 최소 범위 확인

원격제어로 월요일~수요일 데스크톱 사용이 가능해져 기존 D1 환경에서 M1 계획을 이어간다. 짧은 고정 경로·본체 Adapter·직접 Controller·단일 tick 폐루프·로그/평가·정리/복원·렌더링 증거를 최소 범위로 구체화한다. 기존1A/1B/1C를 재설치하거나 처음부터 반복하지 않는다. ROS2/SR는 이후 통합 단계다.

## 다음 작업 시작 문장

“기존 데스크톱 D1 환경을 기준으로 M1 최소 구현 범위와 합격 기준을 구체화해 줘.”

# 과거 행동 — 노트북에서 기존 프로젝트 열기

승인한16개 인계 파일을 ca5518f로 커밋·push 완료했다. 노트북에서 기존 프로젝트 폴더를 열고 아래 문장으로 재개한다. 기존 변경을 확인하기 전에 덮어쓰거나 재초기화하지 않는다. 최신 원격 main에는 게시 완료 기록 후속 커밋도 포함된다.

## 다음 작업 시작 문장

“노트북에서 이어갈게. 기존 폴더의 Git 상태와 미커밋 변경부터 확인하고 최신 origin/main을 안전하게 반영해 줘. AGENTS.md, PROJECT.md, STATUS.md, NEXT_ACTIONS.md와 인계 문서를 읽고 실제 Python으로 작은 테스트를 확인해 줘. 새 기능·설치·설정 변경은 하지 마.”

# 과거 행동 — 인계 변경 목록 확인

docs/GIT_HANDOFF_REVIEW.md의 포함/제외 파일과 검증 결과를 확인하고 커밋/push 승인 여부를 결정한다. 장비 선택은 완료:9/16까지 데스크톱 사용 불가, 노트북에서 이어갈 예정. 현재는 새 기능/설치 없이 인계 준비만 한다. 게시 승인 후에도 원격 조회 문제를 해결하고 원격 변경 유무를 확인한 뒤 진행한다. 강제 push하지 않는다.

## 다음 작업 시작 문장

“인계 변경 목록을 확인했어. 승인한 파일만 커밋하고 원격 상태를 확인한 뒤 push해 줘.”

노트북 재개 시: 필수 문서와 인계 문서를 먼저 읽고 실제 경로/Git/Python을 확인한다. 데스크톱의 완료 결과를 보존하고 기존 프로젝트를 재초기화하지 않는다. 노트북 설치/시뮬레이션은 별도 범위다.

# 과거 행동 — 작업 장비와 다음 작업 중심 결정

Notion 문서06 및 docs/HANDOFF_2026-09-13.md를 읽고, 데스크톱에서 M1 실제 주행을 이어갈지 최신 파일 인계 후 노트북 문서/Python 작업으로 옮길지 결정한다. 현재1C는 완료돼 중단 가능. 이동 전 미커밋1C/발표 방침·Git 제외 증거를 놓치지 않는다. 새 개발/설치는 아직 시작하지 않는다.

## 다음 작업 시작 문장

“장비 이동 판단 문서를 확인했어. 내가 선택한 작업 장비와 범위에 맞춰 다음 작업을 준비해 줘.”

# 과거 행동 — 1C 결과 확인

docs/D1_1C_RESULT.md에서 반복·센서·중단·재시작 결과와 초기 판정 실패를 확인한다. 1C는 완료됐으며 반복 설치하지 않는다. 다음은 M1 실제 경로 추종의 최소 구현 범위 검토다. ROS2/SR 설치 및 방화벽 변경은 이번 실행 범위에 포함하지 않았다.

## 다음 작업 시작 문장

“1C 결과를 확인했어. M1 실제 경로 추종의 최소 구현 범위와 검증 계획을 정리해 줘.”

아래는 과거 기록이다.

# 과거 행동 — 시각자료 확보 방침 검토

docs/PRESENTATION_EVIDENCE_PLAN.md의 우선순위와 단계별 확보 계획을 확인한다. 현재1C 논의·실행은 사용자 요청으로 보류한다. GUI/발표자료 즉시 제작은 요청 범위가 아니다. 개발 재개 시 기존 기능 단계의 검증과 함께 자료 확보 방침을 적용한다.

## 다음 작업 시작 문장
“발표용 시각자료 확보 방침을 확인했어. 앞으로 승인된 개발 단계에서 이 방침에 맞춰 화면·로그·수치를 함께 남겨 줘.”

# 지금 학생이 할 행동 1개 — GitHub 업로드 결과 확인

https://github.com/thk0631/Programming-Project 에서 README와 src/docs/tests 폴더를 확인한다. 로그인과 첫 코드 업로드는 완료됐으며 반복할 필요 없다. 자동 업로드는 설정하지 않았다. 다음 개발 단계는 기존1C 승인 전 범위 확인이다.

## 다음 작업 시작 문장
“GitHub 업로드 결과를 확인했어. 1C 최소 연결 시험의 실행 항목과 승인 범위를 정리해 줘. 아직 설치나 방화벽 변경은 하지 마.”

# 과거 기록 — GitHub 로그인 대기

열어 둔 Codex 브라우저에서 GitHub에 직접 로그인하고 완료를 알려준다. 비밀번호·토큰은 대화에 보내지 않는다. 비공개 Programming-Project 생성과 첫 커밋 업로드 승인은 이미 받았으므로 반복 승인을 요구하지 않는다. 로그인 후 계정 확인과 필요한 커밋 작성자 정보 확보, 저장소 생성·업로드·검증을 이어간다. 현재 GitHub 생성/커밋/push는 미실행이다.

## 다음 작업 시작 문장
“GitHub 로그인했어. 승인한 비공개 저장소 생성과 첫 업로드를 이어가 줘.”

# 지금 학생이 할 행동 1개 — 1C 승인 전 범위 확인

1B 설치·계정·최소 Python·스왑 검증 완료. 추가 재부팅/재설치 필요 없음. 다음은 Windows↔WSL CARLA 최소 연결 시험인1C의 실행 범위·Linux wheel·검증 기준·필요시 방화벽 변경 경계를 확인하는 일이다. 아직1C 승인은 없다.

## 다음 작업 시작 문장
“1B 결과를 바탕으로 1C 최소 연결 시험의 실행 항목과 승인 범위를 정리해 줘. 아직 설치나 방화벽 변경은 하지 마.”

아래는 이전 기록이다.

# 지금 학생이 할 행동 1개 — Windows 재부팅

열린 작업을 저장하고 Windows에서 “다시 시작”을 직접 실행한다. WSL 엔진 설치와 가상화 기능 적용이 완료됐으며 DISM exit3010으로 재부팅이 필요하다. 설치 스크립트는 다시 실행하지 않는다.

## 다음 작업 시작 문장
“재부팅했어. 기존 1B 승인 범위로 상태를 확인하고 Ubuntu22.04 D: 설치와 최소 Python 환경 준비를 이어가 줘. 1C·ROS2·ScenarioRunner·방화벽 변경은 아직 하지 마.”

재부팅 후에도 이번 1B 승인은 유효하다. 배포판 설치·사용자 생성·D: 스왑 실제 적용은 남아 있다. 사용자명은 추정하지 않으며 비밀번호는 로컬 입력만 한다. 상세 docs/D1_1B_RESULT.md. 아래는 이전 기록이다.

# 지금 학생이 할 행동 1개 — 1B 범위 승인 여부 결정

공간 기준 통과. docs/D1_1B_PREAPPROVAL.md의 1B 변경 항목에 대한 승인 여부를 결정한다. AGENTS.md의 WSL/시스템 변경 별도 승인 규칙 및 사용자의 기존 설치 금지 범위를 유지한다.

## 다음 작업 시작 문장
“1B 범위를 승인할게. WSL2와 Ubuntu22.04를 계획대로 D: 중심으로 설치하고, 필요한 가상화 기능과 D: 스왑4GB 설정을 적용해 줘. 재부팅은 내가 직접 할게. 1C 연결 시험과 ROS2·ScenarioRunner·방화벽 변경은 아직 하지 마.”

아래는 이전 기록이다.
# 지금 학생이 할 행동 1개 — C: 공간 대책 검토

1B는 공간 기준상 보류. C: 최소26 GiB 확보 계획을 먼저 검토한다. 자동 삭제/이동/설치 승인은 없다.

## 다음 작업 시작 문장
“C: 여유를 최소26 GiB로 확보할 수 있는 대상을 읽기 전용으로 확인해 줘. 삭제·이동·설정 변경은 하지 마.”

상세 docs/D1_1B_PREAPPROVAL.md. 1B 환경 설치와1C 경계 연결은 별도 범위다. 아래는 이전 기록이다.
# 지금 학생이 할 행동 1개 — Notion 상세 기록 확인

[Notion 프로그래밍프로젝트](https://app.notion.com/p/3ce5985bbc7d81969642dac929cfc928)의 상세 문서 04에서 1B 범위와 D2 전환 조건을 확인하기.

## 다음 작업 시작 문장
“Notion 기록을 확인했어. 1B 승인 전에 변경 항목과 공간 예산을 다시 확인해 줘. 아직 설치나 설정 변경은 하지 마.”

Notion 작성은 완료됐다. 1B 승인은 아직 없으며 1A 반복이나 재초기화가 다음 작업은 아니다. 아래는 이전 다음 행동 기록이다.

# 지금 학생이 할 행동 1개 — 1A 완료

[1A 실제 결과](docs/D1_1A_RESULT.md)를 확인하고, 체크리스트의1B(WSL2/Ubuntu22.04 설치·D:스왑·관리자 기능 변경·재부팅 필요) 진행 승인 여부를 결정하기.1A를 반복하거나 프로젝트를 재초기화하지 않는다.

## 다음 작업 시작 문장
“1A 결과를 확인했어.1B 범위를 검토하고 내가 승인한 범위에 맞춰 이어가 줘.”

현재1B 승인은 없음. 위 문장 자체는 설치 승인이 아니며 사용자가 실제 승인 범위를 명시해야 한다. 설치 시 최신 디스크·변경될 설정을 다시 확인하고 자동 재부팅하지 않는다. D1은 최종 확정하지 않으며 WSL 경계 연결 후 판단한다.

## 이전 다음 행동 기록 (1A 승인 요청은 완료됨)

# 지금 학생이 할 행동 1개 — D1 설치 전 체크리스트 작성 완료

[1차 체크리스트](docs/D1_PREFLIGHT_CHECKLIST.md)를 검토하고 1A 범위 착수 승인 여부를 결정하기. 이번 요청에는 설치 승인이 없다.

## 다음 작업 시작 문장
“체크리스트의 1A 범위만 승인할게. 공식 CARLA ZIP를 D:에 다운로드한 뒤 해제 크기와 공간 예산부터 확인하고, 기준을 통과하면 Windows 서버와 격리된 진단 환경으로 같은 PC 연결 시험까지 진행해 줘. WSL 설치·재부팅·시스템/방화벽 변경은 아직 하지 마.”

승인 시에도 ZIP 크기/용량 초과, 추가 시스템 런타임 필요 등은 기록 후 해당 변경 전에 중단한다. 이후1B/1C는 별도 범위. D1 최종 확정 아님, D2 전환 조건 유지.

## 이전 다음 행동 기록 (체크리스트 요청은 완료됨)

# 지금 학생이 할 행동 1개

D1_VALIDATION_PLAN.md를 바탕으로 1차 설치 승인 전 체크리스트 작성을 요청하기. 아직 설치를 승인할 필요는 없다.

## 다음 작업 시작 문장
“D1 검증 계획에 따라 Windows CARLA와 WSL2 Ubuntu22.04의 최소 연결 시험까지 필요한 1차 설치 목록, 공식 다운로드 크기, D:/C: 공간 예산, 변경·재부팅 범위를 확인해 줘. 아직 설치나 설정 변경은 하지 마.”

D1은 우선 후보이며 최종 확정 아님. ROS2/SR 설치는 최소 경계 연결 검증 이후로 계획한다. D2 전환은 재현 증거와 원인 분리를 거쳐 검토하며 OS/파티션 변경은 별도 승인이다.

## 이전 다음 행동 기록 (아래 장비 연결 요청은 완료됨)

# 지금 학생이 할 행동 1개
집 데스크톱의 Codex에서 이 프로젝트 폴더를 연결하고 아래 요청문으로 읽기 전용 환경 점검을 요청하기.
현재 세션이 집 데스크톱에 연결됐다고 확인한 것은 아니다. 기존 프로젝트를 새로 초기화하지 않는다.

## 다음 작업 시작 문장
“집 데스크톱에 프로젝트 폴더를 연결했어. 경로와 호스트를 확인하고 GPU·드라이버·RAM·실제 디스크 여유와 종류·기존 WSL/가상화 상태를 읽기 전용으로 점검해 줘. 호환성 보고서의 D1/D2 선택에 필요한 결과를 정리하고 설치나 설정 변경은 하지 마.”

## 그 다음 Codex 작업
직접 확인한 환경과 사용자 OS 선호를 바탕으로 D1 Windows CARLA서버+WSL2 Ubuntu22.04 또는 D2 Ubuntu 단일환경의 선택안을 좁힌다. 연결됐다는 증거 없이 현재 PC를 집 데스크톱으로 추측하지 않는다. 설치 계획은 검토 후 별도 승인.

## 현재 결론/미정
제공 사양은 개발용 합리적 후보이며 실제 성능은 미검증. CARLA0.9.16/Python3.10/Humble/SRv0.9.16/XML1.0 및 자체 ROS2 통신 계층은 제안 상태. 소유자/사용 기간 확인을 필수 과제로 추가하지 않음. 학교 장비 문의는 더 이상 다음 행동이 아님. 최종 인식·수업 평가/일정·AI규정 미정 유지.
