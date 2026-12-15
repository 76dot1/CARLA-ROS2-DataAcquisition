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

운영11파일에 Abort 제동 우선 전달과 명시적 `phase_brake_only_live3_functional_v1` 초기 대기 정책을 구현했다. 집중 Python 고유52 PASS(실행65·중복13), 중첩PowerShell18. 새 profile은 첫 준비/첫 RGB만 고정 owner 상위 기한을 사용하고 이후2초/.2초 계약은 유지한다.

실제 준비는 **LIVE3_ENVIRONMENT_BLOCKED**. 새 helper 텍스트 복사로 Bash LF→CRLF, `pipefail` 뒤 CR로 exit2. WSL신규1·Plan1 exit0 이후 ROS import 전에 중단. UAC/CARLA/SR/DDS/추론/차량명령0·정상0/3, 초기2초NOT_RUN·AbortNOT_EXERCISED. holderSTOP/exit0·잔존0·최종WSLStopped, 방화벽/WER무변경. 복원 불필요이며 실제 Actor/World복원 성공으로 세지 않는다. 수정후 재시도0, 승인예산소진. M4 INCOMPLETE/기존62실패 보존.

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

## 2026-10-14 — 재개21: 시험 날씨 계약 미확인 / 재추론 보류

재개19 초기·Actor전·복원날씨는30°/250°/cloud10/fog10으로 M3ClearNoon45°/−1°/cloud5/fog2와 다름. FOLLOW중 실제weather readback미기록으로 맑은주간 일치UNKNOWN/NOT_VERIFIED. XOSC날씨미지정과 공식SR기본날씨 적용경로 확인, 실제적용값/오분류인과관계UNKNOWN. 복원PASS를시험조건PASS로사용하지않음. 조건부 RGB4장추론NOT_RUN, CARLA/UAC0·운영코드수정0. 저장근거정합성exit0. 다음은 별도승인 후 명시적맑은주간 적용·SR초기화후readback게이트 최소보완. 재개19NOT_PASSED/64명령readbackPASS·재개20분석·과거OPEN 유지. [상세](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md), [활성V2](CHATGPT_HANDOFF_V2.md).

---

## 2026-10-14 — 재개20: 관측 소실 단계 확인 / 운영 코드 변경0

저장 RGB/Radar 분석에서 114220의 큰 차량영역이 suitcase0.556560으로 출력되어 클래스 제외됐고, 남은 차량10개도0.1미만이라 연결0→유효선행차소실→안전중단한 것을 확인했다. 0.071740은 다른 작은 bbox의 차량최댓값이다. Radar70점 중54점은 제외된 큰상자에 기하적으로 겹치지만 실제연결·차량정체성 성공이 아니다. 분류변화의 근본원인UNKNOWN, 임계값불변. 저장출력5프레임재계산·집중7PASS, 실제추론/CARLA/UAC0·운영소스변경0. 다음은 새승인 후 저장RGB 고정조건 검출재현 검토. 재개19 readback64/64·안전제동·정리PASS, 전체FOLLOW NOT_PASSED·18초만료미검증·M4미완료 유지. [상세](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md), [활성V2](CHATGPT_HANDOFF_V2.md).

---

## 2026-10-14 기록 — 재개19(10/13 actual): 정상 readback PASS / FOLLOW NOT_PASSED

새서버1·FOLLOW1, 64개 정상명령 다음frame readback64/64 PASS. FOLLOW_ACTIVE3.20s에 유효선행차 상실로 안전제동·다음tick 확인 후 종료했다. frame114220 추론SUCCESS/최대차량confidence0.071740<기존0.1·Radar70점·선택exists=false. 신뢰도 급락원인OPEN, threshold변경0. GT최고8.736km/h·전진5.025m·최종gap4.966m·정상정지hold0s로 전체NOT_PASSED. 18초만료·정상완료 actual 미도달. Actor111→111/신규0, 같은Town02 World·settings/weather/view복원, 서버exit0, Windows독립원복PASS. 재시도0/M4미완료/ROS2미통합/과거FAIL·RGBtimeout/UE원인OPEN 유지. 상세 [V2](CHATGPT_HANDOFF_V2.md), [M4보고서](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md).

---

## 2026-10-13 — M4 재개18: FOLLOW 실행경계 오프라인 PASS / actual NOT_RUN

정상명령을 다음 기존 SR frame에서 readback(throttle/brake/steer·flag) 확인한 뒤에만 다음가속/평가를 허용하도록 보완했다. 불일치·예외·stale frame은 즉시제동, 다음tick 제동미확인은 PASS차단. FOLLOW_ACTIVE에서 한 번 시작하는18초 단일 종료owner와 조기정지후보/timeout/abort 분리, 실행XOSC사본의 레거시18초3경로 제거를 구현했다. 신규24+관련60=84PASS/exit0; 공식schema/parser/Act·Event·Story트리 및 manager종료/cleanup 대역PASS. 실제CARLA/Client/RPC/추론/UAC0.

재개16 BRAKE_ONLY actualPASS·재개17 PREFLIGHT_BLOCKED·V1/과거V2·실제원본 유지. 다음은 새승인 후 M4Town02/warmup0/동일World 경로를 새정상FOLLOW ID에 연결하는 사전검사와 단일actual 검토. 기존승인ID별분기 때문에 Legacy 경로로 자동진입하지 않도록 확인 필요. 정상FOLLOW NOT_RUN/M4미완료, RGBtimeout/Unreal근본원인OPEN. 상세 [M4보고서](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md), `results/analysis/2026-10-12-m4-system-integration/resume-18/`.

---

## 2026-10-13 — M4 재개17: FOLLOW 사전검사 차단 / 실제 NOT_RUN

이번요청의 정상명령 readback·불일치중단 및 FOLLOW활성화 기준18초 연결이 기존경로에서 미충족. 정상경로get_control0/abort없음, normal_start가XOSC종료조건에미연결임을 작은대역으로 확인했다. PREFLIGHT_BLOCKED이며 주행성능FAIL아님. UAC/서버/Client·RPC/추론/실제throttle/FOLLOW모두0, 시스템변경0. 다음하나는 FOLLOW실행경계 최소오프라인보완이다. 재개16무가속actualPASS·과거실패·RGBtimeout/UE근본원인OPEN·M4미완료 유지. [V2](CHATGPT_HANDOFF_V2.md), [보고서](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md).

---

## 2026-10-13 — M4 재개16: 무가속 단일 실제 진단 PASS

`m4sr-20261013-town02-brake-only-16` 서버1회/exit0. 공식마찰Actor116 반환핸들등록→manager반환→destroy1회/true→최종부재 PASS. 초기/최종111개 ID/type 동일, 신규잔존0/초기누락0. 안정화1.30s/hold1s, GNSS/IMU/RGB/Radar 각2callback·4-origin·front PASS, 첫liveRGB1.403661279s<2s/warmup0, workerEOF/exit0. 양의throttle0/FOLLOW0. Town02 A~E World`2958089363121415066` 동일/load0, settings/weather/view/RPC복원PASS. 서버정상종료와 프로세스·포트0 각각PASS. Apply/Restore0, 방화벽Active/Persistent·WER독립원복PASS.

제한된BRAKE_ONLY actualPASS이며 정상FOLLOWNOT_RUN/M4미완료. 과거06/08/12/14 NOT_PASSED, RGBtimeout/Unreal근본원인OPEN 유지. 다음은 새승인후 정지선행차FOLLOW 단일시험 조건제안. 추가실행0/commit·push·Notion0. [V2](CHATGPT_HANDOFF_V2.md), [보고서](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md).

---

## 2026-10-13 — M4 재개15: 확인된 마찰 Actor 소유권·단일 정리 오프라인 보완

확인된 공식마찰Actor 반환핸들의 세션/World/호출경로 기반등록 및 manager정리시도 후 단일destroy 보완. 신규18+관련7=25오프라인PASS/exit0, actual NOT_RUN. 기존unknown차단/전체신규Actor잔존FAIL/코어·센서·PI·2초·warmup0 불변. 재개14 NOT_PASSED·FOLLOWNOT_RUN/M4미완료·재개12timeout/UE원인OPEN 유지. 다음은 별도승인후 동일World BRAKE_ONLY에서 단일제거·전체신규잔존0 실측. [V2](CHATGPT_HANDOFF_V2.md), [보고서](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md).

---

## 2026-10-13 — M4 재개14: 첫 live RGB 성공 / 마찰 Actor 정리 누락 실측 확인

전체NOT_PASSED(신규Actor정리FAIL). 첫live RGB warmup0/1회 왕복1.385971s로2초내성공·센서준비PASS, 이전timeout원인UNKNOWN. 이번116=static.trigger.friction은 공식ChangeRoadFriction 직접생성/pool미등록/최종잔존 실측확정; 역사적116은소급확정금지. 안정화1.30s/연속1s PASS, 양의throttle0/FOLLOW0. Town02 A~E 동일World343718626765867280/load0, settings/weather/view PASS·전체Actor복원FAIL. 서버1/exit0, 워커EOF/exit0/kill0, Windows Apply/Restore각0·독립원복PASS. 다음은 확인된마찰Actor 핸들소유권·단일정리 보완(새지시필요). 추가실행0, M4미완료/UE원인OPEN/과거FAIL유지. 상세 [보고서](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md), [V2](CHATGPT_HANDOFF_V2.md).

---

## 2026-10-13 — M4 재개13: 오프라인 분석·계측 완료 / actual 해결 미검증

첫live RGB timeout 내부 원인UNKNOWN; READY는 모델로딩이며 첫추론완료 아님. worker-9는 부모 failure 즉시kill CONFIRMED. Actor116 실제 타입/생성/정리책임UNKNOWN, 공식 기본friction Actor의 pool 미등록은 코드·대역 확인. 임의삭제나warmup/timeout변경 없이 단계기록·생성호출부·전체신규Actor잔존 gate를 보완했다. 최종관련44PASS/exit0; 실제 실행·UAC0.

재개12 동일World/설정복원/서버정상종료의 제한PASS 및 전체NOT_PASSED/FOLLOWNOT_RUN/M4미완료 유지. Unreal원인OPEN. 다음은 별도 새 지시를 받은 무가속 계측 진단이며 자동 실행하지 않는다. [활성 인계](CHATGPT_HANDOFF_V2.md), [근거](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md). 과거 이력은 아래 보존.

---

## 2026-10-13 — M4 재개12: 종료코드 수정·동일 Town02 World 복원 PASS / 센서 준비·전체 Actor 정리 미완료

**PowerShell 반환 오류는 실제 경로에서 해결됐다. 초기 Town02와 A~E 동일 World, 차량 안정화, settings/weather/view 복원, 서버 정상 종료 및 Windows 원복은 PASS. 실제 센서 준비와 전체 신규 Actor 정리는 미완료여서 전체 NOT_PASSED다.** 정상 FOLLOW NOT_RUN/M4 미완료 유지.

새 `m4sr-20261013-town02-brake-only-12`, Apply1/Restore1 각각exit0·독립readback PASS, 서버1회 PID24488/exit0·supervisor0·프로세스/포트0. Runtime1/상위1은 실제 `DETECTOR:BACKEND_TIMEOUT` 실패 전달이며 이전 미정의 `$LASTEXITCODE` 오류가 아니다. 재시도·양의throttle·정상주행0. 실제map `Carla/Maps/Town02`, A~E 모두 World ID `10247883297819353136`, 프로젝트/SR Client map API 시도·전달0/복원load0.

ActorPreparation1.30s/안정연속1.00s PASS·수평변위0. GNSS/IMU/RGB/Radar 각각2 callback(frame118850/118851), Radar60/67점. 첫 실제RGB 추론이 기존2s 응답제한을 초과해 센서readiness FAIL/4-origin 최종readiness 미확인, 저장RGB warmup0. 워커420은 종료-9/forced_kill, alive=false로 종료됐지만 정상정리FAIL. 센서·명시소유 차량/충돌센서8개는 제거, vehicle/walker/sensor 최종0. 다만 초기없던 **Actor116이 최종목록에 남아 전체 신규Actor잔존0 FAIL**. 타입·소유권 실측 미기록이며 공식 ChangeRoadFriction이 static.trigger.friction을 직접 spawn하는 코드와 관련 가능성만 있다(가설).

중간목록 차량2/센서6은 PENDING으로 보존하고 뒤 최종범주0과 구분했다. settings/weather 일치·view 위치/각오차0·같은World RPC readback은 PASS지만 모든 환경Actor 복원 완료로 확대하지 않는다. 이번 서버 충돌 관측없음·WER덤프0, 재개06/08 NOT_PASSED 및 Unreal 근본원인OPEN 유지.

실제 `resume-12/invoke-admin.ps1` 성공시exit0/실패자식code보존, `run-once.ps1`은 별도 PowerShell 자식의code를 직접수집. 실제helper/parent 대역8PASS 및 새승인분기PASS; 전체회귀·저장RGB재추론0. runtime/supervisor는 새승인·Run/예산 바인딩만 추가, 코어·PI·센서·Launcher기본/공식SR/XOSC/렌더/수치 불변. V1·과거V2·actual/덤프·미커밋 보존, commit/push/Notion0.

다음 하나: **저장 근거로 첫 실제RGB 응답 timeout과 추가Actor116의 생성·정리 소유권을 오프라인 점검**. 한 번 더 실행하거나 timeout/센서기준을 완화하지 않는다. 정상FOLLOW 재개는 아직 보류. raw `results/m4/m4sr-20261013-town02-brake-only-12/` 및 `-checks/`, `-server/`; 파생판정/검사/Windows영수증/보존대조 `results/analysis/2026-10-12-m4-system-integration/resume-12/`. 상세는 기존 M4 시스템통합 보고서 상단.

---

## 2026-10-13 — M4 재개11: UAC Apply·Restore PASS / 실행 보조 종료코드 전달 오류 / CARLA NOT_RUN

**이번에는 UAC를 통과했지만 실제 초기 Town02·동일 World 유지·Actor 정리·World 설정복원·서버 정상종료는 확인하지 못했다(NOT_RUN).** 새 `m4sr-20261013-town02-brake-only-11`의 Apply 관리자 프로세스 exit0/설정 적용·내부 readback PASS 후, 상위 스크립트가 미정의 `$LASTEXITCODE`를 읽다가 중단했다. 관리자 작업 실패가 아니라 성공 반환 전달 오류다. 정식 Restore도1회/exit0으로 완료하고 별도 독립 readback PASS를 확인했다. 서버·Client/RPC·Actor·센서·추론·양의throttle·정상FOLLOW·자동재시도0.

새 승인ID/Run/예산 연결만 runtime·supervisor에 추가; 재개10의 World/센서/안정화/제동 로직 및 Launcher 기본값 그대로. 새 승인 분기와 금지 범위 검사 PASS, 기존5PASS는 재실행 없이 재사용. 성공 helper의 명시적 `exit 0` 누락→StrictMode 오류를 작은 별도 PowerShell 대역으로 재현하고 `exit 0` 추가 시 반환 성공을 확인했다. 실제 호출 원본은 보존했으며 수정 대역으로 UAC/서버를 다시 호출하지 않았다.

방화벽 두 규칙은 양 저장소에서 원래 Any·DeferToUser 등 모든 필드 복원, 앱별 WER 키 제거, 관련 프로세스·포트0 독립확인. 새 덤프폴더의 쓰기 확인 파일은 보존. 상위 `execution-closed.json`의 ApplyExit/RestoreExit null은 전달 오류이며 실제 관리자 자식 exit0과 구분한다. 준비 완료 approval·서버 예산·runtime 원본은 생성되지 않았다.

다음 하나: **다음 실행 보조 스크립트에 성공반환 `exit 0`을 적용한 뒤 새 승인·새 기록으로 동일 무가속 진단**. 이번에는 추가 UAC/서버 재시도 없이 종료. 재개06/08 NOT_PASSED·Unreal 원인 OPEN·정상FOLLOW NOT_RUN/M4미완료 유지. V1·과거V2·raw/덤프·미커밋 보존, commit/push/Notion0. 재개10의 OS 취소 메시지는 직접 취소자나 창 표시 여부의 증거가 아니며, 사용자가 창을 놓쳤을 가능성도 미확정이다. 이번 UAC 통과를 모든 원격접속 방식의 호환성 증명으로 해석하지 않는다. 근거 `results/analysis/2026-10-12-m4-system-integration/resume-11/`, 상세 보고서 상단.

---

## 2026-10-13 — M4 재개10: UAC 취소로 실제 진단 NOT_RUN

**실제 초기 Town02·동일 World·센서 준비·정리·설정 복원·서버 종료는 이번에 확인하지 못했다.** Windows 권한 요청이 `사용자가 작업을 취소했습니다`로 종료되어 설정 적용 전 차단됐다. 새 계획 Run `m4sr-20261013-town02-brake-only-10`, UAC Apply 요청1회, 상위 실행 exit1/`DIAGNOSTICS_APPLY_FAILED`; 서버·Client/RPC·Actor·센서·추론·정상주행·양의 throttle·자동 재시도 모두0. 서버 exit은 없음(NOT_RUN).

사후 독립 readback PASS: 방화벽 두 규칙의 PersistentStore/ActiveStore 모두 원래 Any·DeferToUser와 일치, CARLA WER 키·이번 덤프폴더 없음, 관련 프로세스·TCP/UDP 포트0. 설정을 적용하지 않았으므로 원복 호출도 NOT_RUN이며, 이를 실제 원복시험 PASS로 부르지 않는다.

실행 전 최소 보완: A~E의 서버 World.id·지도·frame·simulation time 기록과 동일성 검사, 공급한 SR/프로젝트 Client의 지도 변경 API 시도 기록·호출 전 차단, 재개10 저장 RGB 워밍업 생략, 새 승인·Run ID·서버1회 예산 분리. 관련 Python5PASS/exit0 및 PowerShell 구문·승인 분기 PASS. 코어·ActorPreparation·BRAKE_ONLY 최종 경계·센서 기준·Launcher 기본값 불변. 실제 적용효과는 미검증이다.

다음 하나: **새 재개 지시가 있을 때 정식 UAC부터 같은 무가속 M4Town02 진단을 새 기록으로 수행**. 현재 권한창 반복 요청·서버 실행0, 정상 FOLLOW 준비완료 판정 불가. 재개06/08 NOT_PASSED·World복원 NOT_VERIFIED, Unreal 원인 OPEN, M4미완료 유지. V1·과거V2·실제 원본·기존 미커밋 보존, commit/push/Notion0. 근거: `results/analysis/2026-10-12-m4-system-integration/resume-10/`의 `preparation-assessment.json`, `admin-apply-result.json`, `execution-closed.json`, `post-cancel-readback.json`, `boundary-tests.log`, `preservation-check.json`.

---

## 2026-10-13 — M4 재개09: Town02 초기 실행 구조 준비 / native 충돌 원인 OPEN

A안 M4Town02 초기설정 사본·엄격한 실제map/WorldID gate 준비. 동일지도 무로딩 복원/다른지도 Legacy 복원 유지, Actor 중간PENDING와 최종잔존 분리. Python17PASS·PS13+26 assertions PASS/exit0(오프라인). 실제지도적용·충돌회피 NOT_RUN/원인OPEN, 서버·RPC·UAC0. 재개06/08 NOT_PASSED/FOLLOW NOT_RUN/M4미완료 유지. [상세](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md), [활성V2](CHATGPT_HANDOFF_V2.md). V1/과거기록/미커밋·raw보존, commit/push/Notion0.

---

## 2026-10-13 — M4 재개08 결과

`m4sr-20261013-brake-only-08` 서버1회/정상주행0/양의throttle0/재시도0. ActorPreparation1.30s내 연속1s PASS, 실제 GNSS/IMU/RGB/Radar2/2 및 live RF-DETR1회 PASS. 센서·워커정리PASS, 즉시Ego잔존경고후 최종Actor목록0 확인. 초기지도복원 load_world 중 재충돌(runtime139/server3)로 World복원 NOT_VERIFIED/전체NOT_PASSED. Windows원복독립PASS·프로세스/포트0. 정상FOLLOW NOT_RUN, M4미완료. 다음은 새 crash/복원호출·Actor확인경계 오프라인검토, 새실행은별도승인. 코어/기준/기존PASS·FAIL보존. 상세는 docs/M4_SYSTEM_INTEGRATION_2026-10-12.md 상단 및 results/analysis/2026-10-12-m4-system-integration/resume-08/actual-assessment.json. 추가실행·튜닝·commit/push/Notion0.

---

## 2026-10-13 최신 — M4 재개07 오프라인 경계 수정

Actor안착 전 정지lead검사를 시작한 연결문제 확인·M4준비단계 분리. 두Actor 3D≤0.2m/s 연속1s/제한2s→센서생성·기존readiness. 정리Provider단일소유/World복원단계 영수증·서버불능 미확인 판정 추가. Python17PASS/상위복원3사례PASS(모두대역). 로컬일치PDB로 서버충돌 지점 FLandscapeRenderSystem::FGetSectionLODBiasesTask::AnyThreadTask+0x76 확인, 유발원인OPEN. 이번서버/RPC/주행0; 재개06 NOT_PASSED/FOLLOW NOT_RUN/World복원미확인 유지. [보고서](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md). 과거FAIL·미커밋·V1/원본 보존, commit/push/Notion0.

---

## 2026-10-12 최신 — M4 재개06 부분진입 / 실제 FOLLOW 미실행

초기Town10HD_Opt→공식Town02 로딩·엄격검사·Ego/lead/센서생성까지 확인. 첫 준비frame54625/t4.2025186755s에서 lead수직낙하1.47m/s가 정지표적 안전검사를 위반하여 중단. 정상throttle0, 실제센서관측0, FOLLOW성능 미평가. 이후 서버 ACCESS_VIOLATION/exit3·Client timeout/exit134, Actor전체정리·World복원 미확인. 전체NOT_PASSED. 서버1회/가속주행시도0/재실행0. 센서·worker정리 근거 있음, 프로세스/포트0·Windows원복 독립PASS. Unreal 미니덤프 보존. 다음은 초기안정화·복원장애 오프라인분석. [보고서](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md). 기존FAIL·미검증·재개04복원미확인 유지.

---

## 2026-10-12 최신 — M4 재개05 지도 검사 시점 최소 수정

읽기진단 서버1회: client/server `0.9.16`, 초기 `Carla/Maps/Town10HD_Opt`로 MAP_MISMATCH 재현. 공식 Town02 로딩 전의 검사 순서가 원인. 초기 복원상태 검증과 로딩후 Town02 엄격검사 분리, 관련10 PASS. 실제 지도 로딩·센서·주행0, M4 actual NOT_RUN. 서버/진단exit0·프로세스/포트0·Windows 원복 독립PASS. 재개04 World복원 미확인 유지. [보고서](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md). 추가실행/commit/push/Notion0, 기존FAIL·보류상태 유지.

---

## 2026-10-12 최신 — M4 재개04: 방화벽 준비 통과, 실제 주행 NOT_RUN

Block→주소/포트 적용과 WER readback PASS. 서버1회·RPC 연결/초기상태조회 후 버전·지도 일치검사에서 차단. 비교 원값 미보존으로 불일치 항목 미확정. 공식 runtime parser/Actor/실제센서/차량명령/주행0. 인지 worker는 저장RGB 워밍업만 성공. 서버exit0/workerexit0/runtimeexit1, Actor목록·관련프로세스/포트0. World복원 미확인. 방화벽/WER Restore exit0 및 독립원본대조 PASS. 종료파일 충돌로 집계오류/최종NOT_PASSED를 원문보존; 주행성능FAIL 아님. 두 기록 오류만 종료 후수정하고 각1검사PASS, 추가서버0. [보고서](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md). 기존상태·FAIL 유지.

---

## 2026-10-12 최신 — M4 준비 방화벽 속성 충돌 / 원복 검증 완료

재개03: 새 명시적 승인·관찰 확인 면제로 진행. UAC 허용/Apply실행 후 기존 CARLA 두 규칙 DeferToUser와 주소 제한 조건 충돌로 exit1. WER 부분 적용은 Restore exit0 및 독립 읽기로 원복 확인; 규칙 원래값/프로세스·포트0. 서버·Client/RPC·주행0, actual NOT_RUN이며 성능 FAIL이 아니다. 기존76 PASS/저장RGB2장 재사용, 승인 처리 Python2/PowerShell14사례 PASS. 실제 사용자 관찰 NOT_CONFIRMED. 코어/평가기 불변. 추가 EdgeTraversalPolicy 변경은 미적용이며 같은 Apply 자동 반복 없음. [근거](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md). 아래 과거 기록 보존.

---

## 2026-10-12 21:20 KST 최신 — M4 관리자 취소 반환 / actual NOT_RUN

새 관찰·설정 변경/원복 승인을 받고 권한 확인을 1회 열었으나 Windows가 취소를 반환했다. 같은 창 재요청 없음. 서버·Client/RPC·주행0, 설정 적용0. 취소 후 앱별 WER 없음/두 방화벽 규칙 원상태/프로세스·포트0 확인, 원복 불필요. 정상 접근·정지는 미측정이며 성능 FAIL이 아니다. 기존76 PASS·저장RGB2장 추론 재사용; 준비 스크립트의 새 RunId/덤프 경로 인자만 변경, 구문/읽기 Plan PASS. [근거와 다음 경계](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md). 아래 과거 기록 보존.

---

## 2026-10-12 최신 결정 — 사용자 요청으로 실제 실행 보류

사용자가 **“이번에는 실행 보류·현재 결과 저장”**을 선택했다. 관리자 권한 확인창을 다시 열지 않고 CARLA 서버·Client/RPC·주행을 수행하지 않는다. 기존 승인·관찰 준비 답변은 보류 이후의 새 실행에 재사용하지 않는다. 추후 실제 실행은 새 재개 지시와 관찰 준비 확인 이후에 검토한다.

완료된 코드·핵심76 PASS·저장RGB2장 실제 추론 결과를 보존한다. 실제 CARLA 통합/정상 정지는 NOT_RUN이다. 직전 읽기 확인에서 WER/방화벽 변경 없음, 서버·관련포트0이며 이번 답변 이후 설정·코드 변경과 추가 시험도 없다. 아래의 권한창 재요청 대기 문구는 과거 상태다.

---

## 2026-10-12 최신 — M4 실행 연결 구현 / Windows 관리자 확인 차단

핵심76 PASS/exit0, 공식XSD·hook PASS(대역), 저장RGB2장 실제추론2/2 PASS. 센서→코어→안전감독/단일적용→평가/복원/서버종료 경로를 구현했다. 실제CARLA 전체parser/센서/주행/정상정지는 NOT_RUN, DDS 미경유. 승인된10km/h 시험 조건·관찰준비는 확인됐으나 Windows UAC취소로 진단/접속설정 적용0·서버0/주행0이다. 같은 권한확인창 재요청 여부 사용자응답대기. 설정읽기재확인에서 원상태/프로세스·포트0. 이전FAIL·미검증 유지.

[구현·검사·승인수치·차단근거](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md). 아래는 과거 기록이다.

---

## 2026-10-12 최신 — M4 공식 Ego hook·격리환경 준비

- 새 WSL Python3.10 SR 환경과 CARLA0.9.16 Linux API import/pip check PASS. 기존 환경 불변.
- 신규/관련50검사 PASS/exit0. 공식 AssignControllerAction→ActorControl→ScenarioController 호출·reset 및 공식XSD PASS(명시적 센서/Actor/모델 대역).
- 기존 SensorEgoProvider origin4개 계약 연결 수정. borrowed Ego/World/role/session 검증, 소유센서만 정리, READY 전/오류 시 가속 차단. 기존 Behavior/Baseline/센서코어 수정 없음.
- 명령 계산·기록만 연결, applied:false. 전체 runtime parser/실제센서/추론/주행 NOT_RUN, 실제 주행 진입점 NOT_READY. M3 인지 worker 전달·session supervisor·안전감독/actuation·독립GT수집/복원은 남아 있다.
- 정지 평가 구현: 초기정지/시간경과는 PASS 불가. 접근1m/최종간격3m는 미승인 제안. 실제 성공0.
- CARLA/Client/RPC/추론/commit/push/Notion0. V1·이전 M3/M4/actual 보존. 속도제어PAUSED 및 모든 기존 FAIL/미검증 유지.

