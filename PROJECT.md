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

## 2026-10-12 최신 — M4 실제 DDS 통신 검증 완료

WSL Humble 설치 및 합성 센서 입력을 사용한 실제 두 프로세스 DDS 통신5사례PASS. 정상32명령·frame/time/source/validity 보존, 오류·소실 정지 확인. M4 전체와 CARLA–ROS2 통합은 미완료다. 다음은 별도 지시에 따른 ScenarioRunner/OpenSCENARIO 실행 구조·CARLA 비의존 시나리오 인터페이스 준비. 기존 M3/속도제어 보류 및 A/B·35km/h·90% 목표 유지. [실제 결과](docs/M4_ROS2_DDS_ACTUAL_2026-10-12.md), [활성V2](CHATGPT_HANDOFF_V2.md). 아래 과거 이력 보존.

---

## 2026-10-12 최신 우선순위 — M4 통신 계층 개발

CARLA 장애 대응은 호출스택 수집 준비로 한정한다. M4 ROS2 thin wrapper 최소 코드와 오프라인30PASS 완료, ROS2 로컬 사용 불가로 실제 메시지 왕복/CARLA 통합은 NOT_RUN. 다음은 별도 승인한 ROS2 최소 환경 준비 및 CARLA 없는 통신 시험이다. ScenarioRunner/OpenSCENARIO 준비를 이어갈 계획이며 M4 전체 완료는 아니다. 기존 M3/속도제어 보류와 최종 A/B·35km/h·90% 목표 유지. 최신 상세는 [활성 V2](CHATGPT_HANDOFF_V2.md)와 [구현 보고서](docs/M4_ROS2_THIN_WRAPPER_2026-10-12.md) 참조. 아래 과거 이력 보존.

---

## 2026-10-12 최신 — 속도제어 보류 / 환경 B 개발로 우선순위 전환

사용자 결정: C4 actual 비교와 추가 속도제어 개발은 **PAUSED**, 완료가 아니다. C1/C2/C3 실제 성능FAIL, C4 오프라인92PASS·actual NOT_VERIFIED, overshoot OPEN, 기본Baseline 유지. 최종35km/h·대표환경A/B·정상IN_ODD 성공률90% 목표 유지. M0/M1/M2는 정의된 범위 완료, M3부분완료, M4 ROS2/ScenarioRunner·M5반복평가 미완료다.

기존 Urban ego-only 신호/회전 및10/10 Endpoint 실제PASS를 보존한다. 다음은 **환경B 인접 같은방향 차선변경 경로·측후방 관측 유효성 기반 허용/거부의 최소 오프라인 구현**이다. 측후방 관측 미구현이면 NOT_READY로 actual 차선변경을 차단한다. 이번CARLA 서버/Client/RPC/실제주행·센서실배치·튜닝은 승인되지 않았다.

코드 체크포인트 `e99788835ff2b39ba2391293acfcf555d6285eb7`: 관련56개 소스/설정/테스트 선별커밋. HEAD 아카이브와 선별파일로 만든 별도 복원 작업사본에서 핵심62PASS/exit0, 커밋 내용과 검사사본 일치 확인. C4를 정식 성능PASS로 승격하지 않았다. 경량근거 `docs/checkpoints/M3_CHECKPOINT_2026-10-12.json`. GitHub main 사전조회는 기존HEAD8f9914a와일치했으며 아래 문서커밋 후 정상push 결과를 별도 기록한다. raw/영상/모델/환경/임시물은 로컬보존이며GitHub백업범위가 아니다. 새다차선코드는 이체크포인트와분리한다.

아래는 이전시점의계획·상태이며C4 actual 실행승인으로재사용하지않는다.

---

# 활성 인계 전환 — 2026-10-11

최신 재개 문서는 [CHATGPT_HANDOFF_V2.md](CHATGPT_HANDOFF_V2.md)다. V1 `CHATGPT_HANDOFF.md`는 원문 과거 이력 보존용이며 새 결과를 누적하지 않는다. Candidate2 opt-in 구현·핵심 오프라인141PASS, 기존1,119명령/stamp동일; actual 성능 미검증/기본Baseline 유지. 현재20km/h는 최종35km/h 목표를 향한 중간검증이다. [이번 구현 결과와 실행 대기 계획](docs/M3_PI_CANDIDATE2_OFFLINE_2026-10-11.md). 아래 문서는 작성 당시 내용을 보존한 이력이며 최신 상태는 V2/STATUS/NEXT_ACTIONS 상단을 우선한다.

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

## 2026-10-10 — 20km/h overshoot 저장 로그 분석 완료 / 개선 미승인

