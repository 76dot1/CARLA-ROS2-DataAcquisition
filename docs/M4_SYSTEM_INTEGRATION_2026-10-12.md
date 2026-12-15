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

## 2026-11-02 — 재개76: 위험 관측→원격 정지 구현, 실제 준비 차단

**CONFLICT_REMOTE_OFFLINE_READY_ACTUAL_PREFLIGHT_BLOCKED**. 새 `conflict_stop_diagnostic_v1`/v2 packet으로 RGB/Radar 표면 위험 근거·원본 frame/time/source/4-origin·구역 hash를 전달하고 기존 FOLLOW base target에 정지 제약 후 단일 Controller.step을 호출한다. stride2 원래 관측 유지, RISK/UNKNOWN 구분, actual_ready=false·근거없는CLEAR/자동재개 금지. 정상 stop proposal 그대로 apply/readback, 새 RISK≥3·최대20요청 종료 연결. 일반 FOLLOW/기존v1/direct·안전기한 불변.

집중 고유61 PASS(Python58+PS3), 총77실행/중복16·FAIL0. 기능OFF R75 저장167입력 command/target 원본 동일·v1 wire/Controller 상태 변경전후 동일(오프라인 재계산). 운영21파일 변경; 실행직전292소스/14테스트/6helper 및 사후해시 일치. float stride간격 roundoff는 producer 비교에만1e−7 허용, 정상CYCLE/Abort .2초·guard .05초 불변.

조건부 승인 실제 Run `m4sr-live3-aea13825ee9e4349b848e83e114eb813`: WSL1/Apply1/서버1/Restore1. 서버 준비114.2587362초에 추가Python2개로 `UNEXPECTED_RELATED_PROCESS`; RPC/SR/ROSpeer/core/인지worker0. 위험요청·step·consume·apply/readback·새RISK·ACK **모두0 / actual NOT_RUN**. 제가 준비 대기 중 분석파일을 생성한 Python과 시각·경로가 일치해 병행 작업 간섭 LIKELY(명령줄 미수집); 앞선 불완전 포트 State의 원인은 UNKNOWN. 보호검사 유지·재시도0.

서버exit0·충돌기록없음·강제종료0. Apply/Restore/holder exit0, 방화벽 두Store4/4·WER 초기부재 readback PASS. holder직후Running→후속독립UbuntuStopped·관련프로세스/포트0. World RPC 복원은 NOT_VERIFIED, Actor/sensor 생성 NOT_RUN. 소스수정과 actual결과·원복을 구분한다.

R75 actual FOLLOW PASS/167회와 과거 실패 유지. 실제 교차차량/보행자 회피·이탈·자유공간·재출발 미완료, M4 INCOMPLETE. 다음 한 작업은 사전분석파일 준비 완료·준비중 병행Python 금지 조건으로 같은 좁은 RISK→원격정지 진단의 새승인1회. 이번 추가actual/설치/Git/Notion0.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-76/`의 README, assessment, ROOT_CAUSE, implementation.diff, test-summary-complete, preservation 및 통합 package/CARLA_M4_R76_CONFLICT_REMOTE_STOP_EVIDENCE.zip. 원본·V1/V2본문·기존미커밋 보존.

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

재개64 산출물은 확인되지 않아 완료로 가정하지 않고 필요한 수정을 이번 범위에서 수행했다. **제동 우선 실패 전달·새 기능 진단 profile 구현 및 집중 오프라인 PASS, 실제 결과는 LIVE3_ENVIRONMENT_BLOCKED**. 운영11파일 변경, 새 `phase_brake_only_live3_functional_v1`에서만 초기 PREPARE/첫 RGB 2초를 관측으로 분리하고 기존 owner 고정 normal_until(잔여 최대580초) 사용. 첫 준비 이후2초/CYCLE.2/Abort.2/guard.05/strict> 유지. owner 있는 실패는 제동 판정 뒤 worker 정리·상세 로그 저장, owner 없는 기존 경로는 즉시 정리 유지.

Python 고유52 PASS/0FAIL(실행65·관련 변경 뒤 중복13), 중첩 PowerShell18검사. 테스트 선택 오류1회/0개 실행 원본 보존. 대역3주기 step/consume/apply/readback각3·ACK9는 actual 근거가 아니다.

새 Run `m4sr-live3-e1b742dbb257432698dc14631d196b8f`, 직접 대화 승인 후 WSL신규1·읽기전용 Plan1 exit0. **새 per-run import-only.bash의 LF→CRLF 복사 오류 CONFIRMED**: Bash line3 `pipefail` 뒤 CR로 exit2, supervisor exit1/IMPORT_ONLY_FAILED_peer. Codex의 helper 생성 오류이며 ROS setup/Python import 이전 차단이다. 실제 정상0/3·step/consume/apply/readback/ACK각0, 초기2초 NOT_RUN, Abort제동 NOT_EXERCISED. UAC/CARLA/SR/DDS/추론/차량명령 모두0. 같은 승인으로 수정·재시도하지 않았다.

holder STOP LF/exit0, 소유PID잔존0, 즉시Running과 후속 **2026-10-30 00:27:54 KST Stopped** 독립조회 구분. 방화벽 동일/WER미생성, Restore불필요·NOT_RUN; Actor/World복원·서버종료도 NOT_RUN. 운영283해시는 실제 준비 전후 동일. runtime claim 영수증 미생성과 별개로 WSL 실행예산 소진·이번 승인/Run재사용 금지.

다음 하나: Bash helper 바이트 보존·기동 전 LF 검사의 최소 오프라인 보완, actual은 새 승인 필요. V1·과거 본문·실패 원본 보존, Git/Notion0. 재개62 정상0/3·제동NOT_VERIFIED와63분석8PASS 소급변경 없음, 새 기능/제동 실제 효과 미검증, M4 INCOMPLETE.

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

## 2026-10-26 — M4 재개32: Scenario rclpy Adapter 오프라인 준비 / 실제 DDS NOT_RUN

기존 Scenario codec·RequestTracker·단일 ScenarioCoreEndpoint를 rclpy/Humble의 std_msgs/String 전송 경계에 연결할 최소 Adapter를 구현했다. 신규 `scenario_dds.py`(SteadyGuard/ScenarioRosIO/ScenarioDdsPeer/ScenarioDdsCore), `scenario_ros2_node.py`(create_scenario_io/load_scenario_dds_core), 신규 검사. 기존 `scenario_session.py`는 새 peer의 **명시적 API 대역만** offline_remote로 허용하며 실제 peer는 거부한다. direct/runtime/launcher·기존 코어/센서/Weather/codec 변경0.

- QoS RELIABLE/KEEP_LAST1/VOLATILE, binding SHA namespace, 앱 TX/RX 각각1개. callback은 enqueue만 하며 core 계산·응답 대기를 실행하지 않는다. single core/consume1, fallback0. 실제 publish를 전용 I/O thread에 격리하고 ROS clock/Executor와 독립인 monotonic guard가 .05초 주기로 기존 **.2초** 기준을 감시한다.
- 첫 통합 **106 PASS/exit0**(기존85+신규21). 측정 시작점에 codec 시간을 포함하고 worker 종료 요청을 peer node 파괴보다 앞에 둔 후, 신규3개 포함 **최종 신규24 PASS/FAIL0/ERROR0/SKIP0/exit0**. 고유 관련85+24=109개이며 전체 프로젝트 회귀 아님. 콜백/publish 점유 중 독립 guard가 최종 대역에서 .25초에 timeout을 기록했다. .2초 내 차량 제동 보장 아님.
- 새 ROS API 대역 경유 저장163입력 재계산: 각 observe/Controller.step/consume1, direct/당시 command·target 및 direct/remote 전체 Controller 상태 동일. selection82+재사용81, Scenario 왕복163, v1 직렬화329표본 바이트 동일. 모의 RTT를 실제 DDS 성능으로 사용하지 않는다.
- WSL 기동0·실제 rclpy/DDS0. 저장 설치기록상 Humble rclpy3.3.22/FastDDS2.6.12/UbuntuPython3.10.12, 이번 Windows검사3.12.14 및 Python3.10 구문 검사만 수행. 현재 WSL·SR venv rclpy import는 NOT_VERIFIED/NOT_RUN. 새 설치0, interface package 추가 불필요(std_msgs 재사용).
- 실제 A 정상163/B 과거162간격/C13장애 계획 확정: 최대15세션/30 ROS자식, 동시2,40초/사례, 자동재시도0, WSL유지20분 상한, 소유 프로세스만 정리. **계획은 새 실행 승인이 아니다.** 다음 승인에서 환경 사전확인 및 작은 A/B/C 감독 드라이버 연결 후 실제 DDS를 검증한다. 기존 일반ThinCore용 check_m4_dds.py를 Scenario 시험으로 그대로 실행하지 않는다.

판정: **OFFLINE_ADAPTER_READY / DDS_PLAN_READY / ACTUAL_DDS_NOT_RUN / CARLA_INTEGRATION_BLOCKED**. 실제 SR의 최종 actuation 직전 guard 확인/감시→제동 전달시간, .2초 stream과 과거 .234596751초 간격 충돌, 프로세스/SDK scheduling은 미검증이다. 정상 pacing 통신 PASS만으로 차량시험 준비 PASS를 선언하지 않는다.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-32/README.md`, `DDS_TEST_PLAN.md`, `environment-evidence.json`, `tests-01/02.json/txt`, `fault-evidence-02.json`, `saved-evidence-02.json`, `preservation-check.json`, source diffs. 변경 전27파일·기존미커밋20개 보존, V1/과거V2/재개28·31·과거DDS290개 근거 및 재개30 주요4SHA 대조, 전체백업 재복사0. HEAD d5ee2cd3da9906111880d63cc96d5e5c07f30a13 유지.

CARLA/Client/RPC/SR actual/WSL·실제ROS2·DDS/모델추론/차량적용/UAC/설치·시스템변경/commit/push/Notion0. 재개19 NOT_PASSED, 재개28 직접FOLLOW PASS/163readback, 과거 timeout/Unreal OPEN 및 M4전체미완료 유지. 다음 하나: **별도 승인 범위의 CARLA 없는 실제 Scenario DDS 시험 환경·감독기 확인과 A/B/C 통신검증**.

---

## 2026-10-26 — M4 재개31: 단일 Scenario backend·실패제동 오프라인 PASS

기존 `ScenarioCoreBridge` 한 개를 사용하는 **명시적 offline_remote backend**를 구현했다. 기본 direct 경로는 유지하며 실제 runtime/launcher에 remote 실행 옵션을 열지 않았다. RequestTracker가 Run/Session/World/Ego/config/Request ID·frame/time·상태를 확인하고 미결1개/단일 소비/오류 latch를 유지한다. 일반 ThinCore 사용0, 자동 direct fallback/재개0.

- 신규 `scenario_backend.py`(RequestTracker/ScenarioCoreEndpoint/OfflineScenarioBackend), `scenario_worker.py`(OwnedScenarioWorker), 신규 `test_scenario_backend.py`. 기존 `scenario_session.py`의 선택·실패제동·정리 연결만 수정. codec/Controller/Actuation/Weather/인지·센서·runtime/설정 변경0.
- **최종85 PASS/FAIL0/ERROR0/SKIP0/exit0**: 신규43+관련42. 발행/응답 소실·중복·역행·오식별·ABORTED·worker 종료·timeout, 단일 step/apply·원복 책임 확인. 실제 기존 ProposalLoop/Actuation의 명시적 대역에서 frame29 제동 요청과 frame30 readback을 분리 검증. 오류 후 정상 재가속0.
- 재개28 저장163입력을 실제 코어에서 재계산: direct/remote command·target·Controller 상태 및 당시 command/target 동일. 각 요청 observe1/Controller.step1/consume1. 새 selection82+원본 재사용81, Scenario 왕복163 및 v1 직렬화329표본의 바이트 동일. 최초 비교검사의 tuple/list 표현 오류는 기록 보존 후 정규화 비교로 수정했으며 코어/평가 기준 변경0.
- 요청대기·stream 감시는 receiver-local monotonic **.2초**. simulation 정지 중 .200001초 timeout 대역 확인, 유한 대기·no auto resume. 저장 .234596751초 간격은 STREAM_TIMEOUT. 163재계산의 wall 간격은 합성 .05초이며 실제 DDS 지연 PASS가 아니다.
- 소유 worker 핸들·세션·readiness·exit0/비영/timeout·중복 정리·타소유 보존을 대역 확인. 실제 프로세스·DDS·steady timer 연결/지연 예산은 **NOT_RUN/미검증**. 기존 일반 ROS Node의 clock 미지정 timer는 미수정이며 새 Scenario 연결에 그대로 재사용하지 않는다.

판정: SCENARIO_BACKEND_OFFLINE / SINGLE_CORE_STEP / REQUEST_REPLY_CORRELATION / FAIL_BRAKE_OFFLINE / STEADY_WATCHDOG_OFFLINE / WORKER_LIFECYCLE_OFFLINE / DIRECT_PATH_REGRESSION = **PASS(오프라인)**. ACTUAL_DDS / ACTUAL_CARLA_INTEGRATION = **NOT_RUN**.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-31/README.md`, `PLAN.md`, `before.json`, `tests-03.json/txt`, `fault-evidence-03.json`, `saved-evidence-01/02/03.json`, `preservation-check.json`. V1/과거V2/미커밋/재개30 체크포인트970파일/기존evidence802개 보존 대조. HEAD d5ee2cd3da9906111880d63cc96d5e5c07f30a13 유지.

CARLA/Client/RPC/SR actual/WSL·ROS2·DDS/실제worker/추론/UAC/시스템변경/차량적용/commit/push/Notion0. 실제 Run ID·승인 생성0. 재개28 직접 FOLLOW/163readback 실제PASS와 재개19 NOT_PASSED, 과거 timeout/Unreal OPEN, M4전체미완료 유지.

다음 하나: **실제 DDS 프로세스·환경 및 지연 예산 검증 범위 결정**. steady timer/통신 hook의 유한성, SR venv/rclpy, 단일 endpoint 설정, .2초 stream/왕복 지연, worker 준비·종료 예산을 먼저 정한다. 실제 실행은 새로운 별도 승인 이후 진행한다.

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

## 2026-10-14 — M4 재개29: ROS2–SR 소유권 사전검토 완료 / 통합 actual NOT_READY

이번은 오프라인 설계 검토만 수행했다. **B안(센서 입력 DDS 왕복 → 단일 기존 ScenarioCoreBridge → 기존 ScenarioActuation)을 다음 구현 대상으로 선택**했다. 운영 통합 코드는 아직 구현하지 않았다. 재개28 직접 센서 FOLLOW 단일 actual PASS(정상163/163 readback)와 기존 합성입력 DDS5사례 PASS(정상24/24·출력32개)는 서로 다른 근거이며 ROS2–CARLA 통합 PASS가 아니다.

- 현재 thin과 SR은 별도의 Controller를 소유한다. thin 기본 요청20km/h·기하2.85m/.70rad와 재개28 요청10km/h·MKZ2.86046875m/1.2217303432379762rad가 다르고, thin에는 기존 SensorFollowControl 경로/종점·LeadSelection 근거가 없다. 기존 thin을 그대로 차량에 연결하지 않는다.
- v1 메시지에는 session/frame/time/source/validity와 WorldState/target/command가 있지만 World·ego 식별, 원격요청 correlation, EgoEstimate4 origins·LeadSelection evidence 및 원자적 reply가 없다. SR 측 DDS 응답 watchdog·단일 remote backend·소유 worker 정리도 MISSING. 기존 v1과 직접 경로는 보존하고 scenario 전용 경계를 제안했다.
- **시간 제약 확인:** 재개28 저장 정상163개에서 연속 lead 검증 시작 간격 최대0.234596751s, .2초 초과9개(162구간). simulation 간격은 .05s다. 이는 DDS 실측이 아니다. 해당 저장 간격을 기존 MessageBridge의 wall-time 입력에 넣으면 .2초 watchdog이 MISSING_OR_TIMEOUT으로 정지 고정됨을 대역 확인했다. 감시기·센서 freshness·추론2초를 완화하지 않는다. 새 통신경로의 지연예산 실증 전 actual은 차단한다.
- 기존 관련27 + 이번 계약/설정/지연 특성확인3 = **30 PASS, FAIL0/ERROR0/SKIP0/exit0**. CARLA·실제 ROS2 import를 금지한 Windows 순수 Python/명시적 대역 검사다. 통합 코드 검증이나 새 DDS actual이 아니다.
- 운영 소스/설정/기존 테스트 변경0. CARLA/Client/RPC/WSL/ROS2/DDS/SR/새 추론/UAC/시스템변경/commit/push/Notion0. V1·과거V2·실제 원본·미커밋 보존. HEAD d5ee2cd3da9906111880d63cc96d5e5c07f30a13 유지.

다음 하나: 별도 승인 후 **B안의 CARLA 비의존 request/reply·단일 코어 backend와 SR 로컬 실패제동 연결을 오프라인 구현**한다. 저장163명령 보존·중복step/apply 차단·0.2초 초과중단·no-auto-resume·cleanup을 확인한 다음에만 별도 DDS/실제시험을 검토한다. SR venv의 rclpy 결합과 실제 전체 처리주기 예산은 NOT_VERIFIED다. 신규 actual 승인/Run ID 생성 없음.

상세 소유권표·message gap·timeout·장애표·파일별 변경안·검사계획: `results/analysis/2026-10-12-m4-system-integration/resume-29/README.md`. 근거 `source-symbols.json`, `timing-evidence.json`, `offline-checks.json/txt`, `preservation-check.json`.

재개19 NOT_PASSED/64readbackPASS, 재개20 분류소실CONFIRMED·원인UNKNOWN, 재개21 날씨UNKNOWN, 재개28단일PASS·18초만료actual미실시, RGBtimeout/Unreal근본원인OPEN·M4전체미완료 유지.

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

사용자의 새 답변 **“원복 전용 UAC 1회 승인”**에 따라 기존 백업으로 원복만 수행했다. 원복 프로세스 PID18240, 시작 **13:51:53 KST**→종료 **13:52:10 KST**, UAC 승인/실제 자식 **exit0**. 13:52:34 KST 독립 readback에서 **Windows 원복 PASS**를 확인했다.

- 기존 scripts/prepare_m4_diagnostics.ps1의 Restore와 재개26 diagnostics-settings/before.json을 그대로 사용. 새 승인ID resume26-restore-recovery-01, 새 UAC 요청1회, 자동재시도0. 기존 실패 영수증을 덮어쓰지 않고 restore-recovery-01/에 요청·PID·종료코드를 분리 기록.
- TCP/UDP 기존2규칙 각각 **PersistentStore/ActiveStore 총4건 모두 초기 백업과 일치**. 주소·포트 Any, EdgeTraversalPolicy DeferToUser 및 기존 Enabled/Public/Inbound/Allow/실행파일·프로토콜 보존. 앱별 LocalDumps/CarlaUE4-Win64-Shipping.exe WER 키 없음. 덤프 폴더·기존 원본 보존.
- 이번 추가 작업에서 CARLA서버·Client/RPC·WSL기동·Plan·시나리오·추론·주행·Apply **모두0회**. WSL은 목록만 조회했고 Ubuntu Stopped. CARLA 프로세스0·관련포트0·원복 자식 잔존0.
- 재개26 당시 WINDOWS_RESTORE FAIL / OVERALL_RESULT FAIL 및 UAC_OR_LAUNCH_FAILED 원본은 그대로 유지한다. **이번 별도 승인 복구 이후 최신 WINDOWS_RESTORE PASS / OVERALL_RESULT PASS**는 기존 ClearNoon BRAKE_ONLY 실제 결과와 이번 원복 완료를 결합한 제한된 종료 판정이다. 이전 취소를 성공으로 소급 변경하지 않는다. 누적 Restore 요청은 취소1 + 새승인성공1 =2회이며 서버/시나리오는 기존1회 그대로다.
- 운영 코드·설정·안전기준 변경0, V1/과거V2/실제 원본·기존 미커밋·HEAD d5ee2cd3da9906111880d63cc96d5e5c07f30a13 보존, commit/push/Notion0. 문서 상단에 이번 결과만 추가. 기존 원복 스크립트를 독립 프로세스로 실행해 Process.ExitCode를 직접 수집했으며 미정의 LASTEXITCODE에 의존하지 않았다.

**현재 남은 Windows 원복 작업 없음.** 다음 하나는 사용자 별도 승인 이후 ClearNoon 정상 FOLLOW 단일 시험 검토다. 이번에는 추가 실행하지 않는다. 정상 FOLLOW NOT_RUN(이번 진단)/재개19 NOT_PASSED, 재개20 분류소실·재개21 과거 주행날씨UNKNOWN·RGB timeout/Unreal 근본원인OPEN 및 M4 전체 미완료는 유지한다.

근거: results/analysis/2026-10-12-m4-system-integration/resume-26/restore-recovery-01/final-assessment.json, 같은 폴더 authorization.json, uac-request-consumed.json, admin-restore-result.json, final-readonly-state.json, preservation-check.json; 원복 영수증 resume-26/diagnostics-settings/restored.json, 독립 조회 resume-26/restored-readback.json. 아래 기록은 이번 원복 이전의 당시 결과이며 원문을 보존한다.

---

## 2026-10-14 — M4 재개26: ClearNoon BRAKE_ONLY actual PASS / Windows 원복 UAC 취소로 전체 FAIL

**WSL 보조 프로세스의 LF STOP 실제 exit0을 확인한 뒤 CARLA에서 ClearNoon 14필드 적용·유지 및 초기 날씨 복원을 확인했다. 무가속 실제 진단은 PASS이나, 종료 후 Windows Restore UAC 요청에 OS가 취소 오류를 반환하여 방화벽·WER가 남아 있다. 전체 절차는 FAIL이며 원복 완료로 표시하지 않는다.**

Run ID: `m4sr-20261014-town02-clearnoon-brake-only-26`, 승인 ID `m4-resume26`. 새 사용자 지시 SHA256 `1ec6288e2a04b32ade50a7753048f51ec6ddfe4690b04c22213a0693cfb11b22` 및 이번 화면 관찰 준비 응답으로 연결. 과거 승인/영수증 재사용0.

| 판정 | 결과 |
|---|---|
| NETWORK_PREFLIGHT | PASS |
| WSL_STOP_PROTOCOL | PASS |
| WINDOWS_APPLY | PASS |
| ACTUAL_CLEARNOON_READBACK | PASS |
| WEATHER_MAINTAINED | PASS |
| BRAKE_ONLY_SAFETY | PASS |
| SENSOR_READINESS | PASS |
| INITIAL_WEATHER_RESTORED | PASS |
| SAME_WORLD_RESTORED | PASS |
| ACTOR_CLEANUP | PASS |
| SERVER_EXIT | PASS |
| WSL_FINAL_EXIT | PASS |
| WINDOWS_RESTORE | FAIL |
| OVERALL_RESULT | FAIL |

### 실행과 종료

- Ubuntu 단일 기동1회. Windows `172.29.80.1/20` ↔ Ubuntu eth0 `172.29.86.81/20`, 네트워크 `172.29.80.0/20`, default via `172.29.80.1`, 실제 mode `nat`, 과거 주소와 일치. 읽기 전용 Plan1회 exit0. 본 유지 세션이 살아 있는 상태에서 보조 Windows PID11008/Linux PID388에 LF STOP `[83,84,79,80,10]`을 보내 exit0·잔존0 확인 후 Apply 진행.
- UAC Apply1회 exit0와 독립 실제 readback PASS. 서버1회(PID8012, 생성 UTC04:30:09.2055446), BRAKE_ONLY1회, 저장 RGB 워밍업0, 정상 FOLLOW0, 양의 throttle0, 자동 재시도0. 실제 invocation·승인·예산·manifest를 새 경로에 보존.
- CARLA/Runner/supervisor exit0, 강제 종료0, 관련 프로세스·2000–2002 연결0, 새 충돌 이벤트·덤프0. 과거 Unreal 충돌 원인 해결 주장은 하지 않음.
- Restore 요청1회(UTC04:34:48.6965184→04:36:50.9259233)에 `UAC_OR_LAUNCH_FAILED`, OS 메시지 “사용자가 작업을 취소했습니다”, 자식 exit code 관측 없음(null), 상위 RestoreExit1. 사용자의 직접 취소·확인창 표시 여부는 미확정. 승인 예산 소진 후 자동 재요청0.
- 현재 두 기존 TCP/UDP 규칙은 host `172.29.80.1`, peer `172.29.86.81`, local ports2000–2002, Edge Block으로 남음. 앱별 WER 키도 DumpType1/Count2 및 이번 Run 폴더로 남음. 초기 Any/DeferToUser·WER 없음 상태로의 원복은 **미완료**. `diagnostics-settings/before.json` 백업 보존. 새 원복 전용 UAC 승인만 질문했으며 새 실행은 하지 않음.
- 본 유지 프로세스 Windows PID19740/Linux PID305: 최대수명1800초, 실제448.617초, LF STOP 수신/OWNER_STOP/exit0. 독립 최종 목록 Ubuntu Stopped·소유 프로세스 잔존0, WSL shutdown/강제종료0. 원래 wrapper의 NETWORK_NOT_VERIFIED는 마지막 Windows 원복 불일치의 종합 이름이므로 네트워크/Plan PASS와 별도로 기록. 최초 종료목록 조회의 문자열 포맷 오류는 원문 보존 후 읽기 전용 목록만 재확인(`final-readonly-state-corrected.json`); WSL 재기동0.

### 실제 날씨·센서·정리 근거

- 공식 `OSCWeatherBehavior.update` 출처와 InitialWeather/InitialEnvironmentSettings 완료 확인. 공식 적용 호출1회, `PacedWorld.set_weather` 기존 단일 변환 사용. 적용 frame113325/sim263.609372307, 센서 생성 직전 frame113350/sim264.859372325. 적용 직후1 + 센서 생성 직전1 + readiness28 = **30회 ×14필드 모두 절대오차≤1e-5**, 후속 공식 날씨 변경0. 초기/복원 각각14필드 별도 기록. 비교 전부 `weather-comparison.json`. 정상 FOLLOW 진입 전 gate는 **NOT_RUN**.
- 초기/복원은 cloud10, sun azimuth250/altitude30, fog10/distance60/falloff0.8999999761581421 등이며 ClearNoon과 다르다. 이번 실제 초기값을 복원했으며 ClearNoon을 종료값으로 남기지 않음.
- A~E World ID 모두 **11001979865648624068**, 초기·최종 지도 `Carla/Maps/Town02`, 지도 load/reload0. settings/weather/view 실제 RPC readback 일치, view 위치·각도 오차0.
- ActorPreparation: frame113324 시작→113330 안정 구간 시작→113350 준비완료. **1.300000019초 안에 완료**, 두 차량3D속도≤0.2m/s **1.000000015초 연속**. 초기 낙하 중 3D 속도를 주행으로 오해하지 않음.
- GNSS/IMU/RGB/Radar callback 각각2회, 마지막 frame113352/sim264.959372327. 기존 SensorEgoProvider origin4개·READY. 첫 현재 RGB 실제 RF-DETR 추론 **1.384219492초**, 기존2초 이내, 워밍업0. callback 수신과 인지 성능을 구분하며 한 장의 성공을 분류 안정성으로 일반화하지 않음.
- 29개 제어 cycle 및 **get_control 29/29** 모두 throttle0/brake1. 적용 API 성공31건(종료 안전제동 포함), 양의 throttle0, 충돌/안전중단 이벤트0. 정지 FOLLOW 성능용 미평가 필드를 정상 정지 PASS로 해석하지 않음.
- 센서117–120·collision114/115·Ego112/lead113 정리. 공식 ChangeRoadFriction 반환 핸들116 등록1/destroy1/실제 최종 제거. 중간 snapshot에는 삭제 대기 Actor가 있었지만 최종 신규 Actor0, 초기111개 ID/type 집합 완전 보존. worker PID486 exit0·강제 kill0. 동일 World settings/weather/view 복원 후 서버 종료.

| WeatherParameters 필드 | 시험 전 | 적용 readback | 복원 readback |
|---|---:|---:|---:|
| cloudiness | 10 | 5 | 10 |
| precipitation | 0 | 0 | 0 |
| precipitation_deposits | 0 | 0 | 0 |
| wind_intensity | 10 | 10 | 10 |
| sun_azimuth_angle | 250 | -1 | 250 |
| sun_altitude_angle | 30 | 45 | 30 |
| fog_density | 10 | 2 | 10 |
| fog_distance | 60 | 0.75 | 60 |
| fog_falloff | 0.899999976158 | 0.10000000149 | 0.899999976158 |
| wetness | 0 | 0 | 0 |
| scattering_intensity | 1 | 1 | 1 |
| mie_scattering_scale | 0.0299999993294 | 0.0299999993294 | 0.0299999993294 |
| rayleigh_scattering_scale | 0.033100001514 | 0.033100001514 | 0.033100001514 |
| dust_storm | 0 | 0 | 0 |


### 수정·검사·보존·다음 하나

운영 변경은 `scenario_runtime.py`의 `validate_approval`/`same_world_session` 및 `invoke_m4_scenario_session.ps1` 승인·예산 분기에 이번 승인ID/정확한 Run ID를 추가한 것뿐. 새 `tests/test_scenario_resume26.py`3개 + 기존 재개24 4개 + 재개22 15개 = **Python22 PASS/exit0**. PowerShell 실제 분기의 오프라인 대역은 잘못된22입력 거부·두 번째 서버 차단·M4Town02 INI 선택 PASS. 실행 중 소스·계수·센서·모델·WeatherGate·공식SR·원본XOSC 변경0.

V1 519,340bytes/SHA256 `fc18118726a656bd3100cb5d3694be8b72ca5ba8fceceba1870f64bc0a0fde94`, 재개19 actual194파일·기존 충돌 원본/사본6쌍 유지. 과거V2/상태/보고서 본문은 바이트 그대로 뒤에 보존. HEAD `d5ee2cd3da9906111880d63cc96d5e5c07f30a13`, 기존 미커밋 변경 유지, commit/push/Notion0.

재개25 실제exit4, 재개19 FOLLOW NOT_PASSED/readback64/64 PASS, 재개20 분류소실 CONFIRMED/원인UNKNOWN, 재개21 과거주행날씨UNKNOWN, 재개22 offline63 PASS 및 재개23~25 원본 유지. RGB timeout·Unreal 근본원인OPEN, 정상 FOLLOW/18초 만료 actual 미검증, M4 전체 미완료. M3 속도제어PAUSED/C1~3FAIL/C4 actual미검증·환경B CLEAR NOT_READY 불변.

**지금 다음 하나는 Windows 원복만 완료하는 것**이다. 새 원복 전용 UAC 승인 또는 사용자의 대화형 관리자 PowerShell 실행이 필요하며, CARLA/WSL/Plan/추론/시험을 다시 시작하지 않는다. 원복 후에만 별도 승인하에 ClearNoon 정상 FOLLOW 단일 시험을 검토한다. 이번 actual 실행 예산은 종료됨.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-26/`의 `final-assessment.json`, `actual-assessment.json`, `weather-comparison.json`, `admin-apply-result.json`, `admin-restore-result.json`, `applied-readback.json`, `firewall-after.json`, `execution-closed.json`, `linux-exit.json`, `stop-request.json`, `final-readonly-state-corrected.json`. 실제 원본은 `results/m4/m4sr-20261014-town02-clearnoon-brake-only-26/` 및 같은 이름의 `-checks/`, `-server/`.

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