[상세](docs/M4_SCENARIO_HOOK_OFFLINE_2026-10-12.md). 아래는 과거 기록이며 새 결과와 구분한다.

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

현재 단계: 분석·차기정책설계 완료. 새 후보 정책은 미구현이며 추가 실행 없이 사용자 확인을 기다린다.

---

# 2026-10-11 최신 — 직선 PI 실제 비교 확보 / 후보 성능 FAIL

**VALID_COMPARISON / Baseline·Candidate FUNCTIONAL_PASS / CANDIDATE_FAIL / SERVER_EXIT_PASS.** 실행 보조 연결을 수정하고 유효한 baseline-05/candidate-05 한 쌍을 확보했다. 종료 조건 A에 따라 추가 실행 없이 종료한다.

15초 GT 최고속도 22.165569→21.827316km/h, GT >20 지속시간 3.500000→1.450000초로 줄었고 최초 목표 도달은 모두4.5초다. 목표 도달 이후 공간·시간×센서·GT×MAE·RMSE 8개 비교는 모두 악화됐다. 15초 GT 추종 MAE1.454916→1.895795 / RMSE1.554276→2.096513km/h, 의미 있는 가속·제동 전환0→5, 센서 목표 경계 통과13→6이다. 후보는 최고21km/h·시간창초과1초·경계2회 기준 일부와 추종8개 기준에 실패했다. 기본 Controller Baseline/후보 미채택 유지, 한 쌍으로 통계적 강건성 주장 없음.

서버3/4회, Runner2/4회(Baseline1/Candidate1), 확인된 인프라 재시도1, 성능 재시도0, 강제종료0. 첫 baseline-04는 새 창 helper의 로컬/UTC 시각 비교 오류로 주행 전 차단됐다. 정확한 소유권 확인과 WM_CLOSE로 정상 종료한 뒤 UTC 비교를 수정하고18PASS/0FAIL/0ERROR/0SKIP·exit0을 확인했다. 두 실제 주행은 동일 frozen312소스를 사용했다. 각 Runner/서버/supervisor exit0, 마지막 관련 프로세스·포트0.

두 실행 collision/controlINVALID/ABORT/SAFETY_STOP 각0, 명령 Baseline549/549/549·Candidate570/570/570, 차체최소여유 각1.076416m. 종점 센서/GT거리 약0.248262/0.248739m, 속도0/0m/s를21표본1.000000015초 유지, cleanup/복원PASS. 실제 주행화면·sparseRGB·로그 연결 보존, 전체영상이라고 주장하지 않는다.

추가: scripts/invoke_m3_pi_session.ps1, scripts/m3_pi_session.py, scripts/m3_pi_window.ps1, tests/test_m3_pi_session.py. 기존308소스·설정·평가기·테스트 불변. 초기 import ERROR와 exit전달 FAIL, 첫actual 창오류 원본·수정 전 소스·재시도 결정을 보존했다. 상태문서5개는 종료 시 누적, 과거 원문 바이트 보존. HEAD main/8f9914a86d1f831563b457260b7f434609dbcb03 유지; remote main NOT_VERIFIED. Git변경명령·설치·보안변경·튜닝·Notion 없음.

과거 Urban Baseline Endpoint PASS, Candidate Urban 기능PASS/공식성능NOT_EVALUATED/종합D 및 pair-01/02/03 차단 원본은 그대로다. Overshoot·ROI OPEN, Curve Lead RESEARCH/PAUSED, M3 전체·M4/M5 미완료 유지.

보고서: docs/M3_PI_STRAIGHT_SESSION_REPAIR_ACTUAL_2026-10-11.md. 근거: results/m3/m3pi-20261011-straight-pair-04-checks/ 및 baseline-05/candidate-05 raw·checks·server, results/analysis/2026-10-11-pi-session-repair/. 최종 보존 대조: 해당 analysis의 preservation-after.json.

현재 단계: 직선 후보 성능 판단 완료(FAIL), 기본값 변경 없음. 다음 구현이나 actual은 시작하지 않는다.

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

현재 단계: 실제 준비 호출 경계의 오프라인 검증 완료. RPC·센서·주행 실제 검증은 새로운 승인 전까지 미실행이다.

---

# 2026-10-11 최신 — 준비 관찰기 반영 actual pair-02 / 호출 오류로 BLOCKED_PRECHECK

**서버 1회 / 준비 관찰기 LIVE 1회(exit 1) / 실제 Client·RPC·Runner·actor·tick·Baseline/Candidate 주행 각각 0회.** 검증된 scripts/observe_m3_pi_preparation.ps1을 사용했으나 Write-M3NewJson 함수를 찾지 못하는 오류로 중단했다. Codex가 검증된 독립 pwsh -File 대신 현재 PowerShell 안에서 & script.ps1으로 호출한 차이를 확인했다. 파일 해시뿐 아니라 실제 호출 문맥까지 일치시키지 못한 실행 연결 문제다. 호출 범위와 오류의 인과관계, 저장 실패 이전의 최초 예외는 추가 오프라인 재현이 필요하다. RPC timeout/서버 기동 실패/PI 오류로 분류하지 않는다.

준비 조건을 우회하거나 수정·재시도하지 않았다. 소유 서버 PID 14512 / Supervisor 25348, 생성 UTC 11:42:03.2519712Z. 실패 후 최초 기록된 LISTEN은 11:42:43.1833061Z(생성 후 약 39.9313초)이며 실제 포트 개방 순간을 의미하지 않는다. 240초 준비 관찰 미완료, 실제 지도·차체·센서 READY·주행 기능 NOT_EXERCISED. 원본 준비 폴더에 관측 JSON이 없으며 stderr와 외부 종료 코드 1을 보존했다.

WM_CLOSE 1회 / 강제종료 0 / 자동재시도 0. 서버 exit 0, Supervisor exit 0, 종료 후 관련 프로세스 0·포트 0 확인. **실험 유효성 BLOCKED_PRECHECK / 기능 NOT_EXERCISED / 후보 성능 NOT_RUN / 서버 SERVER_EXIT_PASS.** Candidate는 NOT_RUN_BASELINE_GATE_FAILED다. 속도·도달시간·오차·진동·종점 및 세 평가창의 실제 자료가 없어 평가기/비교 그래프를 생성하지 않았다.

시작 main/8f9914a86d1f831563b457260b7f434609dbcb03, modified 12/untracked 127/staged 0/lock 0. 최종 검증 소스·설정·스크립트·테스트 306개 일치와 새 helper manifest를 확인했다. 기존 제어·설정·평가기·launcher 변경 없음. 이전 91개/553개 PASS와 과거 actual 원본은 보존하고 이번 LIVE 호출 성공으로 확대하지 않는다. 최종 보존 대조는 새 pair-02-checks/preservation-after.json에 있다.

Controller 기본 Baseline/후보 미채택, 기존 Urban Baseline Endpoint actual PASS, Candidate Urban 기능 PASS/성능 NOT_EVALUATED/종합 D 유지. Overshoot·ROI OPEN, Curve Lead RESEARCH/PAUSED, M3 전체·M4/M5 미완료, 원격 main NOT_VERIFIED, OneDrive Cloud OUT_OF_SCOPE. Git 변경 명령·설치·튜닝·Notion 갱신 없음.

보고서: `docs/M3_PI_STRAIGHT_ACTUAL_PAIR_RETRY_2026-10-11.md`. 근거: `results/m3/m3pi-20261011-straight-pair-02-checks/`, `m3pi-20261011-straight-baseline-02-checks/`, `m3pi-20261011-straight-baseline-02-server/`, `m3pi-20261011-straight-candidate-02-checks/`. 아래 과거 원문은 전체 바이트를 유지한다.

현재 단계: 새로운 준비 호출 오류로 actual 중단, 서버 정상 종료 완료. 이번 비교시험으로 후보 개선 여부를 판단할 수 없다.

---

# 2026-10-11 최신 — 준비 관찰기 정규화 수정 / A OFFLINE PREPARATION OBSERVER FIX VERIFIED

저장 OS State=2(System.Int64)를 문자열 Listen과 비교한 원본 오류를 재현했다. 실제 TCP enum 메타데이터로 정규화하는 재사용 코드 `scripts/observe_m3_pi_preparation.ps1`와 신규 검사 `tests/test_m3_pi_preparation.ps1`를 추가했다. 과거 results 안의 start_session.ps1/os_check.ps1은 수정하지 않았다. 원본값과 정규화 결과를 함께 남기고 포트·PID·프로세스 신원·fatal/crash·240/300초 정책을 유지한다.

최종 신규 고유 66개 + 관련 연결 회귀 고유 25개 = 91개 PASS, FAIL/ERROR/SKIP 각 0, 두 프로세스 exit 0. 기존 launcher 1개 스크립트의 assertion 26개 PASS/exit 0은 합계에 더하지 않는다. 초기 재현 추출/테스트 ID/명령 경로 오류 로그도 보존했다. 이전 553개 PASS는 역사적 결과이며 이번에 재실행하지 않았다.

저장 19개 생명주기 관측을 검사했고 실제 공유 루프·CLI Replay는 startup 관측 13개에서 서버 생성 후 244.2390523초에 SERVER_PROCESS_READY_FOR_RPC_PROBE/exit 0을 반환했다. 최초 기록된 LISTEN은 생성 후 20.9641708초이며 정확한 포트 개방 순간으로 해석하지 않는다. PORT_LISTEN_CONFIRMED와 준비 완료, 실제 RPC_VERIFIED는 별개다. 이번 RpcStatus는 NOT_VERIFIED다.

이번 서버 시작·실제 Client·RPC·actor·tick·주행 각각 0회. 이전 파일럿 BLOCKED_PRECHECK/NOT_RUN과 관찰기 exit 1, 서버 정상 종료 원본을 보존한다. 기존 Endpoint actual PASS, Candidate Urban 기능 PASS/성능 NOT_EVALUATED/종합 D, 이전 RPC PASS 및 이전 실패는 변경하지 않는다. Controller 기본 Baseline/후보 미채택, Overshoot·ROI OPEN, Curve Lead RESEARCH/PAUSED, M3 전체·M4/M5 미완료 유지. 원격 main NOT_VERIFIED.

보고서: `docs/M3_PI_STRAIGHT_PREPARATION_OBSERVER_OFFLINE_2026-10-11.md`. 근거: `results/analysis/2026-10-11-pi-preparation-observer-offline/`. 시작 HEAD main/8f9914a86d1f831563b457260b7f434609dbcb03, modified 12/untracked 124/staged 0/lock 0. 최종 변경·해시 대조는 해당 근거의 preservation-after.json에 기록한다. 아래 과거 원문은 바이트 단위로 보존한다.

현재 단계: 준비 관찰 보조 코드 오프라인 수정 완료. 실제 RPC·센서 READY·직선 PI 주행 검증은 다음 새 승인 전까지 미실행이다.

---

# 2026-10-11 최신 — 연결 수정 반영 파일럿: 준비 관찰 보조 코드 오류 / BLOCKED_PRECHECK·NOT_RUN

**서버1회 / Baseline0회 / Candidate0회 / 실제Client·RPC·actor·tick·주행 각각0. 자동재시도0.** 이번 actual 승인을 받고 새 소스304개 manifest와 환경을 대조한 뒤 Baseline용 서버를 시작했지만, Codex가 이번에 작성한 준비 관찰 보조 스크립트의 자료형 비교 오류로 실행 전 중단했다. 직접 원인은 CONFIRMED_EXECUTION_HELPER_PORT_STATE_SERIALIZATION_MISMATCH다.

포트는 실제로 생성 후20.964초부터 PID27432 소유 LISTEN이었다. OS JSON의 State=숫자2를 관찰기가 문자열 Listen과 비교해 ready=False로 잘못 처리했다. “포트가 열리지 않았다”는 진행 안내는 오류였으며 사용자에게 정정했다. 새 CARLA RPC timeout이나 Runner/PI 실패가 아니다. 저장 원본·열거형 확인으로 원인을 검증했고 실패 코드를 고쳐 재시도하거나 과거 판정을 PASS로 바꾸지 않았다.

준비 관찰은 300초 한도 도달로 exit1. 기존 WM_CLOSE 정상 종료1회 후 서버 exit0 / Supervisor exit0 / 관련 프로세스0 / 포트해제를 확인했다. 강제종료0. 실제 지도·차체·센서READY·제어·평가창·종점은 NOT_EXERCISED이며 서버 정상 종료를 기능 PASS로 대신하지 않는다. Candidate는 CANDIDATE_NOT_RUN_BASELINE_GATE_FAILED, 후보 성능 NOT_RUN. 속도·추종 수치나 비교 그래프는 자료가 없어 생성하지 않았다.

기존 생산 소스·설정·테스트304개, 기준·평가기 해시 유지. 과거553개 PASS는 저장 검증이며 이번 신규 PowerShell 관찰기까지 검증했다는 뜻이 아니다. 이전10/11 RPC PASS·E/NOT_RUN·오프라인A,10/10 RPC timeout,Endpoint PASS,Candidate Urban 기능PASS/성능NOT_EVALUATED/종합D 보존. 과거 RPC timeout 직접원인 NOT_CONFIRMED. Controller기본Baseline/후보미채택, Overshoot·ROI OPEN, Curve Lead RESEARCH/PAUSED, M3전체·M4/M5미완료, 원격main NOT_VERIFIED 유지.

보고서: `docs/M3_PI_STRAIGHT_ACTUAL_PAIR_2026-10-11.md`. 근거: `results/m3/m3pi-20261011-straight-pair-01-checks/` 및 `straight-baseline-01-checks/`, `straight-baseline-01-server/`, `straight-candidate-01-checks/`. 시작 main/8f9914a86d1f831563b457260b7f434609dbcb03, modified12/untracked123/staged0/lock0. 과거 원문은 아래에 그대로 보존한다.

현재 판정은 BLOCKED_PRECHECK / 기능 NOT_EXERCISED / Candidate NOT_RUN, 서버 정상종료 PASS다. 더 이상 서버나 Runner를 시작하지 않는다.

---

# 2026-10-11 최신 — 직선 PI 연결 인자 오프라인 검증 A / actual NOT_RUN

**A — OFFLINE CONNECTION WIRING VERIFIED.** 새 승인 범위인 오프라인 수정·회귀검증만 수행했다. `--host`, `--port`, `--connect-timeout` 전체 지정/전체 생략을 지원하고, 같은 설정을 pre snapshot → 상속된 Adapter.connect → post snapshot에 전달한다. 공용 SessionObserver에 port/RPC timeout opt-in만 추가했다. 옵션 생략 시 기존 localhost:2000, snapshot 상한30초 / connect10초, 호출 순서와 예외 처리 유지. CarlaAdapter.connect·Controller·JSON·신호·센서·tick·cleanup 시간제한은 불변이다.

기존 직선35 PASS 후 신규25 검사에서 테스트의 잘못된 로그 키 참조로 ERROR1/exit1을 발견했다. `motion_target`을 실제 `target`으로 고친 뒤 신규25 PASS/exit0, 기존 회귀528 PASS/exit0. 고유 **553 PASS / FAIL0 / ERROR0 / SKIP0**이며 35개 중복 및 반복 실행을 합산하지 않았다. 첫 오류 로그 보존. Baseline 저장167개 명령/timestamp 재현 PASS, 두 JSON 차이는 적분정책 하나, 기준·평가기 SHA256 불변이다. 이번 결과는 합성 입력/외부 경계 대역의 오프라인 검증이며 속도 개선이나 실서버 연결 성공이 아니다.

생산 코드 수정은 `scripts/run_m3_pi_straight.py`, `src/autonomy/adapters/m1_session_adapter.py` 두 파일, 신규 테스트는 `tests/test_m3_pi_connection.py`다. 명시적 모드의 요청값·전달값·관측 적용값·adapter 보고 endpoint를 구분하고 실제 네트워크 검증은 NOT_VERIFIED로 둔다. pre 실패의 post 미실행 사유와 connect/prepare/주행/cleanup/저장/post 예외를 보존하며 주소 우회 재시도는 없다.

서버/실제Client/실제RPC/actor/tick/주행 각각0. Git stage/commit/push 등·설치·튜닝·추론·Notion·OneDrive 설정 변경0. HEAD main/8f9914a86d1f831563b457260b7f434609dbcb03, 원격main NOT_VERIFIED 유지. 과거10/11 RPC PASS와 E·NOT_RUN,10/10 timeout,Endpoint actual PASS,Candidate Urban 기능PASS/성능NOT_EVALUATED/종합D 보존. 기본Baseline/후보미채택, Overshoot·ROI OPEN, Curve Lead RESEARCH/PAUSED, M3전체·M4·M5미완료 유지.

보고서: `docs/M3_PI_STRAIGHT_CONNECTION_OFFLINE_2026-10-11.md`. 새근거: `results/analysis/2026-10-11-pi-straight-connection-offline/`의 before/backup/시험로그/verification-summary/preservation-after/output-manifest. 기존 원문은 아래에 그대로 보존한다.

다음 actual은 미승인 상태로 중지한다. 현재 A는 연결 인자의 오프라인 전달 구조 판정이다.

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

## 2026-10-10 — Endpoint OFFLINE VERIFIED / actual NOT_RUN

동일29개 테스트를 프로젝트 내부 새 임시 경로에서 재실행해28PASS/0FAIL/0ERROR/1SKIP, exit0. 이전 임시폴더 ERROR12 모두 이번에는 통과했다. 기존 실패 결과는 그대로 보존했다. 과거 sandbox 경로를 현재 조회할 수 없어 정확한 ACL 원인은 미확정이며 시스템 권한·전역 환경변수는 변경하지 않았다.

기존 runner `execute`에 종료 모드를 분리하고 순수 평가 모듈 `m3_urban_completion.py`, Endpoint 전용 config, 신규22개 테스트를 추가했다. 기존 B-stop은 원래 endpoint fallback을 포함해 호환하며, 신규 Endpoint는 B 통과·종점 위치·양쪽 속도와 연속1초·명령/차체/정리 조건을 독립 평가한다. 모든 기존 config와 테스트·Controller·신호 정책은 변경0이다.

최종 검사72개=71PASS/0FAIL/0ERROR/1SKIP(exit0). 기존Urban29 + 신규Endpoint22 + M1 9 + M2정지시간12이며 실행 간 합산이 아니다. 첫 구현 검사는 신규 테스트의 tuple/JSON 배열 직접 비교로11개 메서드 실패(하위21건); 새 테스트의 비교만 수정했고 실패 로그도 보존했다. 선택적 설치 지도 SKIP이 남아 실제 종점 도로·주행은 미검증이다.

기존 10/2 Urban ego-only LIMITED ACTUAL PASS는 B 적색 정지까지다. Endpoint actual은 NOT_RUN, overshoot GT22.040094km/h는 OPEN, curve lead는 RESEARCH/PAUSED다. 원본 FAIL/result/설정/기존 테스트는 보존했다. actual0/모델 추론0/설치0/제어기 튜닝0/commit0/push0/Notion0.

시작 HEAD/main/로컬origin참조8f9914a86d1f831563b457260b7f434609dbcb03, modified9/untracked88/staged0/lock0. 실제 GitHub main은 NOT_VERIFIED 유지. 작업 전392개 파일 해시와 작업 후 보존 검사는 `results/resume/2026-10-10-endpoint-offline/`에 있다. [구현/판정/실제1회 계획](docs/M3_URBAN_ENDPOINT_OFFLINE_2026-10-10.md).

---

## 2026-10-10 — 재개 파일 점검 완료 / 오프라인 실행 검증 일부 미완료

실제 저장소 main/HEAD/local main/origin 추적참조 `8f9914a86d1f831563b457260b7f434609dbcb03`, 시작 staged0/modified8/untracked87/lock0. 시작 시95개 미커밋 파일은 ZIP project/와 원바이트 일치. 선택한60개 실행·설정·테스트·launcher 파일은10/2 actual manifest와 일치한다. 현재 GitHub main은 네트워크 이름조회 오류(exit1)로 NOT_VERIFIED다.

허용된 작은 오프라인 검사1회: import53/JSON4/상속apply_control 확인,29개 중 **16PASS/0 assertion FAIL/12ERROR/1SKIP, exit1**. ERROR12는 sandbox 임시폴더의 WinError5 접근 오류이며 runner/저장/B-cache 일부 새 검증은 미완료다. 프로젝트 내부 새 임시 후보의 파일 쓰기·읽기만 확인했으며 테스트 재실행/권한 변경 없음. 전체PASS나 actual 준비 완료로 표시하지 않는다.

공식10/2 Urban ego-only-02 LIMITED ACTUAL PASS 및 원본01 FAIL 유지. M0/M1/M2 정의 범위 완료, M3전체/M4/M5 미완료. endpoint NOT_EXERCISED,GT22.040094km/h overshoot OPEN,B UNKNOWN8/SAFETY_STOP,curve lead RESEARCH/PAUSED 유지. 10/3은DEMO이며 OBS파일/화질 미확인이다.

사용자 재확인 목표: **2환경·정상 IN_ODD90% 이상·파일럿 후 반복수 확정**, 단일 보행자 제한 대응 포함 Core 유지. 35km/h 미달성, collision/적색위반/중대고장 후 불안전 지속0은 별도 목표. 과거3환경/99%/100회는 역사 기록이다. 발표평가 해석은 사용자 전달이며 화자를 특정하지 않는다.

다음 권장안은 ERROR12 한정 재확인을 선행하는 endpoint 종료 경로 분리의 **오프라인 구현(미승인)**이다. 기능 코드/config/기존 테스트 변경0,actual0/추론0/튜닝0/설치0/commit0/push0/Notion0. 감사 도구·결과와 문서만 추가했다. [상세 점검과 승인 전 로드맵](docs/DEVELOPMENT_RESUME_2026-10-10.md).

아래는 기존 이력이다.

---

## 2026-10-06 — 전체 개발 이력 Work 인계 패키지

새 Work가 처음부터 현재까지 이어 읽도록 `results/work_handoff/20261006_project_history/`와 `results/work_handoff/20261006_CARLA_PROJECT_FULL_HANDOFF.zip`을 구성했다. 루트 `00_READ_ME_FIRST.md` → guide01–06 → 필요한 원문 순서다. 확보된9/10~10/6 사용자/공개 답변·진행1563메시지와 첨부55개, 전체 main80commit bundle, 현재 코드/config/tests/docs·미커밋 차이, 실행 텍스트 근거·발표v1/v2를 포함한다.9/10이전 대화 원문은 복원했다고 주장하지 않고 초기 문서·Git으로 보완한다. 전체 raw픽셀/영상·환경·weights는 제외 목록과 로컬 위치를 남겼다.

공식 Urban ego-only-02 LIMITED ACTUAL PASS와10/3 VIDEO_CAPTURE_REPRODUCTION을 구분하고 과거FAIL·curve lead RESEARCH/PAUSED·overshoot OPEN ISSUE를 유지한다. 최신 발표는10/5 v2/19장/10월8일이며35km/h·3환경·100회+·99%는 향후목표다. OBS파일/화질 NOT_VERIFIED, PPT Gate Pending 유지. 새 기능개발·actual·모델추론·튜닝·설치·commit/push·Notion0, staged0. 이번 검사는 인계파일 복사/링크/해시/ZIP 및 Git bundle의 보존 검사다.

포함파일·출처·제외목록·검증결과는 패키지 inventory에 있다. 초기 작업사본의 해당4문서도 history/document_snapshots_before_handoff에 보존한다. 과거 명령은 새 실행승인이 아니며 OneDrive는 OUT_OF_SCOPE다.

## 2026-10-05 — 교수님 공지 반영 인계 v2 완료

아직 인계하지 않은 v1 ZIP을 보존하고 `results/presentation_handoff/20261005_carla_plan_v2_handoff.zip` 생성. 교수님 사용자 전달 공지의 계획발표일 **10월8일**을 반영했다.19장/계획80% 방향·Core 목표·actual 수치 유지,기능별 역할/공식팀장·실행확인환경·오픈소스와 직접기여·입출력계약·baseline 비교·10/8 준비점검과 조기 ROS2/SR 확인 제안을 보강했다. 새 비교계획·역할표는 제안/TBD,준비 완료 주장이 아니다.

원문공지전사·검토/변경표·공식소스조사·1A/1B/1C 환경근거6개 추가. ZIP112파일/7,234,042bytes,Brief링크141개/개정문서전체149개·CRC·바이트·원본hash검사PASS(exit0),v1 SHA256불변. v2 SHA256 f8d11a09b7bdd2f02660d7f270505b36b63c325d3d1b52174c2c5a3e0cdacf72. PPTX/새CARLA/ROS2·SR예제/설치/단위시험/commit/push/외부전송0. 발표시간·파일제출시각·팀장/나머지역할·3인재현·미검증도구실행은TBD/NOT_VERIFIED다.

## 2026-10-05 — PPT Design House 인계 패키지 생성 완료

최신 사용자 요청에 따라 발표자료 자체는 만들지 않고 UTF-8 Brief와 `results/presentation_handoff/20261005_carla_plan_handoff.zip`을 생성했다. Brief 상태는 Draft, 실제 승인 전인 Brief/Prototype/Final Gate는 Pending이다. 전체 권장 S1–S19, 화면 필수 조건, 고정 용어·단위·근거, 19개 미확정/충돌 항목과 제작 단계 TBD를 기록했다. 이전 S1–S4의 색·폰트·좌표·문구는 미승인 제안으로 분리했다.

ZIP 102파일/7,188,139bytes: 원본 사본96개, 파생 source3개, Brief/manifest/검사기록3개. 원본 해시·ZIP CRC·압축 전후 바이트·Brief 상대링크125개·핵심 actual 수치/코드명 대조 PASS(exit0). 최초 문자열 비교의 CRLF/LF 불일치는 원바이트 동일/CRC 정상 증거로 원인을 확인하고 검사식을 수정했다. OBS 영상 파일 Missing/저장·화질 NOT_VERIFIED, 팀명·2인 역할·공식 시간/제출기한·세부 ODD/허용범위 TBD. 새 CARLA·PPTX·설치·commit/push·외부 전송0. 소스 원문은 패키징 시작 시점 스냅샷이며 이 완료기록 이전 상태를 보존한다.

## 2026-10-05 — 1차 계획발표 S1–S4 설계 검토

후속 재확인: 연결된 Notion v4와 Orientation p4–7 원문, 10/3 assessment 및 M1 표지 후보 이미지를 직접 대조했다. S1–S4는 16:9 배치·실제 문구·발표 멘트를 채팅에서 검토하며 PPTX는 아직 제작하지 않았다.

사용자 요청문, Orientation 원본 p4–7, Notion 발표 준비 페이지의 10/5 Storyboard v4, 기존 발표 문서와 실제 인계 기록을 대조했다. 이번 산출물은 채팅의 S1–S4 문구·배치·시각자료 계획·발표 멘트 검토안이다. PPTX 제작과 S5 이후는 사용자 검토 후 진행한다. 기존 14장 초안은 역사 기록으로 보존하며 최신 19장 계획 중심 방향을 적용한다. 실제 기능 완료 범위는 변경하지 않는다.

10/3 주행 재현 assessment는 확인했으나 OBS 파일 저장/화질은 handoff상 NOT_VERIFIED다. Notion의 영상 확보 문구와 구분한다. 실제 CARLA 실행0, 코드 변경0, 설치0, commit/push0. 기존 미커밋 작업 보존.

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

# 2026-10-01 도시주행 센서 후보 / 곡선 관측 오프라인 결과

기준 main `6cc37db18153d567f232840220f7b2f2a9b4cacc` 유지. 기존 urban foundation 및 실제 PASS/FAIL 보존. **PARTIAL OFFLINE, URBAN LIVE NOT_READY**.

후보 하나: `config/m3_urban_sensor_candidate.json`, RGB1280×720 HFOV160°, Radar160°/10°/60m/5000pps, 기존 고정 mount 유지. 공용 직선90°/30°/1500pps와 P10/median/live selector/Behavior 수정0. 선택한 road5→224/junction188 좌회전→road8의 이상적 차체 시야3–20m는 확보했으나16–20m에서 예상 support<6 구간이 있고 최소 bbox 약10×9px다. 실제 검출·반사 성능 NOT_RUN.

상세: docs/M3_URBAN_MEASUREMENT_2026-10-01.md

---

# 연속 시내주행 후보 — 부분 오프라인 준비 (2026-10-01)