저장된10/2 공식·10/3 DEMO·10/10 Endpoint 원본에서 최고속도를 각각 다시 계산했다. 세 실행 모두 sensor22.019349353/GT22.040094010km/h이며 peak frame4673/29855/59014, simulation time17.898104563/16.847237658/53.603907123s다. 첫throttle 이후8.150000121s, 경로s38.003513427m가 같고 초기482행의 위치·속도·명령 패턴도 일치한다. 서로 다른 원본 해시와 이후 신호 대응 차이를 확인했으므로 보고서 숫자 재사용이 아니다. 동일 N0/초기조건에 따른 초기 동작 일치이며 전체 주행의 통계적 재현성 주장은 하지 않는다.

peak 최종target은20km/h였다. 당시 재구성 P−0.308511707보다 I기여+0.342248067이 커서 throttle+0.033736361/brake0이었다. 양의 적분 잔량으로 목표초과 중에도 가속명령이 남는 현상은 CONFIRMED. 적분범위±2/포화 시 저장 억제가 있으므로 무한windup이나 anti-windup 부재는 원인으로 확정하지 않는다. 차량 동역학과 GNSS50ms 구간 차분속도의 영향은 SUPPORTED_HYPOTHESIS이며 기여량·특정 수정 효과는 미검증이다. 센서 frame/time 정합과 원측정 재생을 확인했고 GT를 제어 입력으로 대체하지 않았다.

초기CRUISE의 GT>20은3구간/37표본, 최대초과2.040094010km/h(10.200470%), 평균초과1.157058847km/h. 관측span 합1.700000025s / 다음tick까지 표본을 유지하는 ZOH 근사1.850000028s를 구별한다. 재구성 명령3341개 불일치0, 원측정 재생 READY속도3440개 차이0, frame/time 검사 통과. PI 내부값은 직접로그가 아닌 재구성이다. 그래프5개/CSV/입력67파일SHA256/검사 로그를 새 `results/analysis/2026-10-10-urban-speed-overshoot/`에 보존했다.

이번은 **분석 완료 / 개선 미구현 / overshoot OPEN**. Endpoint ego-only 단일actual PASS,10/2 제한PASS,10/3DEMO,원본FAIL을 그대로 유지한다. B UNKNOWN19/SAFETY_STOP24는 별도 관측 문제이며 신호 정책을 수정하지 않았다. M0/M1/M2 정의범위 완료, M3전체/M4/M5 미완료, curve lead RESEARCH/PAUSED,35km/h 미달성 목표를 유지한다. CARLA server/client/tick·actual·추론·설치·production/gain/설정 변경·commit/push·Notion 모두0.

1순위 제안은 Controller.step에서 유효한 비정지 입력의 e≤0일 때 양의 적분 잔량을 해제하는 정책 하나의 **오프라인 구현·검증**이다. gain/센서/신호/속도제약을 유지하며 정속 undershoot·불필요한 제동·신호/회전/Endpoint 회귀를 확인해야 한다. 실제 효과는 아직 증명하지 않았다. [근거·그래프·후보·승인 전 비교 기준](docs/M3_URBAN_SPEED_OVERSHOOT_ANALYSIS_2026-10-10.md). 아래는 당시 상태와 권한을 보존한 과거 기록이다.

---

## 2026-10-10 — Endpoint 단일 actual PASS / 속도 초과·UNKNOWN 미해결

승인된 `m3urban-20261010-endpoint-01` 실제 주행 **1회 PASS(Town02 ego-only 단일 범위)**. A RED20.900000311s → GREEN2/재출발 → 약90.040352° 좌회전 → B RED26.500000395s → GREEN2/통과 → 종점 정지 완료. B 정지로 조기 종료하지 않았다. 종점 sensor/GT 평면거리 각각0.249176072m, 잔여거리0.249176010m, 최종속도0/0m/s, 연속정지1.000000014901s(21표본). collision/control INVALID/ABORT/관측된 적색위반0, 명령1691/1691/1691, 차체 최소여유+0.443895296m. 정리/복원 정상, runner/server exit0, 관련 포트 해제 확인. 원본 PASS_PENDING_SERVER_EXIT는 수정하지 않고 별도 assessment로 PASS를 판정했다.

요청20km/h 대비 sensor max22.019349353/GT max22.040094010km/h **overshoot OPEN** 유지. SAFETY_STOP24=A UNKNOWN2+B UNKNOWN19+GREEN1대기3이며 원관측 invalid도 별도 존재한다. 안전정지 시 throttle0/brake>0, 중대 센서고장 주입시험은 NOT_EXERCISED. 이 결과는 속도목표·반복성·M3전체 완료가 아니다. curve lead RESEARCH/PAUSED 및 M4/M5 미완료 유지.