## 2026-10-14 — 재개22: 명시적 ClearNoon 및 공식 SR 환경 완료/readback 게이트

**구현 완료 / 오프라인 검증 PASS / 실제 CARLA 날씨 적용·주행 NOT_RUN.** 공식 초기 환경 처리를 확인한 뒤 실제값을 검증하도록 연결했다. 실제 적용 성공을 이번 결과로 소급 선언하지 않는다.

### 기준값과 출처

`config/scenarios/m4_m3_clear_noon.json`은 M3 두 실제 성공 result의 `environment.weather`를 완전히 옮기고 원본 SHA256을 포함한다. 로드할 때 두 기록과 14필드가 일치하는지도 검사한다. 출처는 `results/m3/m3urban-20261002-ego-only-02/result.json`, `results/m3/m3d2-20260927-stopped-lead-04/run/result.json`.

| WeatherParameters 필드 | 기록값 |
|---|---:|
| cloudiness | 5 |
| precipitation | 0 |
| precipitation_deposits | 0 |
| wind_intensity | 10 |
| sun_azimuth_angle | -1° |
| sun_altitude_angle | 45° |
| fog_density | 2 |
| fog_distance | 0.75 |
| fog_falloff | 0.1 |
| wetness | 0 |
| scattering_intensity | 1 |
| mie_scattering_scale | 0.03 |
| rayleigh_scattering_scale | 0.0331 |
| dust_storm | 0 |

기존 WSL CARLA0.9.16 API의 ClearNoon도 위 값과 float32 반올림 범위에서 일치했다. preset 이름으로 실행값을 추정하지 않으며 저장된 실측값이 기준이다.

### 한 곳의 적용 책임과 실행 순서

- `scenario_weather.py:load_weather_contract/add_runtime_environment`: 실행용 `scenario.xosc`에 Init/GlobalAction/EnvironmentAction을 추가한다. Sun/Fog/Precipitation/TimeOfDay(animation=false), RoadCondition1.0 및 전체 14필드 ParameterDeclarations를 넣는다. 날짜는 OSC 문법용 비애니메이션 메타데이터로 M3 시각 실측값이 아니다. 마찰1.0은 이전 무지정 SR 기본값 유지. 원본 XOSC는 변경하지 않는다.
- **XOSC의 표현 한계:** pinned SR parser는 wind30, fog_density100을 만들며 fog_falloff/scattering 등의 값도 M3와 다르다. 지원하지 않는 Weather 속성을 발명하지 않는다. 실행 사본을 프로젝트 Adapter 없이 독립 실행하면 정확한 M3 환경이 되지 않는다.
- `scenario_runtime.py:PacedWorld.bind_weather_owner/set_weather`: 공식 `OSCWeatherBehavior.update`의 정확한 클래스·메서드 코드·파일 경로를 확인한다. SR `InitialWeather`와 `InitialEnvironmentSettings` 완료 플래그가 모두 true여야 한다. 해당 시점의 **최초 호출 하나**를 완전한 14필드 WeatherParameters로 변환하여 underlying World에 전달한다. SR 시작 전 별도 날씨 적용 없음. 애니메이션/두 번째 호출/다른 호출자는 거부한다. 공식 SR 소스와 원래 Action 코드는 수정하지 않는다.
- 공식 순서: XOSC Init 파싱 → InitialEnvironmentSettings 내부 ChangeWeather가 Blackboard에 기록 → 다음 SR tree 순회의 OSCWeatherBehavior가 호출 → Adapter 단일 적용·readback → 기존 ActorPreparation 완료 후 센서 생성 → 기존 readiness/판단/제어. SR tree의 완료 플래그 전에는 적용 성공으로 인정하지 않는다. 별도 tick·sleep 없음.
- `scenario_session.py:ProposalLoop._start_sensors/step/record`: 센서 생성 직전, 매 readiness 처리 전, 첫 FOLLOW_ACTIVE 및 각 정상 명령 적용 직전 재검사. Gate는 Run ID/World ID에 묶인다. 일반 오프라인 Session 대역과 달리 실제 IntegratedRunner는 gate 없는 실행을 차단한다.

### readback·실패·복원

`weather-readbacks.jsonl`에 Run ID, World ID, frame, simulation time, 실제시각/PID, 기대/실제14필드와 비교 결과를 남긴다. 단계: INITIAL_WORLD → AFTER_SR_ENVIRONMENT → BEFORE_SENSOR_PREPARATION → BEFORE_SENSOR_READINESS → BEFORE_FOLLOW_ACTIVE/BEFORE_NORMAL_COMMAND → RESTORED_INITIAL. SR_WEATHER_DISPATCH에는 공식 호출 위치·완료 플래그·시각을 따로 기록한다.

모든 필드를 유한성/범위 검사 후 절대오차1e-5로 비교한다. 이 값은 float32 직렬화 오차 허용이며 날씨/ODD 허용범위 완화가 아니다. API 요청 반환만으로 PASS하지 않는다. 값 누락·NaN/inf·readback 예외·World 변경·초기 처리 미확인·후속 호출/실제값 변화는 WEATHER_NOT_VERIFIED로 고정한다. 정상 명령 전달을 막고 기존 full brake·다음 프레임 확인·SR stop/cleanup 경로를 사용한다. runtime/final assessment는 환경 사전검사 실패와 성능 미평가를 표시한다.

초기 날씨와 실험 목표는 별개다. 기존 `scenario_lifecycle.restore_world` 구현은 그대로 유지했으며, 저장한 원래 settings/weather/view를 정리 후 복원한다. runtime은 복원 성공 후 원래 날씨와 추가 비교하여 RESTORED_INITIAL을 기록한다. 서버 불응 또는 복원 실패 시 PASS로 기록하지 않는다. A~E 동일 World, 지도 load/reload0, 최종 신규Actor0, friction 단일정리 및 서버/Windows 독립판정을 유지한다.

### 검사와 보존

- 신규 `tests/test_scenario_resume22.py`: 15 PASS. 전체 기준 로드/실행사본, 공식 update 호출, 적용반환 후 불일치, 비유한/누락/예외, 후속 호출, 환경완료 미확인, World 변경, 센서/FOLLOW 미검증 차단, 실제 프로젝트 루프의 안전제동·확인·정리, BRAKE_ONLY, 초기값 복원 확인.
- 직접 관련48개 기존 검사 PASS: friction 소유권/예외 cleanup, BRAKE_ONLY, 명령 readback·종료 경계, finalization. **서로 다른63개 PASS**. 전체 프로젝트 회귀는 하지 않았다.
- 최초58개 검사에서 기존 friction-only fixture가 새 필수 gate를 제공하지 않아 ERROR2(본문과 미닫힌 ticks 파일 cleanup)가 발생했다. `tests-first.log` 보존. `tests/test_scenario_resume15.py`의 해당 연결 fixture만 새 의존성을 공급하도록 보완했으며 기존 마찰 소유권 단언을 유지했다. 후속58 PASS, 추가 게이트 통합/완료플래그 검사까지 통과했다.
- `scripts/check_m4_weather_boundary.py`: 기존 WSL 격리환경에서 **공식 XSD, 실제 공식 환경 parser/InitialEnvironmentSettings/ChangeWeather/OSCWeatherBehavior**를 대역 World와 연결해 PASS. 환경완료 전 대기→최초 적용1회→14필드 readback 확인. CARLA Client는 호출 즉시 실패하도록 막았으며 RPC0/tick0/모델추론0. 마찰 spawn은 명시적 대역, 전체 OpenScenarioConfiguration 및 실제 CARLA NOT_RUN.
- 증거 폴더: `results/analysis/2026-10-12-m4-system-integration/resume-22/`. 집계 `verification-summary.json`, 공식 최종 `official-completion/result.json`, 당시 요청/변환/readback `official-completion/weather-readbacks.jsonl`, 테스트 로그와 변경 전 사본·범위 diff를 보존한다.
- 수정: runtime.py, session.py, 관련 friction 테스트 fixture. 추가: scenario_weather.py, m4_m3_clear_noon.json, test_scenario_resume22.py, check_m4_weather_boundary.py. Behavior/Controller/인지/추론/freshness/정지평가/PI 불변. lifecycle.py·원본XOSC·공식SR 불변. V1 원문 및 기존 문서 이력 보존, Git HEAD/기존 미커밋 작업 보존. commit/push/Notion/시스템변경0.

검사 명령 출처: Windows `D:/CARLA/client-check/Scripts/python.exe -X utf8 -B -m unittest -v`에 위 신규·관련 테스트를 지정했다(PYTHONPATH=src;tests, TEMP/TMP=resume-22/tmp, 프로세스 한정). 공식 검사는 기존 WSL `/home/WSL_USER/.venvs/m4-scenario-runner-0916/bin/python -B scripts/check_m4_weather_boundary.py --output <새 증거폴더>` 사용. 각 최종 검사 exit0. 설치/UAC 없음.

### 다음 실제시험 조건·유지할 판정

새 사용자 실행 승인·새 Run ID가 선행한다. 기존 M4Town02 전용 시작, 승인된 BRAKE_ONLY 또는 FOLLOW 범위, 새 source/config manifest, SR pin, 동일 World 및 단일tick을 확인한다. 최초 환경완료/14필드 readback 전 센서준비·FOLLOW 금지, 실행 중 날씨 변화 즉시 차단, 종료 시 **실제 초기값** 복원·전체Actor0·서버/Windows 종료를 별도 확인한다. 아직 실제 엔진 날씨 적용과 RGB 검출 개선을 확인하지 않았으며, 날씨와 오분류의 인과는 UNKNOWN이다.

재개19 FOLLOW NOT_PASSED/readback64/64 PASS/18초 만료 actual 미검증, 재개20 분류소실 CONFIRMED, 재개21 주행날씨 UNKNOWN 및 재추론 NOT_RUN을 유지한다. 재개12 RGB timeout·재개06/08 Unreal 원인 OPEN, 정상 FOLLOW 및 M4 전체 미완료. 이번 결과를 실제 성공으로 소급 적용하지 않는다. 추가 실행 없이 종료한다.

---

## 2026-10-14 — M4 재개21: 시험 날씨 지정·실측 공백 확인 / 조건부 RGB 재추론 NOT_RUN

**1. 재개19가 ClearNoon 또는 합의된 맑은 주간 조건이었는가? UNKNOWN / NOT_VERIFIED.** 초기·시나리오 Actor 생성 전·종료 복원 날씨는 저장돼 있지만, 실제 FOLLOW 중 weather readback은 저장되지 않았다. 초기와 복원값이 M3 ClearNoon과 다른 것은 CONFIRMED이며, 그것만으로 주행 중 날씨값까지 확정하지 않는다. 명시적인 날씨 지정과 적용 확인이 없다는 시험환경 관리 공백이 확인됐다.

**2. 저장 RGB4장의 추론 결과를 재현했는가? NOT_RUN.** 사용자의 선행조건인 맑은 주간 일치 근거가 확보되지 않아 114216/218/219/220 모두 재추론을 보류했다. 모델 로딩·CPU/GPU 추론·tensor 생성도 수행하지 않았다. 당시114219 새추론없음과 재개20 결과는 그대로 유지한다.

**3. car→suitcase 원인을 추가 확인했는가?** 환경 지정 누락과 공식 ScenarioRunner의 기본 날씨 적용 경로는 CONFIRMED. 이 경로가 당시 주행 날씨를 변경했을 가능성은 LIKELY이나, 당시 적용값·정확한 변경frame 및 분류 변화와의 인과관계는 UNKNOWN. 사진만으로 야간이라고 판정하지 않는다.

### 실제 저장 날씨와 M3 비교

M3 비교 원본 두 개의 실제 `environment.weather` 값이 14항목 모두 일치했다: `results/m3/m3urban-20261002-ego-only-02/result.json` 및 `results/m3/m3d2-20260927-stopped-lead-04/run/result.json`. 기존 `m1_adapter.py` prepare 경로는 `set_weather(WeatherParameters.ClearNoon)` 후 `get_weather()` 값을 metadata에 저장한다. 이름에서 기대한 임의 기본값을 사용하지 않고 이 실제 readback을 비교했다.

M4 아래 초기 열은 `world-before.json`과 `world-after-map-loading.json`이 동일하다. 후자는 **AFTER_SCENARIO_MAP_LOADING_BEFORE_ACTORS** 시점이며 이름과 달리 같은 World에서 지도 재로딩0, 아직 시나리오 날씨 Action 실행 후의 기록이 아니다. 종료 열은 `RESTORE_WEATHER` 호출 이후 `world-after.json`이다.

| weather 항목 | M3 실제 ClearNoon | M4 초기 / Actor 생성 전 | M4 FOLLOW 중 실제값 | M4 종료 복원 |
|---|---:|---:|---|---:|
| cloudiness | 5 | 10 | UNKNOWN | 10 |
| precipitation | 0 | 0 | UNKNOWN | 0 |
| precipitation_deposits | 0 | 0 | UNKNOWN | 0 |
| wind_intensity | 10 | 10 | UNKNOWN | 10 |
| sun_azimuth_angle | -1 | 250 | UNKNOWN | 250 |
| sun_altitude_angle | 45 | 30 | UNKNOWN | 30 |
| fog_density | 2 | 10 | UNKNOWN | 10 |
| fog_distance | 0.75 | 60 | UNKNOWN | 60 |
| fog_falloff | 0.1 | 0.9 | UNKNOWN | 0.9 |
| wetness | 0 | 0 | UNKNOWN | 0 |
| scattering_intensity | 1 | 1 | UNKNOWN | 1 |
| mie_scattering_scale | 0.03 | 0.03 | UNKNOWN | 0.03 |
| rayleigh_scattering_scale | 0.0331 | 0.0331 | UNKNOWN | 0.0331 |
| dust_storm | 0 | 0 | UNKNOWN | 0 |

표의 소수는 표시를 위해 반올림했다. 전체 float·시각·원본 SHA256은 `results/analysis/2026-10-12-m4-system-integration/resume-21/weather-evidence.json`에 보존한다. sun azimuth −1은 M3 preset/readback에 저장된 원문값이며 방위각을 추정 보정하지 않았다.

- 초기: 2026-10-13 **23:53:40.728+09:00**, `world-before.json`.
- 시나리오 Actor 생성 전: **23:53:53.292+09:00**, `world-after-map-loading.json`, vehicle/sensor 없음.
- FOLLOW: frame114156→114220, 3.20 simulation초. 이 구간과 실패114220의 수치 weather readback 없음. 초기30도나 아래 기본 생성자의 값을 실제 주행값으로 채우지 않았다.
- 종료 복원 readback: **23:54:05.580+09:00**, `world-after.json`. 초기14필드와 동일, 기존 `world-restoration.json.weather=true` 유지. 이 PASS는 초기값 복원만 증명하며 ClearNoon 적용 PASS가 아니다.

### World / XOSC / ScenarioRunner 경로

1. 원본 `config/scenarios/m4_town02_stationary_lead.xosc`와 실제 실행사본 `results/m4/m4sr-20261013-town02-follow-19/scenario.xosc` 모두 **EnvironmentAction/Environment/Weather/Sun/TimeOfDay/CatalogReference 0개**. ClearNoon을 명시한 시험 설정이 없다.
2. 실행 당시와 동일한 공식 SR commit `94ff3b8af752bad2b9d464ad5105868906aa34c0`, 현재 공식 소스 작업트리 clean 확인. `srunner/tools/openscenario_parser.py:458`의 `get_weather_from_env_action()`은 EnvironmentAction이 없으면 `Weather(carla.WeatherParameters())`를 반환한다(:475). **현재 World 날씨를 그대로 가져오는 분기가 아니다.** 이 생성자의 수치 기본값을 과거 actual 값으로 추정 기입하지 않았다.
3. `srunner/scenarios/open_scenario.py:227`의 `_initialize_environment`는 pass지만, 이것이 날씨 변경이 없다는 뜻은 아니다. `_create_environment_behavior`(:233)는 Init에 날씨가 없어도 ChangeWeather를 구성하고 `_create_behavior`(:520)가 InitialEnvironmentSettings로 실행 트리에 넣는다.
4. `ChangeWeather.update()` (`atomic_behaviors.py:254`)는 CarlaWeather blackboard(행동 트리 사이의 공유 상태)에 기록한다. `OSCWeatherBehavior.update()` (`weather_sim.py:125`)는 이를 읽어 `CarlaDataProvider.get_world().set_weather(...)`를 호출한다(:152). 기본 Weather는 animation=False이며 임의 시각을 태양각으로 바꾸는 동적 날씨가 이 기본경로에서 켜지지 않는다.
5. 프로젝트 `scenario_runtime.py`는 실행 전 초기 settings/weather/view를 저장하고 `scenario_lifecycle.restore_world()`는 종료 때 원래 날씨를 다시 적용한 뒤 readback한다. 실행 중 `set_weather` 호출인자/반환 또는 후속 get_weather는 별도 계측되지 않았다. 따라서 공식 경로상 초기 날씨가 기본 weather로 덮어써졌을 가능성은 높지만, **시나리오 적용 실측값과 해당 호출 성공의 직접 기록은 UNKNOWN**이다.

### 이번 결론과 다음 최소 보완안 — 구현하지 않음

모델·안전정책 변경에 앞서 **명시적 맑은 주간 적용과 시나리오 초기화 이후 readback을 필수 준비 게이트로 만드는 것**을 다음 하나로 제안한다.

- 기존 M3의 실제 ClearNoon 값을 기준으로 환경 계약을 명시하고, XOSC/SR의 초기 Environment 처리와 프로젝트 적용의 단일 책임·순서를 정의한다. 서버 시작 직후만 적용하면 SR의 기본 Action에 다시 덮일 수 있으므로 그것만으로 준비 PASS를 주지 않는다.
- SR 초기 환경 Action 처리 후, 최초 평가 RGB와 정상 제어를 허용하기 전에 동일 World에서 명시적 적용 및 전체14필드 readback을 보존한다. SR tick 소유권 유지, 별도 tick이나 자동재시도 추가 없음. 잘못된 값/미기록이면 full brake 상태에서 시험 차단.
- 적용 의도와 실제값, frame/simulation time/World ID를 함께 기록하고 첫 RGB·FOLLOW_ACTIVE·실패frame·복원 직전에도 확인한다. 초기 원래값과 시험 적용값, 종료 복원값을 분리한다. 현재 보존되는 camera postprocess/노출 설정도 같은 실행 근거에 연결한다.
- 변경 후보는 프로젝트 `scenario_runtime.py`의 준비 경계와 `scenario_session.py`의 최초 센서/FOLLOW 허용 경계 및 명시적 환경 설정이다. 공식 SR 원본, 모델/가중치, confidence0.1, 기존 안전·정리 계약은 유지한다. 구체 구현은 후속 승인 범위이며 이번에는 소스/XOSC/config를 수정하지 않았다.

맑은 주간을 적용한 향후 한 시험이 잘 되더라도 그것만으로 과거 suitcase 분류가 조명 때문에 발생했다고 확정하지 않는다. 현재는 비교조건 미확인으로 재추론도 승인 조건을 만족하지 않았으며, 임계값 완화·suitcase 차량 인정·Radar 단독 FOLLOW·관측 재사용 확대는 하지 않는다.

### 검증과 보존

`resume-21/check_weather_evidence.py`는 표준라이브러리로 저장 JSON/XML/소스만 읽는다. M3 두 실제값 일치14필드, M4 초기/Actor전/복원14필드 일치, 두XOSC 환경요소0, M3대비 차이6항목, 복원 호출START→RETURN, 관련 프로젝트3소스 actual manifest일치를 확인했다. **최종 검사 exit0 / 저장근거 정합성 PASS**, actual 환경 일치 PASS나 모델 재현 PASS는 아니다. 최초 분석 스크립트의 legacy M3 JSON `environment` 중첩 경로 착오(KeyError)와 수정 후 결과는 `check.log`/`check-final.log`로 보존했다. 전체회귀는 하지 않았다.

CARLA 서버·Client/RPC·주행·새 추론·UAC·시스템변경0, 운영 소스/config/XOSC수정0, Git commit/push·Notion0. 재개19 FOLLOW NOT_PASSED·readback64/64/안전제동·정리PASS, 재개20 직접 분류/필터 소실 분석,18초만료actual미검증, M4미완료 및 재개12timeout/과거Unreal 근본원인OPEN 유지. V1·과거V2/보고서·미커밋·실제 원본 보존. 다음 실행은 새 지시 이후에만 가능하다.

---

## 2026-10-14 — M4 재개20: 저장 RGB 분류 변화·연결 후보 소실 원인 분석

**CONFIRMED: 114220에서는 선행차 전체와 겹치는 큰 상자가 `suitcase`(class 33, 0.556560)로 출력되어 차량 클래스 필터에서 제외됐고, 남은 차량 후보 10개도 모두 연결 기준 0.1 미만이어서 `RadarCameraShadow._associate()`의 입력 필터에서 0개가 됐다.** Radar 점 부족이나 frame/time 오류로 후보가 제거된 사건은 아니다. 왜 해당 영상에서 모델의 클래스 점수가 바뀌었는지는 **UNKNOWN**이다. 재개19 결과는 정상 명령 readback64/64 PASS·안전제동 PASS, 전체 FOLLOW NOT_PASSED 그대로 유지한다.

분석 대상은 `m4sr-20261013-town02-follow-19`의 저장 원본이다. 새 CARLA/Client/RPC/주행/모델추론/UAC/시스템 변경은 모두 0회. 실행 소스·설정·임계값 변경 0, 분석 스크립트와 문서만 추가·갱신했다. WSL에서는 기존 RF-DETR Python 소스 파일을 읽기만 했으며 모델을 import/실행하지 않았다.

### 1. 실제 frame 비교

아래 raw 수는 **RF-DETR predict의 score > 0.05 후 저장된 출력**이며, 네트워크 전체 logits나 그 이전의 모든 후보를 뜻하지 않는다. 괄호의 후보 수는 `raw → 차량 클래스/.05 후보 → 연결 .1 후보`다.

| RGB frame | simulation time(s) | 저장 출력/차량/연결 | 최대 차량 confidence | 큰 차량 영역 출력 | Radar 수 | 최종 lead |
|---|---:|---:|---:|---|---:|---|
| 114212 | 272.968692165 | 72→7→4 | 0.725486 | car | 70 | true |
| 114214 | 273.068692166 | 110→20→3 | 0.741888 | car | 72 | true |
| 114216 | 273.168692168 | 106→20→3 | 0.835795 | car | 73 | true |
| 114218 | 273.268692169 | 65→10→2 | 0.582010 | car 0.582010 / truck 0.144201 | 72 | true |
| 114219 | 273.318692170 | 새 추론 없음 | 미측정 | 기존 stride2로 114218 관측, age 0.050000001s | 74 | 이전 원본 관측 true |
| 114220 | 273.368692171 | 83→10→0 | 0.071740 | suitcase 0.556560 / train 0.105097 등 | 70 | false |

114219 원본 RGB는 실제로 저장되어 있다. 다만 worker 요청·응답은 없고 `NOT_PRODUCED_THIS_FRAME` / `REUSED_ORIGINAL_OBSERVATION`이다. 당시 존재하던 stride2 동작을 설명하는 것이며, 이번에 관측 재사용 정책을 추가하거나 변경하지 않았다. 114212~216은 confidence가 상승했고 218부터 하락한 뒤 다음 추론220에서 급락했다. 중간219의 추론값은 추정하지 않는다.

### 2. 이미지·bbox·전처리·왕복 검증

- 원본은 모두 **1280×720 BGRA8, 3,686,400bytes**. 6개 원본을 SHA256 확인 후 같은 크기의 PNG로 무손실 해제했다. 5개 추론 프레임은 BGRA→RGB 채널 변환 후 SHA256이 worker 요청/응답 payload hash와 일치하고, source/sensor/config/frame/time도 일치했다. 원본 목록·각 해시는 `resume-20/analysis.json`에 있다.
- 육안으로 218/219/220의 선행차는 중앙에 계속 보이며, 전체 후면이 화면 가장자리에서 잘리거나 차량이 시야 밖으로 벗어난 징후는 없다. 어두운 차체와 그림자·거친 영상 질감은 관찰되나 이들이 오분류의 원인이라는 실증은 없다.
- 218 선택 car bbox `[551.1951,392.7622,728.4586,541.4708]`: **177.263×148.709px**, 면적26360.599px², 중심(639.827,467.117), 화면 경계 최소여유178.529px.
- 220 큰 suitcase bbox `[551.4052,394.7388,727.4597,544.0734]`: **176.054×149.335px**, 면적26291.024px², 중심(639.432,469.406), 경계여유175.927px. 218 상자와 IoU(두 상자의 겹침 비율) **0.963236**. 비정상적인 상자 확대·축소나 화면 잘림의 증거가 없다. 서로 같은 모델 query/actor ID라고 추적한 것은 아니다.
- **220 최대 차량점수 0.071740은** bbox `[594.5081,355.9160,611.1306,369.5134]`의 작은 car(class3)로, 위 큰 차체 상자와 겹치지 않는다. 차체 상단 일부와 겹치는 car는 **0.060903**, bbox `[564.8889,397.0273,704.9701,445.1714]`. 큰 차체 영역의 허용 차량 클래스는 저장된 >.05 출력에서 사라졌지만, 그 공간의 검출 자체가 완전히 없었던 것은 아니다.
- 큰 상자에 suitcase33/train7/couch63 등이 중복 출력됐다. 현재 차량 매핑은 **car/motorcycle/bus/truck**이므로 이들은 클래스 필터에서 제외하는 것이 계약대로다. car3/truck8 등은 worker의 기존 COCO ID 사전으로 변환되며 프레임별 ID 재매핑 코드는 없다.
- 프로젝트 전처리는 BGRA→RGB만 수행하고 crop/ROI/letterbox/padding을 하지 않는다. 실제 hook 로그는 매번 **[1,3,384,384] float32**, 원본 bbox 크기[1280,720]이다. 현재 설치된 `RFDETR.predict` 소스는 384×384 resize(`antialias=False`)→normalize→원본 크기로 postprocess 경로이며 padding/crop 없이 가로0.3·세로0.533333 배율로 변환한다. 이 경로는 모든 비교 프레임에서 동일하고 **전처리 오류의 증거가 아니다**. 당시 tensor 픽셀/logits 및 패키지 파일 hash는 미기록이므로 당일 내부 수치 전체의 동일성은 NOT_VERIFIED.
- worker 218 요청32 / 왕복 **0.076648s**, 220 요청33 / 왕복 **0.079336s**, 모두 SUCCESS/2초 이내. project 처리 전체 시간은 각각0.084314/0.086908s로 다른 시간구간이다. 동일 frame Radar와 결합되며 age0; timeout·STALE·원본 바꿔치기 증거 없음.

### 3. Radar → RGB → LeadSelection: 제거 단계

| 단계 | 114218 | 114220 |
|---|---:|---:|
| raw returns / raw 수치 계약 통과 | 72 / 72 | 70 / 70 |
| 원본 frame/time/source·세대·startup 유효 | PASS | PASS |
| Radar 전방 x>0 / 카메라 화면 내 투영 | 72 / 72 | 70 / 70 |
| 차량 클래스 필터에서 제외 | 55 / 65 | 73 / 83 |
| .05 차량 후보(추가 malformed/confidence 제외) | 10 (0/0) | 10 (0/0) |
| .1 RGB 연결 입력 후보 | 2 | **0: 10개 모두 CONFIDENCE_FILTERED** |
| 실제 채택 bbox에 걸린 고유 Radar 점 | 53 | **0** |
| 실제 point 상태 | AMBIGUOUS53 / UNMATCHED19 | UNMATCHED70 |
| LeadSelection eligible / selected | 2 / car index0 | **0 / None** |
| observation | exists=true, gap5.106494m | valid=true, exists=false, gap=None |

- Radar 원점을 `(2.539902,0,0.8)m`, RGB 원점을 `(1.5,0,2)m`로 이동하고 기존 pinhole(핀홀 카메라 투영)로 bbox 포함 여부를 검사한다. 이 단계에는 별도의 '5m 표적 거리 필터'가 없으며, bbox 연결 이후에 P10 거리·6점 support·경로 전방/차선 검사를 수행한다. 220은 연결 입력0이므로 이 후속 거리·경로 검사에서 거부된 것이 아니라 **검사할 후보 자체가 없다**.
- 별도 오프라인 기하 계산: 220의 **제외된 suitcase 상자 안에는 54/70점**, radial depth **4.897180~5.655280m**, 중앙값4.970903m가 있다. raw radial velocity 중앙값−1.026707m/s는 참고 원시값이며 독립적인 차선 방향 상대속도로 승격하지 않았다. 상단의 작은 car 상자에는 2점만 기하학적으로 포함된다. 이 계산에서 상자를 후보로 다시 넣거나 .1을 낮추지 않았다. 실제 생산 연결은 여전히0이다.
- 독립 GT 참고: 218 범퍼간격5.092686m, 219는5.039833m. 저장 Ego 자세·lead 8개 차체 꼭짓점을 투영한 218 예상 영역은 `[542.596,388.214,737.453,570.132]`로 선택 상자/영상과 부합한다. **220 동일 frame GT 상세 DECISION은 중단 전에 기록되지 않았다**. 221 제동확인 GT와 섞거나 220을 보간해 만들지 않았다.
- **LIKELY:** 큰 상자와 근거리 Radar 점 군집은 실제 선행차에 대응한다는 공간 근거가 강하다. **UNKNOWN:** 각 반사점의 실제 actor identity, 모델이 클래스를 바꾼 내부 원인. Radar 수신만으로 차량 정체성·유효 lead·자유공간을 증명할 수 없다.

### 4. 안전중단의 코드·로그 일치