기존 RED512 시연 LIMITED ACTUAL PASS 및 main 6cc37db18153d567f232840220f7b2f2a9b4cacc 유지. Town02 road5/lane1 → junction188 road224/lane1 좌회전 → road8/lane1, 신호 XODR467→461 후보를 로컬 Map으로 생성/검증. 213점/109.140m, 최소반경8.107m. 신규 신호 전환·곡률 speed profile·실제 제한 표시·offline apply_control/writer 경계 구현; 관련55/55 PASS. actual/Client RPC/추론/설치/commit/push/Notion0. 기존 코드/gain/추정기/config 불변.

20km/h actual 준비는 아직 미완료: Radar±15° 대비 gap8m 후면중심 최대44.827°로 회전 앞차 측정 문제, 두 signal stop/lamp binding 미확인, live junction-body/TM adapter 미구현. 현재 후보는 실행용 완성 시나리오가 아니다. [상세](docs/M3_URBAN_FOUNDATION_2026-10-01.md).

---

# RED512 관찰 시연 LIMITED ACTUAL PASS — 2026-10-01

`m3combined-20261001-red512-view-01` fresh actual1회. 창표시확인후기존512실행,정상RED정지6.20s/정지선여유1.997512m,앞차522/522,collision/INVALID0,복원/postactor0/serverexit0/ports해제. 사용자실제관찰구간확인은미수신. 기존제한적PASS유지/M3전체완료아님. 추가자동실행없음. [상세](docs/M3_RED512_VIEW_2026-10-01.md).

---
이하과거기록:

# RED512 checkpoint — 2026-10-01

승인된 GREEN384 및 RED512 LIMITED ACTUAL PASS를 분리 보존. 공용384 유지, 명시적512는 이번 RED 구성에만 검증됨. M2 COMPLETE/앞차·신호 기존 제한적 완료 유지, M3 전체·production 미검증. 별도 Git snapshot 핵심52/52 PASS, 추가 actual/추론/튜닝0. [checkpoint·재개법](docs/M3_RED512_CHECKPOINT_2026-10-01.md).

---
이하 과거 기록이며 당시 next-action은 현재 승인이 아님:

# RED + 움직이는 앞차 / detector512 LIMITED ACTUAL PASS — 2026-09-30

`m3combined-20260930-red-moving-lead-512-01`, fresh actual1회. 기본384·모델생성384 유지, 이번predict512만변경. 관측506/506, 정상독립신호감속witness7samples/.300s,앞차변위.060059m,정상RED정지6.20s/예정제동후hold1.05s. MinGTgap5.589118/final6.562417m,정지선여유1.997512m. Collision/freshness/ABORT/GTdecision0(초기missing3은startuphold). Cleanup/복원/postactor0/exit0/ports0. 기존PASS·과거FAIL보존,production/M3전체완료아님. [상세](docs/M3_COMBINED_RED_512_2026-09-30.md).

---
이하 과거 기록:

# RED + moving lead actual FAIL 보존 — 2026-09-30

`m3combined-20260930-red-moving-lead-01`, actual1회. GREEN2 후6.000s에 frame10419 fresh lead selection이valid absence, control10420에서require_observed_lead 안전중단. STARTUP636/NORMAL0, RED접근·독립감속·정상정지 NOT_EXERCISED. Freshness/renderer실패아님, 후보탈락세부원인은저장자료부족으로NOT_CONFIRMED. Windows/WSL핵심각고유75PASS. Collision0, cleanup/복원/postactor0/서버exit0/ports0. M2·앞차limited·신호단독·기존GREEN통합PASS유지. Runtime소스재수정/재실행/commit/push없음. [상세](docs/M3_COMBINED_RED_ACTUAL_2026-09-30.md).

---
# RED 조합 최소 오프라인 준비 완료 — 2026-09-30

GEOMETRY FEASIBLE / TIMING FEASIBLE_WITH_ASSUMPTIONS / OFFLINE CONNECTION VERIFIED / ACTUAL NOT_RUN. 이전자연GREEN에서lead1m/s, freshRED에서ego정상출발·lead.2m/s×16s 후보. Canonical인지route만road15 s1까지연장,ego경로불변. 신규10/관련고유75PASS. 실제검출/저속동역학/시간여유는미검증; actual별도승인. 기존GREEN통합/앞차/신호/M2판정과원본FAIL보존. [설계·표·검증](docs/M3_COMBINED_RED_PLAN_2026-09-30.md).

---
# RED 조합 설계 재검토 — 2026-09-30

기존 통합 LIMITED ACTUAL PASS 유지. 로컬 XODR상 정지선은 road15 끝보다11.716m 앞이므로 lead의 선 이후 이동이 junction 진입을 반드시 뜻하지 않음을 확인했다. road15 내부 선행 이동을 우선 검토하되 시간창/인지 route 연장/가림 조건 미확정으로 actual READY 아님. 설계만 수행, source/config/test/actual/commit/push 변경 없음. [설계](docs/M3_COMBINED_RED_PLAN_2026-09-30.md).

---
# 승인된 앞차 + 신호 통합 checkpoint — 2026-09-30

M2 COMPLETE·앞차 LIMITED FIRST INTEGRATION COMPLETE·신호단독 LIMITED ACTUAL PASS 유지. GREEN+정지앞차보호2.000s/센서재출발2.165743m ACTUAL PASS. 시도/반환/완료647, STARTUP4/NORMAL643. MinGTgap2.982772m·final3.266706m, finalsensor.055545/GT.035078m/s: 기존정지기준충족이나exact0아님. Originalcombined01FAIL보존, RED+movinglead OFFLINE_ONLY/M3전체완료아님. 이번checkpoint actual0/tuning0. [보존/실행법](docs/M3_COMBINED_CHECKPOINT_2026-09-30.md).

---
아래는 당시 기록:

# 앞차 + RGB 신호 동시 통합 — 2026-09-30

**LIMITED ACTUAL PASS**, `m3combined-20260930-lead-signal-02`, actual1회. 호출계약수정/실제runner회귀59 Windows·WSL각PASS. 명령647반환/647완료(Startup4/Normal643), GREEN+정지앞차보호2.0s, sensor-only재출발GT2.165743m. MinGTgap2.982772m, egoline12.380887m/leadline4.214697m. 정상INVALID/ABORT/collision/GTdecision0, cleanup/복원/postactor0/exit0/ports0. 최종GTspeed.035078m/s는기존≤.2m/s≥1s정지기준PASS이며exact0미검증. Originalcombined01FAIL유지. RED+movinglead는OFFLINE_ONLY, M3전체완료아님. M2/앞차limited/신호단독PASS유지. [상세](docs/M3_COMBINED_CORRECTED_2026-09-30.md).

---
아래는 이전 기록:

# 앞차 + 신호 첫 통합 actual — 2026-09-29

**FAIL — 새 runner가 `apply_control()` 대신 없는 `apply()`를 호출.** `m3combined-20260929-lead-signal-01`: 첫 startup runtime tick11435 후 명령적용 전 중단, 정상주행/앞차정지보호/재출발 NOT_EXERCISED. RGB/Radar31각각, warmup10, detectorprocessed0. 기존 M2 COMPLETE·앞차 LIMITED FIRST INTEGRATION COMPLETE·신호단독 LIMITED ACTUAL PASS 유지. Windows/WSL 관련349/349각각 PASS이나 정상runner 첫cycle 계약검사 누락. Collision0, cleanup/복원/postactor0/serverexit0/ports0. Actual1회/자동수정·retry·commit·push·Notion0. [상세](docs/M3_COMBINED_LEAD_SIGNAL_2026-09-29.md).

---
아래는 이전 기록:

# 승인된 신호 LIMITED ACTUAL PASS checkpoint — 2026-09-29

M2 COMPLETE, 앞차 LIMITED FIRST INTEGRATION COMPLETE 유지. `m3signal-20260929-control-01`의 RGB 수집·이동ROI·정상RED정지·GREEN재출발은 단일접근로 LIMITED ACTUAL PASS. RED정지여유1.997588m와 GREEN후endpoint최종여유.745649m를 구분한다. 초기hold/첫GREEN확인대기/정상신호정지/endpoint정지는 별도다. 교차로통과·앞차+신호동시·다중신호/날씨/반복성·production·일반실시간 미검증, M3전체완료 아님. 과거FAIL 및 RenderThread exactrootcause NOT_CONFIRMED 유지. [checkpoint/실행법](docs/M3_SIGNAL_CHECKPOINT_2026-09-29.md).

---
아래는 이전 기록이며 과거 next-action은 현재 승인 아님:

# RGB-derived RED stop / GREEN restart — 2026-09-29

**LIMITED ACTUAL PASS**, `m3signal-20260929-control-01`, actual1회. RGB1356pairs, normal RED정지≥1s/여유1.997588m, GREEN distinct2→재출발1.251861m, 최종정지선여유.745649m/속도0. Collision/INVALID/ABORT/GTdecision0, cleanup/복원/postactor0/exit0/ports0. Policy고정, mutation0, movingROI/기존Behavior/Controller 실제연결. M2/앞차 기존완료 유지; production신호주행/교차로통과/반복성 미검증. 과거FAIL/rootcause미확정 유지. [상세](docs/M3_SIGNAL_CONTROL_2026-09-29.md).

---
Historical records — 아래는 당시 기록:

# B2B signal natural-cycle stationary collection — 2026-09-29

**B2B-based signal RGB acquisition / natural-cycle color collection / sensor-pose ROI / temporary same-run HSV / lifecycle PASS.** `m3signal-20260929-b2b-natural-01`, actual1회, road15/lane1. RGB1230/1230(관측1200/1200), nominal60s, gap0. 신호 mutation0, 자연 RED920/YELLOW61/GREEN219(관측만), ROI1200/1200 및 대표lamp 시각정렬 확인. 임시HSV S≥.5/V≥.3, calibration587/587·holdout588/588 label일치. 같은run시간분할이며 exact server-state timing 독립입증/production 검증 아님. Collision/crash/timeout0, cleanup/복원/postactor0 PASS, PID11808 exit0/ports0. 기존 known-good 수집 경로/구성 유지, SignalRecoveryAdapter lifecycle 사용0. RED stop/GREEN restart closed-loop NOT_RUN, 과거 FAIL과 원인미확정 유지. [보고서](docs/M3_SIGNAL_B2B_NATURAL_2026-09-29.md).

---
Historical records — 아래는 당시 기록:

# Empty-road Front RGB positive control PASS — 2026-09-29

`m3rgb-20260929-empty-road-positive-01`: 실제 B2B 성공 경로(M3FrontAdapter/RawWriter)를 재사용해 stationary startup30 + observation200 ticks 완료. RGB230/230, 관측200/200, gap0, nominal10s(실제 simulation10.000000149s). 첫 전체 BGRA frame15786부터 즉시 보존 및 preview 확인. Collision0, cleanup/restoration/post actor0 PASS, PID17084 정상 exit0/ports0. Actual1회, 신규4/관련195 PASS. 제한된 RGB known-good baseline 확보; 과거 신호 crash/hang 원인 미확정과 모든 FAIL은 유지. 과거 PID8144는 별도 승인 종료 완료. M2/앞차 완료 유지. 신호 RGB/HSV/RED-GREEN 검증으로 확대 해석하지 않는다. [보고서](docs/M3_RGB_EMPTY_ROAD_POSITIVE_2026-09-29.md).

---
Historical records — 아래 상태는 당시 관측:

# Road15 canonical route / RGB recovery — 2026-09-29

**Canonical 생성 경계 수정: offline9/9 및 실제 서버9/9 full route PASS. RGB 운용복구: FAIL/미달성.** Fresh세션2/2사용. road15-rgb-01은 추가 사전검사의 map 초기화 누락으로 freeze/actor 전FAIL(정상exit0). 수정 후 road15-rgb-02는 settling20/20, RGBcallbacks5/동일frame연결4 후 runtime7번째 tick에서10s timeout. RED/YELLOW/GREEN 평가frame0/0/0, calibration/holdout0, 원본PNG미저장(ROI값3frame만보존). CleanupFAIL/복원·postactor0미확인. **20:55:07 KST 현재 PID8144/ports2000–2002 잔존, 정상종료요청불응; 강제종료미실시.** 새crashartifact없음, 정확원인미확정. 관련90/90PASS, source172/과거329hash불변, commit/push/Notion없음. M2/앞차완료와 과거실패보존. [보고서](docs/M3_SIGNAL_ROAD15_CANONICAL_RGB_2026-09-29.md).

---
Historical records — 아래 next-action은 현재 승인이 아님:

# RGB recovery record-only — 2026-09-28

**RGB 복구 미달성.** 이번 승인 actual2회: recovery02는 full prepare/settling20 후 RGB0·runtime2, RenderThread1 Pure-virtual Assert/exit3. Startup RHI미확인, crash artifact에는 D3D11 기록. recovery03은 road15/lane1 canonical s gate에서 생성 전FAIL; offline 재현 s차이1.245768µm > 기존1µm. Cleanup/restore24signals/postactor0/exit0 PASS. 양 서버 종료/ports0. Offline64/64 PASS, 추가actual 없음. 과거 recovery01BLOCKED·모든 과거FAIL/PASS 및 M2/앞차완료 유지. [보고서](docs/M3_SIGNAL_RGB_RECOVERY_RECORD_ONLY_2026-09-28.md).

---
Historical records — 아래 next-action은 현재 승인이 아님:

# Signal RGB recovery — 2026-09-28

**BLOCKED — actual RHI UNVERIFIED.** Fresh DX11-requested session1회(PID19460), stdout에 selected-RHI 근거 없음. DLL 로드를 active RHI로 과장하지 않고 prepare 전 중단. RGB/색상 수집 NOT_RUN, 조건부 시험2 NOT_RUN. 독립 actor0, mutation0, 정상 serverexit0/portsreleased. Offline signal60/60, launcher26 assertions PASS. M2/앞차 완료 상태와 과거 실패 보존. [보고서](docs/M3_SIGNAL_RGB_RECOVERY_2026-09-28.md).

---
Historical records — 아래 next-action은 당시 기록이며 현재 실행 승인 아님:

# RGB spawn/no-listen02 — 2026-09-28

**M3 SIGNAL RGB-SPAWN-NO-LISTEN ISOLATION FAIL.** RGB139/listen0/callback0 confirmed; settling20/runtime2 then RenderThread1 null EXECUTE crash. Telemetry/result saved. Active listen NOT NECESSARY for reproduction; root cause NOT_CONFIRMED. cleanupFAIL/postunverified/server0xC0000005/portsreleased. [보고서](docs/M3_SIGNAL_RGB_NO_LISTEN02_2026-09-28.md).

---
Historical records:

# RGB no-listen telemetry fix — 2026-09-28

**RGB NO-LISTEN TELEMETRY FIX = OFFLINE VERIFIED.** Existing listening helper reused; primitive metadata + failure persistence. 신규6/신호53 PASS, actual0. Original no-listen01 FAIL/runtime0/20/render NOT_EVALUATED 유지. [보고서](docs/M3_SIGNAL_RGB_TELEMETRY_FIX_2026-09-28.md).

---
Historical records:

# Signal RGB spawn/no-listen — 2026-09-28

**M3 SIGNAL RGB-SPAWN-NO-LISTEN ISOLATION FAIL.** RGB139 spawned/listen0, settling20/20; new telemetry stored callable is_listening in JSON → TypeError before runtime (0/20). Final result serialization also failed. No render crash, serverexit0/postactor0; signal restoration values NOT_SAVED. Experiment question unresolved, prior RGB-absencePASS/history unchanged. [보고서](docs/M3_SIGNAL_RGB_NO_LISTEN_2026-09-28.md).

---
Historical records:

# Signal RGB-absence isolation — 2026-09-28

**M3 SIGNAL RGB-ABSENCE ISOLATION PASS.** Actual1회, RGB actor0/callback0, settling20/20 + runtime20/20, GNSS/IMU pair20/20, crash/timeout0, cleanup/restoration/postactor0/serverexit0. RGB/render-capture가 더 강한 의심 경로이나 root cause NOT_CONFIRMED. 과거 FAIL 유지; RGB/HSV/RED-GREEN은 아직 미검증. [보고서](docs/M3_SIGNAL_RGB_ABSENCE_2026-09-28.md).

---
Historical records:

# Signal Shadow03 — 2026-09-28

**M3 TRAFFIC-SIGNAL RGB SHADOW FAIL.** Shadow03 fullsensorpreparePASS/settling20/skip21 후 첫RGB수신전 RenderThread2 readaccessviolation. 기존과유사하나identicalsignature아님. RGB0/HSVNOT_RUN,cleanupFAIL/postunverified/serverexit3. Ownershipfix실제생성경로통과,원FAIL유지. [report](docs/M3_SIGNAL_SHADOW03_2026-09-28.md).

---
Historical records:

# Signal output ownership — 2026-09-28

**SIGNAL SENSOR-OUTPUT OWNERSHIP FIX = OFFLINE VERIFIED.** Signal adapter만 sensors child전달;exclusivecreation유지. 신규4/신호42/M3회귀727PASS,actual0. Shadow02FAIL/RGB·HSV NOT_RUN유지. [report](docs/M3_SIGNAL_OUTPUT_OWNERSHIP_FIX_2026-09-28.md).

---
Historical records:

# Full Signal Shadow 02 — 2026-09-28

**M3 TRAFFIC-SIGNAL RGB SHADOW FAIL.** shadow02 base settling20/20/skip20 후 SensorTap.mkdir의 existing result root 충돌(FileExistsError). GNSS/IMU/RGB 및 PhaseA/B/HSV NOT_RUN. Servercrash없음,cleanup/restoration/postactor0/exit0. 기존FAIL/PASS 이력유지. [report](docs/M3_SIGNAL_SHADOW02_2026-09-28.md).

---
Historical records:

# Signal prepare isolation A — 2026-09-28

**M3 SIGNAL PREPARE ISOLATION A PASS.** settling follow-view만OFF;20/20ticks8670–8689,skip20,spectatorRPC0,cleanup/restoration/postactor0/exit0. 새crash0. 원인미확정/timingconfound유지;signalRGB/HSV/RED-GREEN NOT_RUN. [report](docs/M3_SIGNAL_PREPARE03_ISOLATION_A_2026-09-28.md).

---
Historical records:

# Prepare02 actual result — 2026-09-28

**M3 SIGNAL PREPARE-ONLY SMOKE FAIL.** prepare02 static preflightPASS/group28,29,30/freezeSUCCESS; tick5432–5434,completeiterations2/20,3rdget_spectator10stimeout. PID24496 RenderThread2 accessviolation0x0/exit3;cleanupFAIL/postunverified. No retry;originalfailurespreserved. [report](docs/M3_SIGNAL_PREPARE02_2026-09-28.md).

---
Historical records:

# Static target structure fix — 2026-09-28

**PREPARE-SMOKE HARNESS FIX = OFFLINE VERIFIED.** list/tuple 구조만 정규화; 숫자·identity·필드비교유지/tolerance0. 신규6/prepare8/신호34/M3회귀719PASS. 원prepareFAIL/이전RenderThreadcrash유지,actual0. [report](docs/M3_SIGNAL_STRUCTURE_FIX_2026-09-28.md).

---
Historical records:

# Prepare-only smoke 결과 — 2026-09-28

**M3 SIGNAL PREPARE-ONLY SMOKE FAIL** — runner JSON/native tuple-list static-target comparison defect; prepare0/20ticks0/groupfreeze0/actors0. Server8900 normalexit0/postTown02asyncnullactor0. Previous RenderThread path not exercised; no retry. [report](docs/M3_SIGNAL_PREPARE_SMOKE_2026-09-28.md).

---
Historical records:

# Latest signal Shadow attempt — 2026-09-28

**M3 TRAFFIC-SIGNAL RGB SHADOW FAIL.** Actual attempt1 m3signal-20260928-shadow-01;Town02 road5/lane-1/light28 geometry selected. Prepare settling spectator RPC10s timeout,server PID14900 exit3. RGB/PhaseA/B0,HSV/holdout NOT_RUN;cleanup FAIL/post restoration NOT_VERIFIED. No retry. Foundation checkpoint78dc12d pushed;new9+signal17 tests26/M3 regression711PASS. M2 COMPLETE/lead limited integration unchanged. [report](docs/M3_SIGNAL_SHADOW_2026-09-28.md).

---
Previous records preserved:

# 최신 오프라인 결과 — 신호 관측 최소 기반

**Front RGB traffic-signal ROI/color foundation = OFFLINE VERIFIED (synthetic). Actual signal perception / RED stop / GREEN restart = NOT_RUN.** 기존TrafficSignalObservation/WorldState/Behavior/Camera packet/Route projection재사용,explicit ROI+HSV policy만신규구현;production thresholds없음. 신규17/M3관련702PASS. 실제저장single-lead image는신호calibration근거없음. Missing/UNKNOWN과validabsence분리/GTstate입력0. D2checkpointdb918fe push완료,앞차LIMITED FIRST INTEGRATION COMPLETE 및exact0/production한계유지. 이번코드/문서미commit,CARLA/Notion0. [상세](docs/M3_SIGNAL_OFFLINE_2026-09-28.md).

---
아래는 이전 기록이다.

# 앞차 기능 사용자 승인 — 제한된 1차 통합 완료

**M3 lead-vehicle function = LIMITED FIRST INTEGRATION COMPLETE.** 현재 ODD에서 sensor-only detection/selection, temporary gap/relative speed, CRUISE→FOLLOW, sustained FOLLOW, stopped-lead response actual verified. Normal stop은기존 sensor/GT≤0.2m/s 연속≥1s 기준이며 actual hold2.85s. Normal exact0 미도달(last0.0386m/s). Production following/estimators/selector, exact standstill, general real-time guarantee, multi-vehicle/occlusion/multiple-seed robustness NOT_VERIFIED. D2세FAIL보존. 다음범위는 Front RGB traffic-signal offline foundation이며 actual은자동실행하지않는다.

---
이전 기록:

# 최신 실제 결과 — M3-D2 no-catch-up pacing PASS

**M3-D2 SENSOR-BASED STOPPED-LEAD RESPONSE PASS.** Actual1회 `m3d2-20260927-stopped-lead-04`,18초완료/FOLLOW275/CRUISE82,exact tick<50ms0,observation RTF0.990463. Maxage0.150000002s/5tick0/6tick0/INVALID0. Lead exact0+11.65s,ego≤0.2 +14.95s/normal hold2.85s,normal exact0 NOT_REACHED(last0.038635m/s,target0.104557). 기존≤0.2m/s·≥1s 정지기준PASS이며 finalization 제동후0과구분. Min/finalGTgap3.136827/3.136949m,collision0/GTfallback0/drain/cleanup/복원actor0/serverexit0. Pacer8/M3 685/Windows1083PASS. Retry03 checkpointff78f54 push;신규수정/결과미commit. D2세FAIL180hash보존/sustainedFOLLOW PASS/M2 COMPLETE유지. [범위·수치·한계](docs/M3_D2_NO_CATCH_UP_2026-09-27.md).

---
아래는 이전 기록이다.

# 최신 실제 결과 — D2 retry03

**M3-D2 retry03 FAIL / runtime ABORTED.** Actual1회 m3d2-20260923-stopped-lead-03, +10.700s/frame4408/source4402 age0.300000004470s로INVALID. 5tick허용1회/6tick거부1회. Early consume source갱신은ABORT전102회로실제작동했지만실제지연은남았다. FOLLOW124/CRUISE86,정상lead/ego정지NOT_REACHED. Min/finalGTgap6.213182/6.222846m,collision0/GTfallback0/stop hold1s/drain/cleanup/복원actor0/serverexit0. Checkpoint048fcc4 push,관련96/Windows1075PASS,원두run120hash보존. 추가수정·재시도없음. SustainedFOLLOW PASS/정지응답NOT_VERIFIED/M2 COMPLETE유지. [보고서](docs/M3_D2_RETRY03_2026-09-23.md).

---
아래는 이전 기록이다.

# 최신 오프라인 진단 — D2 completed-result handoff

**D2 critical-path ordering fix offline verified; actual revalidation NOT_RUN.** 1628 결과는 다음 tick1630 시작28.082ms 전에 이미 완성됐지만 기존 runner는 tick/수집 후에만 관측을 조립했다. 316.517ms는 생성→assembly 시작 구간이며 단일 lock/IO 원인은 미확정이다. FOLLOW cycle 입구에 완료 결과 poll을 추가하고 기존 제어 전 poll도 유지했다. timestamp/source/freshness0.25s 불변. 신규2/관련96/M3 677PASS. run01 FAIL(float경계+delay)/run02 FAIL(6tick실제지연)/sustainedFOLLOW PASS 유지. Checkpoint faab0df push 완료, 새 순서 수정은 미commit. [진단](docs/M3_D2_CRITICAL_PATH_2026-09-23.md).

---
아래는 이전 기록이다.

# 최신 실제 결과 — corrected D2 실제 지연으로 안전 중단

**M3-D2 CORRECTED SENSOR-BASED STOPPED-LEAD RESPONSE FAIL / runtime ABORTED.** Corrected actual1회 `m3d2-20260923-stopped-lead-02`. Frame1633/source1628 age0.250000003725s는허용됐고,1634의6ticks/0.300000004470s는정상INVALID→ABORT. RGB1630 arrival287.333ms,다음결과는abort보다5.846ms늦어실제pipeline지연이다. FOLLOW123/CRUISE87,정상lead/ego정지NOT_REACHED;ABORT후stop hold1s/collision0/GTfallback0/cleanup복원actor0/serverexit0. Original60hash보존. Freshness checkpointbf15cfd push완료,관련94/Windows1073PASS. 추가완화·재시도없음. SustainedFOLLOW PASS유지,stopped-leadNOT_VERIFIED/M2 COMPLETE. [보고서](docs/M3_D2_CORRECTED_STOPPED_LEAD_2026-09-23.md).

---
아래는 이전 기록이다.

# 최신 오프라인 결과 — D2 freshness 경계

**D2 freshness boundary offline correction verified.** Frame3226→3231은5ticks이고age0.250000003725s는5×float32(0.05)다. 기존inclusive0.25s 경계의수치구현문제를국소수정했다. 단RGB3227 arrival186.8ms/ingress지연 및3228추론58.7ms도실측되어순수FLOAT_BOUNDARY로단정하지않는다. Timestamp기준/약3.725ns표현오차만허용,0.30s완화없음. 신규포함관련19/M3 674PASS,원60hash불변. OriginalD2FAIL/ABORTED·stopped-leadNOT_VERIFIED·sustainedFOLLOW PASS유지. CARLA/commit/push/Notion0. [진단](docs/M3_D2_FRESHNESS_DIAGNOSIS_2026-09-23.md).

---
아래는 이전 기록이다.

# 최신 실제 결과 — M3-D2 stopped-lead response

**M3-D2 SENSOR-BASED STOPPED-LEAD RESPONSE FAIL / runtime ABORTED.** Actual1회 m3d2-20260923-stopped-lead-01. Lead 감속 중 window+10.650s/frame3231에서 frame3226 관측age0.250000003725s가 기존0.25s를 초과해 INVALID→ABORT. Target4.795→2.606m/s/ego4.423→2.031m/s 감속은 확인했으나 lead정지 및 정상FOLLOW정지는 미완료다. Final/minGTgap6.295465/6.285480m,collision0,ABORTbrake1/stop hold1s,drain/cleanup/복원actor0/serverexit0. 새로운gain/threshold조정·재시도없음. [원인·원본·수치](docs/M3_D2_STOPPED_LEAD_2026-09-23.md).

Sustained FOLLOW는 승인된 actual PASS로 유지한다. 현재ODD lead detection verified, gap/relative speed Shadow verified, sensor-only observation 및 CRUISE→FOLLOW/sustained actual verified; production car-following NOT_VERIFIED. Undershoot/여러seed반복은M5로유보. Sustained checkpoint a079634 push완료;D2새변경미commit. Lead-vehicle 전체1차완료는 아직 보류, M2 COMPLETE 유지.

---
아래는 이전 기록이다.

# 최신 실제 결과 — M3-D sustained FOLLOW