기존 설치 지도 검사를 이번에1PASS/0SKIP(exit0)로 실행했다. 경로213점/109.140007249m, 정상 종점정지와 차체 조건 양립 확인. 마지막72개71PASS/1SKIP 이후 source/config/test/scripts285파일 변경0이며 전체72개를 이번에 재실행한 것은 아니다. 시작400파일 원본 보존,6문서에만 누적기록. 기존 FAIL/10월2일PASS/10월3일DEMO는 그대로다. 기능코드/config/test/정책/renderer 변경0, 추가actual0/모델추론0/설치0/튜닝0/commit0/push0/Notion0.

HEAD `8f9914a86d1f831563b457260b7f434609dbcb03`, 시작 modified10/untracked92/staged0/lock0. 실제 GitHub main NOT_VERIFIED. [실행 흐름·정량결과·판정·보존 근거](docs/M3_URBAN_ENDPOINT_ACTUAL_2026-10-10.md). 아래는 과거 시점의 기록이며 NOT_RUN/미승인 등의 표현을 현재 상태로 읽지 않는다.

---

# 2026-10-10 최신 상태 — Endpoint 종료 조건 오프라인 구현 완료

사용자가 승인한 임시폴더 오류 재확인과 Endpoint 종료 조건 분리를 완료했다. 동일29개 재검사는28PASS/0FAIL/0ERROR/1SKIP(exit0), 구현 후 관련72개는71PASS/0FAIL/0ERROR/1SKIP(exit0)다. 선택적 설치 지도 검사는 미실행이다.

기존 B-stop 설정/판정과 제어·센서 정책은 유지한다. 별도 Endpoint 설정은 B 정지만으로 성공하지 않으며 A/B 통과, 센서/평가GT 종점거리 각각≤0.5m, 양쪽 속도≤0.2m/s ≥1s, 명령 적용·차체·정리/복원을 요구한다. 위치값은 평가 조건이며 Controller를 수정하지 않았다. 현재는 **OFFLINE VERIFIED / ACTUAL NOT_RUN**이다.

기존 10/2 Urban ego-only LIMITED ACTUAL PASS는 B 적색 정지까지다. Endpoint actual은 NOT_RUN, overshoot GT22.040094km/h는 OPEN, curve lead는 RESEARCH/PAUSED다. 원본 FAIL/result/설정/기존 테스트는 보존했다. actual0/모델 추론0/설치0/제어기 튜닝0/commit0/push0/Notion0.

최종 개발 목표2환경·정상IN_ODD90% 이상·파일럿 후 반복수 확정은 유지한다. 다음은 별도 Endpoint actual 단일 실행계획 검토다. [구현·검증 및 actual 계획](docs/M3_URBAN_ENDPOINT_OFFLINE_2026-10-10.md). 아래는 이전 시점의 상태이며 미승인/다음 행동 문구는 당시 기록이다.

---

# 2026-10-10 현재 목표 — 재개 점검 및 로드맵 검토 단계

사용자가 이번 대화에서 재확인한 목표는 **동일 코어를 사용하는 2개 대표 환경(A 도시형 복합 상호작용/B 다차선), 정상 IN_ODD 성공률90% 이상, 파일럿 후 본 평가 전 반복 횟수 확정**이다. 10/8 발표 후 새 기능·Core·정량 목표 변경을 확정한 것은 아니다. 아래 역사적 3환경/99%/100회 계획과 달리 현재 작업은 이 최신 사용자 지침을 따른다. clear 최대35km/h는 미달성 목표이며 collision0/적색신호 위반0/중대 센서고장 후 불안전 지속0은 별도 목표다.

Core는 목적지 기반 경로, lead/signal, 경로 기반 차선변경·측후방 확인, 교차차량 양보, 비신호 횡단보도 단일 보행자 감속·정지·이탈 확인 후 재출발, 목적지 정지, ODD/fault, ROS2 thin wrapper, ScenarioRunner/OpenSCENARIO 실제 연계, 반복평가다. 동적 재탐색·악천후 확대·공격적 gap acceptance는 확장, LiDAR는 Core 제외. 센서 수/배치와 Town15는 미확정이다.

M0/M1/M2 완료 범위와10/2 Urban ego-only LIMITED ACTUAL PASS를 유지하며 M3전체/M4/M5는 미완료다. endpoint NOT_EXERCISED,20km/h 요청 대비GT max22.040094km/h overshoot OPEN,curve lead RESEARCH/PAUSED를 유지한다. 10/3은 시연 재현이다.