`FrontPipeline.update` → `detect_candidates`(차량 매핑/.05) → `RadarCameraShadow._associate`(.1 입력 필터) → `select_lead`(입력후보0) → `ScenarioCoreBridge.observe` / `SensorFollowControl.step`(VALID_ABSENCE) → `ProposalLoop.step`(ready=false) → `ScenarioActuation.step`의 `not ready and started` 검사 → **READINESS_LOST_AFTER_START** 순서다.

220의 selection은 fresh하고 형식상 유효한 '후보 없음'이다. 실제 도로에 차가 없다는 증명은 아니다. 정지 lead 시험은 시작 후 이 상태에서 정상 가속을 허용하지 않는다. 220에는 정상 APPLICATION이 없고 throttle0/brake1의 LATCHED_EMERGENCY만 있으며 221에서 다음 SR frame 확인 후 NOT_PASSED 종료했다. 7번째 오프라인 검사는 기존 actuation 코드와 명시적 대역으로 동일 readiness loss 시 추가 가속 없이 제동하는 경계를 재현했다. 따라서 이번 안전중단은 기존 계약과 일치하며 완화할 근거가 없다.

### 5. 확정·미확정 및 최소 다음 작업

- **CONFIRMED:** 큰 차량 영역의 저장 출력 분류 변화, 클래스 제외73개, 남은 차량10개 .1 미달, 연결0, 정상 source/frame/time, 70점 수신, 안전중단. 0.071740을 선행차 전체 상자의 confidence라고 해석하면 안 된다.
- **LIKELY:** 영상에서 계속 보이는 선행차 영역을 모델이 suitcase로 오분류했다. 같은 위치/크기/영상·GT 투영이 이를 지지하지만 모델 query 추적이나 Radar actor 정체성까지 확인한 것은 아니다.
- **UNKNOWN:** 어두운 차체/그림자·렌더링 질감·384 resize의 작은 픽셀 차이·학습 데이터 차이 각각의 기여. 저장된 출력만으로 특정 원인, GPU 비결정성, 모델 결함이나 입력 전처리 버그를 확정하지 않는다. 원본 tensor/logits/동일 이미지 반복추론은 이번에 수집/실행하지 않았다.

**운영 코드 수정은 하지 않았다.** `detect_candidates`, `_associate`, `select_lead`의 필터는 현재 계약대로 작동한다. suitcase를 차량으로 추가하거나 이전 lead 유지·Radar 단독 FOLLOW·GT 대체를 제안하지 않는다.

다음 하나로 **별도 승인 후 저장 RGB 114216/218/219/220만 이용한 고정 조건 검출 재현 검사**를 권장한다. 같은 weights/버전/전처리/임계값을 유지하고 당시 기록을 대체하지 않는 새 결과로 단일 입력 재현 여부와 차량 영역 클래스 점수를 확인한다. 필요 기록은 실제 전처리 tensor hash·범위, 전체 차량 영역의 상위 클래스 점수, package/source hash, 기존 원본·request hash와 stage별 후보 탈락 이유다. 이번 재개20에서는 새로운 추론을 수행하지 않았다. 관측 손실의 처리 경계는 확인됐으므로 추가 CARLA 실패 재현보다 이 제한된 검사로 인지 개선 방향을 먼저 결정한다.

다음 actual 전에는 차량 영역 검출의 안정성과 후보 기준 충족을 설명할 근거, 실패프레임의 현재 EgoState/ready/후보탈락 trace 기록 계획, 기존 정지·센서·안전 및 정리 게이트 유지가 필요하다. `RadarCameraShadow.candidate_trace_sink`와 `select_lead(trace=...)`는 이미 존재하므로 기록 보완이 승인되면 `FrontPipeline`에서 연결하는 작은 수정으로 충분하다. 현재는 분석 재계산을 실제 당시 trace라고 표시하지 않는다.

### 6. 검증·실행·보존

- 새 폴더: `results/analysis/2026-10-12-m4-system-integration/resume-20/`. `analysis.json`에 전체 raw detection 목록·상자 면적/위치·원본 hash·frame 연결·Radar 기하·독립 GT 참고 및 재계산 결과를 저장. 원본 PNG는 `images/114218.png`, `114219.png`, `114220.png` 등6개.
- `analyze_saved.py`: 저장된 worker 출력을 읽는 대역만 사용하여 **5프레임의 실제 차량 필터·Radar 투영/연결을 재현**. 후보·상태·원시값은 동일. Windows/Linux 수학 라이브러리의 삼각함수 반올림 차이 최대1.137e−13을 별도 기록한다. 이는 분석 동등성 허용오차이며 운영 평가기준 변경이 아니다.
- 첫 분석 두 실행의 엄격한 부동소수점 전체일치 assert 실패는 `analysis-run-01/02.log` 보존. 이 원인을 확인하여 이산 판정/원시값은 정확히 비교하고 계산 기하만 오차를 보고하도록 분석 스크립트 수정. 최종 `analysis-run-03.log` exit0. Pillow 부재로 원본 해제는 표준라이브러리를 사용했고 설치0.
- `test_saved.py`: **집중7 PASS/exit0**, 원본/64개정상명령·필터재현·분류변화·Radar 기하·219 미추론·빈후보 selector·readiness 제동 대역을 검사. 빈후보 selector 대역의 EgoState/경로는 명시적인 합성값이며 실제220 측위 재현으로 주장하지 않는다. 전체회귀0.
- 재개19 원본 **194개 SHA256 일치**, 관련 실행 소스11개가 actual source-manifest와 일치. V1 원문·과거 V2/보고서·실행원본·미커밋 보존. HEAD `1a41596742b8e3f911b3768eb3d0894581fc3fce` 유지. V1 SHA256 `fc18118726a656bd3100cb5d3694be8b72ca5ba8fceceba1870f64bc0a0fde94` 유지.
- 재개19 정상명령64=CRUISE40+FOLLOW24/readback64/64·마지막 제동·Actor/World/서버/Windows 정리PASS 유지. 정상정지·전체FOLLOW NOT_PASSED,18초만료 actual 미검증, M4미완료. 재개12RGB timeout·06/08Unreal 근본원인OPEN, C1~C3성능FAIL/C4actual미검증·속도제어PAUSED 유지. commit/push/Notion0. 추가 실제 실행은 새 지시 후에만 가능하다.

---

## 2026-10-13 — M4 재개19: 실제 readback 64/64 PASS / 선행차 관측 상실로 정상 FOLLOW NOT_PASSED

**부분 검증이다. 정상 명령의 다음 SR frame readback과 FOLLOW_ACTIVE 시작·안전중단 종료 연결은 실제 확인했다. 3.20 simulation초에 선행차 유효 관측이 사라져 정상 접근·정지는 완료하지 못했다. 18초 만료 경계와 정상 완료 경계는 이번 actual에서 미도달/미검증이다.** 전체 NOT_PASSED이며 실패를 준비 인프라 장애나 시간창 만료로 분류하지 않는다.

새 Run `m4sr-20261013-town02-follow-19` / 승인 `m4-resume19`. 새 지시문 해시와 이번 관찰 준비 답변을 `resume-19/request-scope.json`에 기록했다. Apply1/Restore1 각각 exit0, 서버1/PID21872/exit0, FOLLOW 시도1, 추가 실행·자동재시도0. Runtime·상위·사후 평가 exit1은 기능 실패 전달이며 서버 충돌이 아니다.

### 사전검사와 수정 범위

- `scenario_runtime.py`: `validate_approval`에서 이번 FOLLOW/Run/정확한 조건·1회 예산·warmup0을 고정. `same_world_session`으로 기존 M4Town02 Client 차단, World A~C 기록, 초기 생성제동, batch 기록, 저장 RGB 워밍업 생략을 새 정상 FOLLOW 승인에 연결했다. `runner_type`의 기존 ActorPreparation·센서·actuation·종료 콜백을 재사용했다.
- `invoke_m4_scenario_session.ps1`: 새 승인·프로필·수치조건 검증, 독립 `resume-19/execution-budget`, 서버1회 소비 후 재시작 차단. 새 `run-once.ps1`은 사전 PASS와 소스해시를 확인하고 정식 UAC Apply/Restore 및 독립 readback을 기존 방식으로 수행했다.
- 신규4+관련8=12 Python PASS/exit0. PowerShell 새 dispatch/INI 생성/구문 PASS, 잘못된 선택8개 거부·소비된 서버예산 차단. 공식0.9.16 schema/조건parser 및 Act/Event/Story 트리에서 세 hold 조건 PASS. 기존84개 전체회귀·모델 워밍업은 반복하지 않았다.
- Controller/Behavior/센서/안전/ActorPreparation/마찰정리/종료시계 구현과 공식 SR·원본 XOSC는 변경하지 않았다. 설치·튜닝·commit/push·Notion0. 소스 변경 diff 및 실행 소스 manifest 보존.

### 실제 결과

| 항목 | 실제 근거와 판정 |
|---|---|
| 정상 명령·readback | **64/64 PASS**, 양의 throttle64. 유효 lead가 있는 CRUISE40 + FOLLOW24. 요청114156~114219 → 확인114157~114220, 모든 확인은 다음 명령 전. throttle 최대 수치차2.715e-8, steer6.701e-12, brake0으로 기존1e-7 허용범위 내; flags 일치. 불일치 중단 actual은 NOT_EXERCISED |
| 준비 단계 | ActorPreparation frame114128/268.768692s → 114154/270.068692s, 1.30s 내 안정 연속1s PASS. 첫 센서 READY·유효 lead·FOLLOW_ACTIVE frame114156/270.168692s |
| 종료 시계 | frame114220/273.368692s 안전중단 요청, FOLLOW 경과3.200000048s. frame114221/273.418692s 마지막 throttle0/brake1 readback 후 프로젝트 종료 콜백. 초기 SR B=268.518692s. 18초 만료까지 진행하지 않았음 |
| XOSC 종료 | 실행별 사본의 hold 조건3개, 공식 runtime parser PASS. 이번 종료는 `FOLLOW_TERMINATION_STOP_SR`이며 레거시 조기종료 관측없음. 실제 18초 이후 유지 성능을 검증한 것은 아님 |
| 초기·이동·최고속도 | 초기 GTgap9.997271m. 마지막 정상 전진4.954606m, 마지막 제동 확인 시 관측 전진5.024568m. FOLLOW 구간 GT최고8.736363km/h/센서8.704471km/h(frame114181), 당시 throttle0.298115/brake0. 요청10km/h 초과 관측없음 |
| 최종 정지 | 마지막 정상 GTgap5.039833m; 제동 확인 시 최종/최소 관측gap4.966257m, GTspeed0.019453m/s. 허용2.5~4.5m 밖, 정상 연속정지0s, 제동 후 센서속도 유지 미측정. **정상정지 FAIL**. GTgap2m 미만·충돌0, 독립 GT veto0이나 센서 유효성 안전중단1 |
| 센서/추론 | GNSS/IMU/RGB/Radar 각67 callbacks, localization duplicate/out_of_order/missing/error0. 실제추론33회 성공; 첫/최대1.521784s, 마지막0.079336s, 저장warmup0. timeout·STALE·INVALID 관측없음. 마지막은 유효한 '대상 없음'이므로 정상 가속 차단 |
| 소유권·정리 | worker426 EOF→exit0/kill0, 프로젝트센서·충돌센서 및 SR차량 제거. 등록 friction116 destroy1/true 후 최종 부재. 초기111→최종111 ID/type 집합 동일, 신규잔존0·초기누락0 |
| World/서버/Windows | A~E 모두 Town02/World`7627392895731390231`. 제공 Client load/reload 시도·전달0/복원load0. settings/weather 일치, view오차0, 서버 종료 전 RPC 확인 PASS. 서버exit0/강제종료false/프로세스·포트0, 해당 오류이벤트·새앱덤프0. 두 방화벽 규칙 Active/Persistent와 WER 독립 원복 PASS |

### 중단 원인: 확인과 미확정 구분

frame114218의 최고 차량 confidence0.582010, 선택된 선행차 gap5.106494m(센서값), 114219에서는 같은 원본 관측 age0.05s를 재사용했다. frame114220의 RF-DETR 응답은 SUCCESS/신선한 동일 frame이며 최대 차량 confidence0.071740였다. 기존 RGB/Radar 연결 threshold0.1을 넘는 후보0, Radar raw70점, 선택 결과 `exists=false`, `coverage_valid=true`, `invalid_reason=null`이다. 정상 앞차 제어 준비 조건이 사라져 `ScenarioActuation.step`의 `READINESS_LOST_AFTER_START` → 즉시제동 → 다음 SR tick readback → NOT_PASSED 종료로 이어졌다. GNSS/IMU 유효성 오류나 추론 timeout으로 단정하지 않는다. 왜 confidence가 급락했는지는 **OPEN**이다.

초기 파생 집계가 `NORMAL_SENSOR_FOLLOW` 이름만 세어24개를 출력한 것을 발견해 유효 lead 상태의 `NORMAL_SENSOR_CRUISE`40개를 포함한64개로 바로잡았다. 첫 파생 집계도 보존했으며 **최종 근거는 `actual-assessment-final.json`**이다. 원본 명령·결과·평가기준 변경0.

### 보존과 다음 하나

원본: `results/m4/m4sr-20261013-town02-follow-19/`, `-checks/`, `-server/`. 파생 판정·194개 실제 근거 파일 SHA256·수정 전 파일·새 승인·사전검사·UAC/원복 영수증은 `results/analysis/2026-10-12-m4-system-integration/resume-19/`. 같은 실행의 손실 없는 RGB 원본은 `sensors/rgb/`에 저장했다. 별도 영상 촬영 성공을 주장하지 않는다.

다음 하나는 **저장 frame114218→114220의 RGB 검출 신뢰도 급락·Radar 연결·선행차 소실 처리의 오프라인 원인 분석**이다. 새 실행·모델 추론·임계값 완화·자동 재개는 수행하지 않는다. 이번 정상 명령 readback PASS와 정상 FOLLOW NOT_PASSED를 분리한다. 재개16 제한 actualPASS/17BLOCKED/18오프라인PASS와 과거 실패, 재개12RGBtimeout·재개06/08Unreal 근본원인OPEN, M4전체/ROS2–CARLA 통합 미완료 유지. V1·과거V2·기존 미커밋·실험원본 보존.

---

## 2026-10-13 — M4 재개18: 정상 명령 readback·FOLLOW_ACTIVE 종료 경계 오프라인 보완

**두 경계를 구현하고 오프라인 검증했다. 정상 FOLLOW의 다음-frame 명령 확인/불일치 제동과 FOLLOW_ACTIVE 기준 최대18 simulation초 종료가 프로젝트 코드 및 공식 SR 대역 경로에서 PASS다. 실제 CARLA 보장은 아직 NOT_VERIFIED, 정상 FOLLOW actual은 NOT_RUN이다.** 이번 서버·Client/RPC·실제추론·UAC·시스템변경·주행·Git commit/push·Notion 변경 모두0. 재개16 BRAKE_ONLY actualPASS, 재개17 PREFLIGHT_BLOCKED와 과거 실패를 그대로 유지한다.

### 구현과 명령 확인