**M3-D SUSTAINED SENSOR-BASED FOLLOW PASS.** Actual1회, requested gap10m/실제9.997271m, observation10.000000149s. CRUISE82/FOLLOW115/startupwait3; 최장 연속FOLLOW109주기/5.400000080s. Validlead99/99, age최대0.15s<0.25s, stale/INVALID/GTfallback/collision0. 최소GTgap9.586026m, target4.429180–5.555556m/s. Stop/drain/cleanup/settings-weather-spectator복원/actor0/serverexit0. 신규·관련13/Windows전체1062PASS. 기존Behavior/Controller/Perception 불변; first-run checkpoint55aa525 push완료. 이번시나리오·결과 미commit.

FOLLOW의 M3 1차 통합 완료로 처리 가능; **production car-following NOT_VERIFIED**. Sustained구간 undershoot최대1.409238m/s를 숨기지 않는다. 반복seed검증은M5로유보. M2 COMPLETE/M3전체미완료. [보고서](docs/M3_D_SUSTAINED_FOLLOW_2026-09-23.md).

---
아래는 이전 기록이다.

# 최신 실제 결과 — M3-D first FOLLOW

**M3-D FIRST SENSOR-BASED FOLLOW CLOSED-LOOP PASS.** Actual1회8초,CRUISE120→FOLLOW37cycles(frame6152/elapsed6.15s),validlead79/79,controlvalid157+startupwait3,stale/invalid/collision0. 기존Behavior/Controller불변,target5.5556→4.9144m/s,egoFOLLOW시작5.1608→마지막4.4198m/s. 정지포함minGTgap10.209499m,stop/drain/cleanup복원actor0/serverexit0. 신규9/전체1058PASS,원B4G두run126hash불변. B4Gcheckpoint e2cbbd7 push완료;M3-D미commit. FOLLOW37주기/undershoot관측으로production/장기안정성미검증. [보고서](docs/M3_D_FIRST_FOLLOW_2026-09-23.md).

---
아래는 이전기록이다.

# 최신 실제 결과 — B4G corrected Shadow

**M3-B4G CORRECTED SENSOR-ONLY LEAD OBSERVATION SHADOW PASS.** Support6만runtime추가,actual1회8초/valid79/absence0/invalid0. GapMAE0.027588/RMSE0.036261/P950.071404/max0.139268m,relativeMAE0.033143m/s,maxgapjump0.530523m. 355candidate reject/GT overlap79;collision0/cleanup복원actor0/serverexit0. 관련651PASS,original63hash보존. Temporary support6 actual1회/production NOT_VERIFIED/FOLLOW NOT_RUN. Local checkpoint0068794;push자동승인차단/새변경미commit. [보고서](docs/M3_B4G_CORRECTED_SENSOR_ONLY_LEAD_2026-09-23.md).

---
아래는 이전 기록이다.

# 최신 오프라인 결과 — B4G minimum support 추천

**Temporary Shadow minimum Radar support = 6 (offline recommendation).** Baseline/≥2~6만저장79frame재생. ≥6은validlead79/absence0/overlap79유지,frame7289오차−3.832208→+0.017353m. GapMAE0.028157/RMSE0.039953/P950.066222/max0.210600m. Frame7153은lanefilter없이기존정상선택유지. 신규7포함관련135PASS,original63hash불변. Gate는analysisutility에만존재/runtime미연결/correctedactual NOT_RUN/production NOT_VERIFIED. Duplicate suppression 및point-level lane relevance는insufficient로runtime미적용. OriginalB4GFAIL/M2 COMPLETE/B4F PASS유지.

[분포·2~6비교·추천한계](docs/M3_B4G_MIN_SUPPORT_2026-09-23.md).

---
아래는 이전 분석 기록이다.

# 최신 오프라인 결과 — B4G point-level lane relevance

**point-level lane relevance insufficient.** 기존lane폭4m/±2m와sensorEgoState/Route projection만재사용한79frame비교. Frame7289 nearhit의route offset−0.763361m는corridor내부여서유지되고far-tail만제거돼P10오차−3.832208→−4.579127m로악화. Frame7153에도새6.435956m오차발생. Filter MAE0.165463/RMSE0.889480m,correctedselector미선정/actual준비보류. 신규5포함관련133PASS,original63hash불변,production/CARLA/inference/commitpush0. Duplicate suppression=rejected as fix. Original B4G FAIL/M2 COMPLETE/B4F PASS유지.

[점별5+15표·79frame비교](docs/M3_B4G_POINT_LANE_REPLAY_2026-09-23.md).

---
아래는 이전 분석 기록이다.

# 최신 오프라인 결과 — B4G duplicate suppression 비교

**Duplicate suppression 0.3/0.5/0.7 replay 완료; 유효한 corrected selector 미선정.** 저장79frame baseline 전체selection동일 재현. 문제candidate10과GT-bestcandidate1의bbox IoU0.047401, 다른모든candidate와도max0.080552여서세threshold모두문제후보유지. Gap maxerror3.832208m해소실패,corrected actual준비보류. 신규8/관련275PASS,productionselector/P10/median변경0,CARLA/inference0. OriginalB4GFAIL/인프라20/20PASS/원run63hash보존. Temporary corrected selector=INSUFFICIENT_EVIDENCE, production=NOT_VERIFIED. M2 COMPLETE/B4F PASS유지.

[79frame비교·원인·범위](docs/M3_B4G_DUPLICATE_REPLAY_2026-09-23.md).

---
아래는 이전 실제 실행 기록이다.

# 최신 실제 결과 — M3-B4G sensor-only lead Shadow

**M3-B4G SENSOR-ONLY LEAD OBSERVATION SHADOW FAIL.** Actual1회/8.000000119s/79 same-frame, valid lead79/absence0/invalid0. GT bbox overlap79/79이지만 frame7289의 혼합 Radar 지지 후보 선택으로 gap max error3.832208m/maxjump3.951513m; 안정적인 lead 선택 PASS 아님. Gap MAE0.075827/RMSE0.432960m, relative-speed MAE0.033145m/s. Runtime infrastructure20/20·collision/INVALID/fallback0·stop/drain/cleanup/restoration/postactor0/serverexit0은 PASS이며 원본 status를 덮어쓰지 않았다. 신규15/관련267/WindowsWSL1011 PASS. B4Fcheckpoint f6165c7 push완료; B4G미commit/staged0. Production estimators NOT_VERIFIED / FOLLOW NOT_RUN. M2 COMPLETE 및 curve1회PASS 유지.

[실패 frame·수치·GT 격리·원본 보존](docs/M3_B4G_SENSOR_ONLY_LEAD_2026-09-23.md).

---
아래는 이전 단계 기록이다.

# 최신 실제 결과 — M3-B4F gap + relative-speed Shadow

**M3-B4F ACTUAL GAP + RELATIVE-SPEED SHADOW PASS.** Actual1회/8.000000119s/79 Camera=Radar=exact GT. P10 gap MAE0.027558/RMSE0.033897/P950.064769/max0.114139m; median relative-speed MAE0.033151/RMSE0.052912/P950.104473/max0.207109m/s, 부호79/79. Same-frame ego/lead GT velocity 벡터 평가 전용 기록. Collision/INVALID/GTfallback0, Sensor/GTstop1.000000015/1.050000016s, drain/cleanup/restoration/postactor0/serverexit0 PASS. 신규9/관련252/WindowsWSL996 PASS. B4Echeckpoint2a58354 push완료; B4F미commit. Production추정기NOT_VERIFIED/FOLLOW NOT_RUN, M2 COMPLETE유지.

[전체 결과·세션·범위](docs/M3_B4F_ACTUAL_GAP_RELATIVE_SPEED_2026-09-23.md).

---
아래는 이전 단계 기록이다.

# 최신 상태 — M3-B4E relative-speed offline 검증

**M3-B4E minimal relative-speed interpretation offline validation PASS.** 저장 B4D corrected 79 frame만 분석. Temporary gap=P10 유지; temporary relative-speed=eligible bbox raw radial velocity median. Scalar proxy MAE0.033187/RMSE0.052929/P950.104485/max0.207110m/s, 부호79/79. 실제 순간 GT velocity vector 미저장: scalar proxy와 position-derived interval reference를 분리했으며 production=NOT_VERIFIED/actual relative-speed Shadow=NOT_RUN. 신규11/관련243 PASS(exit0), CARLA/inference/Notion0. B4D checkpoint17e3307 main push 완료, B4E미commit.

[수치·GT 한계·원본 보존](docs/M3_B4E_RELATIVE_SPEED_2026-09-23.md).

---
아래는 이전 단계 기록으로 보존한다.

# 최신 실제 결과 — B4D corrected gap Shadow (2026-09-23)

**M3-B4D CORRECTED ACTUAL GAP SHADOW PASS.** 새6m/s speed guard만제거(다른숫자교체없음),동일ego20/lead15조건actual1회8.000000119s완료. Processed79/GT79/Radar79/네후보79유효. Gapinitial29.997273→final26.182461m,min26.182461/max33.373403m. Collision/INVALID/GTfallback0,Sensor/GTstop1.000000015/1.050000016s,drain/cleanup/restoration/postactor0/serverexit0PASS.

Minimum은frame9030에서−0.772536m과소추정/maxjump1.201775m으로채택보류. **Temporary Shadow 추천=P10 longitudinal clearance**(MAE0.027550/RMSE0.033880/P950.064769/max0.114139m),production=NOT_VERIFIED. 같은run평가용GT-bestbbox기준이며제어/leadselection연결없음. Originalgap-01FAIL/ABORTED/45frame기록62개hash보존. 관련102/WindowsWSL976PASS,이번수정3source파일만,미commit/staged0/Notion0. [전체비교·근거](docs/M3_B4D_CORRECTED_GAP_2026-09-23.md).

---
아래는최초FAIL및이전상태로보존한다.

# 최신 실제 결과 — M3-B4D gap Shadow (2026-09-23)

**M3-B4D ACTUAL GAP SHADOW FAIL / runtime ABORTED / actual1회.** 이번에추가한ego>6m/s safety supervisor가4.600000069s/frame15701에서6.028863942m/s를감지해중단. 당시gap30.255255m/collision0/INVALID0/association정상으로gap부족실패가아니다. 기존B4B성공run도max6.109467m/s였으므로기존과도응답을고려하지못한이번harness준비조건오류다. 기준수정·재주행없음.

Same-frameGT/association45/45확보. 부분minimumMAE0.019951/RMSE0.025612/P950.052585/max0.078689m이나30m이상거리만확보되어temporary=INSUFFICIENT_EVIDENCE/production=NOT_VERIFIED. Cleanup/restoration/independentactor0/serverexit0PASS; 실제1s정지유지는미검증. 신규8포함관련102/Windows·WSL976PASS. B4Ccheckpoint2852c7bpush완료;B4D변경미commit/staged0. M2 COMPLETE/B4B PASS유지. [보고서](docs/M3_B4D_ACTUAL_GAP_2026-09-23.md).

---
아래는B4D실행전기록이다.

# 최신 상태 — M3-B4C minimal gap offline calibration (2026-09-23)

**INSUFFICIENT_EVIDENCE — same-frame GT gap 0/79, temporary estimator 미선정.** 기존79frame의 min/P10/P25/median clearance는79/79 계산 가능하나 lead 3D GT가 저장되지 않아 정확도 bias/MAE/RMSE/P95/max는 미측정이다. Initial29.997m를79frame GT로 재사용하지 않았다. UNIQUE-only1/79. 계산 기반 신규18/M3관련570/Windows·WSL각968 PASS(exit0). Actual CARLA/새 inference0. [결과와 누락 근거](docs/M3_B4C_GAP_CALIBRATION_2026-09-23.md).

B4B checkpoint `2f5faef37a4fa2067418d92bc0d04d95b5f57146` push완료. B4B actual association PASS 유지; B4B57/B3B4원본55/unrelated53 hash불변. B4C 미commit/미push/staged0. M2 COMPLETE/curve1회PASS 유지. Actual gap Shadow 및 production gap estimator 미검증.

---
아래는 B4C 분석 전 기록이며 미commit/다음 행동 표현은 당시 상태다.

# 최신 실제 결과 — M3-B4B Radar-camera association (2026-09-23)

**M3-B4B ACTUAL RADAR-CAMERA ASSOCIATION SHADOW PASS.** Actual1회 / processed79 / same-frame Radar79 / missing0. GT-visible79 중 best positive-IoU candidate79개 모두 Radar evidence 있음(79/79); IoU≥0.5의73frame도73/73. 단 lead-matched bbox 내부824point 중822ambiguous/2unique로, production identity/gap/relative speed 정확도 검증은 아니다. Candidate0.10/raw0.05 유지.

B4A checkpoint `85c79796380bb689a85e595e5d1d99f2b9ae2ba9` push/localremote일치. 신규시험0, 기존950 Windows/WSL sourcehash일치. Runtime18/18 PASS/exit0; INITIALIZING1/READY191/INVALID0/GTfallback0/collision0. Sensor/GT stop1.000000015/1.050000016s. Front/detector drain·새livecleanup exactowned8개absence·restoration·independentactor0·serverexit0. 원run57/기존B3B4원본55/unrelated53hash불변. M2 COMPLETE/curve1회PASS 유지. [수치·해석·overlay](docs/M3_B4B_ACTUAL_ASSOCIATION_2026-09-23.md). 이번결과미commit/미push/Notion0.

---
아래는 B4A 및 이전 단계 기록이다.

# 최신 상태 — M3-B4A minimal association (2026-09-23)

**M3-B4A minimal Radar-camera association offline foundation PASS. Actual Radar-camera association Shadow = NOT_RUN.** Same-frame / polar→Cartesian / 정적 Radar→Camera 투영 / bbox 내부·겹침 AMBIGUOUS / bounded Radar64frame / B2D 원 startup eligibility 보존을 구현했다. Association 입력만 confidence0.10, detector raw0.05 유지. 기존 runner의 선택형 `--association` 및 final drain 로그 연결까지 mock 검증했다.

신규36/M3관련552/Windows·WSL각950 PASS(exit0). GT 독립성 추가 fixture의 session 이름 차이 실패1개를 테스트에서 수정했고 최초 실패 로그를 보존했다. B3B4 원본55/unrelated53 hash 불변. M2 COMPLETE/curve1회PASS 유지. gap/상대속도/clustering/Behavior/과거 replay 없음. 미commit/미push/staged0, CARLA/API0. [최소 구현·검증·다음 actual 연결](docs/M3_B4A_MINIMAL_ASSOCIATION_2026-09-23.md).

---
아래는 B4A 구현 전 B3B5 기록이며, threshold 미적용은 당시 상태다.

# 최신 상태 — M3-B3B5 confidence offline analysis (2026-09-23)

**M3-B3B5 detector confidence calibration offline analysis PASS. Production detector confidence threshold = NOT_VERIFIED.** 기존B3B4 immutable79frame/4795candidate만분석, CARLA/API/새inference0. IoU0.3/0.5/0.7 baseline lead frames78/73/64. 임시Shadow confidence **0.10 추천(미적용)**: 동일matchable frame집합유지, 후보1468개(69.385%감소), mean/P95/max18.582/28/33. Unmatched를FP로단정하지않는다. Same-run calibration이며holdout/production성능은미검증.

신규33/M3관련516/Windows·WSL각914 PASS(exit0), 독립sweep45/45검산PASS. [분포·누락frame·범위](docs/M3_B3B5_DETECTOR_CONFIDENCE_CALIBRATION_2026-09-23.md). B3B4코드3b72885323d6d558e08b4e09e7d0f566c648479a/문서79fcd294f7eaaea71778b3fb45729a0bbd6cd39b push완료. B3B5는미commit/staged0. Original B3B4 FAIL / corrected cleanup PASS / infrastructure CORRECTED PASS / positive YES / new live cleanup NOT_RUN 유지. M2 COMPLETE/curve1회PASS 유지.

---
아래는 B3B5 분석 전 상태다.

# 승인된 B3B4 상태 / B3B5 offline analysis 진입 (2026-09-23)

- Original B3B4 runtime/overall verdict = **FAIL** (internal window state COMPLETED_WINDOW와 구분).
- Corrected cleanup re-audit = **PASS**.
- B3B4 infrastructure verdict = **CORRECTED PASS**.
- Positive vehicle detection observed = **YES**, visible processed79/79.
- New cleanup verifier actual CARLA validation = **NOT_RUN**.
- Production detector accuracy = **NOT_VERIFIED**.

B3B4 구현+cleanup 보완 코드/tests11개 checkpoint `3b72885323d6d558e08b4e09e7d0f566c648479a` push 완료. 원본FAIL/report/manifest/evidence55개와 unrelated53개는 보존한다. 다음 승인 범위는 저장된79frame/4795candidate의 B3B5 confidence·unmatched candidate 분석이며, CARLA/새 inference/production threshold 적용은 하지 않는다.

---
아래는 checkpoint 이전 기록이다.

# 최신 해석 — M3-B3B4 cleanup corrected offline re-audit (2026-09-23 KST)

**Original overall FAIL preserved; corrected cleanup / infrastructure re-audit PASS.** 원본 `m3b3b4-20260923-single-lead-01` 55/55 hash 불변. 독립 post enumeration의 owned8개/잔존0, detector·sensor drain, intentional stop, collision0, restoration/server exit0를 재확인했다. lead139/child140 destroy bool은 원본에 직접 저장되지 않아 당시 실행 source/error log에 근거한 추론임을 명시한다.

새 cleanup은 action과 world enumeration을 분리하고 독립 post도 요구한다. 신규30/M3관련483/lifecycle134/Windows·WSL각881 PASS, corrected audit25/25 PASS(exit0). **새 live cleanup verification actual CARLA = NOT_RUN**, 이번 API/재주행0. Actual positive detector79/79 관측은 유지하되 후보4795개의 FP/threshold 및 production accuracy는 미검증이다. 원본FAIL 보고서/JSON은 덮어쓰지 않았다. [상세·한계·증거](docs/M3_B3B4_CLEANUP_REAUDIT_2026-09-23.md).

M2 COMPLETE / curve1회PASS 유지. 새 변경 미commit/미push, staged0, unrelated 보존.

---
아래는 원본 실행 당시 FAIL 기록이며 그대로 보존한다.

# 최신 실제 결과 — M3-B3B4 single-lead detector Shadow (2026-09-23 KST)

**M3-B3B4 SINGLE-LEAD DETECTOR SHADOW FAIL. Positive vehicle detection observed = YES.** Actual1회, warmup10회와8.000000119s 관측/안전정지 완료. RGB/Radar 각222frame 정상수신, window159RGB /eligible79/processed79/superseded0/failure0. GT VISIBLE79/positive79. INITIALIZING1/READY191/INVALID0/GTfallback0/collision0. 정확도/production confidence·IoU PASS는 아니다.

전체FAIL 직접 조건은 신규lead cleanup 확인의 `get_actor(id) is None` 결과(`lead_absent=false`)다. 기존 actor cleanup·Front/detector drain·settings/weather/view restoration은PASS, 별도SessionObserver는Town02/async/null/rendered/actor0을 실제확인했다. CARLA0.9.16의actor-description cache를 생존검사로 오해한 경로가 source-supported 원인후보다. 원본FAIL을 바꾸거나 actual재시도/수정하지 않았다. 전용PID25676 정상종료exit0/port0.

신규40/관련453/Windows·WSL전체각851 PASS 후 한 번만 실행. Perception venv에carla0.9.16만추가/project venv불변. B3B3문서 `b86c42c9b29c28dbc118e922e64d64e65321829f` commit/push완료; B3B4코드·결과미commit/staged0. M2 COMPLETE/curve1회PASS 유지. [사전기준·실행수치·실패분석](docs/M3_B3B4_SINGLE_LEAD_SHADOW_2026-09-23.md).

---
아래는 B3B4 전 설계 상태로 보존한다.

# 최신 설계 — M3-B3B3 single-lead Shadow runner preflight (2026-09-23 KST)

**설계 정리 완료; unified environment import preflight BLOCKED: perception venv에 carla 미설치. Actual single-lead vehicle detection Shadow = NOT_RUN.** 동일 source의 프로젝트/torch/torchvision/rfdetr import 및 CUDA 가시성은 확인했고, 추가 의존성은 carla0.9.16 한 개로 좁혔다. 설치/모델 생성·추론/CARLA/API/새테스트0. A안 단일process, exact lead allowlist, actual static RGB warm-up10회, GT2D projection/동일frame평가, bounded 결과저장/종료를 설계했으며 아직 미구현이다.

기존90m Route를 사용하는 첫 detector 관측은 lead가 road12 끝까지 진행하는 문제를 피하도록8초 window를 추천한다. 90m 완주나 FOLLOW 검증이 아니며 실행 전 사용자 검토 대상이다. B3B2 코드 `7fb7622c7c62592535db74b6be58f6d8fea29f99`, 문서 `aa0ad72c8335a7c5beba28bcd30a1910f090c8c3` commit/push 완료, 기존41/446/Windows·WSL811 PASS sourcehash일치. 새 B3B3 문서는 미commit/미push. [설계·환경·시나리오 제약](docs/M3_B3B3_SINGLE_LEAD_SHADOW_RUNNER_PREFLIGHT_2026-09-23.md).

---
아래 B3B2 미commit 표현은 당시 기록이다.

# 최신 구현 — M3-B3B2 detector scheduler offline foundation (2026-09-23 KST)

**M3-B3B2 detector scheduling/latest-frame offline foundation PASS. Actual single-lead vehicle detection Shadow = NOT_RUN.** Camera every-frame20Hz는 그대로 두고 armed measurement frame 기준 stride2의 nominal10Hz eligibility, 단일 비동기 worker와 pending1개 latest-frame 교체, 원 frame/time 보존, bounded 결과/진단, warm-up 분리 및 제한시간 shutdown/seal을 구현했다. 실제 adapter 연결·association·production confidence 확정은 하지 않았다.

신규41/41, 관련446/446, Windows Python3.12.14·WSL Ubuntu22.04.5/Python3.10.12 전체각811/811 PASS(exit0). fake backend 오프라인 검증이며 actual CARLA 동시 처리율을 증명하지 않는다. B1은 pairing 후 payload를 제거하므로 향후 Radar frame F association에는 별도 bounded retention이 필요하다. 첫 actual 환경은 perception venv runner+worker(A안)를 추천하며 아직 설치·연결하지 않았다.

B3B1 코드 `d2de46fed046038d8f6764b45b837841968c0cd8`, 문서 `4360cfed610404f036d38c0fb0bf0bbd6e23ec87` commit/push 완료. 새 B3B2는 미commit/미push·staged0. M2 COMPLETE/curve1회PASS/B2B raw actualPASS 유지. 이번 CARLA/API/모델다운로드/실제추론/Notion0. [정책·테스트·환경 비교](docs/M3_B3B2_DETECTOR_SCHEDULER_OFFLINE_2026-09-23.md).

---
아래 B3B1 미commit 및 scheduler 미구현 표현은 당시 상태다.

# 최신 검증 — M3-B3B1 RF-DETR Nano offline benchmark (측정 2026-09-22 / 기록 09-23 KST)

**RF-DETR Nano offline inference benchmark PASS. CARLA vehicle detection accuracy NOT_VERIFIED.** 별도 WSL Python3.10.12 venv에 rfdetr1.10.1/torch2.10.0+cu128/vision0.25.0+cu128를 설치하고 공식Nano weight1개를 검증했다. RTX4060Ti CUDA:0 FP32 actual inference, 기존 empty-road BGRA22/22장→B3A conversion PASS, 총105calls/exception0. 실제 input384×384, bbox원1280×720/frame/time보존. CARLA/API/new scene/Behavior/Notion0.

신규22/관련424/Windows·WSL전체각770/770 PASS(exit0). 22장×2 steady 전체 평균24.200/P95 50.042/max58.044ms, 최초1517.785ms, peak allocated160.441MiB/reserved186MiB. collection threshold0.05에서 차량후보253개와 배경 오탐 확인; production confidence NOT_DEFINED. CARLA 동시 VRAM/20Hz 성능·positive detection accuracy는 미검증이며 production detector 확정은 아니다.

B3B0 Markdown4개 checkpoint `9e939361c2600a5ec62b5c5f68dcb450ed61ebf1` commit/push 완료. B3B1 코드/통합script/테스트/기록은 미commit·미push·staged0. 기존source114/unrelated53/과거B2Bevidence74개 hash불변, 기존 project venv freeze불변. M2 COMPLETE/curve1회PASS/B2B raw actualPASS 유지. [환경·수치·최초 보조 실패·오탐·한계](docs/M3_B3B1_RFDETR_NANO_BENCHMARK_2026-09-22.md).

---
아래 B3A 및 이전 NOT_RUN/미commit 문구는 당시 기록이다. B3A checkpoint는 코드107c1c8b071dfb6d909d6f6fa07a23d7df53d902 / 문서9d4c932a68dd5fda717ce48949de930c3df25de1로 보존됐다.

# 최신 구현 — M3-B3A Front RGB 2D 차량 후보 인터페이스 (2026-09-22)

**M3-B3A Front RGB vehicle-candidate detection interface offline foundation PASS.** 기존 Camera raw 계약을 재사용하고 immutable BGRA→별도 RGB/BGR, 원영상 bbox/identity/frame/time, 명시적 class/confidence, SUCCESS/FAILURE와 정상 후보0 구분을 구현했다. fake backend 신규55/관련369/Windows·WSL전체각748/748 PASS(exit0). 저장된 실제BGRA22개는 shape/channel/hash만 확인했으며 detector를 호출하지 않았다.

**Actual vehicle detector inference = NOT_IMPLEMENTED / NOT_RUN.** 실제 성능/association/gap/speed/Behavior/live 연결은 미검증이다. Actual Radar longitudinal relative-speed accuracy=NOT_VERIFIED, B2D offline PASS/B2B actual raw PASS/M2 COMPLETE/curve1회PASS 유지.

B2D 코드 `f970486a0a1b044b86ba4b1d09960417d47134ce`, 문서 `66d818b76a3ba6d5eb150446f1b44d636aaf2737` commit/push 완료. B3A는 미commit/미push·staged0, 이번CARLA/API/모델설치·다운로드/Notion0. [계약·검증·한계](docs/M3_B3A_VEHICLE_DETECTION_INTERFACE_OFFLINE_2026-09-22.md).

---
아래는 B2D 최초 보고 당시의 기록이며 미commit 표현은 당시 상태다.

# 최신 구현 — M3-B2D Radar startup validity 오프라인 기반 (2026-09-22)

**M3-B2D Radar startup velocity validity offline foundation PASS.** 기존 raw packet/finite velocity/geometry 유효성과 startup-derived eligibility를 분리했다. 같은 session·sensor·config에서 더 작은 frame/time의 accepted Radar measurement가 없으면 STARTUP_NO_PREDECESSOR로 파생 관측을 보류한다. 첫 raw packet 삭제·clamp 없음, 늦은 RGB pairing에도 원래 판정을 유지하고 재생성 시 새 instance로 초기화한다.

신규39/관련330/Windows Python3.12.14·WSL Ubuntu22.04.5/Python3.10.12 전체각693/693 PASS(exit0). 실제 원본457 Radar packet replay에서 첫1개 보류/후속456개 eligible, raw 판정·값 불변. **Actual Radar longitudinal relative-speed accuracy = NOT_VERIFIED.** live ingress 연결/실제 B2D 통합은 NOT_RUN이며 Perception/association/Behavior 미구현이다. 기존 B2B actual raw PASS/M2 COMPLETE/curve1회PASS 유지.

B2C 문서 checkpoint `b961e3ab20c5e5eeb4d5316db317415afc82e3f1` commit/push 완료. 이후 B2D는 미commit/미push·staged0, 이번 CARLA/API/actor0·Notion0. [규칙·검증·한계](docs/M3_B2D_RADAR_STARTUP_VALIDITY_2026-09-22.md).

---
아래는 B2C 분석 당시의 기록이며 미구현/미commit 표현은 당시 상태다.

# 최신 분석 — M3-B2C Radar startup velocity 의미 검토 (2026-09-22)

**M3-B2B ACTUAL RAW SENSOR BRING-UP PASS 유지. M3-B2C Radar startup velocity semantics reviewed offline; root cause unconfirmed.** 성공 기록4개는 `7babf32245993e134a3ca314052c2cbeadace02b`로 commit/push했다. 기존457 Radar packet/19,606detections 분석에서 수천 m/s는 frame13461/time18.691299077123404s의 첫40개에만 존재한다. 이후456packet 범위 -6.127133~0.000980m/s. 정지GNSS/phase와 공식 위치차분 구현은 startup transient 가설을 지지하지만 Radar measurement transform/서버 PrevLocation 미기록으로 원인 확정 불가.