현재 파일 기준은 성공 당시와 일치하지만 재개 오프라인 검사29개 중16PASS/12환경ERROR/1SKIP(exit1)로 일부 미완료다. 다음 권장안은 ERROR12 재확인 후 **endpoint 종료 경로 분리의 오프라인 구현**이며 아직 미승인이다. actual·설치·튜닝·commit/push 승인 없음. [점검·파일별 로드맵·12/10 내부 목표 일정](docs/DEVELOPMENT_RESUME_2026-10-10.md)을 참조한다.

아래 본문은 작성 당시 기록이며 과거 중지/next action/실행 승인을 현재 지시로 재사용하지 않는다.

---

# 2026-10-02 최신 상태 — 기능 개발 일시 중지 / 결과 정리 단계

**URBAN EGO-ONLY LIMITED ACTUAL PASS** — `m3urban-20261002-ego-only-02`.
검증 checkpoint: `6468719b17422f3c27cc511a8636a1cff6305159`. 실행 source checkpoint는 `4613276a88ec9794520aaa08860a603aaa9d2f43`이며 actual 전후 source/config/test 282파일 SHA256 변경0이다. 이번 동기화는 문서 정리이며 코드·설정·검증 결과를 바꾸지 않는다.

- M2 COMPLETE 유지. 센서 기반 localization·route following·직선/완만곡선 Controller 검증을 보존한다.
- 직선 앞차 기능 LIMITED FIRST INTEGRATION COMPLETE, RGB 신호 RED 정지/GREEN 재출발 LIMITED ACTUAL PASS. GREEN+정지 앞차 보호·재출발(384)과 RED+움직이는 앞차(명시적512)의 제한된 통합 PASS를 구분한다. 공용 detector 기본384이며 도시 ego-only는 detector/lead 입력을 사용하지 않는다.
- 이번 urban: 직선 → A RED 정상정지 → GREEN2 재출발 → A 통과 → junction188/road224 좌회전 완주·road8 진출 → B RED STOP_SIGNAL 정상정지. B 사전관측은 A retire 후 회전 중 시작하고 activation 후 fresh B를 소비했다. `lead_enabled=False`다.
- A RED hold12.10s, yaw 변화90.371193°, B activation source5191/age0.050000000745s, B RED hold1.000000015s, 정지선 관측 여유1.997490m, final sensor/GT speed0, body corridor minimum+0.444629m. collision/control INVALID/ABORT0, command825/825/825, server exit0/포트해제.
- B boundary는 OFFLINE FIX VERIFIED에 더해 이번 corrected actual에서 동작 확인. Original ego-only-01 FAIL은 그대로 보존한다. 원본 result의 PASS_PENDING_SERVER_EXIT는 수정하지 않고 assessment와 server exit0 receipt를 결합해 판정한다.
- **한계:** 요청20km/h 대비 GT max22.040094km/h overshoot OPEN ISSUE/not tuned; B UNKNOWN8cycle/SAFETY_STOP; endpoint NOT_EXERCISED; 화면 FPS NOT_MEASURED. Curve lead perception RESEARCH/PAUSED. M3 전체·production/general urban driving·30km/h·multi-seed/weather/traffic robustness 완료가 아니다. 과거 RenderThread exact root cause도 NOT_CONFIRMED다.
- **다음 단계:** 프로젝트 전체 평가표·발표·보고서 준비. Urban ego-only 기능개발은 현재 단계에서 종료했으며 추가 actual·overshoot/UNKNOWN 튜닝·endpoint 시험·curve lead 연구를 자동 진행하지 않는다. ROS2/OpenSCENARIO 및 미검증 확장 목표를 완료로 바꾸지 않는다.

[최종 actual 보고서](docs/M3_URBAN_EGO_ONLY_CORRECTED_ACTUAL_2026-10-02.md). GitHub는 코드·config·tests·경량 보고서, 로컬 `results/`는 원본 evidence, 미commit `CHATGPT_HANDOFF.md`는 상세 재개 문서, Notion은 사람이 읽는 진행 요약이다. OneDrive 경로에 있다는 사실만으로 cloud backup 완료를 뜻하지 않는다.

## 아래 본문은 2026-09-21까지의 역사 기록

아래의 “현재”, “다음”, “미구현/미착수”와 계획 표는 작성 당시 상태다. 최신 상태는 위 요약과 최종 actual 보고서를 따른다. 과거 계획·FAIL·완료 범위는 삭제하거나 소급 재판정하지 않는다.

---

# 최신 milestone — M2 공식 완료 (2026-09-21)

