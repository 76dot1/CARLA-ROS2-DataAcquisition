from pathlib import Path
import hashlib,json

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
before=json.loads((HERE/'before.json').read_text('utf-8'))
for name,digest in before['files'].items():
    assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest, name
base='docs/M3_URBAN_ENDPOINT_ACTUAL_2026-10-10.md'
summary='''승인된 `m3urban-20261010-endpoint-01` 실제 주행 **1회 PASS(Town02 ego-only 단일 범위)**. A RED20.900000311s → GREEN2/재출발 → 약90.040352° 좌회전 → B RED26.500000395s → GREEN2/통과 → 종점 정지 완료. B 정지로 조기 종료하지 않았다. 종점 sensor/GT 평면거리 각각0.249176072m, 잔여거리0.249176010m, 최종속도0/0m/s, 연속정지1.000000014901s(21표본). collision/control INVALID/ABORT/관측된 적색위반0, 명령1691/1691/1691, 차체 최소여유+0.443895296m. 정리/복원 정상, runner/server exit0, 관련 포트 해제 확인. 원본 PASS_PENDING_SERVER_EXIT는 수정하지 않고 별도 assessment로 PASS를 판정했다.

요청20km/h 대비 sensor max22.019349353/GT max22.040094010km/h **overshoot OPEN** 유지. SAFETY_STOP24=A UNKNOWN2+B UNKNOWN19+GREEN1대기3이며 원관측 invalid도 별도 존재한다. 안전정지 시 throttle0/brake>0, 중대 센서고장 주입시험은 NOT_EXERCISED. 이 결과는 속도목표·반복성·M3전체 완료가 아니다. curve lead RESEARCH/PAUSED 및 M4/M5 미완료 유지.

기존 설치 지도 검사를 이번에1PASS/0SKIP(exit0)로 실행했다. 경로213점/109.140007249m, 정상 종점정지와 차체 조건 양립 확인. 마지막72개71PASS/1SKIP 이후 source/config/test/scripts285파일 변경0이며 전체72개를 이번에 재실행한 것은 아니다. 시작400파일 원본 보존,6문서에만 누적기록. 기존 FAIL/10월2일PASS/10월3일DEMO는 그대로다. 기능코드/config/test/정책/renderer 변경0, 추가actual0/모델추론0/설치0/튜닝0/commit0/push0/Notion0.
'''
entry=f'''## 2026-10-10 — Endpoint 단일 actual PASS / 속도 초과·UNKNOWN 미해결

{summary}
HEAD `8f9914a86d1f831563b457260b7f434609dbcb03`, 시작 modified10/untracked92/staged0/lock0. 실제 GitHub main NOT_VERIFIED. [실행 흐름·정량결과·판정·보존 근거]({base}). 아래는 과거 시점의 기록이며 NOT_RUN/미승인 등의 표현을 현재 상태로 읽지 않는다.

---

'''
next_entry=f'''## 2026-10-10 — 다음 한 가지:20km/h overshoot 저장 로그 원인 분석 범위 검토

Endpoint 실제1회는 **PASS**로 종료했다. A/B RED대기·GREEN2·좌회전·B통과·종점 양쪽속도0/1초 정지·cleanup·server exit0 확인. 같은 승인을 추가 actual에 재사용하지 않는다. 최종 sensor/GT 종점거리0.249176072m, 명령1691회 모두 완료. [정확한 범위와 원본 근거]({base}).

다음 제안은 기존20km/h 요청 대비GT22.040094010km/h overshoot의 **저장 로그 기반 진단** 하나다. target/sensor/GT 속도, PI 출력, throttle/brake와 지연을 대조해 확인된 사실과 원인 가설을 분리한다. 이번 실제검증 승인에는 다음 구현·gain튜닝·추가actual이 포함되지 않는다. B UNKNOWN19/SAFETY_STOP24도 숨기지 않으며 curve lead는RESEARCH/PAUSED 유지.

지금 행동1개: 저장 로그만 사용하는 overshoot 원인 분석 범위를 검토한다.

다음 작업 시작 문장: “Endpoint actual 결과를 확인했다. 기존20km/h overshoot의 저장 로그 기반 원인 분석만 진행해 줘. 코드·gain·설정 변경과 추가 actual은 하지 마.”

아래는 이전 요청과 당시 권한이며 현재 작업 승인으로 재사용하지 않는다.

---

'''
handoff=f'''# 2026-10-10 최신 인계 — Endpoint 단일 actual PASS / 다음 지시 대기

{summary}
이번 직접 승인에 따른 서버1개(PID12052,UTC2026-10-10T04:42:26.8473072Z)/runner1회(PID24276)만 실행했다. 초기 지도Town10HD_Opt는 actor0 확인 후 기존 prepare_town02 절차로 같은 서버에서Town02를 준비했다. runner 전 화면 표시와 새 PID 신원을 확인했고 자연 신호주기/단일tick을 유지했다. 실행13:47:03.562414–13:48:59.343934 KST. server WM_CLOSE1회/강제종료0, supervisor exit0와포트해제. 이 세션의 PID/actor/frame을 다음 세션에 재사용하지 않는다.

원본 `results/m3/m3urban-20261010-endpoint-01/`, 전후manifest/assessment/receipt는 동명의`-checks/` 및 `-server/`. 기존 sparse RGB만 저장됐고 종점 전체RGB/영상은 새로 저장되지 않았다. 화면 표시를 영상 녹화로 표현하지 않는다. 285코드/config/test/scripts 변경0; 시작400파일의 기존부분 보존·6문서누적 확인을 preservation-after.json에 기록한다. HEAD8f9914a86d1f831563b457260b7f434609dbcb03,remote main NOT_VERIFIED. 추가실행/수정/튜닝을 시작하지 않고 다음 지시를 기다린다.

다음 제안 하나는 **20km/h overshoot 저장 로그 기반 원인 분석**의 사용자 검토다. [상세 실제 결과]({base}). 아래는 과거 인계이며 당시 NOT_RUN/미승인/다음 행동을 현재 상태나 권한으로 재사용하지 않는다.

---

'''
log='''

## 2026-10-10 — Endpoint 실제 검증1회 PASS 및 정상 종료

'''+summary+'''
사전 source285/보존400파일 확인, 설치 로컬지도 기존SKIP시험1PASS/0SKIP. 정상목표에서차체기하 양립하나+.5m overrun 일부미승인junction76 위험을 확인해 기존차체guard 유지. 일반권한프로세스/포트조회 접근거부는 승인된 읽기권한으로 해소. 최초 API 지도는Town10HD_Opt라검사exit1, actor0 확인후기존SessionObserver로Town02준비/검증exit0. 새서버1개/주행1회, source/config unchanged. 분석도구최초body_assumption 자료형오류exit1은 실제bounding_box_corners 사용으로분석만수정, actual재실행0. diagnostics 보존.

원본result PASS_PENDING_SERVER_EXIT/ENDPOINT_STOP_COMPLETED, endpoint frame60517–60537/t128.753908243–129.753908258. runner13:47:03.562414–13:48:59.343934 KST/exit0. 소유서버PID12052신원재확인/WM_CLOSE1회/server supervisor13:49:20.376129 exit0/13:49:32.832275포트해제. 실제원본121,310,899bytes. 종점전체RGB/별도영상은저장안됨,프레임대체0. 원격main NOT_VERIFIED. 다음은overshoot저장로그원인분석범위검토하나,사용자확인전추가작업0.

상세 [M3_URBAN_ENDPOINT_ACTUAL_2026-10-10.md](M3_URBAN_ENDPOINT_ACTUAL_2026-10-10.md). 과거원문/실패/원본실행근거는보존하고이번결과를추가한다.
'''
decision='''

## 2026-10-10 — Endpoint 실제 검증 범위와 성공 해석

사용자 직접 승인된Town02/20km/h/ego-only Endpoint actual 최대1회만 수행했고전체목표흐름과종점정지/정리/server exit0를확인했다. 새알고리즘/정책결정이나gain/threshold수정없음. 원본PASS_PENDING_SERVER_EXIT를수정하지않고서버종료/포트해제를별도assessment로결합해단일시나리오PASS로판정한다. 소스285파일해시불변이다.

Endpoint위치허용0.5m와whole-body검사는동시에필요하다. 정상0.25m전정지기하는안전경계와양립하지만종점+.5m 일부자세는미승인교차로이므로위치조건만으로허용범위를확장하지않는다. GT는평가/안전감독에만사용하며센서관측을보정하지않는다.

이번최고GT22.040094010km/h는overshootOPEN, B UNKNOWN19와SAFETY_STOP24도미해결품질사항이다. 중대fault주입/반복성/M3전체PASS로일반화하지않는다. 다음권장한가지는기존overshoot의저장로그원인분석범위검토이며추가actual/튜닝승인을뜻하지않는다. 과거10월2일B-stopPASS/원본FAIL과10월3일DEMO는그대로다.
'''
changes={'STATUS.md':('prepend',entry),'PROJECT.md':('prepend',entry),'NEXT_ACTIONS.md':('prepend',next_entry),
    'CHATGPT_HANDOFF.md':('prepend',handoff),'docs/DEVELOPMENT_LOG.md':('append',log),'docs/DECISIONS.md':('append',decision)}
saved=HERE/'documents-before';saved.mkdir(exist_ok=False)
receipts=[]
for name,(operation,extra) in changes.items():
    path=ROOT/name;old=path.read_bytes();backup=saved/name;backup.parent.mkdir(parents=True,exist_ok=True)
    with backup.open('xb') as f:f.write(old)
    added=extra.replace('\n','\r\n').encode('utf-8')
    path.write_bytes(added+old if operation=='prepend' else old+added)
    assert old in path.read_bytes()
    receipts.append(dict(path=name,operation=operation,old_sha256=hashlib.sha256(old).hexdigest(),added_bytes=len(added),old_content_preserved=True))
with (HERE/'documentation-edits.json').open('x',encoding='utf-8') as f:json.dump(receipts,f,indent=2)
print('6 documents updated with original bytes preserved')