Raw 필터/값변경/추가actual/API/WSL/새테스트/Perception 구현 없음. Velocity만 startup validity를 분리하는 방향은 **제안**이며 미구현이다. 이번 분석 문서/파생자료는 미commit/미push. M2 COMPLETE/curve1회PASS 유지. [B2C 분석·분포·근거](docs/M3_B2C_RADAR_VELOCITY_REVIEW_2026-09-22.md).

---
아래는 B2B 성공 당시의 기록이다.

# 최신 실제 검증 — M3-B2B raw Shadow bring-up PASS (2026-09-22)

사용자 승인 후 성공 run의 경량 보고/상태만 `Record M3-B2B actual raw sensor bring-up` checkpoint로 보존한다. 아래 미commit 표현은 최초 보고 당시 상태다. 다음 단계는 원본만 읽는 M3-B2C Radar startup velocity 의미 분석이며 구현/실제 재실행은 포함하지 않는다.

**M3-B2B ACTUAL RAW SENSOR BRING-UP PASS. Actual Front RGB/Radar raw Shadow collection verified.** `m3b2b-20260922-front-empty-geometry-03` 실제1회에서 Camera view/ego sensor control426cycles,Front각457accepted/457pairs/19,606Radar detections/정상FINAL을 검증했다. raw depth>60m303개 모두 forward range검사PASS,reject0. BGRA22개81,100,800bytes 집계일치/cleanup·독립Town02 async/null/rendered/actor0 복원/전용serverexit0. 두 과거BLOCKED 원본 유지.

Radar 계약 코드 `7c9e76faa6cd350c0677f6fa9add6124373bc76c`, 문서 `e445899367b7bfcbbf70b809bdb7e4ac455a4e3e` push 완료. 기존654 PASS sourcehash일치 확인, 이번 suite재실행 없음. 새 actual결과 미commit/미push. 첫 Radar packet velocity 과도값은 원본 보존·원인미확정으로 별도 기록한다. detector/신호인지/association/gap/longitudinal relative speed/환경센서Behavior는 미검증이며 이번 PASS로 확대하지 않는다. M2 COMPLETE/curve1회PASS 유지. [실제 수집 결과](docs/M3_B2B_GEOMETRY_BRINGUP_2026-09-22.md).

---
아래는 actual 재검증 전의 기록이다.

# 최신 오프라인 보완 — M3-B2B-V Radar depth 계약 (2026-09-22)

**M3-B2B Radar depth validation contract corrected and offline verified.** CARLA0.9.16의 radial depth와 forward range를 구분하여 전방 성분 상한 검사로 수정했다. actual tuple regression 포함 신규23/관련307/Windows·WSL전체각654/654 PASS(exit0). 진단/PARTIAL/cleanup 경로 및 제어·측위·경로·센서 사양 변경 없음.

**Actual Front RGB/Radar raw collection remains NOT_VERIFIED.** 두 실제 BLOCKED/제어0 원본은 그대로 보존한다. 이번 actual/API/actor0, 미commit/미push·staged0. M2 COMPLETE/curve1회 PASS 유지. [새 계약과 검증](docs/M3_B2B_RADAR_DEPTH_CONTRACT_2026-09-22.md).

---
아래는 새 계약 적용 전의 실제 진단 기록이다.

# 최신 실제 진단 — M3-B2B diagnostic rerun BLOCKED (2026-09-22)

**M3-B2B ACTUAL RAW SENSOR BRING-UP BLOCKED; actual driving NOT_RUN.** 승인된 진단 재실행1회 `m3b2b-20260922-front-empty-diagnostic-02`에서 static frame14316의 Radar depth60.1226119995m가 기존 range60m contract를 위반했다. 제어0회. primary/raw tuple·PARTIAL·callback38/38 보존, 이전 TypeError 재발 없음. 정상 FINAL 미완료 및 secondary finalization 항목2개는 유지한다. actor 제거/독립 Town02 async/null/rendered/actor0 복원 PASS, 전용server exit0.

코드 checkpoint `41ff4357e1bdc48cd39a7fa83ebcf26d482bc2d6`, 첫 BLOCKED/복구 문서 `390a974ce89aa0cd01530582b91a6e49bc2ee39a` push 완료. 기존 Windows/WSL631 PASS source hash 일치 확인; 새 테스트 실행 없음. 이번 rerun 결과는 미commit/미push. 최초 원본 불변, validator/사양 변경 없음. M2 COMPLETE/curve1회 PASS 유지. [진단 재실행 보고](docs/M3_B2B_DIAGNOSTIC_RERUN_2026-09-22.md).

---
아래는 진단 재실행 전까지의 기록이다.

# 최신 구현 — M3-B2B-R 오프라인 진단/실패 종료 보완 (2026-09-22)

**M3-B2B recovery diagnostics and failure-finalization offline foundation PASS.** Radar 거부 field/value/index·원 frame/time의 strict-JSON 진단, primary/secondary failure 구분, 정상 FINAL과 실패 PARTIAL 및 cleanup 의미 분리를 구현했다. 기존 packet-level 거부·범위 기준·mount/spec/queue/window/제어 알고리즘 유지. 신규33/33, B2A66/B1 61/M3-A50 및 관련회귀, Windows/WSL전체각631/631 PASS(exit0).

**Actual Front RGB/Radar raw collection remains NOT_VERIFIED.** 최초 frame17892의 offending value는 미기록이라 여전히 미확정. 최초 BLOCKED/제어0/secondary TypeError 원본 보존. 이번 CARLA/API/재실행0, commit/push0, staged0. [복구 결과](docs/M3_B2B_RECOVERY_2026-09-22.md). M2 COMPLETE/curve1회 PASS 유지.

---
아래는 최초 B2B actual 시도 결과이며 판정을 변경하지 않는다.

# 최신 실제 시도 — M3-B2B Front raw bring-up BLOCKED (2026-09-22)

**M3-B2B ACTUAL RAW SENSOR BRING-UP BLOCKED; actual driving NOT_RUN.** Front RGB/Radar actor 생성·각19 callback, 각18 packet/18 pair 수신 후 정지 준비 frame17892에서 INVALID_RADAR_DETECTION으로 중단했다. 제어0회/재시도0회. 거부값 세부 field는 미기록이며 원인 미확정. collector finalization 미완료와 후처리 TypeError를 보존했다. actor 제거/독립 Town02 async/null/rendered/actor0 복원 성공, 전용 server exit0. 인지 검증 PASS가 아니다.

B2A checkpoint 코드 `f538f21b1ef496fcfacb0e99dd9a675e1c6b0d76`, 문서 `1dfd2d2450abe8f9628e49c39357b19db72729a9` push 완료. 이후 B2B 신규23/관련321/Windows·WSL전체각598 PASS 뒤 실제 시도1회. B2B 코드·문서·결과는 미commit/미push. M2 COMPLETE/curve 실제1회 PASS 유지. [B2B 결과와 실패 경계](docs/M3_B2B_RAW_BRINGUP_2026-09-22.md).

---
아래 B2A 시점의 NOT_RUN/미commit 문구는 당시 기록이다.

# 최신 구현 상태 — M3-B2A callback/ingress/drain 오프라인 기반 (2026-09-22)

**M3-B2A callback / ingress / shutdown-drain offline foundation PASS**

순수 Python bridge, count/byte bounded ingress, 단일 consumer, final-frame/late-window, in-flight callback quiescence, 선택 RGB writer handoff/accounting을 구현했다. 신규66/66·B1/M3-A/관련255/255·Windows Python3.12.14 및 WSL Ubuntu22.04.5/Python3.10.12 전체각575/575 PASS(exit0). 기존 M1/M2/M3-A/B1 알고리즘·기대값 변경 없음. **Actual Front RGB/Radar CARLA collection = NOT_RUN**; 실제 actor/RPC/파일 writer·detector/association 미구현, actual Camera/Radar timing tolerance NOT_YET_DEFINED. fake writer receipt 검증을 실제 파일 저장 PASS로 표현하지 않는다. [B2A 결과](docs/M3_B2A_SENSOR_INGRESS_DRAIN_OFFLINE_2026-09-22.md).

B2 문서3개 checkpoint `ace8edc8cc6b566780f8e0088e7c5006d0a8d36e` push 완료. 이후 B2A 변경은 미commit/미push·staged0으로 사용자 검토 대기다. M2 COMPLETE 및 Town04 mild curve 실제1회 PASS 유지.

---
아래는 B2A 이전 단계의 기록이다.

# 최신 구현 상태 — M3-B1 raw Shadow collector 오프라인 기반 (2026-09-22)

**M3-B1 Front RGB/Radar raw Shadow collector offline foundation PASS**

원 frame/timestamp와 별도 arrival time, same-frame late pairing, bounded history/퇴거·중복·공백복구 진단, image persistence 분리를 순수 Python으로 구현했다. 신규61/61·관련255/255·Windows Python3.12.14 전체509/509·WSL Ubuntu22.04.5/Python3.10.12 전체509/509 PASS(exit0). 추가 경계검토 중1 FAIL은 B1 시간순서 보존 scalar로 보완했고 원 실패 로그를 보존했다. **Actual Front RGB/Radar CARLA collection = NOT_RUN**, actual perception NOT_RUN/NOT_IMPLEMENTED, actual timing tolerance NOT_YET_DEFINED. M3-A/M2/Curve 결과 유지. [B1 결과](docs/M3_B1_SHADOW_COLLECTOR_OFFLINE_2026-09-22.md). B0 문서 checkpoint push 완료. B1 결과는 사용자 승인되었고 코드 checkpoint d2a1bf6081b07330c6d65d95a49dc89be04a3c34 push 완료, 문서/상태는 별도 checkpoint로 보존한다.

---
아래는 M3-B1 이전 단계의 기록이다.

# 최신 구현 상태 — M3-A 오프라인 기반 (2026-09-21)

**M3-A observation contract and lane-relative WorldState offline foundation PASS**

신규50/50, 관련187/187, Windows Python3.12.14 전체448/448, WSL Ubuntu22.04.5/Python3.10.12 전체448/448 PASS. 기존 자료형과 Behavior를 재사용하는 별도 조립 경계에서 부재/실패·차선 slot·출처/GT 격리·명시적 age/skew 정책을 검증했다. **Actual RGB/Radar perception = NOT_RUN / NOT_IMPLEMENTED**; 실제 runner 연결/차선변경 판단은 미구현이다. M2 COMPLETE와 Town04 mild curve 실제1회 PASS 유지. [M3-A 상세](docs/M3_A_OFFLINE_2026-09-21.md).

---
아래는 M3-A 구현 전까지의 공식 상태 및 이력이다.

# 공식 현재 상태 — M2 정의 범위 완료 (2026-09-21)

**M2 — Sensor-based Ego-State / Localization closed-loop validation COMPLETE**

사용자 승인된 별도 상태: **CURVE SMOKE PASS — actual CARLA curved-road closed-loop validation completed once**. **Actual mild curved-road driving: verified once on Town04.**

최신 별도 Curve Smoke(2026-09-21 22:20 KST): **CURVE SMOKE PASS**, `curve-20260921-Town04-N0-02` 실제1회. 정적검사를 road/lane/s canonical XODR 중심선 비교로 수정(0.15m 유지), Windows/WSL398/398 PASS 후 기존61점/기존Controller·Localization·Route로 주행했다. lateral RMSE0.017424m/max0.025765m,endpoint0.248094m,Sensor/GT정지각1.000000015s,충돌0. 292PNG/125,533,392bytes 최종집계·cleanup/독립복원PASS,전용server exit0. M2완료유지/M3미착수/추가주행0. [새 결과](docs/CURVE_SMOKE_RETRY_2026-09-21.md). 아래 첫시도FAIL/NOT_RUN은 당시 기록으로 보존한다.

별도 확장 Curve Smoke(2026-09-21): **CURVE SMOKE FAIL — prepare / Route map mismatch; actual driving NOT_RUN**. Town04 road45/lane-4,127.578m/27.568도 후보를 정했지만 차량 생성 전 기존 지도 왕복조회 거리검사에서 중단됐다. 실행 진입1회/제어0회/재시도0회. cleanup/독립복원PASS,전용서버exit0. M2 완료 상태와 과거결과는 유지한다. [별도 보고](docs/CURVE_SMOKE_RESULT_2026-09-21.md).

사용자가 C6 결과와 현재 M2 완료 범위를 승인했다. Town02 약90m 거의 직선/20km/h에서 GNSS+IMU sensor-derived 폐루프 N0 정상3/3, N0±0.5m2/2, N1서로다른seed3/3, 단일 GNSS packet loss의 INVALID→ABORT 안전중단을 실제 검증했다. C6 runtime ABORTED / test PASS18/18, GT정지1.000000015s,충돌0. 새 live final counter는 C6에서73장/33,537,084bytes 실제일치 PASS,cleanup/복원/전용server정상종료PASS.

| 단계 | 공식 상태 |
|---|---|
| M0 | ✅ 완료 |
| M1 | ✅ GT-based Route/Controller validation |
| M2 | ✅ Sensor-based Ego-State / Localization closed-loop validation |
| M3 | ⬜ Signal / lead / Route-driven lane-change Perception & Behavior 설계, 구현 전 |
| M4 | ⬜ ROS2 / OpenSCENARIO 미완료 |
| M5 | ⬜ repeated evaluation / reproducibility / final submission 최종마감 전 |

M5 관련 반복시험/기록은 누적해 왔으나 최종제출단계 완료는 아니다. 현실GNSS성능/heading noise/모든fault/일반 곡선·일반도로/실차/Level3는 주장하지 않는다. 최초C1 FAIL,retry01의0.95초,C5 R3 runtimePASS/최초auditFAIL/재감사PASS와 PID11004 원인미확정세션사건을 보존한다.

N1±0.5m,별도M2 Ctrl+C,curve,N2 actual closed-loop,multiple dropout types는 **out of M2 completion requirement / optional·future extension**이다. NOT_RUN 사실을 완료로 바꾸지 않으며 M2 마감의 미충족 필수요건으로 다루지 않는다.

2026-09-21 후속 사용자 결정으로 **GNSS+IMU 유지 + 전방 RGB + 전·좌·우·후방 Radar**를 M3 기본 설계로 채택했다. Route 수행용 인접 1개 차선변경과 이후 좌/우회전·moderate traffic은 최종 Core, 단일 차선 roundabout은 Strong Goal(필수 아님)이다. **Planned / M3 구현·실제 검증 NOT_RUN**이며 사양·알고리즘·gap 기준은 미정이다. 다음 구현 후보는 M3-A 관측/WorldState 계약의 오프라인 기반 하나다. 이번에는 문서만 갱신했다. [새 설계](docs/M3_SCOPE_MULTI_RADAR_2026-09-21.md), [M2 공식 마감](docs/M2_COMPLETE_2026-09-21.md).

---
아래는 당시 기록이며 소급 변경하지 않는다.

# 현재 상태 — M2-C6 실제 센서 가용성 상실 안전중단 PASS (2026-09-21)

**M2-C6 sensor availability loss → INVALID/ABORT actual CARLA validation PASS**

**new live final capture accounting actual CARLA validation PASS**

N0/seed2042에서 정확히1회 실행. READY99회 후 cycle101 GNSS packet1개 차단 → 같은 cycle INVALID→ABORT, GT fallback0. 고정 throttle0/brake1/steer0 적용 후 GT 연속정지1.000000015s/최종0m/s/충돌0. runtime ABORTED와 safety test18/18 PASS를 구분하며 정상 완주 FAIL 표기를 그대로 보존한다.

신규12/12,Windows/WSL369/369 PASS. 실제 live final counter/ledger/inventory/PNG가73장·33,537,084bytes로 일치, final drain/JSON/cleanup/settings/weather/spectator복원 PASS. 독립post Town02/async/null/rendered/actor0, 전용PID25964 정상종료exit0/포트해제. 추가주행0,commit/push/Notion0.

C5 N1 3-seed3/3 PASS 및 R3 최초audit FAIL/재감사PASS,PID11004 원인미확정session사건 보존. M2 전체 완료는 사용자 검토 대기다. 별도 M2 Ctrl+C NOT_RUN/optional,N1편차optional,곡선현재범위밖. [실제 결과](docs/M2_C6_SENSOR_LOSS_2026-09-21.md).

---
아래는 작성 당시 기록이며 소급 변경하지 않는다.

# 현재 상태 — C5 선별 checkpoint 보존 (2026-09-21)

**M2-C5 N1 synthetic-noise sensor closed-loop 3/3 PASS across distinct seeds**. M2 전체 완료는 아직 확정하지 않는다.

R3 original runtime `FIRST_RUN_PASS` / original auxiliary audit `FAIL` / corrected offline re-audit `PASS`를 모두 보존한다. **new live final capture counter actual CARLA validation = NOT_RUN**. PID11004 unexpected sync·복구 불일치·UI hang 후 수동 종료는 원인 미확정 session incident이며 성능 FAIL과 분리한다.

9/17 검증 코드·테스트 87개 해시 일치와 기존 15/15·72/72·Windows/WSL357/357·재감사48/48 PASS 기록을 읽어 확인했다. 새 테스트·WSL·CARLA 실행 없이 코드 checkpoint `bcfedb58bdf5084ad43fbb1ba03c2b6daa27a916`를 commit/push했다. 코드·결과 문서는 별도 checkpoint로 보존한다. 다음은 **M2 완료 기준 검토 및 추가 검증 필요 여부 결정**이다. [선별 기록](docs/M2_C5_CHECKPOINT_2026-09-21.md).

---
아래는 작성 당시 기록이며 소급 변경하지 않는다.

# 최신 상태 — C5 final-capture 오프라인 재감사 완료 (2026-09-17)

**M2-C5 N1 synthetic-noise sensor closed-loop 3/3 PASS across distinct seeds**

R1 seed2042 / R2 seed3042 / R3 seed4042를 확정한다. R3 원본 runtime FIRST_RUN_PASS 및 최초 auxiliary audit FAIL은 그대로 보존했다. cycle byte와 final-drain byte 집계를 분리한 corrected offline re-audit48/48 PASS, PNG/inventory225/225·최종107,143,770bytes·budget PASS·종료 이후 frame0·원본hash불변을 확인했다.

신규15/15,관련72/72,Windows/WSL357/357 PASS. R3 당시 live final counter는 미기록이므로 재감사 장부는 불변PNG에서 오프라인 재구성한 값임을 명시한다. 새 live counter/finalizer는 **실제 CARLA NOT_RUN**, 이번 접속/주행0. M2 전체 완료 아님. 이전 session incident는 원인 미확정으로 분리 유지한다. commit/push/Notion 없음. [재감사 보고](docs/M2_C5_FINAL_CAPTURE_REAUDIT_2026-09-17.md).

---
아래는 당시 기록을 보존한다.

# 최신 상태 — C5 R3 전용 세션 실행 / 사후 감사 보류 (2026-09-17)

R1(seed2042), R2(seed3042)에 이어 R3(seed4042)를 **실제 1회** 수행했다. R3 runtime `FIRST_RUN_PASS`, Sensor/GT 연속 정지 1.000000015s/1.050000016s, Entry Gate·주행·PNG/inventory·cleanup·복원 PASS. 그러나 사후 감사 39개 중 `final_drain_no_extra_bytes` 1개 FAIL: 종료 frame8100 PNG 1장(480,477 bytes)이 final drain에서 저장돼 마지막 cycle의 `capture_bytes`와 최종 합계가 다르다. **C5 전체 3/3 최종 PASS는 아직 확정하지 않는다.** 원본 runtime PASS와 audit FAIL 모두 보존.

SessionObserver snapshot id/frame/time 관측만 보완; 신규3/3, Windows/WSL342/342 PASS. Controller/Localization/Route/Gate 불변. 전용 CARLA PID29180은 독립 사후 async/null/rendered/actor0 확인 후 정상 종료(exit0), 포트 해제. 추가 주행·수정 재시도·commit/push·Notion 없음. M2 전체 완료 아님.

기존 PID11004 unexpected sync/in-place recovery 불일치 및 21:07KST UI hang 후 사용자 수동 종료는 별도 session incident(원인 미확정)로 유지. 상세: [R3 보고서](docs/M2_C5_R3_ISOLATED_2026-09-17.md).

---
아래는 당시 기록을 보존한다.

# C5 재개 확인 — 2026-09-17 15:35:53

시작 상태 sync=true / fixed_delta=.05가 유지되어 준비 FAIL. 추가 주행0, R2/R3 NOT_RUN. 기존 audit/Windows·WSL339 PASS 코드 해시 불변 및 local/remote8fa8e16 일치 확인. 설정을 변경하지 않았으며 원인 주체는 미확정이다.

---
아래는 당시 기록을 보존한다.

# M2-C5 준비 차단 / R2·R3 NOT_RUN — 2026-09-17

C4 checkpoint 8fa8e16 정상FF push 및 local/remote일치. audit/seed13 PASS, Windows/WSL339/339 PASS. 실제R2준비에서Town02/actor0이나sync=true,delta=.05확인→시작검사FAIL. 추가주행0,설정변경0,원인미확정. 기존N1 R1 PASS만유지. M2-C5 3/3 PASS아님. docs/M2_C5_N1_BLOCKED_2026-09-17.md 참조.

---
아래는 당시 기록을 보존한다.

# C4 결과 승인 / C5 실행 준비 — 2026-09-17

C4 N1 첫 주행 PASS 유지. audit 범위 수정 및 seed 전달 준비 검증 완료: Windows/WSL339/339 PASS. C5 R2 seed3042 / R3 seed4042는 사전 고정, 현재 NOT_RUN. 상세 docs/M2_C5_PREFLIGHT_2026-09-17.md.

---
아래는 당시 기록을 보존한다.

# 최신 상태 — M2-C4 N1 최초 센서 폐루프 (2026-09-17)

**M2-C4 first N1 synthetic-noise sensor closed-loop run PASS; repeated N1 validation NOT_RUN**

- N1 canonical B2 설정·holdout Gate 재확인,seed2042는C2와동일. profile전달/허용목록/표기만최소연결,Windows/WSL333/333 PASS.
- actual1회/exit0,INITIALIZING1/READY434/invalid0/GTfallback0. 순항MAE0.396179m/s,횡RMSE0.001206m,종점0.249077m,충돌0.
- Sensor정지1.000000015s/GT1.350000020s,PNG227/107705888bytes,저장·cleanup·복원PASS,잔존actor0.
- 보조역사해시검사는승인된m2_readiness profile변경1건으로FAIL. 원본검사를보존하고읽기대조로raw증거불변/실행후코드불변을확인. [상세](docs/M2_C4_N1_FIRST_RUN_2026-09-17.md).
- N1한번의가능성확인뿐이며반복/heading잡음/실제fault/Ctrl+C/곡선미검증. M2전체완료아님. commit/push/Notion0.

---
아래는당시상태기록을그대로보존한다.

# 최신 안내 — 팀 공유 milestone / C3 보존 (2026-09-17)

**M2-C3 N0 ±0.5m sensor closed-loop recovery 2/2 PASS 유지. M2 전체 완료 아님.**

- C3 관련9파일 checkpoint `aeed1e0c351b356d04559e85859a25e681fc2c8f` / `M2-C3 validate N0 lateral offset recovery`, 정상FF push 후 local/remote main 일치.
- Windows/WSL326/326 PASS 로그와 시험 당시 코드·테스트 해시 일치를 확인했다. 이번 안내 작업에서 코드/테스트 수정·테스트 재실행·CARLA/WSL 실행·Notion수정0.
- README와 docs/00~06에 팀원용 안내 계층을 추가했다. 기존 상세 기록/FAIL/PASS/원본을 보존하고,새 clone에 로컬 raw 증거가 없다는 한계를 명시한다.
- 현재 요약은 [CURRENT_STATUS](docs/03_CURRENT_STATUS.md),처음 읽기는 [START_HERE](docs/00_START_HERE.md).
- 다음 기술 검증: **N1 synthetic noise 조건에서 정상 offset0 sensor closed-loop 1회**. 아직 NOT_RUN. 현재 N0 고정 진입점의 최소 연결 범위와 중단 조건을 먼저 확인해야 한다. 이번에는 구현·실행하지 않았다.

---
아래는 당시 상태 기록을 그대로 보존한다.

# 최신 상태 — M2-C3 N0 ±0.5m 복구 2/2 PASS (2026-09-17)

**M2-C3 N0 ±0.5m sensor closed-loop recovery 2/2 PASS**

- C2 경량5파일 checkpoint1940813 / normal FF push 완료. C2 checkpoint의 실행코드는77c3523과 동일.
- offset0 고정 진입점을 기존 spawn-offset 기능에 최소 연결한 뒤 관련38/Windows326/WSL326 PASS. Controller/Route/Localization/평가/센서설정 불변. 두 실제run 동일 코드,각1회PASS/exit0,재시도0.
- 실제 GT와 sensor 초기 ±0.5m를 별도 확인. 5초 이내 band 진입/연속1초 이상/완주까지 유지. sensor·GT 독립 정지≥1초,충돌0,저장·cleanup·복원PASS,잔존actor0.
- C3 변경/결과 미commit·미push. 최초FAIL/retry01/C2 원본해시 보존. N1/N2/fault/Ctrl+C/곡선/Notion0. M2 전체완료 아님.
- [상세 비교·수치](docs/M2_C3_N0_OFFSET_VALIDATION_2026-09-17.md). 다음1개: C3 결과를 검토하고 N1 진입 전 위험과 다음 검증 범위를 결정한다.

---
아래는 당시 상태 기록을 그대로 보존한다.

# 최신 상태 — M2-C2 N0 반복 센서 폐루프 3/3 PASS (2026-09-17)

**M2-C2 N0 sensor closed-loop repeated validation 3/3 PASS**

- checkpoint `77c3523a49637405115e2685adc1b1aacfa2e7c0` 코드/조건 유지. 기존 retry02=R1 보존 후 R2/R3를 각각1회 실행하여 둘 다 PASS/exit0. 추가 실행2회,재시도0.
- 각 INITIALIZING1/READY426/invalid0/GTfallback0,progress89.760490m/segment44/427cycle. Sensor·GT 각각1.0000000149011612초 정지.
- 세 run의 순항MAE0.394492799m/s,횡RMSE0.001288763m,종점0.248092725m,최종속도0/충돌0. N0 고정조건 내 핵심 run 간 변동0,현실환경 일반화 금지.
- 각 PNG223/목록일치/200MiB이내/JSON저장/cleanup/복원PASS/잔존actor0. R2→R3 상태비교PASS,새 process·provider·hint·timer,센서ID분리확인.
- 최초FAIL/retry01FAIL/R1PASS 원본 해시 보존. 이번commit/push/Notion0,실행코드변경0. [비교 보고서](docs/M2_C2_N0_REPEATED_VALIDATION_2026-09-17.md).
- 다음1개: N0 3/3 결과를 검토하고 다음 센서 폐루프 검증 범위 하나를 결정한다. ±편차/N1/fault/Ctrl+C 자동진행 없음. M2 전체완료 아님.

---
아래는 당시 상태 기록을 그대로 보존한다.

# 최신 상태 — C1 N0 retry02 elapsed-time 실제 검증 PASS (2026-09-17)

**M2-C1 N0 retry02 PASS with elapsed-time stop validation; repeated validation NOT_RUN**

- checkpoint17파일 `77c3523a49637405115e2685adc1b1aacfa2e7c0`, normal FF push/local remote일치. Windows/WSL322/322재확인. unrelated/과거run증거제외.
- 실제retry02정확히1회/exit0/종합RETRY_PASS. INITIALIZING1/READY426/invalid0/GTfallback0,progress89.760490m,segment44,427cycle종료.
- sensor와독립GT각각21샘플·**1.0000000149011612s**,elapsed기준충족후종료. speedMAE0.394493m/s,lateralRMSE0.001289m,endpoint0.248093m,finalspeed0,collision0.
- PNG223/inventory223/105,231,063bytes,저장/cleanup/복원PASS,잔존actor0,Town02/async/rendered유지. finalizer기존큐drain은유지되며추가bytes0.
- 최초FAIL472개/retry01원본236개보존. 이번결과·보고서는미commit/미push,Notion0,추가주행0. [상세](docs/M2_C1_RETRY02_2026-09-17.md).
- 다음1개: retry02결과를검토하고동일N0반복검증범위를결정한다. M2전체완료가아니다.