**M2 — Sensor-based Ego-State / Localization closed-loop validation COMPLETE**

M0/M1 이력 보존. 제한된 Town02 거의직선 약90m/20km/h에서 실제 GNSS+IMU EgoState 센서폐루프 N0정상3/3·N0편차2/2·N1세seed3/3 및 대표 GNSS packet loss INVALID/ABORT 안전중단을 검증했다. 주변 인지/일반도로/실차/모든fault 완료는 아니다. [공식 완료 범위](docs/M2_COMPLETE_2026-09-21.md).

2026-09-21 사용자 후속 결정: 최종 Core는 지정 Route의 직선·곡선, 앞차 추종/감속/정지, 신호 대응, 회전 준비용 인접 1개 차선변경, 좌/우회전, moderate traffic, 종점 정지다. 단일 차선 roundabout은 Strong Goal(필수 아님), 높은 교통밀도/복잡한 gap 상호작용은 Stretch다. 추월·한 번에 여러 차선 이동은 제외한다.

**M3 기본 설계 채택 / Planned:** 기존 GNSS+IMU + Front RGB + Front/Left/Right/Rear Radar. 전방 신호·앞차부터 검증하고 측후방 Shadow → Route-driven lane change로 확장한다. 센서 사양/모델/association/latency/gap 수치는 미정이며 구현·설치는 시작하지 않았다. [최신 M3-A~G 및 통합 목표](docs/M3_SCOPE_MULTI_RADAR_2026-09-21.md). M4 ROS2/OpenSCENARIO는 유지하고 M5는 기능별 반복 정량평가와 최종 통합 Route로 나눈다. M2 완료와 별도 Town04 mild curve 실제1회 PASS, 아래 과거 계획은 그대로 보존한다.

---
아래는 작성 당시 단계별 기록이며 소급 변경하지 않는다.

# M2-C0 준비 구현 — 2026-09-17

**M2-C0 closed-loop readiness implemented; actual sensor closed-loop NOT_RUN.**

M2-A는 오프라인 센서 계약, M2-B는 실제 센서 Shadow, M2-B2는 잡음 Shadow와 Entry/Completion 기준 고정, M2-C0는 2D 속도 및 READY/INVALID/ABORT 준비 구현이다. M0/M1의 GT 기반 완료 결과는 유지한다. 현재 주변 인지나 실제 센서 폐루프를 완료한 상태가 아니다.

첫 센서 폐루프의 향후 범위는 Town02 기존 약90m 빈 도로, 20km/h, GNSS+IMU, 동기20Hz/every-frame, N0다. N1은 N0 반복 검증 후 별도 승인, N2는 현재 단순 차분의 stress 한계로 제외한다. C0에서는 실제 주행 없이 후보 명령만 검증했다. Windows268/268 PASS, WSL은 직전267/267 PASS 및 최종268 승인서비스 차단 NOT_RUN을 구분한다. [구현 보고](docs/M2_C0_READINESS_2026-09-17.md).

---
아래는 이전 단계의 목표·상태 기록으로 보존한다.

# M2 범위 확정 및 M2-A 구현 — 2026-09-16 후속

**M2: Sensor-based Ego-State / Localization Closed-loop Validation.** GNSS+IMU로 EgoState를 구성하고 동적 GT를 차량 판단 입력으로 사용하지 않은 상태에서 기존 Route/Controller로 제한된 빈 도로 폐루프를 검증한다. 실제 신호·앞차·차선 인지 및 RGB/LiDAR는 M3다. M2를 Perception 완료로 표현하지 않는다.

현재는 **M2-A sensor contract/offline foundation implemented; actual CARLA sensor validation NOT_RUN**. 아래 최초 초안의 GNSS+IMU 미채택·M2 최소 Perception 표현은 이 후속 결정으로 구체화됐다. Contract Gate는 채택했고 성능 수치는 Shadow 분석 후 최종 시험 전에 freeze한다. M0/M1 사실·결과는 그대로다. [구현·검증 상세](docs/M2_A_OFFLINE_2026-09-16.md).

---
## 아래는 범위 확정 전 9/16 설계 기록


# 프로젝트 최신 목표 — 2026-09-16 Sensor-first 전환

> **적용 범위:** 아래는 M1 완료 이후의 새 계획이다. 2026-09-15까지의 계획과 검증 결과는 아래 과거 본문과 원래 결과 문서에 그대로 보존한다.

## 근거와 확정 수준