- `src/autonomy/adapters/scenario_actuation.py`: `_apply`가 요청frame/시각/명령을 pending으로 보관하고, `confirm_previous`가 **ScenarioRunner의 다음 기존 tick(n+1, +0.05s)**에서 `get_control`을 비교한다. 앞뒤 World snapshot이 동일해야 하며 session/World/Actor/writer를 재검사한다. 같은frame의 정상 가속 확인·중복정상명령, 누락frame, 조회예외, NaN/Inf, 값/flag 불일치는 차단한다. arm 직후 같은frame에는 준비제동만 허용한다.
- CARLA0.9.16 `Vehicle::GetControl`은 episode ActorSnapshot의 control을 반환한다. 즉 apply 직후 호출만으로 확인할 수 없다. [공식 Vehicle.cpp](https://github.com/carla-simulator/carla/blob/0.9.16/LibCarla/source/carla/client/Vehicle.cpp)와 [VehicleControl.h](https://github.com/carla-simulator/carla/blob/0.9.16/LibCarla/source/carla/rpc/VehicleControl.h)를 근거로 다음frame 검사를 선택했다. cache 일치는 제어값 확인이며 차량의 물리적 정지/가속 성공 자체가 아니다.
- throttle/brake/steer 비교는 CARLA 조향 부호 변환 이후 **절대오차1e-7, 상대오차0**(float32 직렬화 정밀도), hand_brake/reverse/manual_gear_shift는 정확히 false. 자동 변속 gear는 요청한 수동기어가 아니므로 값만 기록하며 임의로0과 같다고 요구하지 않는다. 실제 mismatch 로그는 expected/actual/flags와 실패frame을 남긴다.
- 직전 정상명령 확인 전 다음 양의 throttle은 허용하지 않는다. 평가 StopSample도 해당 명령의 다음frame 확인 후에만 누적한다. 불일치·센서실패는 즉시 기존 full brake 요청으로 대체하고, 다음 **기존 SR tick 하나**에서 이 제동을 확인한다. 제동 미확인·조회실패는 NOT_PASSED, 자동재시도/추가tick/sleep 없음. 기록 IO 실패도 제동 요청을 막지 않도록 finally로 보호했다.
- `normal_stop_candidate`는 기존 접근·moving·센서/GT≤0.2m/s 연속1초·최종gap 조건/오류없음과 명령확인을 모두 요구한다. `check_terminal_safety`는 마지막 제동확인 tick에서 기존 GT 안전검사를 다시 사용하고 늦게 도착한 충돌도 수거한다. 제동 readback 성공과 안전성공을 구분한다. 정상 BRAKE_ONLY 경로와 friction/Actor/World 소유권은 유지했다.

### FOLLOW_ACTIVE·단일 종료 책임

- `src/autonomy/adapters/scenario_session.py`: ActorPreparation→센서/인지 ReadinessGate→유효lead→기존 core/독립안전검사/명령요청 성공 후 **FOLLOW_ACTIVE**를 한 번 기록한다. `normal_start`와 새 `FollowTermination.start`는 동일 clock이다. 낮은 요청상한 때문에 Behavior enum이 CRUISE여도 유효lead와 lead_gap_limit를 유지한 정상 센서제어 진입이 원점이며, 정지 성공은 계속 FOLLOW를 요구한다.
- 새 `src/autonomy/adapters/scenario_termination.py`의 `FollowTermination`이 유일한 종료 판정 책임자다. `elapsed_follow=current_sim_time-start`이며 준비시간은 제외한다. 미진입이면 시계 없음/FOLLOW NOT_RUN; 기존 Actor2초·센서초기화·lead2초 제한은 유지한다. 중복 activate는 원점을 바꾸지 않는다.
- 정상정지 조건 충족→`NORMAL_STOP_CANDIDATE`; 시작+18초에 미충족→`TIME_WINDOW_EXPIRED/NOT_PASSED`; sensor INVALID/STALE·명령불일치→`SAFETY_ABORT/NOT_PASSED`. stop candidate는 아직 전체 PASS가 아니며 Actor/World/서버/Windows 복원 gate가 모두 필요하다. 정상 관측창 만료 tick에서 제동을 요청하고 **다음0.05초 tick은 제동확인 전용**으로 사용한다. 관측창을18.05초로 연장하거나 그때 정상명령을 생성하지 않는다.
- 제동 확인 뒤 `ScenarioManager.stop_scenario()`를 정확히 한 번 호출한다. 공식 manager run loop가 끝나 기존 manager.cleanup→시나리오 terminate/provider cleanup 및 프로젝트의 기존 소유권별 정리로 연결된다. 공식 GameTime reset/수정·추가tick 없음. 서버 또는 World 소실로 확인 불가능하면 FAIL/미확인으로 보존한다.

### 원본 XOSC와 공식 종료 코드 대조

- `scenario_runtime.prepare_xosc(..., follow_window=True)`는 정상 FOLLOW 실행의 **run-local 사본만** 수정한다. Act Stop18초·Storyboard Stop18초뿐 아니라 **Event Start18초→KeepLeadStopped Action완료→Story완료** 경로도 존재하므로 세 조건을 모두 처리했다. 원본 XOSC/공식SR 바이트 불변.
- 실행사본의 정수 ParameterDeclaration `projectExternalTerminationHold=0`과 `ParameterCondition ==1`로 세 레거시 조건을 false에 고정한다. 값을 바꾸는 ParameterAction은 금지하며 실제종료는 위 프로젝트 owner의 공식 manager.stop뿐이다. Act 시작조건0초/lead 초기정지/Actor배치/제어기/기타조건은 유지. BRAKE_ONLY 사본에는 이 변경을 적용하지 않는다. 30/60초 임의연장 없음.
- **공식0.9.16의 세부 의미:** Act Stop과 Maneuver 완료는 SUCCESS_ON_ONE로 경쟁한다. 일반 Storyboard Stop은 `_create_test_criteria`에서 `criteria_` 이름 조건만 채택하므로 이 시나리오의 `TimeoutNotSuccess`가 독립 종료조건으로 실행된다고 단정할 수 없다. 재개17의 ‘두 타이머’ 설명을 실행가능한 공식 트리 수준으로 좁혀 확인한 것이며, 과거 원문은 삭제하지 않는다. 실행사본은 세 선언 모두 일관되게 처리한다.
- `execute`의 정상경로가 새 사본과 종료callback을 사용하고 `finalize_result`가 정상명령 전부 확인·마지막제동확인·단일 정상종료 증거를 필수로 요구한다. 기존 평가/안전 임계값을 완화하지 않았다. launcher/실행허가/새 Run ID는 이번에 생성·변경하지 않았다.

### 검증과 실패 기록

- 신규24+직접관련60 = **84 PASS, FAIL0/ERROR0, exit0** (`test-final-02.log`). 정상값·각축불일치·flag·NaN·조회예외·cache frame·중복명령·BRAKE_ONLY·기존Actor준비/cleanup·센서fail-close·기존core 연결, 조기성공후보/시간초과/안전중단 및 제동미확인 PASS차단을 포함한다. 전체프로젝트회귀는 실행하지 않았다.
- 기존 WSL 격리환경의 실제 `xmlschema`, 고정 SR `94ff3b8af752bad2b9d464ad5105868906aa34c0`의 ParameterDeclaration 등록·공식 조건parser·Act/Event/Story 트리를 사용했다. 스키마 및 세 조건파싱 PASS; 18.05/19.4/20.0초에도 실행사본 공식트리는 RUNNING. 비교용 원본18초 atomic은 SUCCESS. 실제 전체 OpenScenarioConfiguration/물리 Init/Actor·RPC 실행은 NOT_RUN이다.
- 공식 `ScenarioManager.run_scenario/_tick_scenario/stop_scenario/cleanup`과 실제 프로젝트 ProposalLoop/Behavior/Baseline Controller를 **합성World/센서/차량**에 연결: FOLLOW1.4s/frame28, 18.05s 미종료,19.4s/frame388 만료→frame389 제동확인→공식stop/terminate/provider cleanup 각1회 PASS. 추가 프로젝트tick0, carla.Client 생성은 예외로 금지. `official-manager-03/result.json`, 합성 commands/actuation/termination/cleanup 원본 보존. 이는 actual 주행/실제RPC 검증이 아니다.
- 첫 실패 `test-01.log`(1FAIL/6ERROR): 새 대역이 원래 센서초기화0.2초를 넘겨 기다린 문제·기존 대역의 새callback 누락·arm frame변경 기대값을 수정했다. 기준을 완화하지 않았다. `test-final.log`의1FAIL: 마지막 충돌은 검출됐으나 반환 error가 이전 worker reason에 가려져 terminal reason을 별도로 반환하도록 보완했다. 두 최초로그 유지.
- 공식 manager 첫 검사 exit1은 **테스트의 부동소수점 완전동등 비교**(19.400000000000002 vs19.4) 때문. frame388은 그대로 요구하고 시각비교 절대1e-12로 수정했다. 실행타이머/합격기준 완화가 아니다. 첫 실패 설명·tool 출력·후속결과는 `resume-18/failure-notes.txt`, `official-final-execution.json`에 보존. 첫 WSL sandbox 접근거부 후 허용된 호스트 권한으로 기존 환경만 사용했으며 설치/UAC/시스템변경은 없다.

검증 명령 출처: `scripts/check_m4_follow_boundaries.py --case parser|manager --output <새 증거폴더>`는 기존 WSL Python `/home/WSL_USER/.venvs/m4-scenario-runner-0916/bin/python -B` 사용. Windows 핵심검사는 `D:/CARLA/client-check/Scripts/python.exe -X utf8 -B -m unittest test_scenario_resume18.Resume18Tests test_scenario_actuation test_scenario_resume08.BrakeOnlyTests test_scenario_runtime test_scenario_resume07 test_scenario_hook -v`; PYTHONPATH=src;tests, TEMP/TMP=resume-18/tmp. 이 명령들은 오프라인검사이며 실제 실행명령이 아니다.

### 보존 및 다음 단일 작업

V1 519340bytes/SHA256 `fc18118726a656bd3100cb5d3694be8b72ca5ba8fceceba1870f64bc0a0fde94` 유지. Git HEAD `1a41596742b8e3f911b3768eb3d0894581fc3fce` 유지, 원격상태 새검증/commit/push0. 시작시743파일 해시와 Git상태 저장 후 직접 변경분만 비교했다. 재개16 actual 원본127파일은 기존해시와 일치; 재개17 근거/이전 실패·덤프 보존. Behavior/Controller/PI/센서/ActorPreparation/lifecycle/공식SR/XOSC원본 불변. 상세 `results/analysis/2026-10-12-m4-system-integration/resume-18/result.json`, `preservation.json`.

**다음 하나:** 새 사용자 실제시험 승인 후, 새Run/새진단준비 및 기존 M4Town02 동일World·warmup0·단일tick·fullcleanup 경로를 새 **정상 FOLLOW 허가와 명시적으로 연결**하고 사전검사를 통과한 뒤 정지선행차1회를 검토한다. 현재 런타임 동일World 진단 선택에는 이전 BRAKE_ONLY 승인ID별 분기가 있으므로 새FOLLOW ID가 Legacy/warmup10 경로에 들어가지 않는지 반드시 확인해야 한다. 이 실행허가 확장은 이번 두경계 수정에 포함하지 않았다. 실제 cache가 n+1에서 확인되는지, 각정상명령·최종제동확인, FOLLOW원점/만료, 기존간격·접근·센서/GT정지 및Actor/World/서버/Windows복원을 같은실행 증거로 판정해야 한다. 예상과 다르면 가속차단/NOT_PASSED이며 즉석허용오차확대·재시도금지. 재개12 RGBtimeout·06/08 Unreal근본원인OPEN, 정상FOLLOW NOT_RUN/M4전체미완료 유지. 이번추가실행0.

---

## 2026-10-13 — M4 재개17: 정상 FOLLOW 실행 전 계약 검사 차단

**아직 확인하지 못했다. ScenarioRunner 센서 기반 FOLLOW 실제시험은 사전검사에서 차단돼 NOT_RUN이다. 정상 접근·안전정지 성능 FAIL로 해석하지 않는다.** 최신 직접 전달 지시의 정상명령 readback/불일치 중단 및 FOLLOW 활성화 기준18초 계약이 기존실행코드와 맞지 않았다. 사용자 지시7절 **“사전검사 실패 시 정상 FOLLOW를 시작하지 않습니다.”**를 적용해 UAC와 서버 시작 전에 멈췄다.

### 1. 실행 상태

| 요청한 결과 | 상태/근거 |
|---|---|
| 새 Run ID | 예정 `m4sr-20261013-town02-follow-17`, 이번지시 해시·예산 새기록. 실행dispatch/준비완료영수증 없음 |
| 서버/정상주행 횟수 | 각각0; UAC Apply/Restore0, Client/RPC0, 실제추론0, 실제throttle0 |
| 초기지도/World/GT간격 | NOT_RUN — 이번실측 없음. 이전실측 재사용하지 않음 |
| ActorPreparation/센서readiness | NOT_RUN |
| FOLLOW활성화/실제적용명령 | NOT_RUN/0 |
| 최고속도/전진거리/최소간격/충돌 | NOT_RUN — 실측치 없음, 안전PASS 아님 |
| 최종간격/센서·GT속도/정지유지 | NOT_RUN |
| 실제 INVALID/STALE/timeout/감독개입 | NOT_RUN — 이번사전검사는 저장코드·대역만 사용 |
| 인지worker/Actor정리 | NOT_RUN — 생성하지 않음 |
| World복원/서버종료코드 | NOT_RUN — 서버exit0을 생성하지 않음 |
| Windows원복 | NOT_RUN — 시스템변경 없음, 원복할 이번변경 없음 |
| 종합 | PREFLIGHT_BLOCKED; 실제단일시험/성능판정 NOT_RUN |

### 2. 확인된 첫 번째 차이 — 정상 제어 readback 없음

실제파일 `src/autonomy/adapters/scenario_actuation.py`의 `ScenarioActuation.step()`은 `if self.brake_only:` 내부에서만 `ego.get_control()`을 읽고 BRAKE_ONLY 명령일치를 검사한다. `_apply()`의 정상경로는 `apply_control()` API반환을 기록하지만 적용값 readback 비교는 없다. 양의throttle가 가능한 정상경로에서 사용자4절의 요청·적용·readback 기록 및5절의 불일치 중단을 충족하지 않는다.

`tests/test_scenario_actuation.py`의 명시적 차량대역/유효센서 입력을 재사용하고 이번승인값(approach1m, final2.5~4.5m, safe2m, initial9.5~10.5m)을 전달했다. 요청 throttle0.2/steer0.1과 다른 readback throttle0.9/steer0.8을 반환하도록 대역에 설정했다. 정상 `step(ready=True)`는 **get_control 호출0**, api_returned=true, normal_sensor_control=true, abort_reason=null이었다. 즉 API성공과 실제적용일치가 구분되지 않는다. 실제 CARLA 오작동을 재현했다는 뜻이 아니며 이번필수안전경계가 없는지 확인한 작은 오프라인 사례다.

다음보완 대상은 `ScenarioActuation._apply`/`step` 및 필요한 명령계측이다. 정상명령과 해당frame의 CARLA 제어좌표(steer 부호변환 포함)를 비교하고, 불일치/읽기실패 시 기존 emergency_stop에 연결해야 한다. API의 값반영 시점과 수치표현오차를 오프라인 계약으로 확인한 뒤 실제검증해야 한다. 기존PI·차량거동성공 여부를 readback만으로 주장하지 않는다.

### 3. 두 번째 차이 — FOLLOW 시작과 종료 시계 연결 없음

원본 `config/scenarios/m4_town02_stationary_lead.xosc`의 Act StopTrigger `WindowEndNotSuccess`와 Storyboard StopTrigger `TimeoutNotSuccess`는 각각 `SimulationTimeCondition value=18 rule=greaterThan`을 사용한다. 공식 v0.9.16 고정commit `94ff3b8af752bad2b9d464ad5105868906aa34c0`의 `srunner/scenariomanager/timer.py:SimulationTimeCondition.initialise/update`는 조건초기화의 GameTime을 저장하고 그차이를 비교한다. 공식 `open_scenario.py`는 초기설정과 Story를 병렬로 만들며 프로젝트의 센서준비/최초FOLLOW전이를 이시계에 연결하지 않는다.

`scenario_session.py:ProposalLoop.normal_start`는 None초기화 및 첫ready에서의 할당 외에 종료판단에 사용되지 않는다. 승인JSON의 observation_s=18 검사도 실제시계 연결이 아니다. 공식timer 클래스만 AST로추출해 py_trees/GameTime 대역에서 실행했다. 조건초기화0초, 합성FOLLOW활성화1.4초, 조건평가18.05초이면 공식조건SUCCESS지만 FOLLOW경과는16.65초다. 이는 원점불일치의 예시이며 실제17의 시각이나 가용window를 실측한 값이 아니다.

수정한다면 명시적 FOLLOW_ACTIVE 시각과 센서준비를 구분하고 그시각 이후 최대18초를 보장하는 프로젝트 실행경계를 연결해야 한다. 현재XOSC 그대로의 조기종료와 중복되지 않게 원본보존·실행사본/Adapter 변경범위를 정해야 한다. 원본XOSC유지 지시가 있으므로 이번에 시간조건을 임의수정하거나 준비시간을 추정해 상수를늘리지 않았다. GameTime초기화/별도tick/관측창연장도 하지 않았다.

### 4. 수행·보존 및 다음 하나

신규작성은 `resume-17/check_preflight.py`와 새 요청·재현·문서 기록뿐이다. CARLA/SR runtime import/Client/RPC가 없는 실행이며 기존대역의 정상명령 호출과 공식timer 계산만 사용했다. 재현스크립트 exit0, **두필수조건은 FAIL/실제dispatch BLOCKED**다. 정상실행가능 검사를 PASS로 바꾸지 않았다. 전체회귀나 새로운동역학모델 없음.

다음 한 작업: **정상 FOLLOW 실행경계의 readback 안전정지 및 활성화 기준18초 연결을 최소 오프라인 보완**. 원본코어/PI/센서계약/공식SR/기존XOSC 보존하에 정확한실행사본 변경범위를 확인하고, 정상·불일치·준비실패·window종료 및 기존정리 불변을 검사한 뒤 새actual지시로 이어간다. 이번승인으로 조건을바꾼 재시험을 자동진행하지 않는다.

V1 SHA/이전문서bytes·미커밋파일·재개16actual127파일 보존검사는 `preservation-check.json`. 최신문서만 상단추가/개발일지누적한다. 재개16무가속PASS/과거06·08·12·14 NOT_PASSED/정상FOLLOW NOT_RUN/M4미완료/첫RGBtimeout·Unreal근본원인OPEN/속도개발PAUSED 유지. commit/push/Notion0. 새실측수치·종료영수증·성능PASS를 만들지 않았다.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-17/`의 current-instruction.txt, request-scope.json, check_preflight.py, preflight-check.log, preflight-result.json, preflight-closure.json. 기존actual파일은 수정하지 않았다.

---

## 2026-10-13 — M4 재개16: 마찰 Actor 단일 정리 및 전체 World 복원 실제 검증

**예. 공식 마찰 Actor 단일 제거, 전체 신규 Actor 잔존0, 센서 준비, 동일 World 복원, 서버 exit0을 실제 CARLA에서 확인했다. 제한된 BRAKE_ONLY 진단 PASS이며 정상 FOLLOW NOT_RUN/M4 전체 미완료를 유지한다.**

### 1. 실제 결과

| 항목 | 판정 | 실제 근거 |
|---|---|---|
| 새 세션/예산 | PASS | `m4sr-20261013-town02-brake-only-16`; 서버1회/PID19856, 무가속 시나리오1회, 재시도0 |
| 마찰 Actor 생성 | PASS | Actor116, `static.trigger.friction`, 공식 `ChangeRoadFriction.update()`/atomic_behaviors.py:309; 반환후 frame118118/time268.820544105s |
| 소유권 등록 | PASS | 실제 반환 핸들 등록; session `m4sr-20261013-town02-brake-only-16`/World`2958089363121415066` 일치, 초기목록 미포함, 생성후·정리직전 Provider pool[112,113] 미포함 |
| 단일 정리 | PASS | manager cleanup START/RETURN 후 friction DESTROY_STARTED 정확히1회, DESTROY_RETURNED=true |
| 전체 Actor 최종확인 | PASS | 최종 readback에서 friction 없음. 초기111→최종111, ID/type 집합 일치. 전체 신규0/초기누락0 |
| 차량·보행자·센서 | PASS | 최종 세 범주 각각0, 프로젝트 소유 센서6개·SR 차량2개 제거. 임의 전체Actor 삭제 없음 |
| 초기 안정화 | PASS | frame118118→118144, 1.300000019s; frame118124부터 연속1.000000015s, 양쪽3D속도≤0.2m/s(안정구간 최대각0.185553074) |
| 실제 센서 준비 | PASS | GNSS117/IMU118/RGB119/Radar120 각2 callback, frames118145/118146, source/time/freshness·4-origin·front readiness 통과. Radar60/67점 |
| 실제 RGB 추론 | PASS | 요청1/frame118146, 부모 왕복1.403661279s<2s, predict1.343494804s, inference계측구간1.359231045s; 저장RGB warmup0 |
| 인지 워커 | PASS | PID421, 협조적 EOF→wait→exit0, forced_kill=false, 오류0 |
| 무가속 경계 | PASS | full brake API31회, 실제제어 readback29회 throttle0/brake1; 양의throttle0, collision/감독veto기록0 |
| World 동일성 | PASS | 초기/최종 `Carla/Maps/Town02`, A/B/C/D/E 모두 `2958089363121415066`; 프로젝트/SR Client load/reload 시도0/전달0, 복원load0 |
| 설정·최종 RPC | PASS | 서버 종료 전 실제 readback: settings/weather 동일, view 위치·각도오차0, 최종Actor목록 확인 |
| 서버 정상 종료 | PASS | 서버/runtime/supervisor exit0, 강제종료false, 소유WSL종료 확인 |
| 프로세스·포트 해제 | PASS | 서버 종료 후 별도OS확인: 관련 프로세스0/포트0 |
| 이번 충돌 관측 | PASS | 정상exit0, 지정시간 Application Error/WER/.NET CarlaUE4 이벤트0, 앱별덤프0. 과거 충돌원인 해결 판정 아님 |
| Windows 원복 | PASS | Apply1/Restore1 각각exit0. 방화벽2개 × Active/Persistent 4개 비교일치, WER 앱키 최초부재→종료후부재 |
| 정상 FOLLOW / M4 전체 | NOT_RUN / 미완료 | normal_follow 미실행, ROS2 제어경로 미포함; 주행성능 평가하지 않음 |

### 2. 실제 정리 순서와 잔존 검사

동일 부모PID389에서 기록된 UTC 순서:

1. 13:38:06.520247 spawn 반환, 13:38:06.523556 PROJECT_FRICTION REGISTERED.
2. 13:38:09.469802 manager/provider cleanup START, 13:38:10.879673 RETURN.
3. 13:38:10.882814 friction DESTROY_STARTED(1회), 13:38:10.886621 DESTROY_RETURNED true. 이 단계는 `PENDING_WORLD_READBACK`이며 아직 최종제거 판정이 아니다.
4. 13:38:10.939972의 중간 SR_CLEANUP_READBACK은 Actor120개 및 friction을 보여 PENDING으로 유지했다. 이것을 최종잔존0으로 바꾸지 않았다.
5. SR_RUNNER_CLEANUP RETURN 이후 13:38:11.043128 최종 전체Actor 관측/13:38:11.047173 반환에서111개, 신규0/초기누락0 확인. 추가destroy/tick/sleep 없이 기존 lifecycle 진행으로 확인했다.
6. settings/weather/view 적용·readback 및 단계E 13:38:11.154917 확인 후 서버 종료. 원본 pending 경고와 최종 판정을 구분한다. 중간 캐시/반영 지연의 내부원인을 이번 근거만으로 확정하지 않는다.

`all_new_actor_cleanup.automatic_destroy=false`는 최종 목록검사 함수가 미확인 Actor를 자동삭제하지 않는다는 의미다. 앞선 검증된 핸들의 단일destroy와 모순되지 않는다. spawn기록의 `cleanup_owner=NOT_ASSUMED` 이후 별도 REGISTERED 이벤트로 소유권이 확정된다. 이번 숫자116을 역사적 Actor116과 동일 객체로 취급하지 않는다.

### 3. 실행 연결 및 검증 범위

재개15 25PASS의 마찰 처리 구현은 AST(코드 구문구조) 동일함을 확인했다. 이번 변경은 `src/autonomy/adapters/scenario_runtime.py`의 approval/same-world 분기 및 `scripts/invoke_m4_scenario_session.ps1`에 새 재개16/정확한Run/독립예산을 연결한 것이다. 공식SR 0.9.16 commit `94ff3b8af752bad2b9d464ad5105868906aa34c0`/XOSC/코어/센서/PI/추론2초/ActorPreparation 변경0. 전체회귀 및 추가워밍업0.

Python 승인검사(새정상/준비미완료/이전Run/잘못된안전범위) 및 PowerShell scope/budget/profile·금지5조건/parse 검사 PASS. 실제 명령은 `resume-16/run-once.ps1`이며 Apply→독립readback→상위session→서버정리→Restore→독립readback을 한 번 수행했다. Apply/Session/Restore와 최상위 프로세스 모두exit0. 실행전 승인·Run·시작영수증은 새로 생성했다.

`result.json`의 `RUNTIME_COMPLETED_PENDING_EXTERNAL_CLEANUP`, server/ports 외부확인대기, generic `normal_frames=29`는 원문보존한다. 29개는 BRAKE_ONLY cycle이며 정상주행이 아니다. 후속 supervisor/Windows 영수증과 최종Actor목록을 결합한 별도 `actual-assessment.json`에서 제한actualPASS를 판정했다. 저장원본 대조 스크립트 exit0; 실제추가실행이 아니다.

센서 PASS는 기존 callback·origin·front readiness와 첫RGB응답 범위다. raw IMU 가속도·Radar 속도 등 모든 물리측정 품질 또는 정상 FOLLOW 인지성능을 검증한 것은 아니다. 추론계측은 각 프로세스 monotonic 차이이며 순수GPU시간으로 해석하지 않는다. 재개12timeout/재개06·08Unreal근본원인은 OPEN으로 남긴다.

### 4. 다음 작업 하나 — 별도 승인 후 정지 선행차 FOLLOW 1회

실행계획만 제안하며 이번에는 가속/추가실행0이다. 동일M4Town02/World·정식Windows준비/원복·단일SRtick·기존센서/Baseline을 유지한다. 요청상한10km/h(기존FOLLOW 추가제한), 초기범퍼gap10±0.5m, 정상접근≥1m, 목표gap3m/최종GT허용2.5~4.5m, GTgap<2m 안전중단, 센서·GT≤0.2m/s 연속1초, lead준비2초/관측18초를 제안한다. 안전감독 개입·센서실패·충돌·정리실패는 정상FOLLOW성공으로 세지 않는다. 새 승인에서 실행예산과 정상제어 허용을 명시해야 하며 이번BRAKE_ONLY승인을 재사용하지 않는다.

### 5. 근거와 보존

- 실제 원본: `results/m4/m4sr-20261013-town02-brake-only-16/`(lifecycle-stages, result, world-before-full-identity, world-restoration, 센서·워커 원본), `m4sr-20261013-town02-brake-only-16-checks/`, `m4sr-20261013-town02-brake-only-16-server/`.
- 승인/실행/정리·원복: `results/analysis/2026-10-12-m4-system-integration/resume-16/`의 approval.json, run-once.log, execution-closed.json, applied/restored-readback.json.
- 분석: actual-assessment.json, assessment-check.log, actual-evidence-sha256.json(새실행127파일), preservation-check.json. 재개15오프라인25PASS 및 새승인경계 검사근거 별도보존.
- V1 원문·과거V2/문서·실행원본/덤프·기존미커밋 보존. 과거06/08/12/14 NOT_PASSED 유지. Git commit/push/Notion0, 정상FOLLOW0/M4미완료/속도제어PAUSED/환경B미확장. 단일 진단 종료 후 추가실행 없음.

---

## 2026-10-13 — M4 재개15: 확인된 마찰 Actor 소유권·단일 정리 오프라인 보완

**예. 공식 ChangeRoadFriction이 현재 시나리오에서 생성한 것으로 확인된 마찰 Actor만 등록하고, 단일 정리 시도를 수행하도록 프로젝트 경계를 수정했다. 기존 차량·센서 소유권과 최종 전체Actor 잔존 검사는 유지했다.** 단, 이번 결론은 **오프라인 대역25 PASS**이고 실제 CARLA 정리 성공은 NOT_RUN이다. 실제 재개14 NOT_PASSED를 유지한다.

### 1. 근거와 수정 파일

재개14 원본 `m4sr-20261013-town02-brake-only-14/lifecycle-stages.jsonl`: 공식 `ChangeRoadFriction.update()`→spawn 반환 Actor116/type static.trigger.friction, World343718626765867280; 생성직후·정리직전 pool112/113; 최종 신규잔존116. `result.json`의 전체Actor정리FAIL과 공식 v0.9.16 commit94ff3b8af752bad2b9d464ad5105868906aa34c0 소스를 대조했다. 과거 재개12 Actor116의 정체는 여전히 UNKNOWN이다.

| 실제 수정 파일/함수 | 변경 |
|---|---|
| `src/autonomy/adapters/scenario_runtime.py`: `PacedWorld.bind_friction_owner` | 검증된 공식 Action 클래스·소스경로, run_id, World ID, 초기Actor ID목록과 현재 세션확인 함수를 결합 |
| 같은 파일: `PacedWorld.spawn_actor`, `_register_friction` | 직접 caller의 code object와 인스턴스 클래스를 공식 update와 대조. spawn 반환 핸들의 ID/type/World와 현재세션/World, 초기Actor 여부, Provider 소유 중복을 검사한 후 별도 보관 |
| 같은 파일: `cleanup_friction_once`, `_friction_record` | 등록핸들만 한 번 처리, 재식별·ALREADY_REMOVED·destroy START/RETURN/FAIL 기록. 로그오류가 핸들 유실이나 정리 중단을 만들지 않으며 전체 오류는 유지 |
| 같은 파일: `runner_type`/`_load_and_wait_for_world`, `cleanup_manager_once`, `execute` | 실제 공식클래스 전달·World 연결에서 owner bind, manager 정리 직전 pool capture 및 정리 시도 후 finally 연결 |
| `tests/test_scenario_resume15.py` | 신규18개 집중검사. CARLA/ML imports·RPC 없이 공식 메서드와 비활성 대역 사용 |

`scenario_lifecycle.py`, 공식 ScenarioRunner, XOSC, Launcher, 센서/모델/Controller/기존 테스트는 수정하지 않았다. CARLA 객체는 Adapter 내부에서만 보관한다. 새 실행승인 ID나 서버 실행 경로는 추가하지 않았다.

### 2. 소유권·정리 순서

1. 기존 실행 진입점의 공식SR commit/dirty 검사, 승인/시나리오/output 연결을 유지한다. 실제 `_load_and_wait_for_world`가 만든 PacedWorld에 공식 Action 타입과 현재 runner 세션/World를 바인딩한다.
2. 이름 문자열만으로 인정하지 않는다. 직접 caller의 `f_code is ChangeRoadFriction.update.__code__`, 실제 인스턴스 클래스 동일성, 클래스모듈/공식소스경로를 확인한다. 현재 runner의 run_id/World와 Actor.get_world().id가 일치해야 한다.
3. 초기부터 존재했던 ID, 기존 등록핸들, Provider pool 소유 ID는 별도 소유로 등록하지 않는다. 다른 경로의 friction은 REGISTRATION_BLOCKED와 진단오류를 남긴다. 정상 Ego/lead/sensor는 대상 자체가 아니다.
4. manager 정리 직전 pool을 기록한다. 공식 manager의 기본 차량·시나리오 정리 **시도가 종료된 후**, `finally`에서 별도 등록핸들을 처리한다. manager가 일반 예외를 내도 기존 실패를 유지하면서 소유핸들 정리를 시도한다. 서버 timeout이면 추가 Actor RPC 없이 실패로 보존한다.
5. 세션/World 일치와 중복소유 여부를 다시 확인한다. `is_alive=false`는 ALREADY_REMOVED로 기록하고 destroy하지 않는다. 나머지는 destroy START→RETURN 또는 FAIL을 기록한다. 모든 처리 시작 전에 한 번만 수행한다는 guard를 설정해 재호출이나 API 실패 후에도 자동으로 destroy를 반복하지 않는다.
6. destroy가 true를 반환해도 최종제거는 `PENDING_WORLD_READBACK`이다. 기존 `restore_world`의 전체 신규Actor 목록 검사와 `finalize_result`를 그대로 사용한다. 신규Actor가 하나라도 남거나 destroy/소유권/기록 오류가 있으면 전체 성공 불가다. World 변경·소유권 불명확한 경우 무리하게 삭제하지 않는다.

정상 SR 경로에서 manager가 먼저 cleanup을 호출하거나, 예외 종료에서 프로젝트 `_cleanup`이 호출하더라도 manager guard와 friction guard가 중복작업을 막는다. 기존 프로젝트센서/워커→SR차량·시나리오→최종World복원 책임은 유지한다. ID116 하드코딩, 모든static삭제, 전체World삭제, 추가tick/sleep, 잔존검사 완화는 없다.

### 3. 변경 전후와 검증

| 사례 | 이전 | 이번 오프라인 확인 |
|---|---|---|
| 공식 직접생성 마찰 Actor | 관측로그만 기록, 별도 owner 없음 | 확인된 실제 반환핸들 등록·정확히1회 destroy |
| 미생성/None/생성예외 | 등록 없음 | 등록·불필요destroy 없음 |
| 동일 cleanup 재호출 | manager 단일호출 | manager/마찰핸들 모두 단일처리 |
| 기존/다른소유/불명Actor | 임의삭제 금지 | 계속 금지, 신규불명객체 잔존 시 FAIL |
| destroy false/예외 | 별도마찰destroy 없음 | 실패 기록·자동재시도 없음·전체PASS 차단 |
| destroy true이나 World잔존 | 전체잔존검사 FAIL | 그대로 FAIL |
| 이미 제거됨 | 명시처리 없음 | ALREADY_REMOVED, destroy0; 최종목록 별도확인 |
| 세션/World/경로 불일치 | 자동소유 없음 | 자동등록/삭제 차단·근거기록 |
| manager 일반예외/timeout | 기존오류 유지 | 일반예외시 finally정리, timeout시 추가RPC차단 |

**최종25 PASS / FAIL0 / ERROR0 / SKIP0 / exit0 = 신규18 + 직접관련7.** Runner load→binding→공식메서드spawn→manager hook→단일destroy까지 대역으로 연결했다. 기존 미확인Actor잔존 판정, World별초기ID비교, 기록실패시핸들보존, worker-before-manager, manager단일정리/timeout 후RPC차단, 기존코어전달 경계도 통과했다. 기존 전체 프로젝트 회귀는 실행하지 않았다.

검사 실행: Windows 기존 `D:/CARLA/client-check/Scripts/python.exe -X utf8 -B -m unittest -v`에 신규 모듈과 관련7개 메서드를 지정했다. PYTHONPATH=src;tests, TEMP/TMP는 이번프로세스의 프로젝트내 resume-15/tmp만 사용했다. 전역환경 변경0.

최초 `tests-first.log`:34개 중 ERROR15(대역 Location의 x/y/z 누락); RuntimeTests 클래스를 직접 import해 기존17개도 수집된 것을 모듈참조로 바꿨다. 대역수정 후 신규17PASS(`tests-second.log`). 연결검사 추가시 `tests-related.log`25개/ERROR4(대역API의 __file__ 누락1, 선택 검사명 오류3)를 수정했다. 기존 기준이나 실제 구현을 완화하지 않고 최종25PASS(`tests-final.log`). 최초 실패로그 모두 보존한다.

### 4. 미검증과 다음 단일 실제 진단 조건

실제 CARLA 서버/Client/RPC/시나리오/추론/UAC/주행은 **모두0/NOT_RUN**이다. 실제 destroy의 반환시간·실제Actor소멸·World잔존0·성공후서버/Windows복원은 이번 코드로 확인하지 못했다. 대역의 제거를 actual PASS로 표현하지 않는다.

새 사용자 실행지시·새Run/승인/예산, 기존 Windows 준비/원복 및 실제사전검사 통과 후 **M4Town02 같은World BRAKE_ONLY 1회**를 검토한다. warmup0/추론2초/기존ActorPreparation·센서·안전조건 그대로, REGISTERED(정확한새ID/type/World)→공식manager cleanup→해당핸들destroy 단1회→독립최종신규Actor0을 확인한다. 미등록/식별불일치/destroy실패/잔존이면 실패를 유지하고 임의 재시도·기준완화하지 않는다. settings/weather/view와 Actor복원·서버exit·Windows원복도 각각 확인해야 한다. 이번에는 승인분기 추가나 실제 실행하지 않았다.

재개14 NOT_PASSED, 정상FOLLOW NOT_RUN/M4미완료, 재개12timeout 및 재개06/08 Unreal근본원인OPEN 유지. V1 원문·V2/보고서 과거바이트·기존미커밋·actual/충돌덤프 보존. 근거 `results/analysis/2026-10-12-m4-system-integration/resume-15/`의 before/runtime-change.diff/검사로그/preservation-check.json. Git commit/push·Notion0.

---

## 2026-10-13 — M4 재개14: 첫 live RGB 성공 / 마찰 Actor 정리 누락 실측 확인

**질문1 — 첫 실제 RGB는 어디까지 진행했고 어디에서 초과됐는가?** 이번에는 요청 수신→RGB 변환→`model.predict()`→CUDA sync→결과 송신→부모 검증까지 모두 성공했다. 기존 2초 안에 반환됐으므로 **초과 단계 없음/timeout 미재현**이다. 재개12의 지연 내부 원인은 여전히 UNKNOWN이고 워밍업 생략의 인과·장애 해결을 선언하지 않는다.

**질문2 — 잔존 Actor의 실제 정체와 누락된 책임은?** 이번 Run의 Actor116은 `static.trigger.friction`이다. 공식 `srunner/scenariomanager/scenarioatomics/atomic_behaviors.py:309`, `ChangeRoadFriction.update()`의 생성호출과 반환116/타입, 관리 pool 미등록, 최종잔존116/타입이 직접 연결됐다. 생성 핸들을 보관·Provider에 등록하지 않아 정리 책임이 빠진 경로다. 이전 Run의 116과 같은 숫자라는 이유로 역사적 정체를 확정하지 않는다.

### 실행과 전체 판정

새 Run **m4sr-20261013-town02-brake-only-14**, 서버시작1/PID15728, BRAKE_ONLY1, warmup0/live추론1, 양의throttle0/정상FOLLOW0/재시도0. **전체 NOT_PASSED**: 실제 runtime `FAILED_OR_INCOMPLETE`/exit1의 오류는 `ALL_NEW_ACTOR_CLEANUP_NOT_PASSED` 하나다. 서버와 Windows 원복은 정상이며 이 실패를 PASS로 덮어쓰지 않는다.

### 첫 RGB 실제 타임라인

시각은 2026-10-13 UTC이며 한국시각은 +9시간이다. parent PID388, worker PID420, session은 위 Run, request1/frame119734(센서119, sim270.476018626s). 공통 ID와 입력 SHA256 `6b34875a661aae80caa9654449c4732ccbe7fb2e74ffbb4dcb27743c8aa23c3a`가 송·수신·응답에 일치한다.

| 단계 | 실제 UTC | 근거/같은 프로세스 내 측정 |
|---|---|---|
| 워커 생성 요청/반환 | 13:02:44.718634 / .726702 | parent 기록, worker420 |
| 모델 import | 13:02:44.988513→52.424179 | worker7.435671s |
| 모델 load | 13:02:53.352828→56.678017 | worker3.325191s; 기존 CUDA준비 포함 |
| 부모 READY | 13:02:56.694891 | 로딩완료/predict0회, 실제센서준비 아님 |
| 실제RGB callback | parent monotonic26.233078620s | frame119734, callback UTC 없음; 부모 요청까지46.676288ms |
| 부모 요청준비/2초 deadline | 13:02:58.884591 / .888507 | deadline은 parent monotonic28.282020758s |
| IPC 쓰기 반환 | 13:02:58.902254 | deadline측정 시작부터15.395249ms |
| 워커 header/payload/요청완료 | 13:02:58.895587 / .903753 / .906217 | 동일 request1/frame/hash |
| 추론 시작 | 13:02:58.908662 | 실제 이번 RGB 입력 |
| RGB 변환 | 13:02:58.911113→.913788 | worker2.674877ms |
| model.predict | 13:02:58.916603→13:03:00.241825 | worker1.325228350s |
| 기존 CUDA synchronize | 13:03:00.244705→.247506 | worker2.800163ms |
| 추론 반환 | 13:03:00.250320 | START→RETURN1.341660489s, 성공 |
| 결과 직렬화·쓰기 완료 | 13:03:00.256629 / .262133 | RESULT request1 |
| 부모 pipe/queue/검증 | 13:03:00.269547 / .271865 / .275514 | 저장 parent_elapsed1.385971495s, 검증로그시 deadline여유0.611351338s |
| 부모 EOF/worker EOF | 13:03:00.419562 / .420469 | 협조적 종료 요청·수신 |
| 부모 wait 반환 | 13:03:01.791792 | worker exit0, kill0/forced=false |

worker 응답에 기록한 elapsed1.344162798s와 단계 START→RETURN1.341660489s는 측정 경계가 조금 다르므로 혼동하지 않는다. 모델 predict 구간이 이번 응답시간의 대부분이지만 GPU kernel만 분리한 시간이 아니다. 단계 로그 비용도 포함한다. **프로세스 사이 monotonic를 직접 빼지 않았다.** READY→부모요청2.189703251s에는 Actor/센서 준비가 들어가며 추론 지연으로 세지 않는다. 과거 재개12의 2초 초과 구간은 당시 세부계측이 없고 이번 미재현이므로 여전히 확정 불가다.

실제 worker RESULT와 4-origin readiness까지 PASS. GNSS117/IMU118/RGB119/Radar120 각2 callback(119733/119734), Radar60/67점 수신. 이는 기존 수신·origin·front producer 계약의 성공이며, 전체 물리 센서값·주행 안전·FOLLOW 성공을 뜻하지 않는다. raw IMU 가속도와 Radar 첫 프레임 속도에 큰 값이 그대로 기록되어 있다. 이번 진단에서 물리적 의미나 원인은 분석·확정하지 않았으며 정상값으로 정정하지 않았다.

### Actor 소유권과 정리

- 초기 Actor111개. Ego112/lead113은 공식SR Provider pool에 등록; 프로젝트 충돌센서114/115와 GNSS/IMU/RGB/Radar117~120은 프로젝트 소유. friction116은 공식SR 직접 spawn으로 생성됐다.
- friction 생성 반환 UTC13:02:57.374088, frame119706/sim269.076018605s, World343718626765867280. 이것은 **spawn 반환 후 관측 snapshot**이며 엔진 내부 정확한 생성시각으로 주장하지 않는다. 호출파일·함수·클래스·반환ID/type은 실제 계측이다. friction 기본1.0은 고정 XOSC/공식 파서의 코드 근거이며 이번 spawn 로그에 attribute readback이 별도로 있지는 않다.
- 생성 직후 pool `[112,113]`; cleanup직전 UTC13:03:00.298512 typed pool도 MKZ2020 두 대뿐. 공식 manager cleanup START13:03:00.301791→RETURN13:03:01.830075, 이후 runner cleanup도 반환했다. 공식 pinned 코드에서 manager→scenario.terminate→Provider cleanup이 연결된다. **개별 ChangeRoadFriction terminate 시각은 별도 기록하지 않아 NOT_RECORDED**다. inherited terminate는 로그만 남기며 별도 핸들 정리를 하지 않는 코드가 확인된다.
- 프로젝트 stop/destroy·worker EOF 종료 완료, SR 차량정리 완료. 중간 차량2/센서6은 `PENDING_FINAL_READBACK`으로 남기고 최종 vehicle/walker/sensor0과 구분한다. 최종 전체112개 중 신규잔존은 **[116:static.trigger.friction]** 한 개다. 자동삭제0이며 전체신규Actor정리FAIL. 개별116 destroy 요청/반환은 **NOT_RUN**이다.
- 따라서 `world_restoration.ok=true`와 기존 `actor_cleanup_status=FINAL_EMPTY`는 settings/weather/view 및 기존 vehicle/walker/sensor 범주를 가리킨다. 새 `all_new_actor_cleanup.status=FAIL`이 전체 판정을 막았으며 **모든 Actor 복원 PASS가 아니다**.

### 안정화·무가속·복원

ActorPreparation frame119706/sim269.076018605→119732/sim270.376018625, **1.30s** 내 READY. 119712부터 두차량3D≤0.2m/s **연속1.00s**; 기준/제한2초 변경0. 기존 명령경계 fullbrake API반환31회, 실제제어 readback29회 모두 throttle0/brake1; 추가 초기 spawn hook brake는 별도경로이며 이31에 합산하지 않는다. normal_frames29는 루프 표본수이고 정상FOLLOW 프레임수가 아니다.

| 확인 | 실제 결과 |
|---|---|
| 초기지도 / World A~E | Carla/Maps/Town02 / 모두343718626765867280 |
| 공급한 SR·프로젝트Client load/reload | 시도0·전달0; 복원load0 |
| 차량 안정화 / 실제센서준비 | PASS / PASS |
| 프로젝트센서·워커 / SR차량 | 최종정리PASS / 최종정리PASS |
| 모든 신규Actor 잔존0 | FAIL: friction116 하나 |
| settings/weather/view RPC readback | PASS, settings/weather 일치, 위치·각오차0, 동일World |
| 서버 종료 | exit0, 강제종료false, supervisor0, runner1/상위1 |
| 충돌/프로세스·포트 | 이번충돌관측없음, Application관련이벤트0/WER덤프0, 관련프로세스·포트0 |
| Windows | Apply1/Restore1 각각exit0, 두규칙 Active/Persistent 원래Any/DeferToUser, 앱WER키없음 독립readback PASS |

이번 정상 서버종료는 재개06/08 Unreal 충돌 근본원인 해결 증명이 아니다. 미니덤프 부재만으로 무충돌을 판정한 것이 아니라 소유 서버exit0/비강제종료와 로그를 함께 사용했다.

### 이번 변경·검사·보존 및 다음 하나

실행 전 `scenario_runtime.py`/`invoke_m4_scenario_session.ps1`에 새승인·Run/예산 바인딩, `PacedWorld.spawn_actor`의 반환후frame/time·pool목록 및 `cleanup_manager_once`의 typed pool기록/기록실패시정리계속, `scenario_detector_process._trace`의 session_id를 최소추가했다. 공식SR/worker모델/코어/센서/2초/PI/안전/ActorPreparation 수정0. 준비복사본은 새Run 영수증만 생성하며 과거 승인/PID/예산 재사용0.

실행 전 관련 unittest5 PASS(exit0), 추가2개 대역PASS, Python·PowerShell 승인/범위/실패차단 검사PASS. 추가대역 최초 호출에서 PYTHONPATH 누락으로 ModuleNotFoundError가 났고 실행환경만 고친 뒤 통과했다(`check-invocation-error.txt` 보존); UAC/실제실험 재시도가 아니다. 실행후 검증은 저장 원본 간 정합성 assertion만 수행했다. 전체회귀0.

다음 작업 하나는 **프로젝트 `src/autonomy/adapters/scenario_runtime.py`의 `PacedWorld.spawn_actor`와 `cleanup_manager_once` 경계에서 이번 공식 ChangeRoadFriction 호출로 생긴 정확한 핸들의 등록·단일 정리 책임을 추가하고 오프라인 확인**하는 것이다. 공식SR 파일 수정, 무차별 static삭제, 숫자116 하드코딩은 피한다. **이번에는 구현하지 않았으며 후속 지시가 필요하다.** RGB timeout은 재현되지 않은 OPEN항목으로 유지하고 warmup조건비교/timeout변경/추가실행0으로 종료한다.

증거: `results/m4/m4sr-20261013-town02-brake-only-14/`의 worker/parent-stages·worker-stages·requests, lifecycle-stages, sensor원본, result/world-restoration, 같은Run-checks/-server. 파생: `results/analysis/2026-10-12-m4-system-integration/resume-14/actual-assessment.json`, `actual-evidence-sha256.json`(127파일), UAC/원복영수증, 실행전검사/보존대조. V1/과거V2/실패원본·덤프/기존미커밋·공식SR pin 보존. 정상FOLLOW NOT_RUN/M4미완료/재개06·08·12 NOT_PASSED/Unreal원인OPEN. Git commit/push·Notion0.

---

## 2026-10-13 — M4 재개13: 첫 RGB timeout·워커 강제 종료·Actor116 오프라인 분석

**첫 RGB 지연 원인 UNKNOWN, 부모의 즉시 워커 kill 경로 CONFIRMED, Actor116의 실제 타입·생성자·정리 책임 UNKNOWN.** 이번은 저장 근거 분석·최소 계측/판정 수정·오프라인 검사만 수행했다. CARLA 서버/Client/RPC/실제 추론/주행/UAC/Windows 설정 변경 0회. 재개12의 제한된 PASS와 전체 NOT_PASSED, 정상 FOLLOW NOT_RUN, M4 미완료, Unreal 충돌 근본 원인 OPEN을 유지한다.

### 1. 최초 RGB timeout: 확인된 경로와 기록 한계

재개12 `worker/cleanup.json`은 `TimeoutError:WORKER_RESPONSE_TIMEOUT`이다. 기존 `_exchange()` 순서상 RGB 전체 write/flush가 반환된 뒤 응답 대기에서 제한을 넘었다. **WRITE_TIMEOUT은 아니지만 IPC 시간이 짧았다는 뜻은 아니다.** 부모가 2초 안에 응답을 확보하지 못했음을 입증하며, 모델 연산 자체가 2초 이상 걸렸다는 측정값은 없다.

`load_backend()`는 가중치 검증, 모델 생성, CUDA 배치/eval, `torch.cuda.synchronize()`, 입력 어댑터 생성 후 READY를 반환한다. 이때 **predict 호출은 0회**다. 따라서 모델 로딩 완료는 확인되지만 첫 실제 추론 준비 완료는 미검증이다. 모델 로딩 미완료라고 표현하지 않는다. 최초 실행의 지연 초기화·전처리·추론·결과 변환/전송 중 어디에 시간이 소요됐는지는 UNKNOWN이다.

| 단계 | 재개12 저장 근거 | 판정/한계 |
|---|---|---|
| 워커 생성 | invocation의 실제 Python/인자, cleanup PID420 | 생성 시각 미기록 |
| 모델 로딩 | stderr 로컬시각 21:09:07, 21:09:09 가중치 메시지 | 단계별 완료시간 미기록; 로그 자체에 시간대 없음 |
| READY | requests.jsonl의 실제 READY·환경·모델 식별값 | UTC/monotonic 미기록; 첫 추론 완료 아님 |
| 첫 RGB callback | 실제 frame118850, sim271.147660930; producer=EGO_INITIALIZING | 아직 추론 요청 아님 |
| 추론 대상 RGB callback | frame118851, sim271.197660930; RGB119, monotonic_ns26741256175 | 실제 저장 관측 |
| 요청 식별·송신 | 첫 detect, warmup0; request ID는 코드상1 | ID1은 코드 재구성값이며 실제 요청 로그에는 없음. 직렬화/송신 시간 미기록 |
| worker 수신·추론 시작/완료·응답 | 21:09:13 모델 미최적화 경고, 성공 RESULT0 | 경고를 GPU 실행 시작·완료 시각으로 취급하지 않음. 수신·연산·응답 단계 시간 UNKNOWN |
| 2초 응답 제한 | 기존 response_timeout_s=2.0; WORKER_RESPONSE_TIMEOUT | 정확한 deadline/kill 시각 미기록 |
| 최초 센서 정리 | COLLISION_STOP:115 STARTED UTC12:09:15.958622, monotonic_ns29040222109 | 위 RGB callback부터 **2.298965934s**; 전체 구간이며 순수 추론시간 아님 |
| 이후 close 재호출 | RESOURCE_CLOSE:ScenarioDetectorProcess UTC12:09:16.035190→.038372; PROJECT_WORKER_CLOSE .122962→.126954 | 이미 closed인 객체의 재호출. 이 구간을 최초 kill 시각으로 해석하지 않음 |

`ScenarioSession.step()`은 `lease.read()`의 실시간 추론 성공 이후에 4-origin readiness gate를 호출한다. frame118851에서 read가 예외를 내므로 최종 gate/readiness는 완료되지 않았다. callback 수신과 센서 준비 성공은 다르다.

### 2. 재개08 대조

| 항목 | 재개08 | 재개12 |
|---|---|---|
| 모델·환경 | RFDETRNano384 FP32 eager, 동일 weights/metadata | READY의 numpy/torch/rfdetr/Python/GPU 문자열까지 동일 |
| 준비 순서 | 워커 준비·저장 RGB warmup 후 시나리오 준비 | 실제 초기 Town02 확인 후 워커 준비, 저장 warmup 없음 |
| warmup | 요청1, 저장 frame5435, 10회 합계 worker3.088666s / 왕복3.111691s | NOT_RUN |
| 첫 live | 요청2, frame55118, worker37.663910ms / 왕복66.812812ms | 코드상 요청1, frame118851, 2초 응답 timeout |
| 정상 종료 | EOF 종료, exit0/forced=false | 부모 kill, exit-9/forced=true |

warmup 10회 **합계**만 있으며 첫 회차 시간은 없다. 성공한 이후37.66ms를 첫 회차에 적용하거나 10회 합계를 첫 회차 지연으로 대체하지 않는다. warmup 생략에 따른 최초 실행 비용은 가능한 가설이나 비교 두 건만으로 인과관계를 확정할 수 없다. 초기 지도/준비 순서도 다르다. **warmup 복구·timeout 연장·FP16/모델 최적화는 이번에 하지 않았다.**

### 3. exit-9: 확인된 부모 종료 정책

기존 `_exchange()`가 timeout을 failure로 고정하고 `close()`를 호출한다. `close()`는 failure가 있고 워커가 살아 있으면 **stdin EOF보다 먼저 process.kill()** 한다. 당시 forced=true/-9와 정확히 일치한다. 취소 메시지/협조적 종료 요청/유예 대기는 이 분기에서 수행되지 않았다. 이후3초 wait는 이미 kill한 프로세스 회수용이다. 워커가 종료 요청을 거부했거나 CUDA가 영구 정지했다는 증거가 아니다.

정상 close는 stdin EOF→최대3초 wait, 종료하지 않으면 kill→최대3초 회수다. 이 정책과 failure 즉시 kill은 그대로 유지했다. live 실패 반환 경로에 새 유예 대기를 넣으면 바깥 emergency_stop 전달까지 늦출 수 있으므로 이번에 협조적 재시도를 추가하지 않았다. 종료 요청 방식·대기 제한·kill 이유·실제 반환코드를 새 로그로 구분한다. **강제 종료는 정상 정리 PASS가 아니다.**

### 4. Actor116: 실제 식별과 공식 코드 문제를 분리

재개12 최초 전체 Actor111개(ID1–111), 최종 전체목록에 새 ID116만 잔존했다. 중간/최종 readback에는 ID만 있고 type/생성 stack/등록 소유권 기록이 없다. vehicle/walker/sensor 최종0이지만 모든 신규 Actor0은 FAIL이다. **116의 실제 타입·생성자·정리 책임은 UNKNOWN**을 유지한다. 다른 run의 동일 숫자는 사용하지 않았다.

공식 SR commit `94ff3b8af752bad2b9d464ad5105868906aa34c0`에서 다음은 CONFIRMED다.

- 이 XOSC에는 EnvironmentAction/RoadCondition이 없다. 그래도 `OpenScenario._create_environment_behavior()`가 `ChangeRoadFriction`을 만들며 `OpenScenarioParser.get_friction_from_env_action()`은 기본값1.0을 반환한다.
- `ChangeRoadFriction.update()`는 `World.spawn_actor(static.trigger.friction, …)`를 직접 호출하고 반환 핸들을 보관하거나 Provider pool에 등록하지 않는다. 액션 자체에 teardown이 없고 부모 `AtomicBehavior.terminate()`는 로그만 남긴다.
- `ScenarioManager.cleanup()`→`scenario.terminate()`→`CarlaDataProvider.cleanup()`에서 Provider는 `_carla_actor_pool`의 Actor만 destroy batch에 넣는다. BasicScenario의 other_actors 정리와 Runner의 Ego 정리도 이 마찰 Actor를 직접 소유하지 않는다.
- 해당 공식 update 메서드를 **CARLA 없는 대역**에서 실행하면 마찰 Actor를 하나 만들지만 pool은 빈 상태다. 코드상 정리 등록 누락은 확인됐다. 하지만 역사적116과의 직접 대응은 **LIKELY 가설**이다.

따라서 이번에는 자동 destroy를 추가하지 않았다. 다음 계측에서 실제 생성 호출부/반환 ID/타입이 일치하면, 공식 파일을 바꾸지 않는 프로젝트 실행 경계에서 **그 호출로 생성된 핸들만 등록해 한 번 정리**하는 후속 변경을 검토한다. 이번에는 미확인 ID116 삭제나 모든 static.* 삭제를 하지 않는다.

### 5. 최소 변경

| 파일·함수 | 변경 |
|---|---|
| `src/autonomy/adapters/scenario_detector_process.py`: `read_request`, `__init__`, `_exchange`, `_read_responses`, `close` | 별도 parent-stages 기록: 생성, 요청 origin/ID/hash, 직렬화/쓰기, 원래2초 deadline, 응답 pipe/queue, 검증, 실패, EOF/wait/kill/회수. failure 즉시 kill 및 정상3초 대기 불변 |
| `scripts/scenario_detector_worker.py`: `main`, `load_backend` | 별도 worker-stages 기록: import/load/READY, 헤더·payload, RGB 변환, predict/기존 CUDA sync, 추론·직렬화·응답. READY에 MODEL_LOADED_FIRST_INFERENCE_NOT_RUN/실제 readiness 미검증 명시 |
| `src/autonomy/adapters/scenario_lifecycle.py`: `LifecycleJournal`, `actor_removal_readback`, `restore_world` | 기존 기록기 재사용, IPC 기록은 flush만/기존 lifecycle fsync 유지. 최종 타입 추가, 같은 World 초기 전체ID와 비교한 `all_new_actor_cleanup` 독립 판정. 미확인 객체 자동삭제0 |
| `src/autonomy/adapters/scenario_runtime.py`: `PacedWorld.spawn_actor`, `execute`, `finalize_result` | 실제 spawn 호출 파일/함수/클래스·반환ID/타입 기록. 신규Actor잔존/증거없음이면 전체 성공 차단. settings/weather/view 복원과 전체Actor 정리를 별도 판정 |
| `tests/test_scenario_resume13.py`, 기존 runtime/resume07 테스트 대역 | 신규10검사, 기존 대역에 전체목록 영수증/type_id 제공. 기존 안전·timeout·정리 기준 완화 없음 |

진단 로그는 stdout 프로토콜/응답 큐에 섞지 않는다. UTC/monotonic/PID/request ID로 연결하며 새 GPU 동기화·tick은 추가하지 않았다. 기록 비용은 실제 timeout/왕복 측정 안에 포함되고 기존 숫자와 동일한 측정 비용이라고 주장하지 않는다. flush-only 로그는 OS 장애 시 마지막 행 보존을 보장하지 않는다. 부모 기록 실패가 kill을 막거나 spawn 기록 실패가 반환 핸들을 유실시키지 않도록 처리하며, 기록 실패는 별도 오류로 남겨 전체 성공을 차단한다.

### 6. 검사와 보존

**최종 관련44 PASS / FAIL0 / ERROR0 / SKIP0, exit0**: 신규10 + 기존 관련34. 실제 Windows Python subprocess/pipe와 비활성 대역을 사용한 오프라인 IPC이며 CARLA/RF-DETR 실제 실행이 아니다. 모델 초기화 실패→READY 미발행, READY와 live 구분, warmup이 live origin/readiness를 만들지 않음, 실제2초 timeout 유지, 실패 즉시 kill과 정상 EOF/3초 fallback, 기록장애 시 자원 정리, 공식 friction spawn의 미등록, unknown 자동삭제0/잔존FAIL, 기존 단일정리·무가속·동일World 보호를 확인했다.

첫 실행42검사는 errors18/exit1이었다(서브테스트 및 teardown 오류 포함). 신규 close 기록의 자식 `pid`가 공통 기록의 부모 `pid`와 충돌한 TypeError가 원인이고, 후속 파일 핸들 정리 오류가 동반됐다. cleanup을 별도 하위 객체에 저장하도록 수정 후42 PASS. 이후 기록 IO 오류가 정리를 막지 않는 보호2검사 추가, 관련44 PASS. 최초 로그 `tests-first.log`와 후속 `tests-final.log`, `tests-final-44.log` 모두 보존한다. 기존 actual 실패를 고친 결과로 소급하지 않는다.

파생 근거는 `results/analysis/2026-10-12-m4-system-integration/resume-13/`의 `saved-evidence-analysis.json`, `analyze_saved.py`, before/보존 대조 및 검사 로그다. 재개12 source manifest와 작업 전 관련4소스 SHA가 모두 일치함을 확인해 당시 종료경로 해석에 사용했다. V1/과거V2/기존보고서 원문·실험/덤프·미커밋 유지, official SR 변경0, commit/push/Notion0.

### 7. 다음 단일 진단의 선행조건

새 사용자 지시 전 실제 실행하지 않는다. 새 Run/승인/정식 환경 준비가 필요하며 M4Town02·동일World·BRAKE_ONLY·단일tick·2초응답·기존 센서/ActorPreparation 기준을 유지한다. 먼저 새 부모/워커 단계 로그의 생성·쓰기 가능 여부와 공식SR pin을 확인하고, warmup은 자동 복구하지 않는다. 다음 무가속 진단은 **원인 분리용 계측**이며 장애 해결을 전제한 성공 시험이 아니다.

첫 live frame의 request/deadline→worker predict/응답→parent 수신과, 실제 friction spawn 호출·반환타입/ID→Provider 정리→최종 전체목록을 같은 run에서 연결한다. 미확인 Actor 자동삭제는 계속 차단한다. timeout/잔존/강제종료는 그대로 FAIL이고 FOLLOW를 열지 않는다. 실제 warmup 효과, 최초 CUDA/전처리/추론/IPC 지연 배분, Actor116의 역사적 정체, 새 계측의 실제 오버헤드 및 Unreal 근본원인은 미확정이다.

---

## 2026-10-13 — M4 재개12: 종료코드 수정·동일 Town02 World 복원 PASS / 센서 준비·전체 Actor 정리 미완료

**PowerShell 종료코드 오류는 해결했고 실제 Town02의 동일 World와 차량 안정화·설정 복원·서버 정상 종료를 확인했다. 그러나 센서 준비 실패와 추가 Actor 잔존 때문에 전체 진단은 NOT_PASSED다.** 정상 FOLLOW는 실행하지 않았다.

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

---

## 2026-10-13 — M4 재개11: UAC Apply·Restore PASS / 실행 보조 종료코드 전달 오류 / CARLA NOT_RUN

**UAC Apply 승인은 통과했다. 그러나 실제 초기 Town02에서 동일 World 유지·Actor 정리·설정 복원·서버 정상 종료까지 확인하지 못했다. CARLA 진단 전체 NOT_RUN이다.**

### 1. 이번 실행과 독립 판정

새 Run `m4sr-20261013-town02-brake-only-11`, 새 승인 `m4-resume11`. 현재 사용자 지시의 범위 요약을 별도 기록하고, 기존 helper 구현만 재사용했다. 과거 승인 파일·영수증·PID·예산은 사용하지 않았다. 사용자 요청 문구를 알린 직후 정식 RunAs/UAC를1회 호출했고 추가 채팅 준비 답변을 요구하지 않았다.

| 항목 | 실제 근거 / 판정 |
|---|---|
| UAC Apply | 20:50:54 KST 요청 → 20:51:14 완료, EXIT_OBSERVED/exit0, PASS |
| 준비 설정 | 기존2규칙 Block·승인주소/포트, 앱별WER 적용 및 내부 readback PASS; 상위 독립 적용검사 진입 전 오류 |
| 상위 실행 | exit1, `$LASTEXITCODE` 미정의 StrictMode 오류 |
| 서버 시작 / Client·RPC | 0회 / 0회 |
| 초기 실제 지도 / A~E World ID | NOT_RUN / 모두 미측정 |
| load_world/reload_world | 호출0: Runtime 미진입이며 동일 World 검증이 아님 |
| ActorPreparation / 실제 GNSS·IMU·RGB·Radar / RF-DETR | 모두 NOT_RUN |
| 양의 throttle / 정상 FOLLOW | 0회 / NOT_RUN |
| 중간 Actor 경고 / 최종 Actor 수 | NOT_RUN / 미측정 |
| World settings/weather/view 복원 비교 | NOT_RUN |
| 서버 정상 종료 / exit code / 이번 충돌 | NOT_RUN / 없음 / 서버 미실행 |
| UAC Restore | 20:51:14 요청 → 20:51:30 완료, EXIT_OBSERVED/exit0, PASS |
| Windows 독립 원복 확인 | 20:52:20 KST PASS, 방화벽 양 저장소·WER 확인 |
| 사후 CARLA 프로세스·관련TCP/UDP 포트 | 모두0; World 복원 성공 근거로 사용하지 않음 |
| 다음 정상 FOLLOW 준비 | NOT_READY: 동일 World 무가속 actual 진단 필요 |

시간은 2026-10-13 KST이며 원본에는 UTC가 있다. Apply1/Restore1 외 UAC 재요청0, 서버 자동재시도0. `diagnostics-settings/applied.json`과 관리자 `admin-apply-result.json`에 실제 적용 성공이 있고, `restored.json`/`admin-restore-result.json` 및 별도 `restored-readback.json`이 원복 성공을 입증한다. 새 실행 폴더·최종 approval·서버 예산 파일 없음. 이번 새 덤프폴더 `D:/CARLA/diagnostics/dumps/m4sr-20261013-town02-brake-only-11`의 쓰기확인 파일은 유지한다.

### 2. 실제 오류 원인과 최소 조치

원인 확인: 재사용한 `invoke-admin.ps1`은 관리자 자식의 `ExitCode=0`을 JSON에 저장했지만 성공 경로에서 명시적으로 `exit 0` 하지 않고 반환한다. `run-once.ps1`은 StrictMode 상태에서 이를 호출한 직후 `$applyExit=$LASTEXITCODE`를 수행한다. `Start-Process` 자식의 종료코드는 `$p.ExitCode`에 있으며 부모 PowerShell의 `$LASTEXITCODE`를 자동 설정하지 않는다. 새 프로세스에서 그 변수가 없으므로 서버 진입 전에 예외가 발생했다. finally에서 실제 Restore는 성공했지만 같은 읽기 오류가 반복되어 상위 RestoreExit도 null로 남았다. 이는 원복 실패가 아니며 원본 null 값은 수정하지 않았다.

작은 별도 PowerShell 성공 반환 대역으로 **원본 오류 재현 PASS / 명시적 exit0 추가 시 성공 전달 PASS**를 확인했다. UAC·서버·시스템 변경 없는 격리 검사이며 새 CARLA 검증이 아니다. 원본 실행 helper와 run-once는 그대로 보존했다. 다음 실행 helper의 마지막 성공 경로에 `exit 0` 한 줄을 추가하는 것이 최소 수정안이다. 이번 실제 예산을 재개하거나 Apply를 재요청하지 않았다. `reproduce_exit_contract.ps1`, `exit-fixture/`, `exit-contract-reproduction.log` 참조.

이번 source 변경은 새 승인 식별값 연결뿐이다: `scenario_runtime.py`의 validate_approval 및 기존 same-world 경로에 `m4-resume11`/새 Run을 연결했고, `invoke_m4_scenario_session.ps1`에 새 정확한 scope/Run 검사 및 resume-11 독립 예산을 연결했다. 지도변경 차단·World 기록·BRAKE_ONLY·ActorPreparation·센서·Baseline/PI·Launcher 기본값·수치/판정은 불변이다. 변경한 승인 분기만 Python 및 PowerShell로 검사하고(준비미완료/이전Run/Legacy/FOLLOW/예산증대/양의throttle 거부), 구문 검사 PASS. 재개10의 관련5PASS와 재개09 검사 근거를 재사용했으며 전체 회귀와 저장RGB 워밍업0.

실제 orchestration은 `resume-11/run-once.ps1` 1회/exit1, UAC child는 기존 `scripts/prepare_m4_diagnostics.ps1 -Action Apply` 및 `-Action Restore`(새 RecordDirectory/Run/ApprovalId, `-UserApproved`) 각각1회/exit0. 사후 독립 명령은 `resume-11/readback.ps1 -Mode Restored`와 OS 읽기 조회이며 exit0. 새 실제 실행 호출은 하지 않았다.

### 3. 보존·현재 상태·다음 작업

재개10에서 사용자가 직접 취소했거나 권한창이 표시되지 않았다고 단정하지 않는다. OS 오류 문구만 확인됐으며 사용자가 창을 놓쳤을 가능성도 미확정이다. 이번에는 실제 관리자 작업이 수행됐으므로 UAC 통과가 확인됐지만 모든 원격접속/UAC 방식의 호환성을 확인한 것은 아니다.

기존 재개06/08 NOT_PASSED·World복원 NOT_VERIFIED, Unreal 유발원인 OPEN 유지. 정상 FOLLOW NOT_RUN, M4전체 미완료, 기존 DDS PASS·속도제어 PAUSED·C1~C3 FAIL/C4actual미검증·환경B 실행차단 유지. 새 서버 충돌·Radar 기능 실패로 해석하지 않는다.

V1 519340bytes/SHA256 `fc18118726a656bd3100cb5d3694be8b72ca5ba8fceceba1870f64bc0a0fde94`, Git HEAD `1a41596742b8e3f911b3768eb3d0894581fc3fce` 및 기존 미커밋·과거 실제 원본/덤프를 보존한다. V2/상태/보고서 상단 추가, 개발일지 누적. commit/push/Notion0. 다음 하나는 **검증한 성공 반환 수정을 다음 helper에 적용하고, 새 승인·기록으로 같은 무가속 M4Town02 진단**이다. 이번에는 추가 실행 없이 종료한다.

근거 `results/analysis/2026-10-12-m4-system-integration/resume-11/`: `run-once.log`, `execution-closed.json`, `admin-apply-result.json`, `admin-restore-result.json`, `diagnostics-settings/`, `restored-readback.json`, `os-after-restore.json`, `preparation-assessment.json`, 승인분기 검사·exit 대역 재현 로그, `preservation-check.json`. assessment는 파생 판정이며 존재하지 않는 CARLA result.json을 만들지 않았다.

---

## 2026-10-13 — M4 재개10: UAC 취소로 실제 진단 NOT_RUN

**실제 초기 Town02에서 동일 World 유지·무가속 센서 준비·Actor 정리·설정 복원·서버 종료까지 확인하지 못했다. 전체 actual NOT_RUN이며, 준비 단계 UAC 취소로 중단했다.**

### 실행 경과와 판정

새 계획 Run ID는 `m4sr-20261013-town02-brake-only-10`이다. 재개10 현재 승인문을 별도 보존했고 이전 승인·예산·영수증은 재사용하지 않았다. 2026-10-13 20:32:30 KST(11:32:30Z) 정식 UAC Apply 요청을 했지만 20:34:32 KST에 OS가 `사용자가 작업을 취소했습니다`를 반환했다. 관리자 프로세스 PID/exitcode는 없으며 helper와 상위 orchestration은 exit1이다. CARLA 서버 종료코드와 혼동하지 않는다. 자동 승인 심사 거절이 아니라 Windows UAC/프로세스 시작 오류다. 재요청·우회·서버 시작 없이 종료했다.

| 요구 항목 | 이번 결과 |
|---|---|
| 실제 초기 Town02 / World ID | NOT_RUN / 값 없음 |
| A 최초RPC, B SR초기화, C Actor생성, D 정리, E 복원 ID | 전부 NOT_RUN |
| 지도 load/reload API | 실행0, Runtime 미진입; 동일 World 증거가 아님 |
| ActorPreparation / GNSS·IMU·RGB·Radar / live RF-DETR | 전부 NOT_RUN |
| 정상 FOLLOW / 양의 throttle | 시도0 / 적용0; BRAKE_ONLY actual 검증 아님 |
| 중간 잔존 경고 / 최종 Actor 수 | NOT_RUN / 미측정(0으로 대체하지 않음) |
| 초기 settings/weather/view 복원·비교 | NOT_RUN |
| CARLA 서버 시작 / 정상 종료 / 종료코드 | 0회 / NOT_RUN / 없음 |
| Windows 준비 설정 적용 | FAIL: UAC_OR_LAUNCH_FAILED |
| Windows 기존 상태 유지 | 독립 readback PASS |
| Windows 원복 호출 | NOT_RUN: 적용된 변경 없음 |
| 다음 정상 FOLLOW 준비 가능 여부 | NOT_READY: 실제 동일 World 진단 필요 |

20:37:02 KST 읽기 확인에서 방화벽 두 규칙이 PersistentStore와 ActiveStore 모두 사전 값과 일치했다(주소·포트 Any, EdgeTraversalPolicy DeferToUser 및 다른 필드 포함). WER app key·새 덤프폴더 없음, CARLA/CrashReport 프로세스와 관련 TCP/UDP 포트0. 준비 백업·설정 영수증·최종 approval·실행 예산 및 이번 runtime/checks/server 폴더가 생성되지 않았다. `approval-pending-diagnostics.json`은 diagnostics_ready=false인 계획으로 유지한다. Windows 설정 원복 성공이나 차량 정리 성공으로 승격하지 않는다. 기존 WSL은 주소 확인을 위해 기동했지만 CARLA Client나 서버를 실행하지 않았으며 다른 WSL 작업을 끄지 않았다.

### 실행 전 최소 보완과 핵심 검사

- `scenario_lifecycle.py`: `record_world_boundary`가 실제 서버 World.id, 지도, frame, simulation timestamp를 A~E에 기록·검사한다. `SameWorldClient`가 전달된 공식 SR/프로젝트 Client의 load_world/reload_world/generate_opendrive_world 시도를 저장하고 API 전달 전에 차단한다. 엔진 내부 호출 전체를 감청한다는 뜻은 아니며 실제 경계 ID를 함께 확인해야 한다. `restore_world`는 D/E 비교가 있어야 성공한다.
- `scenario_runtime.py`: 새 `m4-resume10` 승인·명시 M4Town02·BRAKE_ONLY만 허용. A 최초조회 후 Town02/ID gate를 통과해야 워커·시나리오로 진행. 공식 SR 초기화·Ego/lead 생성 후 B/C 기록. 이번 승인에서 금지된 저장 RGB 워밍업은 생략하고 실제 센서 경로는 그대로 둔다.
- `invoke_m4_scenario_session.ps1`: 새 Run/승인과 서버1회 예산을 별도 연결. Legacy 자동 전환·정상 FOLLOW·추가 재시도 없음.
- `tests/test_scenario_resume10.py`: 새4검사 + 기존 최종 BRAKE_ONLY 경계1검사 **5PASS, FAIL0/ERROR0, exit0**. 전체 회귀는 반복하지 않았다. PowerShell 구문과 실제 승인 분기 추출 검사도 PASS. 재개09의 Python17/PS13+26은 기존 근거로 재사용했으며 이번 새 실행 수에 합산하지 않는다.

실제 오프라인 명령: `D:/CARLA/client-check/Scripts/python.exe -X utf8 -B -m unittest -v test_scenario_resume10 test_scenario_resume08.BrakeOnlyTests.test_final_boundary_forces_brake_and_rejects_ready_or_other_writer` (`PYTHONPATH=src;tests`, 임시 경로는 이번 evidence/temp). 실제 준비 명령은 `resume-10/run-once.ps1` → `invoke-admin.ps1 -Action Apply`; UAC 취소 후 supervisor를 호출하지 않았다. 사후 `check-unchanged.ps1`은 읽기 전용이며 exit0. 작은 준비 스크립트는 이번 evidence에 저장했다. 실행 조건/코어/PI/센서/안정화/평가기준은 변경하지 않았다.

### 보존과 다음 경계

이 결과는 새 CARLA 충돌이나 Radar/센서 성능 실패가 아니다. 초기 Town02 적용·World 동일성·충돌 회피 효과는 여전히 NOT_VERIFIED, 재개06/08의 NOT_PASSED와 Unreal 근본원인 OPEN은 그대로다. 정상 FOLLOW NOT_RUN/M4 미완료, DDS 기존 PASS, 속도제어 PAUSED/C1~C3 FAIL/C4 actual 미검증, 환경B CLEAR/EXECUTE NOT_READY 유지.

V1 519340bytes/SHA256 `fc18118726a656bd3100cb5d3694be8b72ca5ba8fceceba1870f64bc0a0fde94` 보존. V2·보고서·상태 문서는 기존 바이트를 뒤에 그대로 두고 최신 구간만 추가, 개발일지·결정은 누적. Git HEAD `1a41596742b8e3f911b3768eb3d0894581fc3fce` 및 기존 미커밋/actual·crash 원본 보존(대조는 preservation-check.json). commit/push/Notion/추가실행0.

권한창 취소 이후 자동 재요청하지 않는다. 다음 사용자 재개 지시가 있을 때 새 Run ID/영수증/예산과 정식 UAC로 같은 무가속 진단을 수행하고 A~E·최종Actor0·설정복원·서버종료를 확인해야 한다. 이번 미실행 결과로 정상 FOLLOW를 허용하지 않는다.

근거 폴더: `results/analysis/2026-10-12-m4-system-integration/resume-10/`. `admin-apply-result.json`과 `run-once.log`는 OS 오류 원문, `execution-closed.json`은 ApplyExit1/SessionExit null, `post-cancel-readback.json`은 독립 상태 확인, `preparation-assessment.json`은 이 근거의 파생 판정이다. 존재하지 않는 runtime result.json을 만들지 않았다.

---

## 2026-10-13 — M4 재개09: Town02 초기 실행 구조 준비 / native 충돌 원인 OPEN

**권고는 A안: 실제 초기 Town02 → 같은 World에서 공식 ScenarioRunner → Actor·센서 정리 → 지도 재로딩 없이 초기 설정·날씨·시점 복원이다.** 복원 요구를 유지하면서 두 번의 지도 전환을 제거하는 구조다. M4 명시 선택 설정과 엄격한 초기 지도/World ID 검사까지 구현했다. 초기 Town02 적용과 crash 회피 효과는 **NOT_RUN / NOT_VERIFIED**, Unreal 근본 원인은 **OPEN**이다. 이번 서버·Client/RPC·World/Actor·추론·tick·UAC·시스템변경·실주행 0. 새로운 실제 실행 승인이나 영수증을 생성하지 않았다.

### 1. 두 충돌의 공통점·차이

| 원본 | 재개06 | 재개08 |
|---|---|---|
| Run | m4sr-20261012-stopped-lead-06 | m4sr-20261013-brake-only-08 |
| CrashGUID suffix | 8102DD4F46C03CE35B9E64981CEA4468_0000 | 27A4880443DC2E1100E73EB5D366F448_0000 |
| PID / TID | 15136 / 16828 | 22756 / 24304 |
| 예외 / 읽기 주소 | 0xC0000005 / 0x1000002e0 | 0xC0000005 / 0xffffffffffffffff |
| dump header UTC(초 해상도) | 2026-10-12 14:28:39 | 2026-10-13 10:39:17 |
| Client / 서버 종료 | 134 / 3; timeout 원문 있음 | 139 / 3; timeout 원문 없음 |
| 최종 Actor / 복원 단계 | 최종 readback·단계 journal 없음 | 최종 vehicle/walker/sensor 0; LOAD_INITIAL_MAP START 뒤 RETURN/FAIL 없음 |

공통 PDB GUID `4d1d5fa3-51de-469f-99b3-cddee0ccb5dd`, Age1, 모듈 offset `0x2331d26`, 기존 일치 PDB 해석 `FLandscapeRenderSystem::FGetSectionLODBiasesTask::AnyThreadTask+0x76`. Unreal 보고 PCallStack의 exe 오프셋 7개도 동일: `2331d26 → 233c69c → 1071353 → 1072028 → 107501c → 120e07b → 120bce1`. 예외 스레드는 양쪽 `TaskGraphThreadNP 4`. RenderThread1에 Landscape BeginRenderView, PersistentView UniformBuffer, RenderPrePass/Render_CARLA 경로가 공통이다. 이미 해석된 주소만 재사용했고 새 심볼/도구 설치·전체 덤프 재분석은 하지 않았다.

동일 충돌 위치는 확인됐지만 **동일 근본 원인이나 Python load_world의 직접 메모리 손상은 입증되지 않았다.** 재개06에는 정확한 실패 호출 journal이 없으므로 재개08과 동일 호출에서 충돌했다고 소급 확정하지 않는다. 렌더 작업과 지도 전환 중 참조 수명 경합은 가설이며 GPU/메모리 부족·Actor 정리의 직접 원인설 역시 미확정이다. 파생 비교: `results/analysis/2026-10-12-m4-system-integration/resume-09/crash-comparison.json`.

### 2. 실제 코드와 지도·tick 소유권

현재 원본의 순서는 Launcher positional Town02 요청(실제 초기 Town10HD_Opt) → runtime 초기 상태 저장 → 공식 `OpenScenarioConfiguration._set_carla_town`의 Town02 로딩 → `ScenarioRunner._load_and_wait_for_world(reloadWorld=False)` → 시나리오 → 정리 → runtime `restore_world`의 초기 Town10HD_Opt 로딩이다. 재개08 마지막 로딩 호출은 시작만 남았다.

공식 ScenarioRunner v0.9.16 commit `94ff3b8af752bad2b9d464ad5105868906aa34c0`에서 `_set_carla_town`은 실제 map basename이 Town02이면 load_world를 호출하지 않는다. `_load_and_wait_for_world`의 무조건 로딩은 reloadWorld=True일 때만이며 이 프로젝트는 False다. 동일 지도 분기의 공식 메서드를 AST로 그대로 추출해 대역에서 호출하여 load/tick 없는 분기도 검사했다. 공식 소스 수정 0. [공식 OSC 코드](https://github.com/carla-simulator/scenario_runner/blob/94ff3b8af752bad2b9d464ad5105868906aa34c0/srunner/scenarioconfigs/openscenario_configuration.py), [공식 Runner](https://github.com/carla-simulator/scenario_runner/blob/94ff3b8af752bad2b9d464ad5105868906aa34c0/scenario_runner.py).

ScenarioRunner가 시나리오 tick/차량을 소유하고 프로젝트가 센서·워커를 소유한다. runtime은 별도로 초기 World 값 저장과 최종 복원을 소유한다. Windows 상위 도구는 서버/OS 설정 정리를 소유한다. 새 tick·sleep·destroy·복원 소유자를 추가하지 않았다. CARLA `LoadEpisode`는 새 episode ID 수신을 기다리고 동기 모드에서 내부 tick cue도 사용할 수 있으나, 이를 렌더 TaskGraph 완전 종료 보장으로 해석할 수 없다. 외부 tick은 추가하지 않는다. [CARLA0.9.16 구현](https://github.com/carla-simulator/carla/blob/0.9.16/LibCarla/source/carla/client/detail/Simulator.cpp#L79).

### 3. A/B/C 비교와 채택 범위

| 안 | 판단 | 위험·계약 |
|---|---|---|
| A: 처음부터 Town02 | **다음 단일 진단 구조로 채택·오프라인 준비** | 실제 초기 지도·동일 episode 확인이 선행. 설정이 무시되면 시나리오 차단. crash 해결 미확정 |
| B: 두 번 지도 전환 유지 | Legacy 경로 보존, 우선 시험안으로 비권고 | Provider 단일 정리·fresh World 재취득은 유지/강화. Python에서 신뢰할 render fence를 찾지 못했으며 sleep/tick 증가는 근거 없음 |
| C: 소유 서버 종료로 대체 | **제안만, 구현하지 않음** | 일회성 서버에는 단순하지만 초기 World RPC 복원 평가를 충족하지 못함. 계약 변경과 별도 사용자 승인 필요 |

A 설정: M4 승인 파일의 `initial_map_profile="M4Town02"`를 상위 도구→Launcher에 전달한다. 기존 기본값 `Legacy`와 기존 인자는 유지한다. 설치 `DefaultEngine.ini`를 읽고 **실행별 신규** `-server/M4-Engine.ini` 사본에서 GameDefaultMap/ServerDefaultMap 두 항목만 `/Game/Carla/Maps/Town02.Town02`로 변경하여 `-EngineIni="<절대경로>"`로 전달한다. 설치 파일·레지스트리·렌더링 플래그는 변경하지 않는다. source/생성 INI hash와 실제 invocation은 Launcher 영수증에 남는다. EditorStartupMap/TransitionMap 및 나머지 설정 텍스트는 보존한다.

근거는 [Epic UE4 공식 INI 파일 대체 인자](https://dev.epicgames.com/documentation/en-us/unreal-engine/command-line-arguments?application_version=4.27)와 [CARLA0.9.16 기본 지도 설정](https://github.com/carla-simulator/carla/blob/0.9.16/Unreal/CarlaUE4/Config/DefaultEngine.ini)이다. 이 배포본은 CrashContext상 UE4.26.2이며 Shipping 파일의 `%sINI=` 파서 문자열도 오프라인 읽기로 확인했다. **공식 방법이라는 것과 이 배포본에서 지도 선택이 실제 적용됐다는 것은 다르다.** 문자열 존재는 성공 증거가 아니며 config 계층/생성 캐시가 값을 덮어쓸 가능성도 다음 실제 초기 지도 readback으로 판별한다. 근거가 부족한 `-ini:Engine:...` 단일 속성 문법이나 새 CARLA 전용 map 스위치는 사용하지 않는다. 기존 positional 인자가 무시된 내부 원인은 여전히 미확정이다.

### 4. Actor 경고와 최소 코드 수정

재개08 UTC 순서: manager/provider cleanup 10:39:08.743974 START → 10:39:10.491702 RETURN → 첫 목록 10:39:10.514981 RETURN / Ego135 경고 10:39:10.518657 → 공식 Runner async 설정 정리 RETURN 10:39:10.543440 → 최종 목록 10:39:10.570832 RETURN(vehicle/walker/sensor0) → 초기지도 로딩 10:39:10.590787 START, 반환 없음. 첫 목록과 최종 목록 사이 약55.9ms. 개별 destroy 요청/응답, 각 조회 frame·Town02 World ID·handle is_alive는 당시 저장되지 않아 **NOT_RECORDED**다. 초기 Town10HD_Opt World ID와 마지막 센서 frame을 조회 시점 값으로 대신 쓰지 않는다.

공식 Provider는 apply_batch_sync(DestroyActor 배열)를 한 번 호출하고 풀을 비운다. 반환 응답을 별도 검사하지 않으며 일부 timeout은 삼킨다. World.get_actors는 episode 상태를 사용하는 경로이므로 batch 반환과 목록 변화의 동시성을 보장하는 원문 근거가 없다. 중간에 공식 Runner가 async로 되돌리므로 지연 반영 가능성은 있지만 해당 실행의 정확한 원인은 **미확정**이다. 첫 경고를 오탐으로 지우거나 영구 누수로 확정하지 않는다. [공식 Provider](https://github.com/carla-simulator/scenario_runner/blob/94ff3b8af752bad2b9d464ad5105868906aa34c0/srunner/scenariomanager/carla_data_provider.py), [CARLA World](https://github.com/carla-simulator/carla/blob/0.9.16/LibCarla/source/carla/client/World.cpp#L106), [episode 연결](https://github.com/carla-simulator/carla/blob/0.9.16/LibCarla/source/carla/client/detail/Simulator.h#L318).

- `scripts/m4_initial_map.ps1`: `Get-M4Town02EngineConfig` 신규. 위 두 map key의 유일성 확인·사본 구성.
- `scripts/start_m1_town02.ps1`: `Get-M1LaunchPlan`/`Invoke-M1Launcher`의 M4 선택 분기와 새 INI 경로·hash 기록. Legacy 기본 보존.
- `scripts/invoke_m4_scenario_session.ps1`: 승인 파일의 명시적 profile 전달·source manifest에 helper 포함. 새 실행 승인/예산은 만들지 않음.
- `scenario_runtime.py`: 승인/준비 영수증 profile 일치, 실제 초기 Town02 gate, reloadWorld 금지 및 초기/시나리오 World ID 일치 확인. `_cleanup`의 즉시 잔존은 `PENDING_FINAL_READBACK`으로 따로 보존. 추가 Ego destroy 없음.
- `scenario_lifecycle.py`: `actor_removal_readback`은 World ID/raw map/조회 전후 frame·simtime/목록/is_alive를 구분 기록(비원자적 조회임을 명시). `restore_world`가 같은 World에서 최종 잔존 판정. 남으면 복원 차단, 응답 소실이면 NOT_VERIFIED. 같은 지도는 재로딩0, Legacy 다른 지도는 원래 복원 호출1회 뒤 World 재취득·새 ID/정확한 map 검사 후 설정 적용. M4Town02는 종료 때 episode가 바뀌어도 차단. 기존 최종 snapshot 비교 유지.

### 5. 최소 오프라인 결과와 보존

최종 Python **17 PASS / exit0**(신규9 + 기존 lifecycle6 + 기존 지도경계2), PowerShell 신규 **13 assertions PASS / exit0**, 기존 Launcher **26 assertions PASS / exit0**. 실제 설치 파일로 만든 설정 preview도 두 map key만 대상으로 읽었으며 서버는 시작하지 않았다. 전체76/17/20 테스트 묶음 반복 없음. 처음 Python은16PASS/1ERROR: 기존 지도검사 대역이 manager 속성을 누락한 것을 manager=None으로 보완했다. 기존 lifecycle 대역에 실제 readback에 필요한 map/frame/ID를 추가하고 중간 상태 기대값을 변경했으며 최종 잔존 차단 검사를 유지했다. 별도 원본 XML 분석 첫 오류는 UTF-16 바이트와 XML 선언 불일치였고 올바르게 디코딩하여 해결; raw 수정 없음. 최초 오류 로그 모두 보존.

검사 원문·before/after·diff는 `results/analysis/2026-10-12-m4-system-integration/resume-09/`. V1 bytes519340/SHA256 `fc18118726a656bd3100cb5d3694be8b72ca5ba8fceceba1870f64bc0a0fde94` 유지, 기존 V2/보고서 내용은 접두 추가 뒤 원바이트 보존. 과거 raw/dump 248개와 시작 전 Git 파일을 끝에서 대조. HEAD `1a41596742b8e3f911b3768eb3d0894581fc3fce`, commit/push/Notion0. 코어·ActorPreparation·센서/안전/PI·XOSC 및 기존 M3 작업 불변. 재개06/08 NOT_PASSED와 World복원 미확인은 그대로다.

### 6. 다음 별도 승인 단일시험의 조건

1. 새 Run/승인/실행예산·진단 준비/원복 영수증을 생성한다. 이번 작업은 실행 승인이 아니며 기존 resume08 전용 BRAKE_ONLY 예산/승인 ID를 재사용하지 않는다. 다음 승인에 맞는 상위 scope 갱신은 그때 수행한다.
2. M4Town02 INI 실제 인자·원본/사본 hash 보존. **첫 RPC raw map이 Town02인 경우에만** 공식 시나리오 진행. 다르면 차단하고 설정 미적용으로 기록하며 같은 실행에서 Town02로 fallback load하거나 재시작하지 않는다.
3. reloadWorld=False, 초기/공식 parser 후/종료 World ID 동일, lifecycle map_load_calls=0을 확인한다. 공식 설정·시나리오 외 추가 tick 없음. 재개08과 같은 무가속 ActorPreparation·센서 준비·throttle양수0 범위가 우선이다. 정상 FOLLOW는 별도 승인.
4. 프로젝트 센서/worker→SR Provider 차량→Runner async→runtime 최종목록0→초기 settings/weather/view readback 모두 확인한다. 중간 경고와 최종 상태를 함께 보존하고 snapshot 비교 원기준을 충족해야 복원 PASS다.
5. World복원 PASS와 서버 정상종료/프로세스·포트0/Windows 독립원복을 각각 판정한다. 응답 소실·충돌이면 NOT_VERIFIED/FAIL을 유지하고 원본 보존 후 추가 시작 없이 종료한다. 한 번 정상 종료해도 Unreal 근본 원인 해결로 선언하지 않는다.

M4 전체 미완료·정상 FOLLOW NOT_RUN 유지. 기존 DDS PASS(이 실제 경로 미경유), 속도제어 PAUSED/C1–C3 FAIL/C4 actual 미검증, 환경B CLEAR/EXECUTE NOT_READY 유지.

---

## 2026-10-13 — M4 재개08 실제 무가속 준비·복원 진단

**차량 초기 안정화와 실제 센서 준비는 PASS. 센서·워커 정리 및 지도 복원 전 최종 Actor 잔존 0은 확인. 초기 World 복원은 NOT_VERIFIED, 서버 정상 종료 FAIL. 전체 진단 NOT_PASSED / 정상 FOLLOW NOT_RUN.**

### 단일 실행과 준비 경계

새 Run `m4sr-20261013-brake-only-08`, 서버 **1회**, 정상 주행0, 양의 throttle0, 재시도0. 새 승인·해시·준비 영수증 사용. 사용자의 이번 준비확인 생략 지시를 기록했으며 실제 관찰 상태는 NOT_CONFIRMED로 보존했다. UAC Apply/Restore 각각1회·exit0. 기존 두 방화벽 규칙만 EdgeTraversalPolicy Block 및 Windows172.29.80.1↔WSL172.29.86.81/2000–2002로 임시 제한, CARLA 전용 WER만 적용했다.

WSL은 처음 Stopped여서 사전 검사 WINDOWS_WSL_ADDRESS_CHANGED가 발생했다. 기존 Ubuntu를 시작한 뒤 원래 승인 주소가 그대로 확인됐다. 네트워크 설정 변경 없음. 서버 PID22756, 시작 UTC10:34:24.411. 기존 240초 관찰·프로세스/포트 소유권 게이트 PASS. WSL 런타임 PID389, 인지 워커408. 초기 지도 원문 `Carla/Maps/Town10HD_Opt` → 공식 XOSC `Carla/Maps/Town02`. 초기 settings(비동기, fixed_delta_seconds=None), 날씨·시점·전체 Actor 목록을 지도 전환 전에 저장했다.

### 실제 안정화 PASS

Ego135/lead136, 초기 범퍼 gap9.9972709269m. Ego spawn 반환 관측 frame55085/t3.8325240724s, lead batch 첫 실제 snapshot frame55089/t4.0325240754s. 이는 API 반환/최초 관측 프레임이며 엔진 내부 생성 시각을 임의로 추정하지 않는다.

ActorPreparation frame55090/t4.0825240761s 시작: Ego z0.381500125m·수직속도−2.450000286m/s, lead z0.582400024m·수직속도−1.470000148m/s. 실제 낙하 관측을 보존하고 가속 없이 기다렸다. 두 차량의 3D속도≤0.2m/s 최초 연속구간은 frame55096/t4.3825240806s. frame55116/t5.3825240955s에서 **연속1.000000015s**, 준비 시작 후 **1.300000019s**로 PASS(2초 제한 불변). 완료 시 Ego/lead 3D속도0.00225317/0.00408615m/s, z0.214941904/0.214642823m. 기록된 준비 구간 수평위치 변화는 둘 다0m. 27개 준비 프레임의 위치·3D/수평/수직속도는 raw와 파생 assessment에 보존. 충돌0, 감독 개입0.

### 실제 센서 준비 PASS — 2개 프레임의 제한된 근거

안정화 이후 GNSS140/IMU141/RGB142/Radar143 생성. frame55117·55118 (t5.4325240962·5.4825240970s) 각각 callback **2/2**, 이 관측 구간 누락0. GNSS/IMU collector duplicate/out_of_order/missing/callback_error 모두0. 이전/현재 GNSS·IMU의 네 origin, source=SENSOR, frame/time 대응 및 기존 ReadinessGate READY 확인. 실제 센서 추정속도0m/s.

RGB 두 장의 원본 BGRA를 lossless zlib로 저장. 저장 원본→기존 RGB 채널 변환→워커 입력 SHA256 일치 확인. 저장 과거 RGB warmup 요청1/10회와 **이번 실제 RGB 요청2/frame55118 추론1회 SUCCESS**를 구분했다. RFDETRNano-384-fp32-eager/cuda:0, 순수 worker37.66ms·부모 왕복66.81ms. 25개 차량 후보(25대 실제 차량이라는 뜻 아님). Radar callback2회에 반사점60/67개 수신. 기존 결합 관측은 lead exists/on_route=true, 추정 gap10.018158734m, 지원점37, confidence0.800979, ambiguity_present=true. 이번 한 프레임의 유효 관측을 정상 FOLLOW나 지속적인 인지 성능 PASS로 확대하지 않는다.

### 무가속·정리·복원 판정

| 항목 | 실제 결과 |
|---|---|
| Ego 명령 | **PASS**: 생성 직후 full brake1회 + 최종 경계31회 API 반환, throttle양수0. 실제 get_control29회 모두 throttle0/brake1. 기존 독점 제어자 검사 유지. |
| 정상 코어 | **NOT_RUN**: bridge.start/observe 미호출, Behavior/PI 출력 적용0. 센서 준비 후 SR stop_scenario만 호출, 프로젝트 추가tick0. |
| 프로젝트 센서·워커 | **PASS**: collision137/138 및 GNSS/IMU/RGB/Radar 각각 stop→destroy 반환, 오류0. 늦은 callback 폐기 경계 유지. worker408 exit0/강제종료false. |
| SR Actor 정리 즉시 확인 | **NOT_VERIFIED**: manager/provider cleanup 반환 후 UTC10:39:10.518의 조회에 Ego135가 남아 있었음. `SR_PROVIDER_EGO_REMOVAL_NOT_CONFIRMED` 경고를 보존. 비동기 삭제/관측 갱신 지연 가능성은 가설이며 확정하지 않음. |
| 지도복원 직전 최종 Actor 조회 | **PASS(이 조회 범위)**: UTC10:39:10.570 vehicle/walker/sensor 목록 모두0. 중간 경고를 소급 삭제하지 않음. |
| 중복 처리 | 동일 기록 stage 반복START0, SR manager/provider1회, World복원1회. loop/worker.close의 멱등 재호출은 있었으나 실제 센서 destroy/프로세스 종료를 반복하지 않음. 프로젝트의 Ego destroy0. |
| 초기 World 지도·설정·날씨 복원 | **NOT_VERIFIED**: `RESTORE_LOAD_INITIAL_MAP` START까지만 기록, RETURN 없음. 이후 설정·날씨 적용/최종RPC readback **NOT_RUN**. |
| 서버 정상 종료 | **FAIL**: 새 Unreal crash, server exit3, runtime exit139, supervisor exit1. raw result.json 미생성/INCOMPLETE_NO_RESULT. |
| Windows 원복 | **PASS**: 두 규칙 원래 주소·포트 Any/EdgeTraversalPolicy DeferToUser, PersistentStore·ActiveStore 일치, 이번 WER키 제거. 관리자 종료0 및 별도 restored-readback PASS. 프로세스/포트 각각0. 덤프 보존. |

### 이번 충돌 원본과 시간 관계

UTC10:39:10.590787에 초기 지도 `Town10HD_Opt` load_world 호출 START. 이후 반환/파이썬 예외/Client timeout 문자열 없이 runtime native exit139(외부 관측10:39:17.527). 같은 서버PID22756의 새 Unreal dump header10:39:17, CrashContext 파일기록17.732, WM_CLOSE반환19.071, server exit3 관측10:40:18.272. **파일 기록시각과 초단위 dump시각만으로 Client/서버의 실제 충돌 선후를 확정할 수 없다.** 이번에는 Client TimeoutException 기록이 없으며 재개06의 timeout134와 구별한다.

새 CrashGUID `UE4CC-Windows-27A4880443DC2E1100E73EB5D366F448_0000`, 예외 **0xC0000005 read0xffffffffffffffff**, TaskGraphThreadNP4/TID24304. exe+0x2331d26, PDB GUID/Age가 재개06과 동일하여 이전 정확한 PDB 매핑의 **FLandscapeRenderSystem::FGetSectionLODBiasesTask::AnyThreadTask+0x76**와 일치한다. 새 덤프600062bytes/SHA256 `9a5467c65f776a1cb2e4af69bbf8b6b09cbf0543dd87c9063dddc9d35733a1a0` 및 CrashContext/ini를 별도 보존·해시 대조. WER폴더 덤프0, 해당 Application 이벤트0은 Unreal 충돌 부재를 뜻하지 않는다. **World 지도복원 호출 중 같은 함수 위치 충돌 재관측; 최초 잘못된 참조를 만든 근본 원인은 OPEN.** 렌더링 설정 변경·재시작·추가 RPC·튜닝 없음.

### 최소 구현·검증·보존

수정은 `scenario_actuation.py`(_apply/step의 BRAKE_ONLY·명령 readback·정리 단계 기록), `scenario_session.py`(기존 readiness 이후 실제 추론 확인→full brake→SR종료), `scenario_sensors.py`(callback/raw·실제 추론 출처·정리 기록), `scenario_runtime.py`(명시적 scope·생성 제동/관측·독립 진단결과), `invoke_m4_scenario_session.ps1`(새 승인/서버1회 예산), 신규 `tests/test_scenario_resume08.py`. 코어·PI·센서·ActorPreparation 기준·기존 XOSC 불변.

관련 **20 PASS/exit0**, 전체 회귀 반복 없음. 최초 테스트1FAIL은 중단된 fixture를 재사용해 CLOCK_GAP이 먼저 발생한 문제로 독립 fixture로 수정(운영코드 완화0). 사후 분석 최초 SHA 비교는 저장 BGRA와 워커 RGB를 직접 비교한 분석 오류였으며 기존 채널 변환을 적용해 정합성 확인; 실제 raw/모델 결과 변경0. 최초 오류도 별도 파일 보존.

실제 원본: `results/m4/m4sr-20261013-brake-only-08/` 및 `-checks/`, `-server/`. 요약·검사·새 충돌원본: `results/analysis/2026-10-12-m4-system-integration/resume-08/`의 `actual-assessment.json`, `summarize_actual.py`, `tests-final.log`, `unreal-crash/`, `restored-readback.json`, `os-after-restore.json`, `preservation-after.json`. raw result를 사후 생성하지 않았고 assessment는 별도 파생 문서다. 같은 실행의 센서 RGB 원본·frame·추론·수치는 확보됐으며 정상 주행 영상으로 표현하지 않는다.

**다음 우선순위:** 새 원본을 근거로 `RESTORE_LOAD_INITIAL_MAP`의 native crash와 즉시 Actor readback 경고를 오프라인에서 검토. 무가속 준비는 실제로 진전했지만 정상 FOLLOW 재개 게이트는 아직 열지 않음. 이번 예산 종료/추가실행0. 재개06 NOT_PASSED·M4전체미완료·DDS기존PASS(실제제어경로미경유)·속도제어PAUSED/C1–C3FAIL/C4actual미검증·환경B CLEAR/EXECUTE NOT_READY 유지. V1 및 과거 raw·FAIL/기존 미커밋 보존, commit/push/Notion0.

---

## 2026-10-13 재개07 — 초기 안정화 경계 수정 / 지형 렌더링 충돌 함수 확인, 유발 원인 OPEN

**오프라인 조사·최소 수정만 수행했다. 서버·Client/RPC·tick·Actor·실제 추론/주행·UAC·시스템 변경 0.** 재개06 `NOT_PASSED`, 정상 FOLLOW `NOT_RUN`, Actor 전체 정리·World 복원 `NOT_CONFIRMED`는 그대로다. 아래는 10월12일 실제 원본을 10월13일까지 분석한 결과이며 새로운 actual 결과가 아니다.

### 먼저 답할 두 질문

1. **안착 전 정상 선행차 검사가 시작되는 연결 문제는 확인됐다.** 공식 `ChangeActorControl.__init__ → ActorControl → ScenarioController.__init__ → claim_session → ProposalLoop.__init__`에서 actuator를 arm하고 바로 센서를 생성한다. 이후 `ScenarioManager._tick_scenario → scenario_tree.tick_once → UpdateAllActorControls.update → ActorControl.run_step → ScenarioController.run_step → ProposalLoop.step`의 최초 `WAITING_FOR_FIRST_TICK → record → ScenarioActuation.step → _collect → _supervise`가 센서 READY 이전에도 lead 3차원 속도를 검사했다. frame54625의 수직속도 −1.47m/s가 기존 0.2m/s 경계를 넘어 중단됐다. 별도의 물리 안정화 확인이 없었던 것이 직접 연결 원인이다.
2. **서버 충돌의 발생 함수·스레드는 특정했지만 최초 유발 원인은 미확정이다.** 덤프와 일치하는 로컬 PDB로 `FLandscapeRenderSystem::FGetSectionLODBiasesTask::AnyThreadTask+0x76`을 확인했다. Actor 제거·World 로딩 함수가 직접 faulting 함수라는 증거는 없다. 특정 cleanup 호출, 지도 전환, 객체 수명/경합, GPU/메모리 문제 중 무엇이 이 잘못된 참조를 만들었는지는 OPEN이다. 이 부분을 해결 완료로 기록하지 않는다.

### 저장 원본에서 복원한 사건 순서

| Windows UTC / KST | simulation frame·시각 | 호출·소유권·반환 근거 |
|---|---|---|
| 10/12 14:23:54.125Z / 23:23:54.125 | 해당 없음 | Launcher가 서버 PID15136 생성. 이후 프로세스 하나의 생명주기 |
| 14:28:25.659Z / 23:28:25.659 | frame54521 / 265.373546168s | WSL runtime PID385의 초기 snapshot: Town10HD_Opt, World1907679408203587711, 빈 Actor. Windows wsl.exe PID23424와 구분 |
| 14:28:29.741Z / 23:28:29.741 | frame54612 / 3.786713067s | 공식 지도 로딩 뒤 Town02, World6738867297824399007, 빈 Actor; client/server0.9.16 PASS. 지도 변경 전후 simulation time은 이어 붙이지 않음 |
| 정확한 wall 시각 미기록; 위 로딩 뒤 | 공식 tick 반환54621,54622,54624,54625 | Ego135 생성 뒤 공식 request_new_actor tick, ego준비 tick. lead136 batch의 do_tick 단계는 pacer 파일 밖(54623), 이어 provider tick54624/basic scenario tick54625. 개별 spawn RPC 응답시각은 없음 |
| 정확한 wall 시각·Linux thread ID 미기록 | frame54625 / 4.202518675476313s | arm→full brake, collision137/138 및 GNSS139/IMU140/RGB141/Radar142 생성. 처음부터 sensor lease와 동일 frame이라 WAITING_FOR_FIRST_TICK. lead속도 [0,0,−1.4700001478], ego [0,0,−2.4500002861], gap9.9972709269m. 감독차단, brake API반환 총4회/양의throttle0 |
| 정확한 wall 시각 미기록; 로그·제어흐름 순서만 확정 | 다음 정상 제어 frame 없음 | ProposalLoop 예외제동→close, 프로젝트 센서정리 오류0, worker PID402 exit0. manager/provider 정리 뒤 Runner의 Ego135 destroy가 다시 호출될 수 있는 경로 및 `actor not found` 확인. 완료 Actor 목록 없음 |
| 14:28:39.115~.335Z / 23:28:39 | Unreal crash시 simulation frame 미기록 | PID15136, native thread16828, TaskGraphThreadNP 4. CrashContext/덤프 생성. 서버 로그의 [634]를 CARLA frame으로 취급하지 않음 |
| 14:28:47.896Z / 23:28:47.896 | 미기록 | runtime stderr: 10000ms Client TimeoutException, native exit134. 요청을 시작한 정확한 시각·API는 없음 |
| 14:28:49.295Z / 23:28:49.295 | 해당 없음 | 소유 서버 창 Close 반환true. 당시 PID/리스너가 남아 있었으므로 ‘서버 프로세스가 이미 종료됨’이라고 표현하지 않음 |
| 14:29:39.842Z / 23:29:39.842 | 해당 없음 | 서버 exit3, 이후 supervisor exit1/프로세스·포트0. World 복원 성공 근거 아님 |
| 14:30:40Z 이후 / 23:30:40 이후 | 해당 없음 | 재개06 Windows 원복 및 독립 readback PASS. 이번 작업에서는 재실행하지 않음 |

원본 `observed_at`·UTC·동일 PID로 Windows 시각을 대조했다. pacer의 Linux monotonic ns는 Windows clock과 직접 동기화한 자료가 없어 절대 wall 시각으로 변환하지 않았다. 센서/cleanup 파일 내용에 없는 thread/시각은 임의 보충하지 않았다. native crash 기록이 Client native 종료보다 먼저라는 점은 확인되지만, timeout 요청 시작과 충돌의 인과는 확정할 수 없다. `world-after`/`world-restoration`/runtime result 부재로 실제 복원 호출 진입 여부조차 확정되지 않는다.

### Actor 높이·물리·준비 순서

XOSC는 `CARLA:` 설명에 의해 CARLA 좌표계를 사용한다. Ego (136.501373291,105.449432373,0.5), lead (121.611724854,105.439300537,0.5), yaw −3.140912482rad. 공식 단일 spawn와 batch spawn 모두 비보행 차량 z에 **+0.2m**, 따라서 요청 높이는 **0.7m**다. `physics=off` 없음, 초기 속도0, 새 Ego에는 waitForEgo 분기의 transform/target_velocity/기본control 초기화가 실행되지 않는다. lead는 공식 NpcVehicleControl의 목표0 경로이며 프로젝트가 lead actuator를 소유하지 않는다. Ego의 첫 명시적 제어는 arm의 full brake이고 hand_brake는 지정하지 않았지만, 브레이크가 중력 낙하를 없애지는 않는다.

공식 source와 ticks의 대응으로 Ego 생성 후 동기 step5개(약0.25s), lead batch 생성 후3개(약0.15s)를 재구성할 수 있다. 이는 관측 낙하속도2.45/1.47m/s와도 일치하나 **실제 spawn 시각을 직접 측정한 영수증은 아니다.** t_sim4.20s 전체를 Actor 안착시간으로 보지 않는다. 첫 표본의 Ego/lead z0.381500/0.582400m, 차체 아래 꼭짓점 z0.385207/0.586106m는 저장된 road12 평면 z0 위에 있었다. 정확한 wheel 접촉·충돌 mesh 높이는 이번 raw에 없으므로 접지 완료를 주장하지 않는다.

동일 XY/yaw의 과거 M3 `m3d2-20260927-stopped-lead-04`, frame5455에서는 두 차량 z0.214756429m와 lead속도0이 기록됐다. `m1_adapter.prepare`는 Ego full brake 후20tick, 기존 M3 front startup은 lead 생성 후30개 정적 tick을 거쳤다. M4는 이 대기 구조를 재사용하지 않고 공식 생성 직후 바로 감독했다. **정상 안착 중이었을 가능성은 강하지만, 좌표 오류/지면 오류 또는 물리 엔진 결함을 덤프 없이 수직속도만으로 확정하지 않는다.** 좌표·물리·시나리오는 수정하지 않았다.

### 미니덤프 분석 — 함수명은 추측이 아님

`resume-06/unreal-crash/inventory.json`의 크기/SHA256를 재검증했다. dump595343bytes, CrashContext75102bytes, ini112bytes 모두 그대로다. 덤프 SHA256 `c223fa46d998e8fe1c98591e0cd2546be2acf678aaa1c7c599ea309b21b04697`. CrashContext의 UTF16 원본을 디코딩만 했고 수정하지 않았다.

PATH/일반 SDK 위치에서 cdb/WinDbg/dumpchk/lldb 실행파일은 확인하지 못했다. 대신 이미 설치된 `C:/Windows/System32/dbghelp.dll`과 CARLA 옆 **838332416byte PDB**를 사용했다. 새 설치·symbol download·서버 실행·live attach·외부 업로드 없음. 덤프 CodeView와 PDB stream1의 GUID `4d1d5fa3-51de-469f-99b3-cddee0ccb5dd`, Age1을 독립적으로 일치 확인했다. 심볼 경로는 그 로컬 폴더만 명시하고 exact-symbol 옵션으로 조회했다.

- exception **0xC0000005**, 읽기 대상 **0x00000001000002e0**.
- exception instruction **0x00007ff7ab281d26**, exe base **0x00007ff7a8f50000**, offset **0x2331d26**.
- crash thread **16828 / TaskGraphThreadNP 4**, PID15136, seconds since start275.
- Unreal가 저장한 PCallStack: `FLandscapeRenderSystem::FGetSectionLODBiasesTask::AnyThreadTask+0x76 → TGraphTask<…>::ExecuteTask+0x1cc → FTaskThreadAnyThread::ProcessTasks → ProcessTasksUntilQuit → FTaskThreadBase::Run → FRunnableThreadWin::Run/GuardedRun`.
- 같은 CrashContext의 RenderThread1 주소는 `FLandscapeRenderSystem::BeginRenderView`, `FLandscapePersistentViewUniformBufferExtension::BeginRenderView`, `FDeferredShadingSceneRenderer::RenderPrePass/Render_CARLA`로 해석됐다. GameThread는 `GameThreadWaitForTask/FEngineLoop::Tick` 대기 경로다.

이는 **저장된 Unreal 스택을 심볼화한 결과**이며 전체 메모리를 새로 unwind하거나 포인터의 생성·해제 이력을 복원한 결과가 아니다. 지형 렌더링 작업에서 잘못된 읽기가 발생한 사실까지 확정한다. 현재 자료로 Actor 제거, 지도 복원 또는 센서 callback 종료를 최초 유발 원인으로 지정할 수 없다. 메모리 통계만으로 OOM/드라이버 오류를 확정하지 않는다. 이전 환경B `0xC0000409/ucrtbase.dll` 사건과 별개다.

분석 코드·전체 주소/함수 대응은 `resume-07/inspect_dump.py`, `dump-analysis.json`에 보존. 형식/API 근거: [Microsoft MINIDUMP_EXCEPTION_STREAM](https://learn.microsoft.com/en-us/windows/win32/api/minidumpapiset/ns-minidumpapiset-minidump_exception_stream), [MINIDUMP_MODULE](https://learn.microsoft.com/en-us/windows/win32/api/minidumpapiset/ns-minidumpapiset-minidump_module), [SymFromAddr](https://learn.microsoft.com/en-us/windows/win32/api/dbghelp/nf-dbghelp-symfromaddr). 사용자 덤프 내용은 웹으로 전송하지 않았다.

### 실제 수정 범위

| 파일·함수 | 변경과 불변 경계 |
|---|---|
| `src/autonomy/adapters/scenario_preparation.py:ActorPreparation.observe` | 새 작은 M4 준비 guard. ACTOR_CREATED→PHYSICS_SETTLING→PRE_DRIVE_READY. 기존 정지기준 **두 차량 3D속도≤0.2m/s 연속1s**(dt0.05에서21표본), 기존 준비예산 **2s**를 제한으로 사용. 안정 표본이 끊기면 유지시간 재시작. 위치 연속성≤0.2m는 v_stop×hold이며 수평이동 예산은 기존 초기배치±0.5m를 각 차량에 적용. 수평속도>0.2, 비유한값, road12/lane−1 차체 이탈, 저장된 지면0~공식 spawn0.7m 범위 이탈은 준비실패. 이 높이 범위는 접지 센서/실제 안전 검증이 아님 |
| `scenario_actuation.py:step/_supervise/_collect/_record` | live 준비 guard가 있는 동안만 3D lead정지 검사를 별도 준비검사로 대체. 충돌·차체·최소gap·불필요 traffic 검사는 계속 활성. 준비 완료 후 기존 STATIONARY_LEAD_MOVED 그대로 적용. ready 제안으로 준비단계를 우회하면 중단. full brake/기존 normal core 불변. UTC/monotonic/PID/thread/원본 pose·속도와 준비상태 기록 |
| `scenario_session.py:ProposalLoop.__init__/step/_start_sensors/close` | 안정화 중 센서생성·센서 read를 미뤄 다음 SR tick을 기다리는 교착 방지. 매 호출 fullbrake 후 반환, 추가tick/sleep0. 안정화 완료 시 센서를 생성하고 그 시각으로 **기존 ReadinessGate를 그대로** 시작. 이어 SENSOR READY→기존 lead 준비→정상 core. 준비중 중단은 센서 NOT_CREATED로 구분. 준비 정지는 정상 FOLLOW 성공 표본0 |
| `scenario_runtime.py:runner_type/_cleanup/execute` | 실제 Runner가 준비 guard를 반드시 주입(실제 승인 JSON으로 끄는 옵션 없음). manager/provider cleanup을 정상/예외 경로에서1회만 수행. Provider가 Ego/lead 삭제의 단일 소유자이며 Runner의 2차 Ego삭제 목록 제거. fresh Actor조회에 Ego가 남거나 응답이 없으면 미확인 오류 기록, 재삭제/지도변경 성공 추정 금지. 반환없음에 대해 cleanup 무한재시도 없음 |
| `scenario_lifecycle.py:LifecycleJournal/restore_world` | 정리/복원 STARTED·RETURNED·FAILED를 UTC/monotonic/PID/thread와 함께 flush/fsync. 최종 map/settings/weather/view 복원 소유자는 project runtime 하나. SR의 async 전환은 기존 cleanup 역할, Supervisor는 World RPC 없음. 지도 로딩 후 World 재취득, 초기값은 값 객체만 보관, 잔여Actor가 있으면 load 금지, 기존 compare_snapshots 재조회 성공만 RESTORE_VERIFIED. 이전 cleanup timeout이면 추가 RPC 없음. timeout은 RESTORE_NOT_VERIFIED_SERVER_UNAVAILABLE |
| `scripts/invoke_m4_scenario_session.ps1` | future native abort로 result가 없으면 consumed receipt를 보고 INCOMPLETE_NO_RESULT. 별도 external 복원판정 생성; 프로세스·포트0을 복원PASS로 간주하지 않음. raw result를 만들지 않음 |
| `tests/test_scenario_resume07.py`, `tests/test_scenario_runtime.py` | 준비·정리 두 경계 집중 대역검사 및 actual Runner의 준비정책 주입 assertion 추가 |

공식 ScenarioRunner source/commit은 그대로다. borrowed Ego·lead를 프로젝트 actuator/sensor lease가 직접 destroy하지 않는다. callback close flag→stop→owned sensor destroy를 유지하며 기존 late callback 검사도 통과했다. 다만 원본은 callback in-flight 전부의 종료나 wheel 접지를 증명하는 자료가 아니고, 이번 대역검사도 이를 actual PASS로 대체하지 않는다. 모든 소유 센서·worker 정리는 차량정리/지도복원보다 앞선다. manager의 terminate→ScenarioController.reset→ProposalLoop.close는 idempotent이며 ScenarioSession.close는 등록만 해제한다. 복원 후 남아 있는 예전 World 참조에 새 API를 호출하지 않고 pacing 파일만 닫는다. Client는 같은 runtime 소유이며 새 Client/재접속 경로를 추가하지 않았다. native abort 시 Python finally 자체가 실행되지 않을 수 있으므로 상위 프로세스의 미확인 판정이 필요하다.

### 검증·보존·한계

최종 Python **17 PASS / exit0**(신규 경계11 + 선택한 기존회귀6), PowerShell 구문 및 외부 복원판정 **3/3 PASS / exit0**. 낙하중제동, 연속안정/재이동차단, timeout·위치·비유한 실패, sensor 생성 지연/기존 readiness→core 연결, 중복/예외정리, 응답소실과 새World 재취득, cleanup 미확인 성공금지를 확인했다. 원본 76개 전체는 반복하지 않았다. 모두 명시적 테스트 대역이며 실제 복원·주행 실증이 아니다. 작은 첫 오류들은 `tests-first/second/third.log`에 그대로 보존했다: 테스트 EgoEstimate 생성자 순서/인수와 불변 tuple 직접수정 오류, 첫 실행의 import된 unittest class11개 중복수집을 바로잡았다. 제품 계약이나 판정기준을 바꿔 통과시킨 것이 아니다. 최종명령/전체결과 `tests-final-17.log`, 상위검사 `check-supervisor.ps1`/`supervisor-tests.log`.

새 실제 실행0. 지형 렌더링 crash 유발 원인 OPEN, 수정효과 실제검증 NOT_RUN. 18s 시나리오 종료·2s lead준비·freshness·최소/최종gap·평가기준 그대로이며 물리준비는 그18s 안의 별도 선행 단계다. 이를 더 긴 정상 주행 평가창으로 변경하지 않았다. GT는 준비와 독립감독에만 사용한다. Baseline/Behavior/FOLLOW·ROS2·PI·환경B·시나리오/센서설정은 변경하지 않았다. V1/기존 V2 원문·과거actual/덤프 보존은 `preservation-after.json`과 `document-preservation.json`으로 대조한다. HEAD1a41596742b8e3f911b3768eb3d0894581fc3fce 유지; commit/push/Notion0.

### 다음 실제 실행 전 조건과 다음 작업 하나

**현재 바로 정상 FOLLOW 시험을 재개할 준비가 됐다고 판정하지 않는다.** 새 실행은 별도 지시가 필요하다. 다음 작업 하나로 **양의throttle을 닫은 Actor 안정화→센서준비→정리·World 복원 단일 진단의 범위 검토**를 권한다. 확인된 준비순서 수정과 새 단계영수증으로 어느 단계가 반환됐는지 확인하는 목적이며 crash가 해결됐다는 가정에 따른 재시도가 아니다. 이번 작업에서는 그 진단 실행부 추가나 실제 실행도 하지 않았다.

그 전에 기존 소유권/프로세스/포트/버전·지도·새승인 게이트, 정확한 소스manifest, 기존 장애수집·원복 준비가 충족돼야 한다. 실행 시 두 Actor 연속안정·위치와 새센서 frame/time·최초READY를 먼저 확인하고, 센서/worker→SR Provider 단일삭제→Actor목록→지도 복원 START/RETURN→새World 재조회 비교를 전부 남겨야 한다. 비정상 서버종료/복원 미확인은 즉시중단·원본보존이며 성능시험으로 넘어가지 않는다. 지도/렌더링 설정 임의 변경이나 새 crash 반복 수집을 자동 수행하지 않는다.

---

## 2026-10-12 재개06 — Town02 진입, 준비 중 안전중단 / 서버 충돌·World 복원 미확인

**수정된 지도 검사로 실제 Town02 시나리오에는 진입했지만, 센서 기반 FOLLOW 주행과 전체 복원에는 성공하지 못했다.** 새 Run `m4sr-20261012-stopped-lead-06`. 서버1회, 실제 양의 가속명령 적용에 따른 주행시도0회, 추가 서버/시험0. 사용자 관찰 NOT_CONFIRMED. 전체 결과 **NOT_PASSED**, 정상 FOLLOW 성능은 NOT_EVALUATED다.

### 실제 통합 도달 범위

| 단계 | 이번 원본 근거 |
|---|---|
| 초기 World | client/server `0.9.16`, raw `Carla/Maps/Town10HD_Opt`. 빈 vehicle/walker/sensor 목록·World settings·날씨·view·simulation snapshot을 새 실행에서 저장 |
| 공식 지도 로딩 | 공식 XOSC 설정 처리 후 raw `Carla/Maps/Town02`; 로딩후 버전/지도/빈Actor/설정 검사 통과. 새 World를 받아 사용 |
| 공식 시나리오 | ScenarioManager 실행 진입. MKZ2020 Ego135·lead136, road12/lane−1, 초기 범퍼gap **9.9972709269m**로 9.5~10.5m 게이트 2회 통과 |
| 실제 센서 | GNSS139·IMU140·RGB141·Radar142와 collision137/138 생성·listen 및 소유권 기록. GNSS/IMU collector callback0, front-observations0행; 실측 관측 수신 성공으로 판정하지 않음 |
| 인지 워커 | PID402 READY, 기존 저장RGB warmup SUCCESS. 실제 새 RGB 추론·LeadSelection0, 저장영상 워밍업과 구분 |
| 제어 | `WAITING_FOR_FIRST_TICK`, Sensor READY 이전. 준비/안전/정리 full brake4회 API 반환, throttle 양수0. 정상 Behavior/Baseline Controller FOLLOW 호출·적용 NOT_RUN |
| 첫 안전중단 | frame54625, simulation **t=4.202518675476313s**, `STATIONARY_LEAD_MOVED`. 정상제어 시작 기준 상대시간은 정의하지 않음 |
| 복원/종료 | 프로젝트센서 및 워커 정리 근거는 있음. ScenarioRunner Actor전체 정리와 World 복원 최종 비교는 미확인. WSL runtime exit134, 서버exit3, supervisor exit1. 사후 관련프로세스·포트0 |
| Windows | Apply/Restore 각 정식UAC1회·exit0. 기존 두 규칙 Active/Persistent 원본 주소/포트/DeferToUser 및 앱별WER 제거 독립 readback PASS. 미복원 Windows설정0 |

### 최초 차단 원인과 뒤이은 충돌

첫 감독표본의 lead 속도벡터 `[0,0,-1.4700001478]m/s`, Ego `[0,0,-2.4500002861]m/s`였다. 수평성분은 모두0이고 z는 각각0.582400024m/0.381500125m다. 기존 `_supervise`는 lead의 3차원 속도 크기 `1.47m/s > 0.2m/s`를 정지 표적 조건 위반으로 차단했다. 즉 정상 전진이 아니라 **spawn 직후 수직 낙하 중 준비 감독이 시작된 사실**을 확인했다. 감독을 해제하거나 속도를 수평값으로 바꾸거나 기준을 완화하지 않았다. 준비가 안정되지 않았다는 원인이며 정상 FOLLOW 성공/실패 성능 비교와 다르다.

이후 공식 로그는 `Destroying ego vehicle 135` 및 중복 정리 중 `actor not found`를 남겼다. 최종 Actor 목록은 저장되지 않아 전체 정리 PASS로 해석하지 않는다. 워커는 exit0/강제kill false, 센서 cleanup 오류 없음. 정리·복원 구간에서 서버 PID15136이 **23:28:39 KST `EXCEPTION_ACCESS_VIOLATION reading address 0x00000001000002e0`**를 기록했다. WSL에는 `carla::client::TimeoutException` 10000ms 후 native 종료(exit134, 23:28:47)가 남았다. 이 순서는 서버 충돌이 Client 종료보다 먼저였음을 보여주지만 충돌을 유발한 정확한 함수·내부 원인은 미확정이다. World 복원 호출 중인지 다른 정리 작업인지 Python 단계별 종료 기록만으로 확정하지 않는다. 메모리 사용량 로그만으로 OOM을 단정하지 않는다.

소유창 Close 이후 서버 exit3(23:29:39), supervisor exit1. 프로세스·포트 해제는 확인됐지만 **정상 서버 종료는 실패**다. `world-after.json`/`world-restoration.json`/runtime `result.json`이 생성되지 않았다. 초기지도 복원 성공을 추정하지 않는다. 재개04 World복원 미확인도 그대로 유지한다. 원인 미확정 서버충돌/World복원 미확인 중단조건에 따라 허용상한2회 중1회만 사용하고 재실행하지 않았다.

### 성능 수치의 한계

초기/유일한 감독 gap9.9972709269m, GT progress0m, 해당 표본의 충돌목록0. 이는 전체 주행의 최소/최종gap 또는 정상 접근거리 기록이 아니다. 정상 접근거리·주행 최소/최종gap·센서/GT 최종 정지속도·연속 정상정지시간은 **미측정**이다. StopDuration 원본은 samples0/statusFAIL이며 정상정지0초 성공으로 바꾸지 않는다. INVALID/STALE은 센서제어 표본이 없어 NOT_EVALUATED. 안전감독 개입1종류/준비중단은 확인됐고 이를 정상 FOLLOW 정지로 세지 않는다.

runtime result가 없으므로 기존 `finalize_m4_scenario.py`는 필수 입력 부족으로 미실행. `supervisor-result.json`의 runtime_status NOT_RUN은 결과파일 부재에 따른 기본값이고 지도/Actor 실행 자체가 없었다는 뜻이 아니다. 원본은 수정하지 않고 분석폴더의 `partial-actual-assessment.json`에 단계별 실제 근거와 **NOT_PASSED**를 별도 기록했다. 가상의 runtime result/성능표본을 생성하지 않았다.

### 수정·검증·보존

실행 전 변경은 새 `m4-resume06` 승인 예산을 별도폴더로 분리한 `scripts/invoke_m4_scenario_session.ps1`, 그리고 프로젝트센서/제어 종료→인지워커 close→공식 Actor cleanup→World 복원 순서로 맞춘 `scenario_runtime.IntegratedRunner._cleanup`뿐이다. 기존 worker close는 idempotent이며 이번 actual exit0을 확인했다. 관련 신규/기존2검사PASS·PowerShell 승인/예산/구문 검사PASS. 기존 핵심76/재개05 10/저장RGB 추론 근거 재사용; 전체회귀·별도추론검사 반복0. PI/FOLLOW/센서/모델/시나리오/평가기준 변경0. 실행 후 제어·복원 코드를 추측으로 수정하지 않았다.

WER 지정폴더 덤프0, 해당 시간 Application/WER 이벤트0. 그러나 Unreal 자체 `UE4CC-Windows-8102DD4F46C03CE35B9E64981CEA4468_0000`에서 같은 PID·시각의 CrashContext(75102bytes), UE4Minidump(595343bytes), ini(112bytes)를 찾아 `resume-06/unreal-crash/`로 복사·SHA256 대조 보존했다. 덤프 확보와 원인분석 완료는 구분한다. CrashContext 원본은 UTF-16 BOM/UTF-8 XML선언 불일치여서 분석기 최초parse오류가 발생했고 BOM으로 디코딩하도록 로컬 요약스크립트만 수정했다. 원본 바이트는 그대로다.

근거: `results/m4/m4sr-20261012-stopped-lead-06/`의 initial/loaded identity, world-before, world-after-map-loading, sensors/actuation-evaluation.jsonl·commands.jsonl·sensor-ownership.json·cleanup.json, worker/cleanup.json. Windows 원본은 같은 ID `-checks/`와 `-server/`. 준비/원복·부분평가·덤프·소스manifest는 `results/analysis/2026-10-12-m4-system-integration/resume-06/`. V1 SHA256/바이트·V2 과거원문·기존미커밋/실험/FAIL 보존, commit/push/Notion0.

### 다음 작업 하나

**저장 원본과 새 Unreal 덤프로 M4 초기 Actor 안정화·정리/복원 장애를 오프라인 분석한다.** 정지 Actor가 안정되기 전에 준비감독이 시작되는 경계(`scenario_runtime._prepare_ego_vehicles`, 공식 Actor 생성/초기화 순서)를 검토하고 기존 감독·센서 기준은 유지한다. 서버충돌은 `scenario_runtime.execute`의 공식 cleanup/지도 복원 구간과 덤프로 호출 지점을 확인해야 한다. 원인 확정 전 추가서버나 새실주행을 자동 계획하지 않는다. 이번 결과는 제한된 지도/Actor 생성 경로 실증이고 DDS는 미경유, M4전체·A/B·35km/h 미완료다. 속도제어PAUSED/C1–C3 FAIL/C4 actual미검증/환경B CLEAR·EXECUTE NOT_READY 유지.

---

## 2026-10-12 재개05 — 초기 Town10HD_Opt를 Town02 로딩 전에 검사한 순서 문제 확인

**이번 동일 경로 진단에서 MAP_MISMATCH를 재현했고, 원인은 공식 지도 로딩보다 앞선 Town02 검사였다. 버전 문제나 지도 이름의 단순 표기 차이가 아니다.** 원인에 직접 해당하는 검사 시점과 기록만 수정했다. 실제 지도 로딩·수정 후 주행은 NOT_RUN이다. 재개04 원값은 유실되어 복구할 수 없으므로 이번 원값으로 과거 파일을 채우지 않았다.

### 실제 반환값과 비교

Run `m4sr-20261012-session-diagnostic-05`, 23:06:05 KST 조회. `client.get_client_version()` = **`0.9.16`**, `get_server_version()` = **`0.9.16`**. `world.get_map().name` = **`Carla/Maps/Town10HD_Opt`**; 공식 SR와 같은 마지막 경로 요소는 `Town10HD_Opt`. 설정은 버전 `0.9.16`, 지도 `Town02`.

Python `/home/WSL_USER/.venvs/m4-scenario-runner-0916/bin/python`, 실제 모듈 `/home/WSL_USER/.venvs/m4-scenario-runner-0916/lib/python3.10/site-packages/carla/__init__.py`. 수집 오류 없음. 검사 시점 `BEFORE_SCENARIO_MAP_LOADING`. 실제 원본은 `results/m4/m4sr-20261012-session-diagnostic-05/identity.json`, 단계별 `identity-00..04.json`, `world-before-validation.json`, `original-guard-error.json`에 보존했다.

기존 비교 `('0.9.16','0.9.16',observed_map)==('0.9.16','0.9.16','Town02')`에서 지도만 불일치. `observer.snapshot → validate_snapshot → runner.run` 순서였다. 공식 고정 커밋 `94ff3b8af752bad2b9d464ad5105868906aa34c0`의 `ScenarioRunner._run_openscenario → OpenScenarioConfiguration._set_carla_town`은 현재 지도가 다를 때 `load_world(self.town)`을 호출한다. 그 후 `_load_and_run_scenario → _load_and_wait_for_world → _prepare_ego_vehicles`로 이어진다. 원인 분류는 **VALIDATION_ORDER_OR_FORMAT_ISSUE(검사 순서)**이며 관측 불일치 분류 MAP_MISMATCH와 구분한다.

Launcher의 기존 Town02 실행 인자는 그대로였으나 초기 World는 Town10HD_Opt였다. 실행 인자가 초기 지도를 선택하지 못한 엔진 내부 이유는 미확정이며 Launcher를 추측으로 바꾸지 않았다. Town10HD_Opt를 Town02로 정규화하거나 모든 지도를 최종 통과시키지 않는다.

### 최소 수정

- `src/autonomy/adapters/session_identity.py`: API 원문·인터프리터·모듈·기대값·phase·Run/session·시각·부분 오류를 판정 전에 단계별 저장. 버전/지도/동시/자료불완전 구분. 읽기 전용 진단은 고정 새 승인과 Windows 준비 영수증을 요구하고 실제 제어 승인은 false.
- `scripts/run_m4_scenario.py`, `scripts/invoke_m4_scenario_session.ps1`: 기존 Launcher/안정화/소유권/창/정리를 재사용하는 읽기 전용 분기만 추가. 별도 1회 서버 예산과 소비 영수증, 기본 실행 비활성. ScenarioRunner·모델 워커·Actor·차량명령 진입 없음.
- `src/autonomy/adapters/scenario_runtime.py`: `record_session_phase`로 initial 원값 저장·검사 후 초기 World/설정/날씨/시점을 복원 기준으로 보존. 초기 지도는 관측값을 기준으로 검사하되 버전·빈 Actor·비동기/렌더링 조건은 기존 그대로. 공식 지도 로딩 후 `IntegratedRunner._load_and_wait_for_world` 입구에서 Town02·버전·Actor·설정을 **base의 설정/tick 및 시나리오 Actor 생성 전에** 엄격히 재검사한다. 기존 World 복원 경로는 초기 지도로 돌아가 비교하도록 그대로 유지. 기본 `validate_snapshot` 수정0, PI/센서/평가기준 변경0.

### 실행·검사·원복

서버1회 PID10396, 23:01:53 KST 시작. 기존 준비 게이트 PASS; 읽기 Client만 실행하고 원래 guard의 MAP_MISMATCH를 저장했다. 진단·서버·부모 supervisor 모두 exit0, 강제종료0, 남은 관련 프로세스/포트0. 지도 로딩0, World 설정 쓰기0, Actor·센서0, 명시 tick0, 추론0, 제어·주행0. 서버 자체의 비동기 시간 진행과 클라이언트 World 변경은 구분한다. **재개04 World 복원 미확인 상태 유지.** 이번 읽기 진단을 World 복원 실증 PASS로 세지 않는다.

Apply/Restore 각각 정식 UAC1회·exit0. 두 규칙 Active/Persistent 원본 주소·포트·DeferToUser와 앱WER키 제거를 독립 readback 확인. 미복원 설정 없음. 덤프 폴더/원본 보존, 덤프0·해당 Windows 오류이벤트0. 관찰 여부 NOT_CONFIRMED. 관리자 준비 스크립트 수정0.

직접 관련 최종 **10 PASS/exit0**: 원문·부분 오류 보존, 분류, 진단 승인 경계, 초기 지도와 최종 지도 분리, 버전/Actor/설정 차단 유지, 공식 mutation 전에 차단, 기존 세션 연결·cleanup·준비 영수증 회귀. 실행 전 소규모5 PASS와 진단 승인 PowerShell 분기 검사도 보존하며 합산해 부풀리지 않는다. 최초 post-fix 검사는 9 PASS/1 FAIL: 버전과 지도 모두 다른 대역에 버전 단독 오류를 기대한 fixture 오류. 버전 단독 사례의 지도를 Town02로 바꿨고 생산 기준 완화0. 별도 초기 Plan 호출에서 `.py` 직접 실행이 Windows 접근거부였으며 지정 Python으로 Plan 실행 exit0, Client0. 로그 원본 모두 보존.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-05/`의 `diagnosis.json`, `diagnostic-source-manifest.json`, `offline-01/02/03.log`, `admin-apply-result.json`, `admin-restore-result.json`, `applied-readback.json`, `restored-readback.json`, `os-after-restore.json`; 실제 생명주기는 같은 run의 `-checks/lifecycle.json`, `supervisor-result.json`, `-server/server-observation.json`. 진단 당시 소스와 이후 검사순서 수정 소스는 별도 manifest로 구분한다.

### 다음 단일 actual의 조건

새 사용자 승인 이후 기존 같은 Town02 정지lead 시험만 검토한다. 새 Run ID/원복 가능 준비/소유권·포트·정상 버전/초기 빈 World의 복원 snapshot 확보 → 공식 XOSC Town02 로딩 → Town02 최종 검사 → 기존 센서·인지·안전 게이트 → 승인된 단일주행 → Actor정리/초기지도·설정복원 검증/서버exit0/Windows원복 순서다. 이번에는 파서·지도 로딩·센서·주행·World 복원을 실증하지 않았다. M4 실제 통합은 계속 NOT_RUN, DDS 미경유. 추가 서버0·commit/push/Notion0; 속도제어PAUSED/C1–C3 FAIL/C4 actual미검증/환경B CLEAR·EXECUTE NOT_READY 유지.

---

## 2026-10-12 재개04 — 방화벽 준비 PASS / 초기 세션 검사 차단 / 설정 원복 PASS

**방화벽 준비는 통과했다. 실제 센서·인지·판단·제어·정지까지는 연결되지 않았다.** Run ID `m4sr-20261012-stopped-lead-04`. 주행 전 기술적 준비 차단이며 자율주행 성능 FAIL로 해석하지 않는다. 실제 사용자 관찰 여부는 NOT_CONFIRMED다.

| 경계 | 이번 실측 결과 |
|---|---|
| 관리자 준비 | Apply 정식UAC1회/exit0. 기존 정확한TCP·UDP 두 규칙 DeferToUser→Block 확인 후 local172.29.80.1/remote172.29.86.81/localport2000–2002 적용. Active/Persistent 일치와 원래 Action/프로그램/방향/프로필 유지 |
| WER | 앱별 DumpType1/Count2/Folder 새04 및 값형식 확인. 관리자와 실제 서버사용자 쓰기probe 성공. 덤프 확보 자체는 별도이며 이번덤프0 |
| 서버/준비 | 서버1회 PID6600, 22:34:34 KST 시작. 기존 안정화게이트 PASS, 소유창 표시 PASS. RPC 이전 보호 우회 없음 |
| 실제 연결 | WSL SR PID390에서 CARLA RPC의 버전/지도/Actor/settings/weather/view/snapshot 조회까지 반환. 이후 validate_snapshot의 버전·지도 비교에서 ValueError |
| 최초 차단 | `scenario_runtime.execute`→`m1_session_adapter.validate_snapshot`: `Session version/map mismatch`. client/server0.9.16 및 Town02 기대값 중 적어도 하나 불일치. 개별 반환값은 미보존으로 미확정 |
| 공식 파서/차량/센서 | ScenarioRunner 객체는 생성. `runner.run()` 전 실패하여 공식XOSC runtime parser·시나리오Actor·센서생성·LeadSelection·차량명령·Ego주행은 NOT_RUN |
| 인지 worker | PID409 READY, 저장D2 RGB frame5435를 이용한 기존 warmup 요청1 SUCCESS(실행코드 iterations10). 새 실시간 센서 추론은 아님. 정상close/exit0/강제종료false |
| 성능 수치 | 접근거리·최소/최종gap·정지속도·연속정지시간·주행충돌·센서오류·안전개입은 미측정. 0값/PASS로 채우지 않음 |
| 자원/World | cleanup 후 vehicle/walker/sensor 목록 없음, WSL runner 종료. World snapshot 복원/비교 경로는 완료하지 못해 raw world_restored:false 유지 |
| 서버 종료 | 기존소유창 Close, server-observation ExitCode0, 사후CARLA/CrashReport프로세스·포트0. 서버충돌 증거/해당Application오류 이벤트0, 덤프0 |
| 종료 집계 오류 | 자식과 부모가 supervisor-exit.json을 중복 생성하려 해 부모 집계 실패. 자식 원본 ExitCode0, 부모 supervisor_exit_code:null. 이를 원문대로 보존 |
| Windows 원복 | Restore 정식UAC1회/exit0. 원래 주소·포트 확인→DeferToUser 확인→앱WER 제거. 독립 readback에서 양쪽저장소가 백업과 일치, WER키 없음. 미복원설정 없음 |
| 최종 병합 | 원복 실확인 후 기존finalize 실행 exit1/NOT_PASSED. actual NOT_RUN 및 평가자료없음·기록오류 때문이며 새 주행성능 FAIL이 아님 |

### 이번 수정과 관련 검사

- 실행 전 `prepare_m4_diagnostics.ps1`: EdgeTraversalPolicy 포함한 원본과 양쪽저장소 기록, Block readback 후scope제한, 원복시scope→Edge순서, 부분실패 finally rollback, 독립 Restore 유지, 다른설정변경 발견시중단. `invoke_m4_scenario_session.ps1`도 Block 실제값을 확인.
- 명시적 Windows정책 대역5사례PASS: 정상 적용/복원 순서, 첫규칙후 두번째오류, WER만 부분적용, 두규칙+WER부분실패의실제Apply finally, 동시다른변경거부. 첫 테스트는 대역의 Action 변수 누락으로 실패했고 변수만 보완해 통과; 최초출력보존. 실제Windows적용PASS는 별도readback 근거다.
- 실행 종료 후 원본을 보존하고 두 기록 오류만 최소수정했다. `record_initial_snapshot`은 검증 전에 원값을 저장하고 원래 validate_snapshot 검사는 유지(관련1검사PASS). `Finish-Owned` 부모 영수증은 supervisor-process-exit.json으로 분리해 자식 supervisor-exit.json을 보존(대역1검사PASS). 과거 raw와 판정 수정0, 이수정후actual0.
- 기존76 PASS/저장RGB2장 실제추론 근거 재사용. 코어·PI·FOLLOW·센서·모델·freshness·시나리오·승인수치·평가기준 변경0. 실제 준비의 worker warmup은 기존실행경로의 단계이며 반복적인오프라인추론 재검증이 아니다.

### 한계와 다음 작업

초기 snapshot을 검증 이후에 기록했던 순서 때문에 최초 차단의 개별 원값을 남기지 못했다. 이전 성공 세션의 지도·버전을 이번 값으로 대체하지 않는다. 지도 준비 누락/버전 차이 중 어느 것이 실제 원인인지는 아직 확인하지 못했다. 원인 미확정과 World복원 미확인 상태에서 두 번째 서버를 추측으로 시작하지 않았다. 허용2회 중 사용1회, 주행시도0회.

다음은 수정된 기록 경계로 실제 client_version/server_version/map을 먼저 확보하는 제한된 연결 진단 하나다. 해당 원값에 따라 기존Town02 준비 경로의 최소 수정 여부를 결정하며, 현재검사 통과값을 강제로 지정하지 않는다. 이번 방화벽 충돌은 적용·원복실측으로 해결됐으므로 준비 구조를 다시 만들지 않는다. DDS는 이번경로에없고 M4전체완료 아님.

원본 `results/m4/m4sr-20261012-stopped-lead-04/`: exception.txt, result.json, final-result.json, source-manifest.json, worker/requests.jsonl·cleanup.json. Windows 근거는 같은 이름의 -checks/ 및 -server/. 준비/원복/검사는 `results/analysis/2026-10-12-m4-system-integration/resume-04/`: applied-readback.json, diagnostics-settings/, post-restore-readonly.json, offline-policy-02.log, snapshot-record-test.log, receipt-test.log, execution-closed.json, preservation-after.json. 실제 실행 소스와 종료후수정 소스를 구분하기 위해 *.actual-source 사본도 보존한다. V1·기존미커밋·actual원본·FAIL 보존, commit/push/Notion0. 아래 과거 기록은 유지한다.

---

## 2026-10-12 재개03 — 관리자 실행 허용, 방화벽 속성 충돌, 원복 실확인

**실제 센서·추론 입력부터 ScenarioRunner 차량의 정상 접근·감속·정지 및 종료까지 연결됐는가? 이번에도 준비 단계에서 차단되어 actual NOT_RUN이다.** 준비 오류는 자율주행 성능 FAIL과 구분한다. 이전 UAC 취소와 달리 이번에는 관리자 스크립트가 실행됐다.

### 승인 경계와 최소 변경

새 지시(첨부102305ed)의 실행·적용/원복·단일시험 승인을 사용했다. 실제 사용자 시청 여부는 확인하지 않았다. `observation_ready:false`, `observation_status:NOT_CONFIRMED`, `observation_confirmation_waiver:{authorized:true,run_id:이번ID,instruction_sha256:이번첨부SHA}`를 분리했다. 같은 Run ID/명시적 부울/해시/상태를 갖춘 면제만 기존 관찰 확인의 대안이며 실행·수치·진단·준비 영수증·센서·안전 검사는 그대로다.

수정: `scenario_runtime.validate_approval`, PowerShell `Read-Approval`, `run_m4_scenario.py`의 Plan 안내, `tests/test_scenario_runtime.py`의 관련 검사. 기본 비실행·기존 확인 방식 유지. Python 승인 검사2개(기존1+신규1), PowerShell 실제 Read-Approval 함수14사례 PASS/exit0. 기존 핵심76 PASS와 저장RGB2장 실제추론 재사용. 모델 추론/전체 회귀 재실행0. 코어·기준·배치 변경0.

### 실제 준비와 원복

Run ID `m4sr-20261012-stopped-lead-03`.

| 단계 | 결과 |
|---|---|
| 적용 UAC/스크립트 | 정식 요청1회, 관리자 실행됨. 22:04:29→22:04:40 KST, exit1 |
| 부분 적용 | 앱별 WER DumpType DWORD1/Count DWORD2/Folder REG_EXPAND_SZ 및 새덤프 폴더 생성 |
| 실제 오류 | prepare_m4_diagnostics.ps1 117행 첫 Set-NetFirewallAddressFilter: “사용자가 결정' 설정은 프로그램 경로와 TCP/UDP 프로토콜이 추가 조건 없이 지정된 방화벽 규칙에만 사용할 수 있습니다.” |
| 읽기 확인 | 지정 TCP/UDP 모두 ActiveStore/PersistentStore에서 EdgeTraversalPolicy=DeferToUser, 주소·포트 Any 유지 |
| 원복 | 승인된 Restore 정식 관리자 요청1회, 22:06:05→22:06:29 KST, exit0 |
| 원복 실검증 | 앱별 WER 없음, 백업과 두 규칙 값 일치, DeferToUser 유지, 관련 프로세스·TCP포트0 |
| 보존 폴더 | D:/CARLA/diagnostics/dumps/m4sr-20261012-stopped-lead-03/ — 쓰기검사41bytes만, 충돌덤프0 |
| 실제 실행 | 서버0/Client·RPC0/파서0/Actor·센서0/추론0/명령0/주행시도0 |

상위 준비 검사는 EdgeTraversalPolicy를 원래 기록·사전검사하지 않았고 이 호환성 오류를 Apply 전에 차단하지 못했다. 원본 before/current-plan은 그대로 두고 별도 `partial-apply-readback.json`에 실제 속성을 보존했다. 방화벽 첫 변경에서 거부되어 주소/포트 변경은 없었다. 원복 전후 속성 동일과 코드의 해당 속성 쓰기 없음으로 확인했다.

일반 준비 확인 질문을 추가하지 않았고 Apply 재요청0. 실제주행 자료가 없으므로 접근거리·최소/최종gap·센서/GT정지속도·연속정지시간·충돌/센서오류/안전개입은 모두 미측정이다. 0이나 PASS로 채우지 않는다. World 미생성으로 World 복원은 해당 없음, 서버 미시작으로 서버 정상종료 PASS도 해당 없음. Windows 설정 원복은 실제 실행 및 읽기 확인 PASS다. raw runtime/result가 없어 finalize 미실행.

### 다음 수정 범위 한 가지 — 아직 미승인/미적용

동일한 기존 CARLA TCP/UDP 두 규칙만 EdgeTraversalPolicy를 임시 Block으로 바꾸고 원래 DeferToUser로 돌리는 방안을 제안한다. Microsoft 문서의 Block은 NAT 경계를 넘어오는 비요청 인터넷 트래픽 차단을 뜻한다. 이번 오류가 보여준 DeferToUser의 조건 제약을 피하려는 최소 변경안이며 실제 WSL 접속 성공을 증명한 것은 아니다. [공식 Set-NetFirewallRule 문서](https://learn.microsoft.com/en-us/powershell/module/netsecurity/set-netfirewallrule#-edgetraversalpolicy).

대상 이름은 `current-plan.json`의 두 Name 그대로다: TCP Query User{168C81A7-7FE9-41E5-8C01-78F831656C62} 및 UDP Query User{E6216C22-3922-4B70-80C0-2B8255CE17A0}, 각각 뒤에 동일 CARLA exe 절대경로가 붙는다. 기존 Allow/Public/Inbound/Enabled/프로그램/프로토콜을 유지하고 주소172.29.80.1↔172.29.86.81·로컬포트2000–2002만 제한한다. 원격 접속 프로그램·다른 규칙은 변경 대상이 아니다.

추가 범위 확정 후 준비 스크립트가 EdgeTraversalPolicy까지 사전 기록하고 승인값을 검사하도록 해야 한다. Apply는 Block→주소/포트 제한, Restore는 원래 주소/포트→원래 DeferToUser 순서로 처리하고 동시 변경을 거부하며 두 저장소를 재확인한다. 이번 작업에서는 EdgeTraversalPolicy 변경과 Apply 재시도 없이 종료했다. 현재 Apply를 그대로 수동 반복하도록 안내하지 않는다.

원본 묶음: `results/analysis/2026-10-12-m4-system-integration/resume-03/`. `before.json`, `prepared-source-manifest.json`, `approval-tests.json`, `trial-approved-pending-settings.json`, `admin-apply-result.json`, `diagnostics-settings/before.json`, `diagnostics-settings/apply-error.json`, `partial-apply-readback.json`, `admin-restore-result.json`, `diagnostics-settings/restored.json`, `post-restore-readonly.json`, `execution-closed.json`, `preservation-after.json`. V1/과거 기록/미커밋·actual 원본 보존, commit/push/Notion0. 아래 이력은 수정하지 않는다.

---

## 2026-10-12 21:20 KST 재개 결과 — 관리자 취소 반환으로 실제 시험 미진입

**실제 센서·추론 입력부터 ScenarioRunner 차량의 정상 접근·감속·정지와 종료까지 연결됐는가? 이번에는 실제 실행하지 못해 확인하지 못했다.** 새 사용자 확인은 받았지만 Windows 관리자 절차가 취소를 반환했다. 사용자의 의도적인 클릭인지 원인을 단정하지 않는다.

- 새 Run ID: `m4sr-20261012-stopped-lead-02`; 실제 서버0, Client/RPC0, 센서/추론/Actor/차량명령0, 주행 시도0. 예산 미소비를 이유로 자동 재요청하지 않았다.
- 승인된 동일10km/h/간격/정지/18초 조건 유지. 실제 접근거리·최소/최종 간격·정지속도·연속정지시간·충돌·센서오류·안전감독 개입은 모두 **NOT_RUN/미측정**. 0m나 충돌0의 actual 근거로 채우지 않았다.
- `Start-Process -Verb RunAs -WindowStyle Hidden`으로 기존 준비 스크립트 Apply를 1회 요청. 21:17:23→21:19:25 KST; Windows 반환문 “사용자가 작업을 취소했습니다”. 관리자 자식 프로세스 종료코드는 null(미시작), 호출 셸은 exit1. `diagnostics_ready:false` 유지.
- 승인 경로는 `scripts/prepare_m4_diagnostics.ps1 -Action Apply -RunId m4sr-20261012-stopped-lead-02 -RecordDirectory <resume-02/diagnostics-settings> -ApprovalId user-20261012-m4-resume-02-settings-and-restore -UserApproved`. 미시작이므로 Apply 성공으로 기록하지 않는다.
- 취소 후 동일 스크립트 `-Action Plan` 읽기 확인 exit0: 앱별 WER 키 없음, 지정 TCP/UDP 두 규칙의 ActiveStore/PersistentStore 원래 Any 주소·포트와 정책 유지. 새 덤프 폴더·설정 영수증·서버/검사/raw 출력 폴더 없음. CARLA/CrashReport 관련 프로세스와 TCP2000–2002 연결0. **부분 적용 없음 / Restore 불필요**. 실제 복원 명령을 실행했다고 주장하지 않는다.
- 변경은 준비 스크립트의 필수 RunId와 해당 덤프 경로 분리뿐이다. 변경 전 사본 보존, PowerShell 구문과 읽기 Plan PASS. 코어/모델/센서/평가 기준 불변. 기존76 PASS와 저장RGB2장 실제추론 근거 재사용, 전체 검사 재실행0.
- runtime/result가 생성되지 않아 `finalize_m4_scenario.py`는 실행하지 않았다. 단계별로 Windows 준비=BLOCKED, actual 전체=NOT_RUN, 설정보존 읽기확인=PASS이며 전체 통합 PASS/FAIL로 확대하지 않는다. DDS 미경유.
- 다음 작업은 사용자 재지시에 따른 관리자 확인 완료 가능 여부 확인과 동일 단일시험 재개 하나다. 이번 승인 상태를 종료 기록과 함께 보존하며 추가 UAC/서버/실험 없이 종료한다.

원본: `results/analysis/2026-10-12-m4-system-integration/resume-02/`의 `resume-before.json`, `trial-approved-pending-settings.json`, `admin-apply-result.json`, `post-uac-readonly.json`, `execution-closed.json`, `preservation-after.json`. 아래 기존 보류 결정·검사·구현·승인 기록은 과거 원문 그대로 유지한다.

---

## 2026-10-12 최신 결정 — 사용자 요청으로 실제 실행 보류

사용자가 **“이번에는 실행 보류·현재 결과 저장”**을 선택했다. 관리자 권한 확인창을 다시 열지 않고 CARLA 서버·Client/RPC·주행을 수행하지 않는다. 기존 승인·관찰 준비 답변은 보류 이후의 새 실행에 재사용하지 않는다. 추후 실제 실행은 새 재개 지시와 관찰 준비 확인 이후에 검토한다.

완료된 코드·핵심76 PASS·저장RGB2장 실제 추론 결과를 보존한다. 실제 CARLA 통합/정상 정지는 NOT_RUN이다. 직전 읽기 확인에서 WER/방화벽 변경 없음, 서버·관련포트0이며 이번 답변 이후 설정·코드 변경과 추가 시험도 없다. 아래의 권한창 재요청 대기 문구는 과거 상태다.

---

# M4 단일 정지 선행차 실행 연결 — 2026-10-12

## 현재 판정

**실제 센서부터 차량 적용·정상 정지까지의 코드 연결은 구현했고, 실제 CARLA 폐루프 성공은 아직 확인하지 않았다.** 20:05 KST 기준 서버/Client/RPC/실제 주행 0회. 새 시험 조건·화면 관찰 준비·CARLA 전용 WER/방화벽 변경과 원복은 이번 사용자 답변으로 승인됐다. 그러나 Windows 관리자 확인이 취소되어 설정 스크립트가 시작되지 않았다. 변경 0, 서버 예산 소비 0이며 보호 검사를 우회하지 않는다.

이번 증거 묶음: `results/analysis/2026-10-12-m4-system-integration/`. 이전 결과와 FAIL은 그대로 둔다. 실제 시행 시 독립 Run ID는 `m4sr-20261012-stopped-lead-01`이다.

## 구현한 단일 경로

`scripts/invoke_m4_scenario_session.ps1` → 기존 Launcher/준비검사/소유 창 표시 → WSL `scripts/run_m4_scenario.py` → 같은 프로세스의 `ScenarioSession` 등록 → 공식 AssignControllerAction/ActorControl/ScenarioController → borrowed Ego의 GNSS/IMU/RGB/Radar → 별도 M3 추론 프로세스 → 기존 FrontPipeline/LeadSelection → ScenarioCoreBridge/Behavior/Baseline Controller → ScenarioActuation 안전감독·단일 적용 → 독립 평가 → 센서/워커·SR Actor 정리·World 복원 → Windows 서버 종료 → `scripts/finalize_m4_scenario.py`의 근거 병합.

ROS2/DDS는 이 제어 경로를 거치지 않는다. 기존 별도 DDS PASS는 유지하며 CARLA–ROS2–SR 전체 통합으로 부르지 않는다.

| 파일 | 실제 연결/책임 |
|---|---|
| `src/autonomy/adapters/scenario_detector_process.py`, `scripts/scenario_detector_worker.py` | SR NumPy1.24.4와 기존 M3 NumPy2.2.6 환경 사이의 실제 RGB 전달. 바이트·원본 frame/time/센서·요청/session·체크포인트 해시 검증, 2초 응답 제한, 오류 후 재개 차단 |
| `src/autonomy/adapters/scenario_runtime.py` | 공식 SR subclass, Ego 생성 후 hook 전에 세션 등록, 승인·같은 실행 준비 영수증·일회 소비 확인, run-local XOSC, 기존 NO_CATCH_UP, 원상태 보존·복원·판정 병합 |
| `src/autonomy/adapters/scenario_session.py`, `scenario_controller.py` | 기본 명령 적용 비활성. 같은 승인 세션에서만 적용 경계 연결. 첫 tick 준비 브레이크, 기존 Ego readiness, 최초 lead 준비 한도, 오류 즉시 정지·정리 |
| `src/autonomy/adapters/scenario_sensors.py` | 기존 SensorEgoProvider/검출/Radar 결합 재사용. 원본 BGRA 무손실 저장과 frame/time 연결, GNSS/IMU 포함 종료 후 callback 폐기 |
| `src/autonomy/adapters/scenario_actuation.py` | GT는 독립 gap/차체/충돌/배치·정지 평가 및 veto(차단)만. 제안 명령·최종 명령·적용 시도/API 반환·다음 물리 관측 분리. 소유 충돌 센서만 정리 |
| `src/autonomy/m3_follow.py`, `adapters/scenario_bridge.py` | 기존 검증 조건을 공유 함수로 추출하고 요청속도만 선택적으로 BehaviorConfig에 전달. 기본20km/h·Baseline PI·원래 감속/정지식·freshness 불변 |
| `scripts/prepare_m4_diagnostics.ps1` | 승인된 앱별 WER/기존 방화벽2개만 Apply/Restore. 기본 Plan. 실제 적용 아직 안 됨 |

기존 XOSC/JSON/route는 변경하지 않는다. 해당 실행에만 XOSC의 session과 actuation을 명시적으로 설정한다. 승인 JSON만으로 독립 CLI를 실행할 수 없으며 Windows 준비 통과·표시·서버 PID/생성시각에 묶인 영수증이 필요하다. 세션 일회 소비와 신규 출력 경로로 과거 준비 기록의 재사용을 막는다.

SR만 World tick을 호출한다. 정상 Manager tick은 기존 pacing을 통과한다. 공식 초기 준비 tick과 Actor batch tick까지 모두 같은 pacing을 거쳤다고 주장하지 않는다. callback·워커는 추가 tick을 하지 않는다. 시뮬레이션 시각은 센서 정합성에, 같은 프로세스의 monotonic 시각은 timeout에 사용한다.

## 이번에 확정된 시험 수치

| 항목 | 사용자 확인값 |
|---|---|
| 환경/배치 | CARLA0.9.16 / Town02 road12 lane−1 / 기존 MKZ2020 Ego·정지 lead / 초기 GT 범퍼 간격9.5–10.5m |
| 요청속도 | 10km/h 상한. 기존 FOLLOW가 더 낮게 제한할 수 있음. 기존 기본20km/h 변경 아님 |
| 정상 접근 | 센서 READY/유효한 lead 이후 센서·GT 전진/접근 각각≥1m, 실제 이동 필요 |
| 정지 | 기존 목표 간격3m, 독립 GT 최종 허용2.5–4.5m. 센서·GT≤0.2m/s 연속1초 |
| 안전 | GT gap<2m, 충돌, 차체/경로 이탈, 예상 밖 차량/보행자/신호, lead 이동, 입력/추론/세션 오류는 중단 |
| 준비/종료 | 기존 Ego 센서 준비 계약 그대로. 첫 lead 확인까지 최대2초/전제동. 공식 시나리오 관측창18초이며 단순 시간 종료는 PASS 아님 |

이전20km/h 요청에서는 gap10m에서 FOLLOW 초기 상한 약16.8km/h. 관측 age0.25s 동안 이동+2m/s² 이상적 감속거리+목표gap3m를 합하면 약9.61m로, PI/차량 지연을 빼고도 여유가 약0.39m였다. 승인된 요청10km/h를 같은 단순 계산에 넣으면 약5.62m다. **이 계산은 시험 요청속도 선정 근거일 뿐 검증된 제동거리나 실제 안전 보장이 아니다.**

준비 중 유효한 absence(대상 없음)는 가속하지 않고 기다린다. INVALID/STALE/GT 출처는 준비 대기로 숨기지 않는다. 시작 뒤 소실은 정지·재개 차단. 초기 요청 상한이 더 낮아 Behavior가 CRUISE일 때도 유효 lead/lead_gap_limit를 계속 요구한다. 최종 정상 정지 유지시간에는 FOLLOW 및 낮은 목표속도를 요구한다. 준비 브레이크/GT veto/예외 정지는 정상 FOLLOW 성공이 아니다.

## 검사와 실제 추론 근거

- `core-checks-01.log`: 기존 hook/bridge/FOLLOW/freshness/handoff **38 PASS, exit0**.
- `integration-final.log`: runtime14 + actuation17 + worker7 = **38 PASS, exit0**. 합계 서로 다른76개 검사이며 반복 실행을 합산하지 않았다.
- `official-hook-new/official-hook.json`: 공식 XSD, get_controller→ActorControl→ChangeActorControl/UpdateAllActorControls PASS. World/센서/모델은 명시적 대역. Client/tick/차량 적용0. **전체 runtime parser NOT_RUN**.
- `runtime-import.json`: 실제 WSL 격리 환경의 공식 ScenarioRunner와 새 진입점 import/default Plan PASS. Client 생성은 검사에서 금지했다.
- `worker/actual-stored-02/actual-worker-result.json`: 기존 D2 run04 RGB frame5435/5436의 **실제 RF-DETR 추론 2/2 PASS**, 검출113/117개. Nano384 FP32, 기존 weights SHA/원본1280×720 좌표와 RGB 변환 확인. 원래 frame/time/센서ID 보존. SR 호출자와 기존 인지 환경을 분리했고 워커exit0/잔존0/강제종료0.
- 실제 추론 왕복 약0.0368/0.0749초. 50ms를 넘은 표본이 있으므로 NO_CATCH_UP가 필요하다. 저장 입력 결과는 이번 CARLA 센서 수신이나 정상 FOLLOW 성공이 아니다.
- PowerShell 준비/세션 스크립트 구문 및 세션 기본 Plan PASS. Apply/Restore/실제 CARLA 경로는 아직 미실행이다.

최초 Windows TEMP 접근 오류, 워커 메타데이터 키 불일치, 테스트 대역 frame 자료형·Behavior 기대값 오류, 종료 후 GNSS/IMU callback 유입 재현은 각각 원본 로그를 보존했다. 워커 키/lease-local callback guard/테스트 연결만 수정하고 관련 검사로 확인했다. 소스 리뷰에서 warmup 파일 경로와 부분 실패 시 정리 예외 격리도 수정했다. 기존 실제 FAIL이나 평가 기준을 변경하지 않았다.

## 실제 실행 차단 상태와 다음 실행

`trial-approved.json`에 이번 승인값을 기록했으나 `diagnostics_ready:false`다. 관리자 변경 승인 자체는 받았지만 `Start-Process -Verb RunAs`가 Windows UAC 취소를 반환했다. `diagnostics-uac-attempt-01.json`에 이 사실을 기록했다. 바깥 셸은 오류 뒤 null 프로세스를 참조하며 exit0을 반환했지만 **이는 설정 성공이 아니다**. Apply의 before/applied 파일과 변경 폴더가 생성되지 않았다. 동일 권한 확인 창을 다시 열지 사용자 답변을 기다린다.

허용받은 설정은 CARLA 실행파일 하나의 WER 미니덤프(Type1/Count2/새 D: 폴더)와 기존 TCP/UDP 규칙을 Windows172.29.80.1↔WSL172.29.86.81/2000–2002로 한정하는 변경뿐이다. 완료 후 원래 두 규칙/앱별 키 상태로 복구하고 덤프는 남긴다. WER 설정은 덤프 확보를 보장하지 않으며 이전0xC0000409 근본 원인은 미확정이다.

설정 적용/검증 후에만 `execution-approval.json`을 준비하고 `invoke_m4_scenario_session.ps1 -Execute -ApprovalPath <해당 파일>`로 한 번 진입한다. 원인 불명 추가 프로세스·충돌은 기존 준비검사로 차단한다. 실제 runtime 결과와 외부 종료 기록을 `finalize_m4_scenario.py --run-id m4sr-20261012-stopped-lead-01`로 병합한다. 정상 주행1회·서버최대2회 예산, 주행 성능 재시도 금지이며 현재 예산소비0. wrapper는 더 보수적으로 runtime 진입 자체1회를 소모한다. 실패를 숨기려고 반복 실행하지 않는다.

## 보존

시작 HEAD `1a41596742b8e3f911b3768eb3d0894581fc3fce`; 시작 상태·716개 파일 SHA는 `before.json`에 기록했다. V1 원문 SHA256 `fc18118726a656bd3100cb5d3694be8b72ca5ba8fceceba1870f64bc0a0fde94`를 유지한다. 원본 M3/M4·기존 실제 결과·미커밋 코드, 기본 Baseline, 속도제어PAUSED/C1–C3 FAIL/C4 actual 미검증/overshoot OPEN, 환경B CLEAR/EXECUTE NOT_READY를 보존한다. commit/push/Notion/설치0. 새 실제 성공을 아직 기록하지 않는다.