---
아래는 당시 상태 기록을 그대로 보존한다.

# 최신 상태 — C1 elapsed-time 정지 기준 통합 (2026-09-17)

**M2-C1 elapsed-time stop criterion integrated and offline validated; actual retry NOT_RUN**

- sensor EgoState timestamp 연속≥1초로 종료, 독립 GT elapsed 평가. 기존 threshold/종점/Controller/Localization/Route/센서 조건 유지.
- 신규12개 포함 정지·semantics32/32, recovery22/22, Windows322/322, WSL collection322/실행322 PASS(exit0).
- retry01 재평가: sensor/GT 모두20샘플·0.9500000141561031초 → 새 stop-duration FAIL. 과거 runtime/assessment 원본 수정0. 최종검사719/720 동일, 기존 서버 감시로그1개에 종료 관측 append(원인 미확정). 최초 FAIL472개/실제 retry 원본 동일.
- 실제 CARLA 접속/재주행0, commit/push/Notion0. [상세 보고](docs/M2_C1_STOP_DURATION_INTEGRATION_2026-09-17.md).
- 다음1개: elapsed-time 통합 결과를 검토한 뒤 동일 N0 조건 실제 C1 retry 1회의 범위를 승인한다.

---
아래는 당시 상태 기록을 그대로 보존한다.

# 최신 상태 — C1 validation semantics 오프라인 보완 (2026-09-17)

**M2-C1 retry physical run preserved; validation semantics corrected offline; repeated validation NOT_RUN**

- 같은 raw에서 합산만 순차 누적으로 바꾸면 Windows 결과도 WSL 저장값과 정확히 일치함을 확인. 지표 재계산은 abs_tol1e-15/rel_tol1e-14, 재계산 진행률만 abs_tol1e-13m. frame/status/failure kind/기록 control 등은 exact 유지.
- elapsed-time 정지 후보 StopDuration 구현·오프라인 검증 완료. 현재 live C1의 20샘플 종료 조건은 아직 변경하지 않음. 후보의 실제 경로 채택/연결은 후속 검토 사항.
- retry01의 sensor/GT 정지20샘플 duration0.950000014s, 뒤따르는 raw 없음. 20샘플 PASS 및 연속1초 미충족을 구분. 과거 runtime FIRST_RUN_PASS/assessment FAIL은 변경하지 않음.
- 신규20/20, Windows310/310, WSL Ubuntu22.04.5/Python3.10.12 310/310 PASS. 양쪽 후처리·legacy replay PASS. 실제 CARLA 접속/재주행0, commit/push/Notion0.
- [상세 보고](docs/M2_C1_VALIDATION_SEMANTICS_2026-09-17.md). 최초472개 및 retry 기록을 합친720파일 보존 대조.
- 다음1개: elapsed-time 후보를 M2-C 센서 종료 및 독립 GT 평가에 연결하는 최소 변경 범위를 검토한다. 실제 재주행은 아직 하지 않는다.

---
아래는 당시 상태 기록을 그대로 보존한다.

# 최신 상태 — C1 N0 retry01 실행 종료 / 사후 검증 미완료 (2026-09-17)

**M2-C1 N0 retry runtime PASS preserved; postrun verification incomplete; repeated sensor closed-loop validation NOT_RUN.**

- 실제 retry1회, 코드/조건 변경0. raw top-level FIRST_RUN_PASS, run COMPLETED, exit0. sensor READY425/426, invalid0, GT fallback0. progress89.760490m/segment44,426cycle에서 sensor termination.
- 20cycle 정지 기준 PASS, 종점0.248093m, 속도0, 충돌0. PNG223/inventory223/105,133,083bytes, 예산·저장·cleanup·독립 복원 검사 PASS. Town02/비동기/렌더링 및 actor잔존0.
- 보조 Windows 사후 재계산의 exact float 비교가 실패(최대차2.78e-16, 판정 항목은 동일). 코드 수정/재실행 없이 1차 진단 후 중지. 정지20cycle의 명목1s와 실제 첫/마지막 관측span0.95s를 구별하며 연속≥1s 실측은 확인하지 못함.
- 종합 retry-assessment는 FAIL/POSTRUN_VERIFICATION_INCOMPLETE. raw 주행 PASS를 덮어쓰거나 Controller 실패로 분류하지 않음. recovery 오프라인 완료와 최초 FAIL472개 해시는 유지.
- 서버1회 시작(PID23632), 추가 주행/재시도0. commit/push/Notion0. [이번 실행 보고](docs/M2_C1_RETRY01_2026-09-17.md).
- 다음1개: 사후 수치 비교 오류와20주기정지/연속1초실측의 판정 차이를 검토한다. 추가 주행·코드 수정은 아직 수행하지 않는다.

---
아래는 당시 상태 기록을 그대로 보존한다.

# 최신 상태 — C1 recovery 오프라인 검증 완료 (2026-09-17 최종 후속)

**M2-C1 first run FAIL preserved; termination/evidence recovery offline validated; retry NOT_RUN**

- 보조 probe만 JSON 직렬화 후 비교로 수정. 순서·길이·값·status·failure kind를 유지하며 production/설정/기존 테스트75파일 해시 불변.
- probe PASS → recovery8/8 PASS → Windows290/290 PASS → WSL Ubuntu22.04.5/Python3.10.12 290/290 PASS, 모두exit0.
- raw replay는426cycle/frame6643에서 sensor progress89.760490m,20cycle 정지 종료. GT evaluator hint399회 변경에도 sensor control trace와 종료 결과 동일. 종료 이후 save_images 호출0.
- 과거 PNG 중 종료 프레임까지223장/105,422,026bytes(200MiB 이내). 새 촬영은 없음. 과거 cleanup 및 before/after 복원 결과를 출처와 함께 저장했고 probe top-level JSON 생성/parse/전체 값 비교 PASS. 실제 카메라 queue drain·물리 종료/복원 재검증은 NOT_RUN.
- 최초 FAIL 보호472파일 해시 모두 일치. 최초450PNG와 예산초과/중단 기록은 그대로. 과거 probe 실패도 보존.
- 자료: results/m2/m2c1-recovery-20260917-03 및 [누적 recovery 보고](docs/M2_C1_RECOVERY_2026-09-17.md).
- 실제 CARLA 실행/접속0, commit/push/Notion0. **다음1개: M2-C1 최초 FAIL의 termination/evidence 복구 결과를 검토한 뒤, 동일 N0 조건의 C1 retry1회를 수행한다. 이번 작업에서는 실행하지 않았다.**

---
아래는 당시 상태 기록을 그대로 보존한다.

# 최신 상태 — C1 recovery 회귀 PASS / 추가 replay 검증 중단 (2026-09-17 후속)

**M2-C1 first run FAIL preserved; Windows/WSL 290/290 PASS; baseline raw replay PASS; supplemental replay probe incomplete; retry NOT_RUN.**

- 이전 실패5개는 recovery 테스트 기대값/JSON 비교만 수정하여5/5 PASS. recovery 신규8/8, Windows Python3.12.14 및 WSL Ubuntu22.04.5/Python3.10.12 각각290/290 PASS, exit0.
- 기존 실행 코드·설정56파일 해시 불변. 원본 보호 manifest472개 해시 모두 일치, 최초 run FAIL 유지.
- 기본 raw replay:426cycle, sensor progress89.760490m, 종점거리0.248093m,20cycle 정지, COMPLETED. 원본 제어명령과 최대차6.35e-13. 실제 재주행 결과가 아님.
- 추가 GT hint 교란 replay도426cycle 종료 및 sensor control trace 동일. 그러나 보조 검증 코드가 메모리 tuple/저장 JSON list를 직접 비교해 실패(exit1). 후속 촬영 호출 중단·top-level 저장 probe assertion은 NOT_RUN. 자동 수정/재실행 없이 중지하므로 recovery 전체 완료로 표시하지 않는다.
- 자료: results/m2/m2c1-recovery-20260917-02. 실제 CARLA 실행/접속0, commit/push/Notion0.
- **다음1개: 추가 replay 보조 검증의 직렬화 비교 오류와 미검증 assertion부터 재개한다. 실제 C1 retry는 아직 수행하지 않는다.**

---
아래는 당시 상태 기록을 그대로 보존한다.

# 최신 상태 — C1 recovery 미완료 / 종료 인계 (2026-09-17)

**최초 C1 FAIL 보존. termination/evidence 수정 저장, Windows285/290 PASS·5 FAIL. WSL/replay NOT_RUN. actual retry NOT_RUN.**

- sensor 종료는 C0 sensor hint, GT평가는 독립 hint를 사용하도록 보완. 예산초과 controlled FAIL 및 사후 중단 top-level JSON 저장 경로 추가.
- 새 테스트의 정확한0 기대1건·JSON tuple/list 비교4건에서 실패해 추가 수정/재시험 없이 중지. 기존282개 PASS. Localization/2D/Controller/Route/Gate 불변.
- 최초 FAIL 원본·보고서 등472개 해시 일치, PNG450/inventory450/JSON parse 확인. 새 자료는 results/m2/m2c1-recovery-20260917-01에 분리.
- CARLA PID26344 정상 종료(exit0), 감시프로세스 종료, WSL은 Stopped. 실제 재주행/추가 API접속0회.
- commit/push/stash/Notion/설치 없음. main/c783acb 기준 유지.
- [Recovery 인계 보고](docs/M2_C1_RECOVERY_2026-09-17.md).
- **다음1개: 현재 recovery 실패/미검증 지점부터 재개한다. 실제 C1 retry는 아직 수행하지 않는다.**

---
아래는 과거 상태 기록이다.

# 최신 상태 — M2-C1 최초 N0 시험 FAIL (2026-09-17)

**M2-C1 first N0 sensor closed-loop attempted once; FAIL; repeated validation NOT_RUN.**

- C0 Windows/WSL268/268 PASS 후 관련16파일 checkpoint c783acb223831e1967a336135d5fae248cbfcb41 및 정상FF push/remote일치. 과거 C0 WSL NOT_RUN은 후속 검증으로 해소됨.
- C1 신규14개 포함 Windows/WSL282/282 PASS 후 실제 N0 센서제어1회. INITIALIZING1/READY880, invalid0, GT fallback 없음. 실제 종점거리.248093m/속도0/충돌0.
- 새 C1 종료·GT로그 투영의 segment hint 누락: progress18m에 고정되어 종료조건 불성립. 촬영 지속→200MiB 예산초과로 run FAIL. 중단 요청 SIGINT는 cleanup 후 PNG검사에 도착해 outer결과저장누락. 이후 코드수정/재주행0.
- cleanup/settings/weather/spectator 및 독립 after비교 PASS. Town02/async/rendered/자기actor잔존0. 원본·450PNG·실패 보존.
- C1 미commit/미push. Controller/Route/M1/C0 provider/readiness/Gate 불변.
- 다음1개: C1 종료·기록 hint 및 사후 결과 저장의 최소 수정안 검토.
- [첫 실행 보고](docs/M2_C1_FIRST_RUN_2026-09-17.md) / [작은 증거](docs/M2_C1_EVIDENCE_2026-09-17.json).

---
아래는 당시 상태 기록으로 보존한다.

# 최신 상태 — M2-C0 Closed-loop Readiness Implementation (2026-09-17)

**M2-C0 closed-loop readiness implemented; actual sensor closed-loop NOT_RUN.**

- M2-B2 관련16파일만 `67cf6a750c32f65d1fb3ac22ce57aed5bdaf9dce` checkpoint 및 정상FFpush 완료. Windows/WSL228/228 재확인 후 기존 unrelated 변경을 제외했다.
- 실제 Localization은 수평2D 차분 속도로 전환. z 위치와 원 timestamp/frame, 초기화·유효성 계약 유지. 과거3D 결과·B2 Gate 수치/파일 불변.
- READY Gate 및 offline control dry-run 구현. INITIALIZING은 출발 금지, 첫 invalid는 같은 cycle에 INVALID→ABORT, 정상센서 복귀 후에도 ABORT 유지. stale EgoState cache/GT fallback/가짜환경관측 없음.
- 기존 M1과 같은 throttle0/brake1/steer0 제동 후보만 생성. 실제 apply_control/CARLA 접속0회. 기존 Controller/Route/M1 runner·adapter/평가·경로·M1 테스트는 수정하지 않았다.
- 신규40개 포함 Windows **268/268 PASS**. WSL은 요약 명칭 수정 전 **267/267 PASS**. 최종268은 자동승인검토 `Selected model is at capacity`로 명령 실행 전 차단되어 **NOT_RUN**, 우회/재시도 없음.
- 최초 조건은 Town02/기존90m/20kmh/빈 도로/GNSS+IMU/동기20Hz/every-frame/N0. N1은 N0 반복 후 별도 승인, N2 제외. 실제 월드·센서 제동·정리 접합은 후속 미검증 항목이다.
- 현재 C0는 미stage/미commit/미push, Notion·설치·CARLA 조작 없음. 다음1개: 변경 없는 현재 코드로 WSL 최종268회귀 확인.
- [구현 보고](docs/M2_C0_READINESS_2026-09-17.md) / [검증 증거](docs/M2_C0_OFFLINE_EVIDENCE_2026-09-17.json).

---
아래는 M2-B2 완료 당시 기록이며 그때의3D/미커밋 상태를 소급 수정하지 않는다.

# 최신 상태 — M2-B2 Robustness Shadow / Gate Freeze (2026-09-17)

**M2-B2 robustness shadow and M2-C entry gate validation 수행 완료. M2-C 진입 제안 CONDITIONAL. 센서 폐루프 및 M2 전체 완료 아님.**

- M2-B 독립14파일 checkpoint `0d1e94dd46f37c893f0eff8c71ab89b5ac12b9ab`, 정상 FF push 및 remote 일치. 당시 Windows/WSL 각각216/216 PASS. unrelated 변경은 제외했다.
- N0 기존 원본 재사용, N1/N2 calibration 정지·주행 각1회, seed1042 holdout N0 +.5m/N1 -.5m/N2 0m 각1회. 새 실제7회(정지2+GT제어5), sensor제어0회. 수집·GT주행·cleanup·복원 모두 성공, collision0, 자기actor 잔존0, Town02 유지.
- 한국시간00:03:02에 Entry/Completion 기준 별도 freeze 후 holdout 평가1회씩. **추천2D 기준 N0/N1 PASS, N2 위치·속도 FAIL**. Holdout speed MAE .019052/.066697/.593770m/s. threshold 재조정·재시험 없음.
- 2D baseline 추천. 현재 provider는3D 그대로이며 2D 선택 구현/회귀와 M2-C READY·invalid·abort 경로가 선행되어야 한다. N2 및 실제 heading noise/현실 GNSS/곡선은 검증범위 밖.
- Windows/WSL 최종 오프라인228/228 PASS, 신규12개 포함. 오류주입10종 상태차단/속도기준 재초기화 PASS. Controller 민감도는 한단계 분석이며 종점 부근 취약 가능성을 남겼다.
- M2-B2 변경은 미stage/미commit/미push, Notion·설치 없음. Controller/Route/기존M1runner·adapter/평가/localization/경로 불변. M0/M1 완료범위와 모든 과거 기록 유지.
- [최종 보고](docs/M2_B2_ROBUSTNESS_2026-09-17.md) / [전 조건 실측 표](docs/M2_B2_MEASUREMENTS_2026-09-17.md) / [고정 기준](config/m2_entry_gates_v1.json).

---
아래는 M2-B 완료 당시 기록이며, 당시 미정/미커밋 상태를 소급 수정하지 않는다.

# 최신 상태 — M2-B 실제 센서 수집·Shadow 검증 완료 (2026-09-16)

**M2-B actual GNSS/IMU capture and shadow validation completed. M2-C sensor closed-loop NOT_RUN; M2 전체 완료 아님.**

- M2-A 전용16파일 commit `9e6b800974f523308204367d9240f43cb545cc35`, 정상 fast-forward push 후 remote main 일치 확인. 기존 일일문서31줄/STATUS 야간2줄/untracked43파일은 제외했다.
- WSL Ubuntu22.04.5/Python3.10.12: M2-A39/전체196 PASS. M2-B 최종 전체 **216/216 PASS**. Windows 전체216 PASS도 확인.
- Town02 정적6위치 교차검증 PASS. 실제 GNSS/IMU 수집: 정지01 누락으로 FAIL 보존 → sensor_tick=0.0 매frame 설정 → 정지02 100쌍 계약PASS → **M1 GT제어 Shadow 정상주행1회 완료**.
- Shadow: GNSS/IMU430쌍, READY429/초기화1, 누락·중복·역순0, 20Hz. 위치RMSE8.382039e-10m, 기존3D speed MAE.018451548m/s, max.507483724m/s. **무잡음·거의 평탄한90m 개발자료이며 현실 측위 성능을 뜻하지 않는다.**
- 기존 GT 주행 PASS: cruise MAE.102470148m/s, 횡RMSE.001073284m, 종점.247238221m, 최종속도0, collision0, 촬영225장. 차량/모든자기센서 cleanup·settings/weather/spectator 복원 PASS, Town02/false/null/rendered/잔존actor없음.
- Sensor EgoState는 평가로그 전용. Controller/Route/Behavior/기존adapter/평가/config/M2-A estimator 불변; runner는 기본M1을 보존한 선택적adapter주입만 추가. M0/M1 과거완료범위 유지.
- Performance Gate와2D/3D선택은 미확정. 센서추가후 실제Ctrl+C·유잡음·다중조건·센서제어는 NOT_RUN. M2-B 변경은 미커밋/미push, 설치·Notion수정 없음.
- 다음1개: **M2-C 성능 Gate·운영조건·별도검증 데이터 계획 결정**. [실제 결과/실패/재현 보고](docs/M2_B_SHADOW_2026-09-16.md).

---
아래는 M2-B 수행 전 기록을 그대로 보존한다.

# 최신 상태 — M2-A 오프라인 기반 구현 (2026-09-16 후속)

체크포인트 전 추가 확인: 기존 WSL Ubuntu22.04.5/Python3.10.12에서도 신규39/39·전체196/196 PASS, exit0. 기본 sandbox E_ACCESSDENIED 후 승인된 권한으로 실행했으며 소스 수정 없음. 아래 WSL NOT_RUN은 최초 구현 당시 기록이다. 실제 센서 검증은 아직 NOT_RUN.

**M2-A sensor contract/offline foundation implemented; actual CARLA sensor validation NOT_RUN.**
- M0/M1 완료 결과 유지. M2 전체 완료·Perception 완료가 아니다.
- M2는 GNSS+IMU 자기 상태/측위 폐루프 범위로 확정. 실제 RGB/LiDAR 환경 인지와 Behavior 연결은 M3.
- 센서 계약·정적 좌표/yaw/장착 변환·차분 속도·sensor EgoState·별도 GT observer 구현. 실제 수집/주행 harness는 아직 없음.
- Windows Python3.12.14 신규 **39/39**, 전체 **196/196 PASS**, exit0. WSL Python3.10 및 실제 CARLA 센서 시험은 NOT_RUN.
- Contract Gate 채택. 성능 수치/노이즈/반복 수는 미정이며 Shadow 분석 후 최종 폐루프 시험 전에 freeze.
- 다음1개: 정적 지도 변환 교차검증과 첫 센서 capture/Shadow 준비 범위 정리. 설치된 Town02와 좌표 프로파일 일치는 아직 미검증.
- Controller/Route/Behavior/기존 adapter·runner/평가/config·기존 tests 불변. commit/push·Notion 수정 없음.

[구현과 시험 기록](docs/M2_A_OFFLINE_2026-09-16.md). 아래는 이번 구현 전의 상태 기록이다.

---


# 최신 상태 — M1 완료 보존 / M2 센서 기반 최소 폐루프 설계 (2026-09-16)

- **실제 검증:** M0 완료. M1은 Town02 약 90m 거의 직선·20km/h·Ground Truth 기반 Route/Controller 폐루프 검증이다. 정상 3/3, 초기 ±0.5m 편차 2/2, 촬영 보완 후 실제 Ctrl+C 1/1 PASS를 유지한다.
- **현재 기준점:** 문서 갱신 시작 시 main HEAD는 `ba576cbe718f010590ea700585cfaf87afd84424`다. 기존 `c9ca5d5` 및 정상 반복 `c237fd0` 이력과 실패 결과를 보존한다.
- **우리 설계 결정:** M2 이후는 Sensor-first. 기본 목표는 센서 기반 인지·판단·제어 → ROS2 → OpenSCENARIO / ScenarioRunner → 평가·재현성 마감이다. Level 3-like는 Stretch Goal, Autoware는 핵심 범위 밖이다.
- **현재 다음 단계:** **M2 센서 기반 최소 폐루프 설계 — 센서 입력 계약 및 최소 검증 기준 확정.**
- **미구현:** 실제 센서 기반 Perception / Localization과 sensor-derived WorldState 경로. 기존 RGB 촬영과 충돌 센서가 이 계층의 구현을 의미하지 않는다.
- **미검증:** 곡선 경로, 실제 신호·전방 차량 대응, ROS2, OpenSCENARIO, ODD/Takeover/Fallback. M1 완료를 전체 자율주행 완료로 표현하지 않는다.
- **후보/미정:** GNSS+IMU·RGB·LiDAR의 선택과 순서, 인지 알고리즘, 반복 횟수, ODD 수치. 반복 10회는 확정 기준이 아니다.

이번 작업은 승인된 로컬 문서 갱신만 수행한다. 코드·설정 변경, CARLA/WSL/테스트 실행, 설치, commit/push, Notion 수정은 하지 않는다. 기존 85/85 등 테스트 수치는 과거 실행 결과이며 이번에 다시 실행한 결과가 아니다.

근거 구분과 상세 계획: [9/16 로드맵](docs/ROADMAP_SENSOR_FIRST_2026-09-16.md), [M2 계약 초안](docs/M2_SENSOR_CONTRACT_PLAN.md). 실제 M1 수치와 소스 버전별 검증 경계는 [M1 최종 보고](docs/M1_FINAL_VALIDATION_2026-09-15.md)를 유지한다.

---

# 2026-09-15 마감 상태와 후속 관측 — 과거 원문 보존

아래는 기존 기록이며 이번 문서 전환으로 삭제하거나 수정하지 않는다. 당시의 다음 단계 표기는 현재 NEXT_ACTIONS의 9/16 항목으로 이어진다.


# 최신 상태 — M1 정의 범위 검증 완료 (2026-09-15)

23:32 야간 읽기 확인(cutoff 2026-09-15T23:32:02+09:00): main/HEAD ba576cbe718f010590ea700585cfaf87afd84424, 시작 시 staged/unstaged0·untracked43·Git lock0. 기존 Notion의 같은 커밋 정상 push 완료 기록을 확인했다(이번 원격 재조회/commit/push 없음). 새 주행 결과는 없지만 로컬 서버 관찰 파일에 PID7764의20:13:17 EXIT_OBSERVED, ExitCode=-1073740791이 추가되어 있었다. 종료 사유·주체는 이 파일만으로 미확정이며 crash/사용자 종료로 단정하지 않는다. 별도 PID23936의 사용자 종료 사실과 구분한다. M1의18:25:34 복원 PASS는 유지하며 현재 서버 생존을 추정하지 않는다. 상세 docs/DAILY_PROGRESS_2026-09-15.md 야간 후속. 이번 자동화는 읽기와 Markdown/Notion 기록만 수행했다.

M1 정의 범위 검증 완료: 정상3/3·초기 ±0.5m 편차2/2·실제 Ctrl+C1/1 PASS. Town02 약90m 거의 직선 경로·20km/h·Ground Truth·capture=true 범위이며 전체 자율주행 프로젝트 완료가 아니다. 곡선·신호·앞차·ROS2·OpenSCENARIO는 미검증이다.

사용자 수동 ctrlc-02의 outer PASS/run INTERRUPTED/interrupt_check PASS/errors[] 확인. 로그141개·정상 PNG80장/목록80개 일치, evidence·cleanup·독립 restoration PASS, 충돌0. 마지막 사후 관측 Town02/false/null/rendered/자기 actor 없음. ctrlc-01의 핵심 중단 PASS·PNG90/목록89 outer FAIL은 보존한다. 실제 중단 시도2회 중 보완 후 필수검증1/1 PASS다.

원본 재계산: ±편차 모두1.750000s 진입, +19.35s/-19.30s 완주까지 유지. 정상/편차5회 기존 평가와 일치. 신규19/전체85개 오프라인 PASS는 직전 작업 기록이며 이번 재실행 없음. 정상·편차는 보완 전 코드, Ctrl+C02는 보완 후 코드 검증이라는 경계를 유지한다. Controller/PID·Route·평가·config 불변. 상세 [최종 보고](docs/M1_FINAL_VALIDATION_2026-09-15.md), [발표 자료](docs/evidence/m1-final-2026-09-15/README.md).

이번 마감은 기존 증거 읽기·CSV/그래프·문서·선별 백업이며 추가 CARLA/WSL 실행·기능 수정 없음. 이전 known-good c9ca5d5와 정상3/3 c237fd0을 보존한다. 아래 기록은 각 시점의 상태다.

# 과거 상태 — Ctrl+C 촬영 일관성·사후 복원 보완 / 오프라인85개 PASS (2026-09-15)

현재 main 기준 c237fd0을 보존하고 승인된 촬영 파일/목록 중단 처리와 evidence 실패 후 restoration 독립 확인만 수정했다. 신규19/19 및 기존66개 포함85/85 PASS(WSL Python3.10.12, exit0). 실제 CARLA 재시험/접속/서버 조작/설치/commit/push 없음. Controller/PID·Route·Behavior·주행 평가·config·합격 수치는 유지했고 runner는 촬영 목록 전달 두 곳만 변경했다. 상세 docs/M1_CTRLC_CAPTURE_FIX_2026-09-15.md.

사용자 수동 manual-20260915-ctrlc-01: INTERRUPTED/핵심중단·제동호출·cleanup PASS, 로그161개/PNG90장/목록89개, 02326678.png 미등록으로 outer FAIL. runner 내부 복원 PASS이나 outer 사후 복원 조회는 evidence 오류 때문에 미실행이었다. 기존 FAIL 결과는 그대로 보존하며 Ctrl+C 전체1/1 PASS로 인정하지 않는다. 새 코드의 실제 검증은 NOT_RUN. 정상3/3 기존 증거와 수동 -0.5m PASS 결과는 보존하며 -0.5m 원본 횡오차 재계산/공식 편차 기록 마감은 이전 보류 항목이다. M1 전체 미완료.

# 과거 상태 — -0.5m 서버 준비 PASS 후 주행 명령 승인 차단 / NOT_RUN (2026-09-15 17:38 KST)

세 번째 사용자 승인 요청에서 기존코드불변 및 현재서버API읽기1회PASS(exit0): Town02/false/null/rendered/차량센서없음. initial JSON저장. 이어진 주행명령은 Selected model is at capacity 자동승인검토오류로실행전거부되어 runner/차량센서생성/주행0,성능미측정. 이전두차단은읽기도0이지만이번읽기조회는실행됐다는차이를보존한다. 추가시도/코드설정변경/commit/push없음. 정상3/3·편차1/2·-0.5m NOT_RUN·Ctrl+C0/1 유지.

# 과거 상태 — -0.5m 준비 명령 자동 승인 검토 차단 / 주행 NOT_RUN (2026-09-15)

후속 재개 승인에서도 동일한 자동 승인 검토 모델 용량 오류가 실행 전에 재발했다. 이번 후속 요청 CARLA접속/주행0이며 추가시도 없이 NOT_RUN 유지. 프로젝트/CARLA/Controller/Route/WSL 실패로 분류하지 않는다. 정상3/3·편차1/2·Ctrl+C0/1 유지.

정상3/3 및+0.5m PASS 소스/설정/테스트 해시 동일 확인. WSL의 CARLA 읽기 명령이 실행 전 자동 승인 검토에서 Selected model is at capacity 오류로 거부됐다. 셸 종료코드나 CARLA/Controller 오류가 아니며 현재서버미조회, CARLA접속/주행0, 새CSV/실측JSON미생성. 재시도/우회/코드설정수정/commit/push없이중지. 상세 docs/M1_OFFSET_MINUS05_PREPARATION_BLOCKED_2026-09-15.md. 정상3/3·편차1/2·실제Ctrl+C0/1 유지.