| 구분 | 내용 |
|---|---|
| 실제 확인된 사실 | M0 완료. M1은 Ground Truth(시뮬레이터 정답 상태) 기반 Route/Controller 폐루프 주행 검증이었다. |
| 조교 면담 의견 | 센서 기반 인지·판단·제어를 우선 완성하고, 목표를 과도하게 넓히지 않으며, 선택 근거와 반복 실험·실패 분석을 남기자는 의견. 수업 공식 합격 규정으로 해석하지 않는다. |
| 우리 설계 결정 | 9/16 사용자 승인에 따라 M2 이후를 Sensor-first(센서 입력 우선)로 전환한다. 기존 구조와 M1 기준점은 유지한다. |
| 검토 중인 후보 | 구체 센서 조합·도입 순서·인지 알고리즘·반복 횟수·ODD 가중치와 임계값. GNSS+IMU → RGB → LiDAR 및 반복 10회는 확정 요구사항이 아니다. |

## 최신 핵심 목표와 완료 범위

CARLA 센서에서 얻은 관측을 처리해 자기 위치와 주변 상황을 추정하고, 그 결과로 판단·제어하는 모듈형 자율주행 시스템을 직접 구현한다. 서로 다른 시나리오에서 성능과 실패를 정량적으로 평가한다. 시뮬레이션 검증을 실차 안전 보장으로 표현하지 않는다.

- **M0 완료:** 순수 Python 구조와 단위 테스트, 기존 개발환경 준비 결과를 유지한다.
- **M1 정의 범위 검증 완료:** Town02 약 90m 거의 직선 경로, 20km/h, Ground Truth 기반 경로·속도 제어와 종점 정지. 정상 3/3, 초기 ±0.5m 편차 2/2, 보완 후 실제 Ctrl+C 1/1 PASS.
- 정상·편차 시험은 촬영 중단 보완 전 코드, Ctrl+C 최종 시험은 보완 후 코드에서 검증됐다. 이 차이와 실패 이력을 보존한다. 상세 수치·합격 기준은 [M1 최종 검증](docs/M1_FINAL_VALIDATION_2026-09-15.md)을 따른다.
- M1을 센서 기반 인지 검증으로 바꾸어 부르지 않는다. 곡선·신호·전방 차량·ROS2·OpenSCENARIO는 아직 실제 검증되지 않았다.

## 기본 목표와 확장 목표

| 단계 | 9/16부터 적용할 계획 | 현재 상태 |
|---|---|---|
| M2 | 실제 센서 입력, 최소 Perception(인지) / Localization(측위), 센서 기반 자기 상태, GT와 독립 비교 | 입력 계약과 최소 검증 기준을 정할 설계 단계 |
| M3 | 센서 기반 신호·전방 차량 대응, Route와 Scenario 분리, 기존 Behavior 연결 | 계획 |
| M4 | ROS2 통신 모듈화 후 OpenSCENARIO / ScenarioRunner 통합 | 계획, 버전·설치는 별도 검토 |
| M5 | 반복·조건 변화 평가, 실패 분석, 재현 절차와 최종 문서·영상·코드 정리 | 계획. 기록 체계는 M2부터 적용 |
| Stretch Goal | ODD Monitor, DEGRADED, TAKEOVER_REQUESTED, Fallback / Minimal Risk Stop | 기본 목표 안정화 이후 선택 확장 |

Autoware는 핵심 로드맵에서 제외한다. 과거 검토 이력은 유지하며, 필요하면 최종 선택 비교 대상으로만 재검토한다. ODD(시스템이 동작하도록 정한 환경 범위)의 Hard Constraint + Weighted Risk Score는 후보 설계로 보존하며 수치를 확정하지 않는다.

기존 Adapter → WorldState → Behavior → MotionTarget → Controller를 폐기하지 않는다. 센서 주행 경로에는 Perception/Localization을 추가하고, GT는 별도의 평가 경로로 분리한다. 센서 조합과 정적 지도·경로 정보의 허용 범위는 [M2 계약 초안](docs/M2_SENSOR_CONTRACT_PLAN.md)에서 다음 단계에 확정한다.

근거·완료 조건·리스크는 [9/16 로드맵](docs/ROADMAP_SENSOR_FIRST_2026-09-16.md), 설계 변경 이력은 [결정 기록](docs/DECISIONS.md)을 참조한다.

---

# 2026-09-15까지의 프로젝트 설명과 계획 — 과거 원문 보존

아래의 단계 번호·도입 순서·미구현 설명은 작성 당시 상태다. 현재 목표와 다음 작업은 위 9/16 계획이 우선하며, 과거 사실을 새 계획으로 소급 변경하지 않는다.


# CARLA 기반 모듈형 자율주행 시스템 구현 및 시나리오 기반 성능 평가

최신 상태(2026-09-15): M0/1A/1B/1C 완료 유지. M1 정의 범위 검증 완료: 정상3/3·초기 ±0.5m 편차2/2·실제 Ctrl+C1/1 PASS. Town02 약90m 거의 직선 경로·20km/h·Ground Truth·capture=true 범위이며 전체 자율주행 프로젝트 완료가 아니다. 곡선·신호·앞차·ROS2·OpenSCENARIO는 미검증이다. 상세 [최종 검증](docs/M1_FINAL_VALIDATION_2026-09-15.md). 월요일~수요일 원격제어 데스크톱 사용 가능 정보는 문제 해결 사례로 분류하지 않는다. D1 후속 통합 호환성은 별도 검증한다.

현재 방향 갱신: 2026-09-10. 목표: CARLA 환경에서 경로 추종·신호 대응·전방 차량 대응을 위한 판단·제어 로직을 직접 구현하고, ROS2와 OpenSCENARIO를 연동하여 반복 가능한 시나리오에서 직접 구현한 로직의 성능과 개선 효과를 정량적으로 평가한다.

기본 추진 방향 A: CARLA + Python 직접 구현 + ROS2 + OpenSCENARIO. 목표와 스택 방향을 선택한 것이며 호환 버전·OS·설치 방식이나 실제 통합 성공을 확정한 것은 아니다.
M0 결과, F1~F5, 운영/제외 범위, M0~M5 구조는 보존한다.

## 목표와 요구사항 상태

가상 도로의 지정 경로를 주행하며 신호등과 전방 차량에 대응하고 반복 가능한 시나리오에서 성능을 평가한다. 아래 F1~F5와 M0~M5는 사용자와 정한 프로젝트 계획이다. 수업 최종 합격 조건 자체로 확정된 것은 아니다. 수업 근거는 docs/COURSE_REQUIREMENTS.md에 별도로 기록한다.

- F1: 미리 지정한 경로 추종.
- F2: 빨간 신호 정지와 초록 신호 재출발.
- F3: 같은 차로 전방 차량 추종 및 감속·정지.
- F4: 시나리오 설정 기반 실행.
- F5: 로그 저장, 성공/실패 판정과 성능 분석.

## 운영 범위

실제로 검증한 지도 1개, 짧은 고정 경로, 같은 차로 유지, 맑은 낮과 건조 노면, 전방 차량 우선 1대, 필요한 경우 신호 있는 단순 직진 교차로. 초기 20 km/h, 실제 검증 후 최대 30 km/h 수준을 검토한다. 복잡한 자동 교통보다 통제 가능한 조건을 우선한다. M1 검증 지도·경로·생성 위치는 config/m1_route.json에 고정되어 있으며, 현재 실제 검증은 주변 교통이 없는 약90m 거의 직선 경로에 한정한다.

제외: 차선 변경·추월·주차, 복잡한 비보호 교차로, SLAM(주변 지도 작성과 자기 위치 추정)·새 지도, 센서 융합, 대규모 딥러닝, MPC(미래 움직임을 최적화하는 제어)·강화학습, 전체 스택 재구현, 실차 연결, KITTI/Waymo 등 대용량 데이터셋 별도 프로젝트.

## 기술 계획

발표 자료 확보도 기존 개발 기록에 포함한다. 실제 주행 영상, 구조·환경·진행 도식, 실패 해결 및 정량 비교 자료를 기능 단계에 맞춰 남긴다. 설계/구현/실제 검증을 구분하며 자료 제작을 위한 별도 GUI는 현재 범위에 추가하지 않는다. 시점·우선순위·근거 연결은 [발표 자료 기록 방침](docs/PRESENTATION_EVIDENCE_PLAN.md)을 따른다.

A 방향에서 판단·제어 로직을 직접 구현하고 ROS2(프로그램 간 상태·명령 통신)와 OpenSCENARIO(시나리오 표준 형식)를 통합한다. 호환 ScenarioRunner 등 실행 도구의 구체 조합은 후속 조사 대상이다. Git/GitHub 활용 계획을 유지하며 수업의 세부 활용 방식은 안내 대기다.

직접 기여: 경로 추종, 신호/앞 차량을 함께 고려한 판단, 조향/가감속 제어와 개선. 통합 기여: CARLA 상태/제어, ROS2 실제 송수신, 표준 시나리오 실행. 평가 기여: 로그·지표와 기본 구현 대비 개선 효과 분석. 최종 결과물을 CARLA+Python 단일 프로그램으로 한정하지 않는다. 현재 구현 완료를 뜻하지 않는다.