# 과거 상태 — +0.5m 편차 복구1회 PASS (2026-09-15 17:25 KST)

정상3/3 기준점 c237fd0 코드/설정/합격기준 유지. 기존Town02서버에서 final-20260915-offset-plus05 20km/h/capture=true 실제1회PASS(exit0). 최초샘플+0.500000m, |횡오차|≤0.25m 최초관측1.750000s, 완주21.1s까지19.35s 연속유지. 내부개발기준PASS(수업공식기준아님). MAE0.14514310511102238m/s, 횡RMSE0.12935524464351458m, 종점0.2483868629910594m, 최종속도0/1초정지/충돌0. 226PNG·JSON·로그저장/cleanup/설정날씨시점복원PASS. 종료Town02/false/null/rendered. 전체횡오차CSV와복귀요약저장. 상세 docs/M1_OFFSET_PLUS05_2026-09-15_RESULT.md.

정상3/3, 편차1/2(+0.5m만), 실제Ctrl+C0/1. -0.5m/중단/최종증거마감미완료·곡선미검증. 코드수정/재시도/추가주행/commit/push없음. M1전체완료아님.

# 과거 상태 — N3 정상1회 PASS / 정상 반복3/3 PASS (2026-09-15 16:28 KST)

기존 서버 API 준비 Town02/false/null/rendered/actor부재 PASS 후 설정 덮어쓰기·지도재로드 없이 final-20260915-N3 정상1회PASS(exit0). 20km/h/기존경로/편차0/capture=true, MAE0.15164052227183447m/s, 횡RMSE0.0011465962358197634m, 종점0.24880615989319976m, 최종속도0/1초정지PASS, 충돌0. 226PNG/108069587bytes, 주행일치211장. JSON/로그저장·cleanup·설정/날씨/시점복원PASS. 종료Town02/false/null/rendered/actor부재. N1/N2/N3 코드·config일치 및 기존사전기준3/3 PASS. 상세 docs/M1_N3_2026-09-15_RESULT.md.

기존N2 준비FAIL/설정변화미확정은보존. 코드·파라미터수정/추가시험/서버시작/commit/push 없음. ±0.5m/실제Ctrl+C 미실행, 곡선미검증, M1전체완료아님. N3 이후추가주행없이중지.

# 과거 상태 — 새 서버 N2 재시도 정상1회 PASS (2026-09-15 16:20 KST)

사용자 정정: PID23936의16:06:28 종료는 작업 관리자를 통한 사용자 직접 종료다. crash/원인 미확정 종료로 추적하지 않는다. N1 종료false/null→이전N2 준비true/0.05 변화는 별도 미확정 유지.

production32파일/직접 테스트 N1 해시 유지, 고정 서버1회 시작PID7764. 최초Town10HD_Opt/false/null/rendered 확인 후 기존 Town02 load1회, 준비 후false/null/rendered 확인, 20km/h/편차0/capture=true N2 주행1회PASS(exit0). 실행ID final-20260915-N2-retry1. MAE0.20888095843919868m/s, 횡RMSE0.0011308887633574897m, 종점0.24749022318909206m, 최종속도0,충돌0. 227PNG/108152964bytes, 주행일치212장. 저장/cleanup/설정·날씨·시점복원PASS, 종료Town02/false/null 유지. 추가시도/코드·설정파일 수정/설치/commit/push 없음. 상세 docs/M1_N2_RETRY1_2026-09-15_RESULT.md. 정상2/3PASS, 이전 준비FAIL 보존, N3/편차/중단미실행, M1미완료.

# 과거 상태 — N2 설정 차이 원인 미확정 / 현재 서버 조회 timeout (2026-09-15 16:12 이후)

N1 종료 후 별도 API 관측 false/null과 N2 준비 true/0.05 차이를 확인했다. 현재 진입점의 N1 cleanup 이후에는 true를 적용하는 경로가 없으며 N2는 runner/지도로드0. 변경 주체는 기존 증거로 미확정. 현재 CARLA 프로세스 없음, 기존PID23936 종료관측16:06:28/exit1, 현재 API 읽기1회는 server_version에서30초 timeout/exit1. 현재 settings 미확인. 조건 미충족으로 코드·설정 수정/회귀 시험/N2 재시도/서버 시작·재시작/commit/push 없이 중지. production32파일 N1 해시 동일. 상세 docs/M1_N2_SETTINGS_DIAGNOSIS_2026-09-15.md. 정상1/3 PASS 유지, M1 미완료.

# 과거 상태 — N2 준비 FAIL / 주행 NOT_RUN (2026-09-15 15:27 KST)

N1 당시 production32파일/직접 테스트 해시 유지 후 N2 직접 진입점1회 실행(exit1). API/버전/Town02/actor부재 관측 성공, 기존 validate_snapshot에서 synchronous_mode=true로 차단(ValueError: Session must be asynchronous and rendered). N1 종료 관측은 false/null, N2는 true/0.05였다. 변경 주체/원인 미확정. 주행/차량센서생성0, 지도로드0, 재시도0. 결과 results/m1/final-20260915-N2/recovery-result.json 보존. 코드·설정 변경/테스트/서버 조작/commit/push 없음. 상세 docs/M1_N2_2026-09-15_RESULT.md. 정상1/3 PASS 유지, 이후 시험 중지. M1 전체 완료 아님.

# 과거 상태 — 최종 정상 N1 1회 PASS (2026-09-15 14:48 KST)

오프라인 66/66 PASS 코드 유지 후 final-20260915-N1 정상1회 PASS(exit0), 재시도0. 20km/h/기존 약90m 경로/편차0/capture=true. 초기 Town10HD_Opt에서 Town02 API load1회 후 지도 확정·기준 저장·주행·결과 저장·정리·복원 모두 PASS. MAE 0.10152602990836657m/s, 횡RMSE 0.0010950958758172919m, 종점0.24943991342758715m, 최종속도0, 충돌0. 225장/107181859bytes 저장, 주행과 frame/시각 일치210장. 차량·센서 부재 및 settings/weather/spectator 복원, Town02 유지 확인. 실행 전후 production32파일 및 직접 진입점 테스트 해시 동일. 코드 수정/설치/시스템 설정 변경/commit/push 없음. 상세 docs/M1_N1_2026-09-15_RESULT.md.

M0 완료 유지. M1 최종 정상1/3 PASS이며 N2/N3·편차±0.5m·실제 Ctrl+C는 NOT_RUN. M1 전체 완료 아님. 이번 승인 범위 N1만 수행하고 추가 주행하지 않았다.

# 과거 상태 — 테스트 stat 대역 보완 후 오프라인 66/66 PASS (2026-09-15)

이번 코드 수정은 tests/test_m1_direct_recovery.py의 용량 초과 테스트 대역뿐이다. 실제 stat_result를 바탕으로 대상 PNG의 st_size만201MiB로 바꾸고 디렉터리/다른 파일 stat은 그대로 반환한다. 단독1/1 PASS(0.006s,exit0) 후 기존 WSL 관련66/66 PASS(7.701s,exit0). production(src/config/scripts)는 작업 전후 SHA256 전체 일치. 이전 오류 기록은 보존하며 이번 CARLA/N1/설치/시스템 변경/commit/push 없음. 실제 최종 검증은 여전히 NOT_RUN.

# 과거 상태 — 최종 진입점 보완 후 오프라인 시험 오류로 중지 (2026-09-15)

known-good main c9ca5d5 보존. 직접 진입점/관련 테스트2파일에 촬영·편차·수동 중단 구분과 증거 확인을 보완했다. Controller/Route/runner/평가/경로/합격 수치 불변. WSL 관련66개 시험 중65개 성공/1개 오류(exit1): 용량 초과 테스트의 Path.stat Mock이 st_mode 정수를 제공하지 않아 pathlib.glob에서 TypeError. 전체 회귀 PASS 아님. 실패 후 수정/재시험 없이 중지했으며 N1/N2/N3/편차/Ctrl+C 전부 NOT_RUN, CARLA 조회·시작·접속0. 상세 docs/M1_FINAL_ENTRY_OFFLINE_2026-09-15.md. commit/push/설치/시스템 변경 없음.

# 과거 상태 — 직접 주행 경로 복구 시험 1회 PASS (2026-09-14 22:52 KST)

23:30 기록 후속: 사용자 별도 승인으로 known-good c9ca5d5911b29b2323f18b3c79f614fb42ef0069를 GitHub main에 정상 push한 기록을 확인했다(origin/main reflog 23:23:47 KST, 앞선 원격 재조회 해시 일치). 현재 로컬 HEAD/origin/main도 동일하다. 이번 자동화는 원격 재조회·push·코드 수정·새 테스트·CARLA 실행 없이 문서만 갱신했다. 상세 docs/DAILY_PROGRESS_2026-09-14.md의 후속 절 참조. 최종 M1 검증 상태는 아래와 동일하다.

후속 계획 정리: 정상 최종0/3·편차0/2·실제 수동 중단0/1을 남은 검증으로 유지한다. 복구 PASS를 최종 N1에 합산하지 않는다. 현 복구 진입점의 촬영off/편차0/정상 판정 고정 때문에 최종 검증용 최소 연결 준비가 먼저 필요하다. docs/M1_REMAINING_AFTER_DIRECT_RECOVERY.md에 정리했으며 이번에는 문서만 변경, 코드/테스트/WSL/CARLA/서버 조회·조작/commit/push 없음.

M0/1A/1B/1C 완료 유지. M1 직접 복구 시험 direct-recovery-20260914-01은 PASS이며 최종 N1과 구분한다. 신규 Python 진입점/관련 테스트 2파일 추가, 기존 Controller/Route/runner/평가/합격 기준/서버 시작 스크립트는 변경하지 않았다. WSL Python 관련 오프라인17개 PASS(exit0). 기존 서버/포트 없음 확인 후 고정 시작 스크립트로 서버PID19024 시작1회, Python 복구 실행1회(exit0). Town10HD_Opt → load_world('Town02') 1회 → Town02 확인 → 기준 상태 저장 → 20km/h 동일 경로/capture=false → 현재 runner → 결과/복원 확인 모두 통과했다.

속도 MAE 0.14895135197661208m/s, 종점 거리0.2494585287075275m, 최종속도0, 충돌0,420샘플. 결과 저장/자기 actor 삭제/설정·날씨·시점 복원 PASS. 마지막 관찰 Town02 유지. 재시도0, 최종 N1/설치/시스템 설정 변경/commit/push 없음. 상세 docs/M1_DIRECT_RECOVERY_2026-09-14.md 및 results/m1/direct-recovery-20260914-01/recovery-result.json. 반복 안정성과 최종 M1 완료는 아직 주장하지 않는다.

# 과거 상태 — 준비 명령 변수 충돌로 N1 미실행 (2026-09-14)

현재 구현의 실제 N1 승인 후 코드40파일 비교와 Windows 환경조회 다음, 진단 $mode='NEW'가 dot-source한 시작 스크립트의 Mode ValidateSet(PlanOnly,Start)와 충돌했다(exit1). Codex 진단 명령 구성 오류이며 프로젝트 코드 오류로 확정하지 않는다. 서버 신원검사/WSL/CARLA 연결/지도로드/주행/새서버시작에 도달하지 않았다. 사용자 실패 즉시 중지 조건대로 재시도0, 코드/설정 변경·설치·commit/push 없음. 상세 docs/M1_N1_MODE_PREFLIGHT_BLOCKED_2026-09-14.json. Town02 준비 로직의 실제 검증과 N1은 NOT_RUN 유지.

# 과거 상태 — Town02 API 준비 구현·오프라인 검증 PASS (2026-09-14)

adapter/세션호출/테스트3파일만 변경. 현재 Town02면 로드0, 아니면 load_world('Town02') 최대1회 후 새 지도 확인, 확정 뒤 기준 상태 저장. 실패 시 runner/차량/센서 생성 차단. 종료 관찰은 읽기 전용이며 다른 지도로 복귀하지 않는다. Windows/WSL Python 전체119개 PASS, PowerShell120+23검사 PASS. 나머지 코드37파일 불변. 실제 CARLA/서버조작/N1/설치/설정변경/commit/push 없음. 상세 docs/M1_TOWN02_API_PREP_RESULT.md, 다음 코드 기준 docs/M1_TOWN02_API_PREP_EVIDENCE.json의 new_baseline_sha256. N1 NOT_RUN 유지.

# 과거 상태 — CARLA 연결 성공, 실제 지도 불일치로 N1 주행 전 중지 (2026-09-14)

준비 통과 후 새 서버PID27484를 Town02 인수로1회 시작. Windows 관리 세션1회 실행/종료 코드1. Windows→WSL 및 CARLA API 읽기는 성공했고 양쪽 버전0.9.16, 실제 지도는 Town10HD_Opt였다. Town02 조건 불일치로 before_snapshot 단계 중지: 주행/차량생성/촬영0, N1 NOT_RUN, 세션FAIL. 22:15:47 KST 사후 서버 신원PASS. 서버는 마지막 관찰 지도 Town10HD_Opt로 유지하며 지도전환/재시작/추가시험 없음. 코드40파일 유지, 설정변경/설치/commit/push 없음. 원본 results/m1/n1-fresh-20260914-01/session/worker/session-result.json 및 windows-session-result.json. 시작 인수의 지도 미반영 원인은 미확정이다.

# 과거 상태 — 기존 서버 PID2008 부재로 N1 준비 차단 (2026-09-14)

-S를 제외한 준비 재개 승인 후, 코드40파일/출력 경로 확인 통과. Get-Process -Id 2008에서 프로세스 없음/종료 코드1로 중지했다. WSL 호출0/CARLA 접속0/주행0/N1 NOT_RUN. 서버 부재 시 중지 조건을 적용하여 새 서버 시작·추가 조회·재시도 없음. 서버 소멸 시점/원인 및 다른 서버 존재 여부는 조사하지 않았다. 코드/설정 변경·설치·commit/push 없음. 상세 docs/M1_N1_SERVER_ABSENT_2026-09-14.json.

# 과거 상태 — N1 준비 명령의 -S 옵션으로 차단 (2026-09-14)

사용자 기존 서버 재사용/정상1회 승인 후 준비 확인에서 코드40파일 및 Get-M1ServerEvidence 통과. 이어진 진단 Python 명령에 Codex가 잘못 추가한 -S 옵션 때문에 site 초기화가 생략되어 carla 패키지 메타데이터 조회가 PackageNotFoundError/종료 코드1로 실패했다. 실제 운영 스크립트에는 이 -S 옵션이 없다. 패키지 제거/설치 손상으로 단정하지 않는다. 실패 시 중지 조건에 따라 재시도 없이 종료. Windows 세션 관리 실행0/CARLA 접속0/주행0/N1 NOT_RUN. 서버 시작·종료·재시작·코드/설정 변경·설치·commit/push 없음. 상세 docs/M1_N1_SITE_PREFLIGHT_BLOCKED_2026-09-14.json. 다음에는 실제 운영과 동일한 Python 옵션으로 준비 명령을 구성해야 한다.

# 과거 상태 — 기존 Windows 서버 신원 비교 PASS (2026-09-14)

22:03:40 KST 읽기 조회에서 기존 시작 기록과 현재 PID2008·생성 시각 2026-09-14T12:22:54.1647760Z·실행 경로·포트2000 소유자(PID2008)가 일치했다. 새 PowerShell7의 실제 Get-M1ServerEvidence 종료 코드0. 시작 기록 해시도 조회 전후 유지. 서버 조작·CARLA 접속·WSL 호출·N1·코드/설정 변경·설치·commit/push 없음. 실제 지도/API 응답/주행은 미검증이며 N1 NOT_RUN. 상세 docs/M1_WINDOWS_SERVER_IDENTITY_2026-09-14.json. 이번 PASS는 조회 시점의 서버 신원에 한정한다.

# 과거 상태 — Windows→WSL 호출 사전 점검 PASS (2026-09-14)

Windows 서버 확인 분리 구현 후, 새 PowerShell 7.6.5/RemoteSigned에서 파일 로딩·구문 검사 통과. 기존 Ubuntu 22.04.5/Python 3.10.12의 읽기 진단과 한글·공백·리터럴 인수 전달은 종료 코드 0. 코드 40파일은 직전 구현 및 Windows/WSL 간 해시 일치. 공간 C59.16/D133.01/WSL953.35 GiB로 기준 충족. 첫 진단 문자열 구성 오류(exit1)는 명령만 고쳐 통과. 서버 조회·CARLA import/접속·N1·코드/설정 변경·설치·commit/push 없음. N1 NOT_RUN. 상세 docs/M1_WINDOWS_CALL_PREFLIGHT_2026-09-14.md 및 JSON. 다음 후보는 별도 승인된 기존 서버 신원 읽기 확인이다.

# 과거 상태 — Exec format 직접원인 WSLInterop 부재 확인 (2026-09-14)

읽기진단에서성공환경WSLInterop등록존재/실패환경항목부재확인. 실패환경단순출력·check_server·절대경로모두errno8,binfmt마운트/status는정상. 등록소실의근본원인미확정(systemd-binfmt조건skip만기록). 이전호출방식만의설명정정. 상세 docs/WSL_INTEROP_REGISTRATION_DIAGNOSIS_2026-09-14.md 및JSON. 서버조작/CARLA접속/N1재시도/코드설정설치commitpush없음,38파일불변.

# 최신 상태 — 새서버 실행 중에도 Exec format 차단 (2026-09-14)

사용자 새시작 승인 후PID2008 서버1회시작/포트2000확인. 셸경유 세션1회는powershell.exe Exec format/exit1.21:23:46서버응답확인,따라서CARLA종료만으로오류설명불가. API/주행0,N1 NOT_RUN. 서버유지/38파일불변/추가시도없음. 상세 docs/M1_N1_REOPEN_RESULT_2026-09-14.md.

# 최신 상태 — 기존 서버 재사용 준비 Exec format 오류 (2026-09-14)

기존PID22860/생성시각/경로/포트일치,38파일해시/환경/공간통과. 세션명령1회가 check_server의PowerShell실행에서Errno8 Exec format error/exit1. API접속/runner/주행0,N1 NOT_RUN. 새서버시작/종료/재시작/재시도없음. 이전단순호출성공과이번파일실행실패차이원인미확인. 상세 docs/M1_N1_EXEC_FORMAT_BLOCKED_2026-09-14.md. 코드/설정/설치/commit/push없음.

# 최신 상태 — 기존 서버 재사용 N1 범위 정리 (2026-09-14)

docs/M1_N1_EXISTING_SERVER_RESUME_SCOPE.md 작성. 마지막PID22860의 영수증과 현재소유권이 일치할 때만 재사용 제안. 서버없음/불일치/다른점유는 중지, 새시작/종료/재시작 제외. 새38파일 해시 일치, 실제서버현재조회/CARLA접속/조작/N1재시도 없음. 준비통과시 정상1회/성공후Town02유지 계획이며 아직 실행승인 아님.

# 최신 상태 — 시각 처리2파일 수정·Python3.10 검증 완료 (2026-09-14)

실제7자리 입력 ValueError/exit1 재현 후 UTC초+7자리정수 비교 구현. WSL Python3.10.12 전체105개 OK/12.202초/exit0, Windows105개 OK/2.959초/exit0. 승인2파일만 변경/나머지36파일 불변. 상세 docs/M1_TIMESTAMP_FIX_RESULT.md, 새해시 M1_TIMESTAMP_FIX_EVIDENCE.json. 서버조회/조작/CARLA접속/N1재시도/설치/설정/commit/push없음. 기존서버현재상태 미조회, N1 NOT_RUN.

# 최신 상태 — 서버 시각 최소 수정·회귀 시험안 정리 (2026-09-14)

docs/M1_TIMESTAMP_FIX_PLAN.md 작성. 예정 변경2파일(run_m1_session.py/test_m1_session.py), UTC초+7자리 소수부 정수로 정밀도 보존 비교 제안. PID/경로/포트 검사 유지, 실제Windows7자리 입력과 Python3.10 T01~T12 회귀 및 전체시험 계획. 이번 코드수정/시험/WSL명령/CARLA조작/N1재시도 없음.38파일 불변, 기존 서버 현재상태 미조회.

# 최신 상태 — N1 서버 시작 후 시각 형식 오류로 차단 (2026-09-14)

Town02 인수로 서버1회 시작 PID22860/포트2000 확인. 세션 명령1회 exit1: Python3.10 datetime.fromisoformat이 Windows7자리 소수초 문자열 거부. server_check 단계라 API접속/차량생성/주행0, N1 NOT_RUN.21:03:30 PID Responding=true, 실제 지도 NOT_VERIFIED, 종료/재시작 없음.38파일 불변. 상세 docs/M1_N1_TIMESTAMP_BLOCKED_2026-09-14.md 및 results/m1/n1-20260914-01. 다음은 CARLA 없는 시각처리 수정안 검토.

# 최신 상태 — PowerShell 호출 방식 진단 완료 (2026-09-14)

wsl --exec basename만 exit1 재현. 절대경로/Ubuntu셸/기존가상환경Python subprocess는 고정문자출력 exit0. 앞선 N1 차단은 준비 점검 호출 방식에서 발생, 실제 프로젝트 subprocess 방식은 기본 실행 성공. 이번 문제만으로 코드/설정 변경·설치 불필요 판단. 실제 서버 조회권한/판정/Town02/N1은 미검증. 상세 docs/WSL_POWERSHELL_PATH_DIAGNOSIS_2026-09-14.md 및JSON.38파일 불변, CARLA/N1재시도/설정/설치/commit/push 없음.

# 최신 상태 — N1 재개 준비 중 Windows 명령 경로 차단 (2026-09-14)

허용된 권한으로 Ubuntu 시작/22.04.5/Python3.10.12/carla0.9.16/주소/공간 확인 통과. 기존 서버·포트0,38파일 해시 일치. wsl --exec powershell.exe 직접 실행이 execvpe/No such file or directory(exit1)로 실패하여 추가 시도 없이 중지. CARLA시작0/접속0/주행0/N1 NOT_RUN. 셸 command -v에서는 경로가 발견되어 진입 방식 차이 원인 미확인. 상세 docs/M1_N1_INTEROP_BLOCKED_2026-09-14.md 및JSON. Ubuntu는 시작했지만 종료/재조회하지 않음. 코드/설치/설정/commit/push 없음.

# 최신 상태 — WSL 조회 권한 경계 진단 완료 (2026-09-14)

동일 wsl --list --verbose가 제한환경 exit4294967295/E_ACCESSDENIED, 샌드박스 밖 exit0으로 비교 확인. Ubuntu-22.04 Stopped/WSL2 등록 확인, WslService는 기존 Running. 도구 실행 권한 경계 관련 열거 실패로 좁힘. 정확한 내부 접근 검사/배포판 실행 건강성 미검증. WSL/CARLA 시작·접속/설정변경/설치/N1재시도/코드수정/commit/push 없음. 상세 docs/WSL_ACCESS_DIAGNOSIS_2026-09-14.md 및JSON. N1 NOT_RUN 유지.

# 최신 상태 — N1 준비 차단 (2026-09-14)

PlanOnly에서 기존 CARLA/포트 점유0, C/D 공간 기준 및38파일 해시 통과. WSL 목록 조회 Wsl/EnumerateDistros/Service/E_ACCESSDENIED로 사용자 조건에 따라 추가 시도 없이 중지. CARLA 시작0/접속0/주행0/WSL시작0, N1 NOT_RUN. WSL 권한 오류의 발생 계층 미확인. 상세 docs/M1_N1_PREPARATION_BLOCKED_2026-09-14.md 및JSON. 코드/설정/설치/commit/push 없음. M1 최종 미완료.

# 최신 상태 — N1 실제 실행 승인 범위 정리 (2026-09-14)

docs/M1_N1_APPROVAL_SCOPE.md 작성. 기존 WSL 시작+새 Town02 서버 최대1회+준비 통과 시20km/h 최종 정상 첫1회만 제안. 기존 서버/포트 점유 시 무조작 차단, 성공 후 Town02 열람 유지, 실패 시 추가 시도/재시작 없음. 현재 실행 승인 아님. 기존33파일 및 준비5파일 해시 일치, 이번 문서만 변경. CARLA 실행/접속·WSL기동·테스트·코드수정·설치·commit/push 없음.

# 최신 상태 — Town02 준비 구현·오프라인 검증 완료 (2026-09-14)

승인 신규5파일 구현, Python92개(기존63+신규29) OK/2.177초, PowerShell23검사 PASS. 기존33파일 C해시 동일, Controller/경로/평가/기존 runner 유지. 상세 docs/M1_TOWN02_PREFLIGHT_RESULT.md 및 TEST_EVIDENCE.json. 실제 CARLA/WSL기동/접속/설치/commit/push 없음. Town02 직접 시작/실제 Ctrl+C/최종6회 미검증, M1 최종 미완료. 다음 실제 실행 범위 별도 확인.

# 최신 상태 — Town02 실행 전 준비안 구체화 (2026-09-14)

docs/M1_TOWN02_PREFLIGHT_PLAN.md 작성. 신규5파일(Windows 시작/세션 실행/읽기 adapter/시험2개)과 P01~P12를 제안했으며 미구현. 기존 본체 유지, Town02 직접 시작/실제 Ctrl+C 전달은 미검증. 실제 수동 중단 상태 INTERRUPTED와 자동주입 EXPECTED_INTERRUPT를 구분하도록 문서 정정. 문서만 갱신, 코드/설정/테스트 실행/CARLA 접속/설치/commit/push 없음. M1 최종 미완료.

# 최신 상태 — 2026-09-14 D0 반영·Town02 전용 운영 계획

D0에서 C 서버 PID33056의18:52:06 crash(EXCEPTION_ACCESS_VIOLATION, 주소0) 확인. 정확한 실패 API/근본 원인은 미확인. docs/M1_TOWN02_OPERATION_PLAN.md에 전용 Town02 시작·주행별 정리/설정/날씨/시점 복원·종료 지도 재로드 생략 계획을 정리했다. 아직 운영 적용/실행 승인 아님. C 주행 PASS/세션 FAIL/RECOVERED 보존. 남은 최종 정상3회·편차2회·수동 중단1회 및 증거 마감, 곡선 미검증. 지도 왕복 진단은 필수 선행에서 제외하고 필요 시 별도 검토. 이번 문서만 갱신, 코드/설정/테스트 실행/CARLA/설치/commit/push 없음. main HEAD fa7a84e 유지, 기존 미커밋 보존.

# 최신 상태 — 2026-09-14 C 복원 실패 기존 증거 분석·종료 방침 제안

docs/M1_MAP_RESTORE_ANALYSIS.md 작성. 객체 정리 후 복원 구간의 timeout/서버exit3은 확인되지만 호출별 기록이 없어 정확한 실패 API·근본 원인은 미확인이다. 기존 문서의 'load 단계' 표현을 이 한계로 보완. Town02 전용 세션에서 주행별 정리/시점 복원 후 불필요한 종료 지도 재로드를 생략하는 방침을 제안(미적용). 다음은 D0 기존 로그 보강, 필요 시 별도 승인된 빈 월드 왕복1회 D1. 이번에는 기존 파일 읽기·문서 작성만 했고 CARLA 접속/시험·코드 수정·설치·commit/push 없음. C PASS/세션 FAIL/RECOVERED 기록 보존.

# 과거 상태 — 2026-09-14 C 주행 PASS·세션 복원 FAIL·재시작 복구 완료

승인된10km/h 촬영 주행1회 PASS(exit0):724표본, 속도MAE0.043415m/s, 종점0.249504m, 충돌0, 객체 정리/주행 설정·시점 복원 PASS. PNG377장171.43MiB 확보·362장 주행 frame/시각 일치. 이후 Town10HD_Opt 지도 복원에서30초 timeout 및 서버exit3으로 최초 세션 FAIL. 서버1회 재시작 후 추가 주행 없이 저장된 시작 지도·설정·날씨·시점 복구 RECOVERED(exit0). 최초 실패를 덮어쓰지 않음. 상세 docs/M1_C_2026-09-14_RESULT.md 및 SUMMARY.json. 마지막 확인 서버PID2408, 원인 미확인. 최종 반복/설치/commit/push 없음, 본체 코드 불변. 다음은 지도 전환 실패와 세션 종료 방침 검토이며 M1 최종 완료 아님.