B(CARLA+ROS2+Autoware+OpenSCENARIO)는 미채택 대안으로 보존한다. 직접 판단·제어를 구현하고 이해하려는 사용자 목표에 따라 A를 기본 추진 방향으로 선택했다. B가 불가능하거나 열등하다는 기술 평가를 수행한 것은 아니다. Autoware는 현재 기본 구성에 포함하지 않으며 기능/통합 이점이 환경 구축 난이도, CARLA/ROS2 통합 난이도, 프로젝트 기간, 직접 구현·수정 범위, 결과 분석·비교 가능성, 수업 적합성에 비추어 충분할 때 재검토한다. Docker/OpenCV/Open3D/C++ 등도 구체적 필요가 있을 때 검토한다.

프로젝트 목표와 직접 구현 범위 확인 → 사용할 소프트웨어 스택 결정 → 각 프로그램의 호환 버전 조사 → OS/실행 환경 결정 → 필요한 설치 승인 → M1 실제 실행. 현재 목표와 기본 스택 방향을 정하고 호환 후보 조사를 마쳤다(docs/COMPATIBILITY_RESEARCH.md). 다음은 장비 확인과 조합/실행 환경 선정이다. 조교가 ROS2 Humble을 권장했지만 채택 버전은 미확정이다. UE4/UE5 문서와 native interface/별도 bridge를 구별하고 OS/설치 방식을 미리 고정하지 않는다.

초기에는 Ground Truth(시뮬레이터의 정답 정보)로 판단·제어를 검증한다. 최종 센서 기반 인식과 정답 정보의 사용 범위는 별도 판단하며 두 종류의 입력을 혼동하지 않는다.

## 단계와 완료 조건

M0~M5 구조와 아래 조건은 유지한다. 후속 통합 조사 결과에 따라 M2~M4 세부 조건을 조정할 수 있으나 변경 근거를 기록하며 지금 임의로 단계를 완료하거나 다시 시작하지 않는다.

| 단계 | 완료 증거 | 현재 상태 |
|---|---|---|
| M0 초기화 | 로컬 파일, 환경 검사, 순수 Python 테스트, 다음 행동 | 완료, 기존 증거 STATUS.md에 보존 |
| M1 첫 경로 | 서버 연결·생성·상태·제어·정리, 우리 경로 추종과 실제 로그 | 정의 범위 검증 완료: 정상3/3·편차2/2·Ctrl+C1/1, 약90m 거의 직선 한정 |
| M2 ROS2 | 실제 상태/명령 송수신 및 차량 반영, 시간/좌표/지연 검증, 직접 연결 기준 버전 보존 | 미착수 |
| M3 기본 3종 | 일반/신호 정지·재출발/앞 차량 추종·정지 실제 실행과 평가 | 미착수 |
| M4 표준·반복 | OpenSCENARIO 최소 1개 실제 실행, 설정 반복, baseline/ablation, 실패 분석 | 미착수 |
| M5 제출 | 팀원 재실행, README·출처·결과·영상·보고서 및 코드 이해 | 미착수 |

baseline은 비교 기준 구현, ablation은 일부 기능을 제한한 비교다. M1은 첫 작동 기준일 뿐 전체 과목 완료가 아니다. M3 안정화 전에는 선택 기능 확장보다 통합·평가·제출을 우선한다.

최종 완료 제안: F1~F5, M2 및 M4 통합의 실제 증거, 팀원 재현, 수치 목표를 최종 비교 전에 고정한 시험 보고서, 라이선스/AI 사용 공개와 수업 제출물 충족. 교수님 확인 결과로 이 기준을 변경하며 DECISIONS.md에 변경 이력을 남긴다.

## 수업 답변과 남은 결정

사용자 전달 조교 답변: 고정된 직접 구현량보다 목표의 명확성과 달성이 중요하며 목표에 맞는 직접 구현·수정·개선이 바람직하다. A 같은 구성은 괜찮다는 의견이며 전체 호환성/최종 결과물의 완성 승인이 아니다. 초기 Ground Truth 판단·제어 검증은 가능하다는 답변을 받았다.

ROS2 Humble 권장, 미래자동차사업단/학과 장비 대여 가능 여부 문의, 필요시 직접 환경 구축 안내를 받았다. 장비·설치 이미지 제공 확약은 아니다. GitHub 활용·최종 제출·평가 상세는 발표 당일 안내 예정이다. AI 규정·실제 날짜는 답변에서 확인되지 않았다. 팀원·역할·가용 기간도 미확인이다. 상세 출처 구분은 docs/COURSE_REQUIREMENTS.md를 따른다.