# 과거 상태 — 2026-09-14 M1 C 전 보강·회귀 시험 완료

승인 범위 소스3개(runner/Adapter close/CLI) 보강·신규 시험2파일 추가. 수정 전47개 중 실패5/오류2를 대역으로 재현, 수정 후 최종63개 PASS/0.775초/exit0. 지연 충돌·정리/저장 실패를 최종 FAIL에 반영하고 진단/입력 검사 및 중단 구분 검증. Controller/경로/평가 수치/기존 테스트/과거 결과 보존. 실제 CARLA/WSL 실행·설치·commit/push 없음. 상세 docs/M1_PRE_C_FIX_RESULT.md 및 시험 증거 JSON. 다음은 B 읽기 준비 확인 범위 검토, C 실측 미실행·M1 최종 미완료.

# 과거 상태 — 2026-09-14 M1 C 전 보강안 구체화

docs/M1_PRE_C_FIX_PLAN.md에 지연 충돌 최종 판정·진단 유효성 조건·정리/저장 실패 처리·CLI 입력/종료 코드와 회귀 시험 R01~R14를 제안했다. 예정 소스3개/신규 테스트2개, Controller/경로/평가 기준 보존. 이번에는 문서만 작성했고 코드/테스트 실행/CARLA/설치/commit/push 없음. 기존34개 PASS는 A 당시 결과. 다음은 이 계획의 구현 범위 확인이며 B/C는 아직 보류한다.

# 과거 상태 — 2026-09-14 M1 재개 A 확인 완료

기존 Windows 번들 Python으로 scripts/run_tests.py 실행:34개 PASS,0.233초,exit0. 코드/설정/기존 테스트 수정·CARLA 실행·설치·commit/push 없음. runner/CLI 직접 시험 공백, finally에서 새 충돌 수신 시 PASS 유지 가능 경로, 진단 증거 기록과 판정 조건의 차이, 정리/결과 저장 예외 및 실제 인자 기록 보완 항목을 정적 검토로 확인했다. 실제 장애 재현은 하지 않았다. 상세 docs/M1_RESUME_A_RESULT.md. A 조사 완료지만 B/C로 자동 진행하지 않으며, 최소 수정/회귀 시험안 구체화를 다음으로 권장한다. M1 최종 미완료 유지.

# 과거 상태 — 2026-09-14 M1 재개 범위 정리

사용자가 복원 이력을 확인했다. docs/M1_RESUME_SCOPE.md에 CARLA 없는 준비 검증 → 실행 조건 고정 →10km/h 개발 확인 →20km/h 정상3회 →편차2회 →중단1회 →증거 마감 순서를 제안했다. 다음은 A(기존 단위 시험·미검증 변경 검토)부터 권장하며 아직 실행하지 않았다. 거의 직선 범위와 곡선 미검증, 수동 중단과 예외 주입, 지도 복원 범위를 구분했다. 코드/설정/테스트/CARLA/commit/push 없이 문서만 정리. M1 최종 미완료 상태 유지.

# 과거 상태 — 2026-09-14 M1 개발 이력 복원·개발 일시 중단

M0 완료 / 1A PASS / 1B PASS / 1C PASS 유지. **M1 최소 본체 구현·개발 시험 진행, 최종 M1 완료 아님.** 현재 코드·Git diff·원본 결과·이전 도구 기록을 대조했다. 10km/h는 주행 로그723개가 있으나 결과 JSON 저장 실패; 20km/h 첫 개발 시험은 순항 MAE0.501891m/s와 시점 복원 FAIL, 수정 후 개발1회는 MAE0.147175m/s·종점0.249642m·정리 PASS. 별도 의도적 접촉 센서 진단 PASS는 정상 주행 성공으로 합산하지 않는다.

최종 정상3회/편차±0.5m/중단 시험/성공 실행의 저장 렌더링 증거는 미완료. 현재 runner는 마지막 주행의 해시와 다르고, 이후 스크립트·테스트 보강도 있어 현재 코드 전체 검증 완료로 보고하지 않는다. 당시31개/32개 unittest PASS는 이전 도구 출력으로 확인, 현재34개 시험의 실행 기록은 없다. 원래 지도 최종 복원과 초기 서버 종료 원인 미확인. 상세 [M1 개발 이력 복원](docs/M1_DEVELOPMENT_RECONSTRUCTION_2026-09-14.md), [사후 증거 목록](docs/M1_HISTORY_EVIDENCE_2026-09-14.json).

이번 작업은 읽기 감사·문서 정리만 수행. 소스/설정/시험 원본 수정, unittest 재실행, 추가 CARLA 시험, 설치/시스템 변경, commit/push 없음. HEAD fa7a84e 유지, M1 변경은 로컬 미커밋. 현재는 사용자 이력 검토가 우선이며 자동으로 개발을 재개하지 않는다. 아래 미착수 표기는 해당 시점의 과거 상태다.

# 과거 상태 — 2026-09-13 M1 최소 범위·합격 기준 v1 작성

docs/M1_MINIMUM_PLAN.md에 실제 고정 경로 추종·종점 정지·원본 로그·렌더링 증거 범위와 제안 합격 기준을 구체화했다. 경로80~120m/순항20km/h, 횡오차RMSE≤0.5m·최대≤1m, 순항속도MAE≤0.5m/s, 종점1m/속도0.2m/s 이하1초 유지, 정상3회+편차2회+중단1회 제안. 수치는 시험 전 목표이며 미달성/NOT_RUN. 실제 경로 좌표는 미확인. M0/1A/1B/1C 완료, M1 구현·실행 미착수 유지. 이번 문서만 수정, 기존 렌더링 서버 조작·설치·코드·테스트·push 없음.

# 과거 상태 — 2026-09-13 렌더링 창 열람

사용자 요청으로 기존 CARLA0.9.16을 보이는1280×720/Low 창으로 실행(PID10672). API exit0: Town10HD_Opt, frame640, no_rendering_mode=False. 실제 창 캡처에서 도시 렌더링 확인. 사용자가 볼 수 있도록 서버를 실행 상태로 남겼다. 새 차량 제어/M1 실행은 하지 않았으며 설치·시스템 설정 변경 없음. 다음 시험 전 기존 서버 확인 후 중복 실행하지 않는다. 빨간 항목은 정확한 문구가 특정되지 않아 개별 판정 보류; 최근 CRLF 경고와 과거 해소된 실패를 구분해 설명. 이번 기록 로컬, push 없음.

# 과거 상태 — 2026-09-13 작업 환경 정정·M1 계획 재개

사용자 전달: 월요일~수요일에도 원격제어로 데스크톱 사용 가능. 이전 사용 불가 전제를 정정하며 문제 해결 항목에는 기록하지 않는다. 원격제어 자체의 성능/연결을 이번에 시험한 것은 아니다. M0/1A/1B/1C 완료, M1 직접 경로 추종 미착수 유지. 다음은 기존 Windows CARLA+WSL Python에서 M1 최소 구현 범위·검증 기준 구체화. 이번에는 계획 재확인과 문서 정정만 수행, 코드/설치/CARLA 실행/commit/push 없음.

# 과거 상태 — 2026-09-13 노트북 인계 게시 완료

사용자가 승인한16개 파일만 ca5518f 커밋으로 생성하고 origin/main push exit0. 사전 원격 main은 f1c04a3으로 로컬과 일치했다. 앞선 HTTPS helper 오류는 허용된 실행 환경에서 조회하여 해소했으며 설치/설정 변경 없음. M0 완료 / 1A PASS / 1B PASS / 1C PASS / M1 직접 경로 추종 미착수 유지.9/16까지 노트북 작업 예정. 다음은 노트북에서 최신 main과 필수 문서를 확인하고 실제 Python으로 작은 테스트부터 검증하는 일이다. 전체 프레임/PNG·CARLA/WSL은 Git 제외·데스크톱 로컬 보존. 이 완료 기록도 승인된 파일 안에서 후속 커밋으로 게시한다.

# 과거 상태 — 2026-09-13 노트북 인계 준비·커밋/push 확인 대기

**M0 완료 / 1A PASS / 1B PASS / 1C PASS / M1 직접 경로 추종 미착수.** 사용자는9/16까지 데스크톱을 사용할 수 없어 노트북에서 이어가기로 결정했다. 현재는 Git 인계 정리만 승인, 새 M1 기능/설치 없음. README의 오래된1C 미실행 표기를 수정했다. 전체1C 프레임 JSON과 results 원본은 로컬 보존·Git 제외, 작은 D1_1C_SUMMARY.json으로 결과/설정/원본 해시를 인계한다. 상세 docs/GIT_HANDOFF_REVIEW.md. stage/commit/push 미실행, 사용자 검토 대기. 원격 조회 exit128(HTTPS helper 부재), 현재 원격 HEAD 미확인.

# 과거 상태 — 2026-09-13 Notion 정리·장비 이동 결정 대기

Notion 과목 아래 진행 총정리05/장비 이동 판단06 작성 및 재조회, 허브와 과거02~04 후속 링크 갱신. 상세 docs/HANDOFF_2026-09-13.md. M0/1A/1B/1C 완료 유지, M1 미착수. 다음 작업 중심(데스크톱 실제 M1 vs 노트북 문서/Python) 사용자 선택 대기. 1C/발표 방침은 아직 미커밋, results 원본22개 약2.32MiB는 별도 인계 대상. 오늘 원격 Git 조회는 HTTPS helper 부재로 실패하여 최신 원격 상태 미확인. 새 개발/시뮬레이션/설치/설정 변경/commit/push 없음.

# 과거 상태 — 2026-09-12 1C 최소 연결 시험 PASS

사용자 승인으로 WSL Python carla0.9.16 설치 및 Windows↔WSL 실제 제어·카메라 시험 완료. 300tick×3회, 의도적50tick 중단 정리, 서버 재시작 후300tick PASS. 초기 설정 문자열 비교 FAIL1회는 보존하고 실제 설정 속성 비교로 수정·재검증했다. 기존 단위 테스트25개 PASS. RGB 이미지16장/프레임 로그 확보, GUI 영상은 미확보. 서버 종료, 방화벽/시스템 설정 변경 없음. D1 우선 유지·최종 확정 보류, M1/ROS2/SR 미실행. 상세 docs/D1_1C_RESULT.md 및 D1_1C_EVIDENCE.json. 이번 변경은 로컬이며 commit/push 없음. 아래는 과거 기록이다.

# 과거 상태 — 2026-09-12 발표용 시각자료 기록 방침 반영

사용자 제안에 따라 docs/PRESENTATION_EVIDENCE_PLAN.md에 우선순위·M0~M5 확보 시점·렌더링 촬영·영상/로그 연결·실패/결측 보존·설계/구현/검증 구분을 기록했다. 기존 AGENTS/PROJECT/ARCHITECTURE/TEST_PLAN에 연결. 현재1C는 논의·실행 보류, M0/1A/1B 완료 유지. 이번은 문서 변경이며 도식/영상/GUI/그래프 제작·CARLA 실행·설치·설정 변경 없음. 현재 발표용 주행 영상 확보 증거 없음. 이번 변경은 로컬이며 commit/push하지 않았다.

# 최신 상태 — 2026-09-12 GitHub 첫 코드 업로드 완료

비공개 저장소 https://github.com/thk0631/Programming-Project 에 코드·설정·진행 기록·실제 검증 증거54개 파일을 업로드했다. 사용자가 만든 초기 커밋2768862를 보존하고 첫 코드 커밋7ee5301을 추가, git push exit0. origin/main 추적 설정 완료. 작성자는 기존 원격 커밋의 thk0631 및 GitHub noreply 이메일을 확인해 이 저장소에만 설정했다. 전역 작성자 변경 없음. 업로드 전25개 테스트 PASS, 설치 파일·수업 원본 제외 확인. 현재 M0/1A/1B 완료·1C 미실행은 유지. 자동/지속 업로드는 설정하지 않았으며 후속 작업의 로컬 변경은 별도 커밋과 push가 필요하다.

# 과거 기록 — 2026-09-12 GitHub 첫 업로드 준비

사용자가 비공개 저장소 생성 및 현재 프로젝트 첫 커밋 업로드를 승인했다. 요청 이름 Programming Project는 GitHub 저장소명 Programming-Project로 정규화할 계획. 계정 로그인 대기이며 저장소 생성·커밋·push는 아직 하지 않았다. 로컬 작성자 정보와 remote 없음. 업로드 전 단위 테스트25개 PASS(0.219초), 토큰/개인 키 대표 패턴 검사 발견 없음(완전한 비밀 정보 부재 보증은 아님). README에 1A/1B 결과를 반영하고 MSI/WSL/VHD 제외 규칙 보강. GitHub 로그인 후 계정·저장소 중복 여부를 확인해 이어간다. 지속 자동 업로드는 설정하지 않았다.

# 최신 상태 — 2026-09-11 1B 완료

재부팅 후 Ubuntu22.04.5 x86_64를 D:\WSL\Ubuntu-22.04에 WSL2로 설치(exit0). WSL2.7.13/VMP활성, D:4GiB스왑 실제 활성, 기본 일반 사용자 WSL_USER(UID1000) 및 로컬 비밀번호 설정 상태P 확인. 비밀번호 수집 없음. /home/WSL_USER/.venvs/carla-project의 Python3.10.12/pip22.0.2/pip check PASS, 사용자 소유권 확인. 마감 C:63.739/D:133.419GiB. 1B 완료,1C 미승인·미실행. ROS2/SR/방화벽 변경 없음. D1 최종 확정 보류. 상세 docs/D1_1B_RESULT.md. 아래는 과거 기록이다.

# 최신 상태 — 2026-09-11 1B 재부팅 대기

1B 승인에 따라 WSL2.7.13 설치 exit0, VirtualMachinePlatform 활성화 exit3010(재부팅 필요). D: 스왑4GB 설정 저장, 실제 적용은 WSL 실행 후 검증 예정. Ubuntu22.04.5 이미지는 D: 다운로드·공식 SHA256 검증 완료, 배포판 설치는 아직 미실행. 사용자 직접 재부팅 후 기존 승인 범위로 계속한다. 1B 전체 완료 아님. 마감 C:64.258/D:135.184 GiB. 상세 docs/D1_1B_RESULT.md 및 D1_1B_WINDOWS_RESULT.json. 1C/ROS2/SR/방화벽 변경 없음, D1 최종 확정 보류.

# 최신 상태 — 2026-09-11 11:12 공간 기준 통과

C:65.337/D:135.763 GiB 재측정. 1B 예산 차감 후59.337/95.763 GiB로 잔여 기준 모두 통과. 공간 부족 보류 사유 해소, 1B 설치 승인은 대기. 사용자 공간 확보 알림을 설치 승인으로 해석하지 않음. 상세 docs/D1_1B_PREAPPROVAL.md 후속 기록 참조. 설치/시스템 변경 없음.

# 최신 상태 — 2026-09-11 1B 승인 전 재점검

[1B 변경 항목과 공간 예산](docs/D1_1B_PREAPPROVAL.md) 작성. C:21.790/D:135.763 GiB 실측. 추가 예산 C:6/D:40 GiB 적용 시 C:15.790으로 기존20 GiB 잔여 기준 미달 → 설치 보류. C: 최소26 GiB 필요(현재 약4.210 GiB 부족). WSL 기능 비활성, 배포판 위치/.wslconfig 없음. 1B는 환경 설치, 연결 시험은1C로 구분. 설치/설정 변경 없음, D1 최종 확정 보류.
# 최신 기록 — 2026-09-11 Notion 상세 문서화 완료

기존 Notion 「내 대시보드 / 대학생활 / 수강과목 / 프로그래밍프로젝트」 아래 상세 문서 4개(목표·설계, 호환성·실측·공간 예산, 개발 연대기·1A 실패/최종 결과, 다음 단계·D2 전환·GitHub 기록 운영)를 작성했다. 과목 페이지의 진행 현황·다음 할 일·개발 로그도 갱신하고 2026-09-07 기록과 과목 속성은 보존했다.

[Notion 진행 기록](https://app.notion.com/p/3ce5985bbc7d81969642dac929cfc928)

실행 근거는 2026-09-10 기록이며 이번에 하드웨어를 재측정하거나 CARLA를 재실행한 것은 아니다. 1A PASS와 두 차례 삭제 판정 FAIL, 미실행 WSL/ROS2/SR를 구분했다. D1은 우선 선호이며 최종 확정 아님. 1B 설치·재부팅·시스템 변경은 미승인 상태를 유지한다. GitHub 생성/commit/push 없음.

# 최신 상태 — 2026-09-10 23:04 D1 1A 완료

사용자 승인한1A만 수행:공식 CARLA0.9.16 ZIP 다운로드/해제, D:격리 Python3.12.14+carla0.9.16, Windows 내부 실제 연결·차량 가속/정지·정리·설정 복원 PASS. docs/D1_1A_RESULT.md 및 JSON 증거 참조. ZIP7.276GiB, 해제18.066GiB, 마감 C:27.23/D:136.00GiB 여유. 시험 서버 종료.
초기2회 삭제 판정 FAIL 보존. snapshot/차량목록과 get_actor 조회 차이를 실측해 판정 수정 후 최종exit0. 실제 Town02에서140개 연속frame, 이동0.501m, 최종0m/s. 이는 사전 정의 제어명령 연결 진단이며 M1 직접 경로추종 완료 아님. M0 단위테스트25개PASS/exit0. WSL/ROS2/SR 및1B/1C NOT_RUN, 미승인. D1최종 확정 아님. 아래 과거 NOT_RUN 표기는 이1A 실측 결과와 구분.

# 최신 상태 — 2026-09-10 D1 1차 설치 전 점검

D1 우선 후보 유지, 최종 확정/설치 승인 없음. docs/D1_PREFLIGHT_CHECKLIST.md와 D1_PREFLIGHT_METADATA.json에 설치 목록·공식 크기·변경 범위·미확정 항목 기록. 재조회 C:27.28 GiB/D:161.45 GiB, VirtualMachinePlatform/WSL 선택 기능 비활성, 기본 포트 대기0. WSL MSI/Ubuntu/양쪽 client 포함 확인 다운로드7.889 GiB(추가 apt/OS 전송 별도). D:1차90 GiB/C:6 GiB 예산 제안 및 D:스왑4GB 제안; 실제 설치 크기 상한 보장 아님.
CARLA ZIP Range 조회가200으로 반환되어 헤더에서 중단(exit1). 해제 크기는 승인 후 ZIP 목록으로 확인할 미확정 항목. 설치/설정 변경/프로젝트 복제 없음. 코드와 테스트 변경 없음, CARLA/ROS2/SR/단위테스트 NOT_RUN. 다음 행동은 체크리스트 검토 후 1A 착수 승인 여부 결정. 아래 과거 계획의 여유 수치/다음 행동은 이 항목으로 갱신.

# 최신 상태 — 2026-09-10 D1 우선 검증 계획

M0 완료 유지, M1 실제 실행 미착수. 같은 대화에서 집 데스크톱 사양과 디스크/드라이버/WSL 미설치를 실측 확인했다. C:28.37 GiB, D:166.27 GiB 여유는 그 시점 값이다. 사용자는 D1을 우선 선호하되 최종 확정하지 않고 중대한 Windows↔WSL CARLA 문제 확인 시 D2 전환 검토를 요청했다.
설치 위치·최소 연결/제어/반복 검증·D2 전환 조건을 docs/D1_VALIDATION_PLAN.md에 기록. 설치/설정 변경 승인 없음. 이번 변경은 문서만이며 단위 테스트/CARLA/ROS2/SR는 NOT_RUN. 다음은 1차 설치 범위와 실제 용량을 확인하는 승인 전 체크리스트 작성.
아래는 보존한 과거 기록이며 '장비 실측/선호 대기'는 이 최신 항목으로 갱신한다.

# 현재 상태

계획 갱신 2026-09-10T18:18:13.423939+09:00: M0 완료 유지, M1 호환 후보 조사 완료, 실행 장비/조합 선정 대기. A 방향과 조교 답변을 문서에 반영했다. 기존 단위 테스트 증거를 보존하고 실제 주행·ROS2·OpenSCENARIO는 NOT_RUN이다.

마지막 코드 검증: 2026-09-06 23:57:53~23:57:56 +09:00. 문서 포함 마감 검사: 2026-09-07 00:00:26 +09:00.

후속 확인: 2026-09-07. 학생 제공 PowerShell 화면에서 `Ran 25 tests in 0.382s`, `OK`와 프롬프트 복귀를 확인. 화면에 종료 코드와 실행 시각은 표시되지 않아 별도로 추정하지 않았다. M1 준비 사항 정리 완료, 실제 구현/설치는 미착수.

**M0 완료: 로컬 파일 생성, 환경 점검, 순수 Python 테스트 PASS. M1~M5 미착수.**

## 완료

- 연결된 빈 로컬 Codex 폴더를 루트로 사용. 기존 프로젝트/저장소/미커밋 변경은 시작 시 없었음. 타 작업자 파일/lock 흔적은 확인 범위 내 없었음. 동시 실행 작업 전체를 조사한 것은 아님.
- 요청 문서·코드·JSON·scripts·tests·results 구조 생성. 기존 코드 삭제나 덮어쓰기 없음.
- 자기 상태/관측/경로/목표/명령 자료형, 제약을 결합하는 작은 behavior 함수, 수치 지표, 설정 검증, adapter 명시적 미구현 처리.
- 수업 PDF31쪽 텍스트 및 관련 페이지 시각 확인. PPTX 원본은 발견 못함. 필수 도구와 예제, 일정 눈금과 발표 설명을 구분해 기록.
- Windows/CPU/RAM/GPU/디스크 조회. 일반 PATH와 Codex 번들 Python/Git를 구분. 설치 조합은 미선정.
- 로컬 Git main 초기화. 커밋 없음, 신규 파일은 untracked(아직 이력에 넣지 않은 파일). remote 없음. 작성자/전역 설정/push 없음.
- .gitignore의 원본 수업자료·비밀 파일·대용량 결과/실행 파일 제외 확인.

## 검증 증거

실행기 Python3.12.14: `C:\Users\WINDOWS_USER\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe`

| 실행 | 결과 |
|---|---|
| -X utf8 -S scripts/run_tests.py | PASS: 25 tests, failures0/errors0/skipped0, exit0 |
| 같은 테스트 실행기를 프로젝트 밖에서 절대 경로로 호출 | PASS: 25 tests, 0.559 s, exit0 |
| -X utf8 scripts/doctor.py | PASS: root_read_write=true, exit0; CARLA 적합 판정은 아님 |
| -X utf8 scripts/check_config.py --draft | PASS: 초안 구조 유효, exit0 |
| -X utf8 scripts/check_config.py | EXPECTED_BLOCK: 미설정 지도/경로/spawn/검증 표시 및 신호/앞 차량 설정, exit2 |
| Git status/check-ignore/remote | PASS: main/no commits, 무시 규칙 적용, 원격 없음 |
| 실제 CARLA/ROS2/OpenSCENARIO 통합 | NOT_RUN |
| 학생 본인 PowerShell 재실행 (2026-09-07 이미지 확인) | PASS: 25 tests, 0.382 s, OK; 종료 코드 미표시 |

정확한 명령·작업 경로·출력·종료 코드·검증한 코드/설정 SHA256는 `docs/m0_verification.txt`에 저장했다. `docs/m0_environment.json`은 그 시점 환경 스냅샷이며 이후 문서 추가분은 당시 Git 목록에 없을 수 있다. 현재 코드 식별은 커밋 대신 이 해시 목록을 사용한다.

## 미완료/제약

CARLA 서버 설치 위치/실행 적합성, 검증 지도/경로/좌표, controller/Safety Guard 실행부, logger/evaluator, ROS2, OpenSCENARIO 실제 실행 전부 미완료. results에는 README만 있고 실제/가짜 주행 결과가 없다.
GPU 명칭8GB와 CIM 메모리 약2GiB 불일치, 초기/후속 디스크 여유 변화 원인은 미확정. 일반 PATH의 Python/Git 부재는 번들로 M0를 진행했으므로 M0 차단이 아니다. 큰 설치/시스템 변경을 하지 않았다.

## 요구사항 확인 상태

사용자 전달 조교 답변 수신 및 직접 구현 목표 확인 완료. 기본 추진 방향 A: CARLA + Python 직접 구현 + ROS2 + OpenSCENARIO. 목표와 스택 방향을 선택한 것이며 호환 버전·OS·설치 방식이나 실제 통합 성공을 확정한 것은 아니다.
초기 Ground Truth 판단·제어 검증은 긍정 답변, Humble은 권장이다. CARLA 서버/클라이언트/Python 조합, ROS2 연결 방식, ScenarioRunner/OpenSCENARIO 지원 조합, OS/설치 방식, 실행 장비, 최종 센서 인식 및 Ground Truth 사용 범위, 실제 제출 날짜·평가 세부 사항·AI 사용/공개 규정은 미정이다. 수치 합격 기준도 미정이다. 이전 학교 문의 전송과 학생 테스트 재실행은 완료된 과제다. 설치 없는 A 호환 후보 조사는 완료했다. 다음은 실행 장비 정보를 확보한 뒤 조합/OS를 선정하는 일이다.

## 2026-09-07T00:32:15.711296+09:00 후속 마감 검사

코드/설정18개 해시 일치, 변경 문서5개 재읽기 통과. Git main/no commits, remote/lock 없음. 문서만 변경하여 이번 세션 unittest 재실행은 NOT_RUN. 학생 이미지 PASS는 위에 별도 기록.

## 2026-09-08T09:21:06.413366+09:00 프로젝트 경로 변경 확인

현재 루트: `C:\Users\WINDOWS_USER\OneDrive\Desktop\2026-2-2\프로그래밍프로젝트-Codex\Codex`. 이전 상위 폴더 이름이 프로그래밍프로젝트-Codex로 변경됨. 이 경로를 명시한 터미널 실행과 문서 쓰기/재읽기로 접근을 확인했다. 세션의 기본 작업 경로는 여전히 이전 위치여서 명시적 workdir가 필요했다. 새 경로가 세션의 기존 쓰기 허용 목록에 반영되지 않아 이 문서 갱신 명령에 한정한 권한 승인을 사용했다. 앱의 기본 경로나 지속 권한 설정을 변경한 것은 아니다.

README/NEXT_ACTIONS/ENVIRONMENT의 현재 경로를 갱신했다. 과거 m0_environment.json/m0_verification.txt의 경로는 당시 증거로 유지. 기존 코드/설정 18개 해시 일치. 코드 변경 없음, 단위 테스트 및 CARLA 실행은 이번 작업에서 NOT_RUN.

마감 검증 2026-09-10T18:18:13.911399+09:00: 문서13개 쓰기/재읽기 PASS. M0 코드/설정18개 해시 일치, 소스/스크립트/테스트/설정/과거 증거 변경 없음. 새 테스트 실행 없음.

## 2026-09-10T18:31:11.177759+09:00 호환 후보 조사

공식 출처 비교를 docs/COMPATIBILITY_RESEARCH.md에 저장. 0.9.16/Python3.10/Humble/SRv0.9.16/XML1.0을 우선 검증 후보로 제안했으며 채택하지 않았다. native ROS2와 자체 통신 계층, 이전0.9.15의 제약을 분리했다. 코드/설정18개 기존 해시 일치. Git main/no commits, 신규 파일 untracked, 확인 범위 lock 없음. 단위 테스트 재실행 및 CARLA/ROS2/SR 실행 NOT_RUN. 설치 없음.

## 2026-09-10T19:20:54.365739+09:00 집 데스크톱 검토

M0 완료 유지. 집 데스크톱 제공 사양 기반 실행 환경 선택안 작성 완료, 실측/채택 대기. 현재 다음 행동은 해당 데스크톱에서 프로젝트 폴더를 연결해 읽기 전용 점검 요청. 학교 장비 문의는 선행 조건 아님. D1 Windows+WSL2, D2 Ubuntu 단일환경 비교 및 기존 A1 버전/통신계층 제안 유지. 코드/설정18개 해시 일치, 문서만 갱신, 테스트/통합실행 NOT_RUN.
