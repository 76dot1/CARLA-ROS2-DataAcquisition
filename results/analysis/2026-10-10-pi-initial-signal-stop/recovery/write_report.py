"""Finish the missing report/design using preserved, verified saved calculations."""
from pathlib import Path
from datetime import datetime,timezone,timedelta
import json,hashlib
HERE=Path(__file__).resolve().parent;A=HERE.parent;ROOT=A.parents[2]
def read(n):return json.loads((A/n).read_text('utf-8-sig'))
E=read('initial-13-samples.json');S=read('summary.json');V=read('validation.json');CB=read('candidate-summary.json');BB=read('baseline-summary.json')
prefix='../results/analysis/2026-10-10-pi-initial-signal-stop/'
def link(label,name):return f'[{label}]({prefix}{name})'
def table(headers,rows):return '\n'.join(['|'+'|'.join(headers)+'|','|'+'|'.join('---' for _ in headers)+'|',*['|'+'|'.join(map(str,r))+'|' for r in rows]])
category={'GREEN1_CONFIRMATION_WAIT':'G1','RGB_VALID_UNKNOWN':'U'}
time_table=table(['Control','제어시각(s)','RGB source','RGB시각(s)','Age(s)','원RGB','GREEN count','분류'],[
    [r['frame'],f"{r['time']:.9f}",r['source_frame'],f"{r['source_timestamp']:.9f}",f"{r['source_age_s']:.9f}",r['raw_rgb'].upper(),r['green_count'],category[r['classification']]] for r in E])
pixel_table=table(['Control','ROI [x0,y0,x1,y1)','R/Y/G 픽셀','같은 source BGRA','센서 km/h','GT km/h','진행 s(m)'],[
    [r['frame'],str(r['roi']),'/'.join(str(r['support'][c]) for c in ['RED','YELLOW','GREEN']),'있음' if r['image_files'] else '없음',f"{r['sensor_kmh']:.6f}",f"{r['gt_kmh']:.6f}",f"{r['progress_m']:.6f}"] for r in E])
groups=table(['제어 frame','표본','첫/끝시각 span(s)','명목 표본×0.05(s)','다음 명령까지 ZOH(s)'],[
    [f"{g['first']}–{g['last']}",g['samples'],f"{g['observed_span_s']:.9f}",f"{g['nominal_sample_time_s']:.2f}",f"{g['command_zoh_s']:.9f}"] for g in S['early_groups']])
freq=[]
for name,doc in [('Baseline',BB),('Candidate',CB)]:
    for identity in ['467','461']:
        q=doc['signal_frequency'][identity];cat=q['safety_categories']
        freq.append([name,'A' if identity=='467' else 'B',q['raw_samples'],q['raw_valid_unknown'],q['raw_invalid'],cat.get('RGB_VALID_UNKNOWN',0),cat.get('GREEN1_CONFIRMATION_WAIT',0)])
frequency=table(['실행','신호','raw 관측','raw valid UNKNOWN','raw invalid','UNKNOWN 안전명령','GREEN1 안전명령'],freq)
core_inputs=[]
manifest=read('input-manifest.json')
for run in ['m3urban-20261010-endpoint-01','m3urban-20261010-endpoint-pi-release-01']:
    for name in ['control.jsonl','signal-frames.jsonl','signal-ticks.jsonl','tick-requests.json']:
        p=f'results/m3/{run}/{name}';core_inputs.append([p,manifest[p]])
hash_table=table(['원본 경로','SHA256'],core_inputs)
trajectory=table(['첫 throttle 후(s)','Baseline 진행(m)','Candidate 진행(m)','Baseline GT(km/h)','Candidate GT(km/h)'],[
    [f"{r['requested_relative_s']:.2f}",f"{r['Baseline']['progress_m']:.6f}",f"{r['Candidate']['progress_m']:.6f}",f"{r['Baseline']['gt_kmh']:.6f}",f"{r['Candidate']['gt_kmh']:.6f}"] for r in read('trajectory-alignment.json')])
text=f'''# M3 Urban PI 후보 1 — 초기 A 신호 안전정지 분석 및 전원 종료 후 복구

## 결론과 판정 경계

**이번 원인 분석은 B — 부분 확인(PARTIALLY_CONFIRMED)이다.** 13개 제어 표본의 직접 원인과 신호→판단→제어 연결은 모두 확인했다. 원본 RGB UNKNOWN 10개와 정상 GREEN1 확인 대기 3개다. UNKNOWN 9개 고유 source 중 4개에는 같은 시각의 원본 BGRA가 있어 ROI 안의 녹색 지지량 부족을 재현했다. 나머지 5개 source는 픽셀이 없어 더 깊은 영상 원인은 NOT_VERIFIED다.

**기존 actual 판정은 기능 PASS / PI 공식 성능 NOT_EVALUATED / 종합 D를 유지한다.** 이번 B는 원인 분석의 완성도이며 실제 주행 결과를 B 또는 PASS로 재판정한 것이 아니다. 후보는 기본값 미채택, Controller 기본은 Baseline, overshoot OPEN이다.

직접 원인은 ‘13번 멈춘 숫자’가 아니라 그 명령들이 **첫 정상 throttle부터 경로0–40.1m까지 연속 정상 CRUISE라는 고정 평가조건을 분할한 것**이다. 첫 GREEN1 한 표본만으로도 최초 비교 구간이 끊겼다. 안전 표본을 버리거나 시작점을 옮겨 이어 붙이지 않았다. 실제 최고 GT21.668653km/h, 목표 도달5.95초, MAE/RMSE 악화도 유지한다.

## 전원 종료 이후 복구

사용자가 Windows/Codex 전원 종료를 알린 뒤 먼저 현재 파일과 Git을 읽었다. 전원 종료의 정확한 시각·Windows 이벤트 로그·클라우드 동기화 완료는 확인하지 않았다. 과거 CARLA 종료 receipt를 이번 재시작 증거로 쓰지 않았다.

- 현재 branch `main`, HEAD `8f9914a86d1f831563b457260b7f434609dbcb03`. 복구 시작 modified11/untracked98/staged0/lock0. 실제 원격 main은 NOT_VERIFIED다.
- 기존 분석 폴더에는 **57파일**이 있었다. 각각 크기·최종수정 UTC·SHA256을 {link('복구 전 목록','recovery/analysis-files-before.json')}에 기록했다. 기존 분석 전 manifest의 **1,103파일은 모두 같은 해시**였다. 누락·손상·임시/0byte 파일 발견0, JSON19개 완전 파싱, Python 구문 검사 통과다.
- 기존 PNG12개(4개 그래프+8개 문맥 crop), PDF4개, SVG4개를 끝까지 읽어 확인했다. {link('그림 검증','recovery/asset-validation.json')}의 **20개 자산/4개 그림을 재사용**했다. 재계산·재생성0이다.
- 최초 프로세스 조회는 제한 권한 CIM 접근 오류(exit1)였다. 읽기 권한으로 재확인한 21:09:22 KST에는 Python/CARLA0, TCP2000–2002에 PID0/상태11(TIME_WAIT)의 종료 대기 연결만 관측됐다. 임의 종료하지 않았다. 21:10:56 KST의 새 {link('환경 기록','recovery/environment-current.json')}은 Python/CARLA0, 해당TCP/UDP0이다. 과거 연결의 출처는 추정하지 않았다.
- 최종 보고서는 존재하지 않았고 저장된 실험 설계안도 없었다. 이 두 문서 작업과 상태 누적·종료 감사를 이번 재개 후 완성했다. 이전 계산을 덮어쓰지 않았다.

|단계|복구 시 실제 상태|이번 조치|
|---|---|---|
|입력 해시·13표본·source/pose/freshness|COMPLETE_VERIFIED|기존 파일·원본 대조|
|신호/Behavior/Controller 재구성|COMPLETE_VERIFIED|저장된 검증·시계열·스크립트 확인, 재실행0|
|후보 입력→Baseline 명령 대조|COMPLETE_VERIFIED|저장된 명령을 원본과 대조, 재구성 재실행0|
|ROI/HSV·픽셀·구간/궤적 통계|COMPLETE_VERIFIED|기존 결과 사용; 원인 미확정 범위는 유지|
|그림 A/B/C/D|COMPLETE_VERIFIED|파일 decode·입력 경로 확인 후 재사용|
|최종 보고서·저장된 실험 설계|NOT_STARTED|이번에 작성|
|상태문서 누적·최종 보존 감사|NOT_STARTED|이번에 완료|
|전원 종료로 인한 손상|확인된 항목 없음|손상을 가정한 복구·삭제·덮어쓰기 없음|

{link('복구 검증 결과','recovery/saved-work-verification.json')} 참조. 과거 stdout 로그에는 프로세스 종료 코드 전용 receipt가 없다. 대화의 당시 도구 응답은 최종 분석·추가진단·그림·source검사에 exit0을 기록했지만, 누락된 파일 필드에 과거 exit0을 새로 채워 넣지 않았다. 복구 검사는 별도 새 실행/exit0이다.

`analysis-run-01/02/03.log`는 분석도구 작성 중 JSON의 tuple/list 표현 및 SimulationClock 타입·인수 순서 오류를 보존한 기록이다. 실제 주행 실패나 전원 종료 손상이 아니다. `plots-run-01.log`는 차트 API 속성 오류이며 뒤의02에서 해결됐다. `analysis-run-04.log`의 `replayed_fields:19`는 메타데이터 오기이고, 실제 비교 목록과 현재 validation은16이다. 모두 삭제·수정 없이 보존했다. 이번 복구에서는 해당 분석 스크립트를 다시 실행하지 않았다.

## 입력과 증거 범위

Baseline=`m3urban-20261010-endpoint-01`, Candidate=`m3urban-20261010-endpoint-pi-release-01`. CARLA0.9.16/Town02/20km/h/ego-only/Endpoint 실제 원본을 읽었다. 전체 경로·SHA256은 {link('입력 목록','input-manifest.json')}에 있다. 핵심 원본 해시는 다음과 같다.

{hash_table}

추가 입력은 두 실행의 `registered-targets.json`, `scenario.json`, `result.json`, sensor settings·raw GNSS/IMU, front packets/callbacks/BGRA inventory, 과거 고정 평가파일·분석결과, 현재 소스와 지정된 기존 보고서다. 센서 raw와 RGB packet은 초기 source chain을 검증했고, 전구간 신호/제어 재구성에는 저장된 센서 EgoState를 사용했다. 이번에 GNSS 측위 전체를 새로 재생했다고 표현하지 않는다.

없는 자료는 source35244 및35256–35260의 원본 픽셀, 정확한 rendered camera pitch/roll, 독립 GT 신호색·phase elapsed다. `signal-ticks.jsonl`의 모든 label은 `UNLABELED / RGB_ONLY_NO_GT_COLOR_QUERY`다. GT 차량 속도는 평가용으로 사용했으며 GT 신호를 센서 관측으로 바꾸지 않았다. 후속 시각의 이미지로 누락 source를 대신하지 않았다.

## 13개 표본의 전체 대응

G1=`GREEN1_CONFIRMATION_WAIT`, U=`RGB_VALID_UNKNOWN`. `OBSERVATION_INVALID_OR_MISSING`, `OTHER_CONFIRMED_REASON`, `NOT_VERIFIED`로 분류된 초기 표본은0이다. 다만 영상 배경 원인의 미확정은 아래에 별도로 남긴다.

{time_table}

{pixel_table}

**13개 모두 공통으로 실제 확인한 값:** 관측 대상 A/static XODR467/session actor33, cache target467/actor33. RGB 및 pose는 같은 source frame/time, raw valid=true/error=null, ROI in-bounds, 기존 freshness 통과. 최종 TrafficSignalObservation은 relevant=true/state=unknown/valid=true이고 Behavior는 EMERGENCY_STOP, mode는 SAFETY_STOP, MotionTarget0m/s·stop_required=true·target point=None, throttle0/brake1, attempted/returned/cycle_completed=true다. 직접 reason은 전부 `unknown_or_invalid_signal`, binding은 `safety`와 해당 reason이다. G1의 원RGB가 GREEN이라는 사실을 최종 UNKNOWN과 혼동하지 않는다.

표에 없는 정밀 원값, source/cache/consume 단조시각, 원본/최종 observation 전체, RouteProgress의 front_s/remaining_m, 모든 cap·reason은 {link('13표본 전체 JSON','initial-13-samples.json')}에 있다. 표의 속도·진행·시각은 반올림 표시이며 JSON이 정밀 원값이다. 이름 `RGB_VALID_UNKNOWN` 등은 분석 범주이고 원본 reason과1:1 대응하지 않는다.

### 3개 연속 명령 구간

{groups}

ZOH는 해당 명령이 다음 기록 시각까지 유지된다고 집계하는 방식이다. 총0.650000009686초이며, 첫/끝 timestamp의 span 합은0.500000007451초다. 실제 차량이 정지해 있던 시간·소실된 가속시간·목표 도달 지연과 같지 않다. 13회는 제어 표본 수, 별개의 정지 사건은3구간이다.

## Source 수신·소비·GREEN2 계약

{link('원측정 연결 검사','source-chain-validation.json')}에서 초기13개 제어가 사용하는12개 고유 RGB source를 packet(sensor139/1280×720/BGRA8/3,686,400bytes/PAIRED/valid), ENQUEUED callback, 같은 frame/time의 GNSS·IMU, tick 요청과 연결했다. arrival≤enqueue≤collector consume≤signal produced≤cache insert≤control consume의 기록 순서가 유지된다. 실제 픽셀이 현재 저장됐는지와 당시 정상 payload를 받았는지는 구분한다.

source35277은 control35278/35279에서 반복 소비됐다. 두 번째 age0.100000001490초는 기존0.25초 freshness 이내다. source35278의 raw GREEN은 signal 기록에는 있으나 control에는 소비되지 않았다.

|사건|단조시각(s)|의미|
|---|---:|---|
|source35277 cache|25561.171|UNKNOWN 결과 저장|
|control35278 소비|25561.171|source35277 사용|
|control35279 소비|25561.187|source35277 재사용|
|source35278·35279 cache|각25561.234|기록 순서대로 GREEN 저장, 최신값은35279|
|control35280 소비|25561.234|source35279를 첫 fresh GREEN으로 소비|
|control35281 소비|후속 기록|source35280으로 GREEN2 성립|

같은 단조시각으로 반올림된 내부 세부 순서는 로그 행 순서와 코드에 기대며 더 미세한 지연을 만들어내지 않는다. 이 경우 UNKNOWN 명령1개가 더 유지된 사실은 확인된다. 그러나 다른 scheduling에서 얼마나 빨리 가속했을지는 미검증이다. {link('cache 대응','cache-transition.json')}.

코드 분기는 다음 순서다.

1. `UrbanEgoAdapter.drain_observer()` → `signal_sample()`: static target/같은 source 센서 pose로 ROI를 투영하고 기존 HSV로 raw observation 생성·cache. error가 없으면 색상UNKNOWN도 valid다.
2. `UrbanEgoControl.step()`: target/actor/pose/ROI/error 정합 검사 후 `RouteSignals.observe()` 호출.
3. `RouteSignals.observe()`: 새로운 fresh source만 GREEN count에 반영. UNKNOWN이면0으로 reset, 첫 GREEN이면1. count<2인 GREEN은 제어용 UNKNOWN으로 매핑한다. 동일 source 반복으로 count를 추가하지 않는다.
4. `constrained_target()` → `Behavior.decide()`: relevant UNKNOWN → `unknown_or_invalid_signal` 정지 목표. GREEN1과 rawUNKNOWN의 reason 문자열이 같은 이유다.
5. `Controller.step()`: stop_required 경로에서 integral=0, throttle0/brake1 반환. 후보 전용 적분 해제 분기보다 앞에 있는 공통 정지 경로다.

관련 소스는 [신호 분류](../src/autonomy/m3_signal_color.py), [ROI/픽셀](../src/autonomy/m3_signal_shadow.py), [관측 생성](../src/autonomy/m3_signal_control.py), [GREEN2](../src/autonomy/m3_urban.py), [Urban 연결](../src/autonomy/m3_urban_ego.py), [Behavior](../src/autonomy/behavior.py), [Controller](../src/autonomy/controller.py)다. 이번에 변경하지 않았다.

## RGB·ROI·HSV 원인

기존 정책은 H: RED330–30°, YELLOW30.001–65°, GREEN65.001–170°; S≥0.5/V≥0.3, 최소1픽셀 **및** ROI 비율≥0.01이다. 정확히 한 색만 기준을 통과할 때 그 색이며, 0색 또는 복수색이면 UNKNOWN이다. ROI가 영상 안에 있다는 valid 판정은 실제 켜진 전구를 ROI가 모두 포함한다는 보증이 아니다.

- source35256–35260: R/Y/G=0/0/0, 면적90픽셀(마지막105). 지원색0이므로 UNKNOWN임은 **CONFIRMED**. 픽셀이 없으므로 어두움·채도·영상 위치·실제 신호 전환 중 어느 것이 지원량을 없앴는지는 NOT_VERIFIED다. 전후35255 GREEN2픽셀→35261 GREEN3픽셀만 확인된다.
- source35274: 면적112, R/Y/G=0/0/1. GREEN1픽셀은 HSV 자체를 통과했지만1/112=0.008928571<0.01이다. **최소 비율 미달 CONFIRMED**, 복수색 충돌이 아니다.
- source35275/35276: 면적112, 세 색0. source35277: 면적96, 세 색0. 저장된 같은 source BGRA에서 기존 함수로 동일 결과를 재현했다. ROI 안에는GREEN hue 픽셀 자체도0이었다. 따라서 이 구간을 단순히 S/V threshold가 너무 높았다고 단정할 수 없다.
- 같은 source의 ROI 밖12픽셀 문맥을 읽었을 때 source35274는 ROI 안1/밖6개,35275–35277은 안0/밖7개의 기존GREEN 조건 충족 픽셀이 있었다. 녹색 전구 영역이 y362–364이고 ROI 하단은 **y362 미포함**이다. source35273→35274→35275에서 ROI 안GREEN4→1→0, 이후35278→35279에서2→4로 복귀한다. 같은 영상의 전구와 ROI 경계 어긋남은 확인됐고, 이 문맥값을 제어 입력으로 넣거나 ROI를 넓혀 재판정하지 않았다.

UNKNOWN 10개 제어 중 이미지로 검증 가능한 것은5개 제어/4개 source다. 35277의 반복소비를 두 이미지로 세지 않는다. source35278은GREEN이지만 소비되지 않았으므로 GREEN2를 소급 성립시키지 않는다. 같은 원본을 재분류한 전체 유효 저장이미지는Baseline26/Candidate25개이며 모두 기존 통계·색상과 같았다. {link('픽셀 진단','pixel-diagnostics.json')}, {link('같은 시각의 공간 문맥','same-frame-spatial-context.json')}.

![그림 A — 신호·GREEN count·안전정지]({prefix}figures/figure_A_signal_timeline.png)

![그림 D — 같은 source의 실제 픽셀과 원래 ROI]({prefix}figures/figure_D_same_source_roi.png)

그림 D는 원본 BGRA를 같은 시각에서 잘라 최근접 확대하고 원래 ROI를 표시한 **분석용 파생 이미지**다. 새 장면이나 원본 영상이 아니다. 전체 연속 영상은 없다.

## 확인된 원인과 가설

|주장|판정|근거와 한계|
|---|---|---|
|G1 세 표본은 정상 GREEN2 대기|CONFIRMED|rawGREEN/count1→최종UNKNOWN→정지; 별도freshGREEN에서재개|
|첫 G1은 관측 RED→GREEN 변경과 관련|CONFIRMED(관측), 자연 위상 원인 SUPPORTED_HYPOTHESIS|source35243 RED→35244 GREEN. 독립GT주기/elapsed 없음|
|초기UNKNOWN은 모두 실제 신호가YELLOW/RED가 된 때문|저장영상이 있는 구간에서는 REJECTED; 전체GT단정은 NOT_VERIFIED|같은 frame 녹색 전구가ROI아래 존재, 초기 R/Y 지원0|
|세 번째 구간은ROI 내 녹색 지원부족|CONFIRMED|same-frame 픽셀·원래HSV·ROI로 통계 재현|
|ROI 투영과 렌더링된 전구 위치가 어긋남|해당 저장 구간 CONFIRMED|영상 내ROI하단 밖녹색 전구; source/pose시간오류는없음|
|차체 pitch/roll 또는 렌더링 때문에 어긋남|SUPPORTED_HYPOTHESIS|현재 camera_points는yaw/위치만 쓰고평평한카메라가정. 실제rendered회전로그가없어기여량미확정|
|첫UNKNOWN도 같은공간원인|SUPPORTED_HYPOTHESIS|작은ROI·지원량감소패턴유사, 해당5source픽셀없음|
|stale/누락/다른신호혼합이13표본원인|REJECTED(이13표본의저장계약범위)|source/actor/pose/cache/fresh검사모두통과|
|적분 해제가초기안전정지를직접발생시킴|REJECTED(명령수준)|첫정책명령차이35355,모든초기13표본은그이전|
|HSV 알고리즘전반의결함 또는문제없음|NOT_VERIFIED|보수적UNKNOWN과정지는계약대로이나ROI표적포함품질문제가존재|

## 전체 안전정지와 초기13의 관계

{frequency}

Candidate 전체30=A UNKNOWN15+GREEN1 6+B UNKNOWN8+GREEN1 1. 초기13은A UNKNOWN10+GREEN1 3이고, **나머지A는8(UNKNOWN5+GREEN1 3)**, B는9다. A 전체21을초기13으로 부르지 않는다. source원관측수와control명령수는 합산하지 않는다.

Baseline A의UNKNOWN2는 출발초기가 아니라 정지선부근GREEN재출발 뒤 약48m에서 R/G복수지원으로 생겼다(source59517–59518). Candidate 초기UNKNOWN은약0.77–4.44m에서 지원량부족이다. Candidate의나머지A UNKNOWN5는뒤의황색접근/정지후재출발중 복수색지원과 관련된다. 서로다른접근위치·ROI크기·색상변화구간을빈도만비교해후보의인지성능악화라고부르지 않는다. B는통계만확인하고원인심화분석하지 않았다. B의raw invalid133은사전관측/ROI범위등이며모두controlSAFETY_STOP가아니다.

## Baseline과 Candidate의 출발·신호 차이

|관측 사건|Baseline|Candidate|
|---|---|---|
|최초 raw A|58817 invalid/다음58818 YELLOW|35202 invalid/다음35203 RED|
|첫 정상throttle|58851/t45.453907002, rawYELLOW|35236/t78.058678258, rawRED|
|첫후속색상변경|source58857 RED(+0.30s)|source35244 GREEN(+0.40s)|
|최초GREEN2 소비|59504/t78.103907488(+32.65s)|35246/t78.558678266(+0.50s)|
|A정지뒤GREEN2|59504|36152/t123.858678941|
|A관련성종료|59531/t79.453907508(+34.00s)|36180/t125.258678962(+47.20s)|

두 실행의 첫pose/요청속도·경로는 같지만 **출발의 관측 신호 이력은 이미 달랐다**. 초기 RED/YELLOW에서도 정지선이멀어 기존신호속도cap이20보다높으면CRUISE할수있다. 이때색변경의GREEN1확인이정지목표를만든것이며,적색정지선을통과하도록허용한것이아니다.

독립GT색상·위상시간은없어‘정확한자연주기위상이몇초달랐다’고계산할수없다. 최초관측색상변경과A정지후GREEN2같은사건으로만정렬한다. 절대simulation time/frame을두실행에서동일상태로간주하지 않는다. 첫throttle기준다음관측대조도인과효과추정이아니다.

{trajectory}

## PI 상태와 명령 재구성

기존`analyze.py`는CARLA/rclpy/torch/rfdetr import를차단하고순수모듈만호출했다. 저장source를typed observation으로복원하고`UrbanEgoControl.step()`의16개필드(신호·GREEN count·진행·cap·target·mode·command등)를실제JSON과대조했다. Baseline1691행/Candidate1956행에서차이0, sourcejoin오류0. STARTUP각4개를제외한Controller호출1687+1952=3639개. valid ROI 재투영도1483+1746=3229개일치했다. 이는**과거입력재생검사**,새actual이아니다. {link('검증 결과','validation.json')}.

정지직전첫구간과두번째구간의저장적분은0이었다(초기출력포화로저장억제). 세번째구간직전35274에서적분0.152227562까지누적됐지만35275의공통stop분기에서0으로reset했다. 모든13표본후적분0이다. 복귀35246/35263은적분0·throttle1,35281은적분0→0.080756274·throttle0.902855144다. 적분/P/I는직접로그아닌재구성이고,실제속도와명령은관측값이다.

후보입력을Baseline Controller에공급한**open-loop 명령대조(저장된차량궤적을고정한비교)**에서35355이전119개Controller호출의steer/throttle/brake/stamp가원본과동일하다. 전체정책명령차이는90개,최초차이35355다. 첫차이에서후보는I1.853172615를해제해throttle0/brake0.010586362,같은입력Baseline은throttle0.322984708/brake0을계산한다. **초기안전정지13표본이후에야정책차이가발현됐다.**

35355 시점에이미경로진행은Baseline26.037204m/Candidate23.135684m,GT18.386113/20.781756km/h(각첫throttle+5.95초)였다. 따라서다른궤적의신호·속도·적분상태를정책효과와분리해야한다. 이명령대조로Baseline을실제재주행한속도나최고값을예측하지 않는다. {link('후보 시계열/명령대조','candidate-series.json')}, {link('궤적 대조','trajectory-alignment.json')}.

![그림 B — 초기 속도와 명령·적분]({prefix}figures/figure_B_speed_command_integral.png)

## 공식 비교가 불완전해진 정확한 이유

첫throttle35236/t78.058678258→첫안전정지35245/t78.508678265. 최초연속CRUISE는9표본,관측span0.400000006초/다음안전명령까지0.450000007초,진행약0m다. 이후정상구간은+0.50–1.05초,+1.35–1.95초,+2.25–9.30초로분리된다. 마지막구간은이미s4.847901m/GT13.839695km/h에서시작하므로‘출발0부터동일40.1m구간’을대체하지못한다.

Baseline은171표본/s0–40.057888m,다음s40.334171m까지8.550000127초로초기공간구간을포괄했다. **13개존재자체가배제이유가아니라발생위치·시점·목표0전환이사전연속성조건을깨뜨린것**이다. 재정렬·안전표본제거·사후창변경0. 고정평가파일은기존actual checks의원본해시그대로다.

최초PI해제/GT20도달35355(+5.950000089초),GT최고35357(+6.050000090초). 참고GT최고22.040094→21.668653km/h,센서22.019349→21.666138km/h,초기초과ZOH1.85→0.40초,전체초과1.85→0.80초,도달4.50→5.95초,MAE1.396892→1.914301/RMSE1.514676→2.119610km/h다. **관측성능미달과통제된인과비교미성립은동시에존재한다.** 제동명령ZOH0.65초를도달차이1.45초의원인기여량이라고빼거나더하지않는다.

![그림 C — 실제 궤적과 연속 비교구간]({prefix}figures/figure_C_comparison_eligibility.png)

그림의속도·위치는실제표본점,명령은ZOH로명시했고,적분은재구성으로표시했다. 새측정값을보간하지않았다. PDF/SVG도같은이름으로보존한다.

## 다음 비교실험 설계 — 제안만, 미구현·미실행

**추천은 B: 같은Town02의신호없는직선에서속도응답을분리하고,Urban Endpoint로통합회귀를별도수행한다.** 대표평가환경A도시형/B다차선의범위를변경하거나세번째대표환경을추가하는것이아니다. 제어알고리즘검사용시험조건이다.

|항목|A.기존Urban 자연신호|B.전용직선+Urban회귀|
|---|---|---|
|재사용|기존runner/config대부분재사용|동일차량/센서/Controller/명령·cleanup재사용,별도시험route/설정·얇은연결필요|
|통제가능|지도·차량·시드·출발pose·정책·dt|왼쪽항목+신호/교차로비개입과일정한목표창|
|통제한계|자연위상·RGB처리지연·GREEN1介入은보장불가|센서·구동기초기상태/스케줄·물리응답차이는계속검사필요|
|PI단독효과분리|연속창이성립한쌍에한해제한비교;선택편향위험|목표·경로cap간섭을사전제거하면더공정|
|첫파일럿실행부담|최소2회이나유효쌍0일수있음|새Baseline1+Candidate1=2회,채택전Urban회귀별도최소1회|
|벽시간|신호대기·미평가run으로증가가능|직선주행은짧을수있으나새실행벽시간미측정;준비비용존재|
|구현부담|작음,인지문제수정없이유효창보장못함|route/계약검사추가부담있음,Controller/HSV튜닝불필요|
|공정성/재현성|모든시도·신호조건·미평가분모공개필수|동일조건manifest와쌍비교,후속반복으로재현성확인|
|Urban회귀|해당실행에서동시에관측;자연이벤트미발생가능|속도시험통과와독립,신호/회전/Endpoint유지는반드시별도검증|

### A를유지할경우의사전규칙

첫throttle기준0–40.1m/target20/연속CRUISE를그대로고정한다. GREEN2/UNKNOWN등이중간에개입하면제어창NOT_EVALUATED,기능·안전결과는별도로판정한다. 자연신호를조작하거나GREEN을기다린뒤유리한시점에출발시키거나시작점을사후이동하지않는다. 신호색/초기센서상태를공변량으로남길수있지만GT위상완전동일을보장하지못한다.

파일럿은**1쌍(각1회)처럼시도수를승인전에고정**하고미평가면0/1유효쌍을보고한다. 성공창이나올때까지재시도하지않는다. 본평가N은파일럿실행시간·분산을본뒤실행전에확정한다. 사전차단/실제시도/유효쌍/성능FAIL/안전FAIL/미평가수를모두공개하며,성공률분모에서실행실패를조용히빼지않는다. 반복시BC/CB순서를미리균형배치한다.

### 추천B의구체적인초안

1. **오프라인준비:** 같은Town02에신호/교차로/차선변경/선행차가평가창에개입하지않는직선을선정한다. 위치·도로ID·길이는아직NOT_VERIFIED이며새설정은작성하지않았다. 단순히현재A신호를무시하는방법은금지한다. static route/corridor가유효한신호없음을검증하고source/valid/time계약을유지한다.
2. **평가창:** 최초정상적용throttle>0을t0,경로0–40.1m를고정하고최종target20km/h를전구간확인한다. endpoint감속은창밖에서시작해야한다. 현재종점cap식기준끝40.1m에서남은길이가10.538m이상이어야20km/h를제한하지않는다. 따라서**60m이상직선**은선정후보조건일뿐,현재지도에적합구간이있다는검증결과는아니다. 길이/경사/곡률/도로폭/차체경계를오프라인확인한다.
3. **쌍조건고정:** CARLA0.9.16,lincoln.mkz_2020,20km/h,GNSS/IMU N0와기존센서속도,기존PI gain/출력/조향,dt0.05/no-catch-up,같은maphash/route/pose/weather/seed,동일센서준비·STARTUP절차와reset상태를manifest로고정한다. 정책키만Baseline/候補로다르게한다. 같은시드만으로같은궤적을보증하지않는다.
4. **실제준비 gate초안:** t0에서양쪽속도≤0.2m/s,위치각spawn거리≤0.05m/차이≤0.05m,yaw차이≤0.5°/속도차이≤0.05m/s,READY·fresh·same-frame,다른actor없음,신호/곡률/endpoint cap비개입을요구한다. 이는**새시험의검토용사전조건**이며기존주행의안전기준을수정하는것이아니다. 수치는실제실행승인전에확정하고결과후완화하지않는다.
5. **평가지표:** 기존이번후보의검토기준GT/센서peak≤21km/h,GT>20 ZOH≤1초,최초GT≥20−t0≤5초,불필요제동0,직접전환1초창<4/센서초과episode경계≤2를새실험계획에明記한다. MAE/RMSE는새쌍Baseline대비각소수6자리로악화없음을提案하며,이비교정의는両run전에固定한다. 옛Baseline한번의1.396892/1.514676은참고값으로병기하고과거판정은수정하지않는다.
6. **판정시점/失敗:** source/actor/설정/기하gate실패는주행전BLOCKED. 실행중안전사건·invalid·timeout/cleanup실패는실행FAIL로보존한다. 정상경로인데GT20에도달못하면도달FAIL/tracking미정의로표시하고미평가를이유로숨기지않는다. 예기치않은제약이평가창을끊으면그시점에연속성失敗를latched기록하고원인구분,계획한창을바꾸지않는다. 모든run에전체peak·안전사건을남긴다.
7. **실행횟수:** 최초파일럿은새Baseline1회+Candidate1회=고정1쌍提案. 기존Urban원본을새直線Baseline으로代用하지않는다. 둘중하나失敗/미평가여도자동보충하지않는다. 파일럿한쌍은통계적우월성·최종90%성공률의증거가아니다. 本평가쌍수N은파일럿시간·분산검토뒤별도실행승인전에고정하며,쌍별차이와전체시도분모를같이보고한다.

새直線Baseline은사용자추가승인이필요하며이번에는실행0이다. 정확한벽시간도NOT_MEASURED다. baseline/candidate정책키만바뀌었는지검사하고두run각원본을독립보존한다. 예상하지못한차이를단순차분에서정책인과효과로승격하지않는다.

### Urban Endpoint 별도회귀

속도시험에서채택가능성이확인돼도기존Urban기능보존은별도다. 후속승인시기존213점/Town02/20km/h/ego-only/자연신호/정책만候補를명시하고A RED양쪽속도≤0.2m/s≥1초→freshGREEN2→재출발→약90°좌회전→B RED동조건→GREEN2/B통과→Endpoint를검증한다. 종점각평면거리≤0.5m·잔여절댓값≤0.5m·양쪽속도≤0.2m/s≥1초,차체승인corridor(기존평가여유≥0.4m),정상명령·collision/관측적색위반/INVALID/ABORT0,cleanup/복원/runner·serverexit0/포트해제를유지한다.

자연RED가없으면該当항목NOT_EXERCISED이며통합PASS금지,실패후자동재실행0이다. A/B신호와기능시험을분리한다고GREEN2/UNKNOWN안전정책을완화하지않는다. 기존候補actual기능PASS는원본보존기준이고새환경의속도性能PASS를代用하지않는다.

## 수행·보존 및 다음 승인 하나

복구후기존analysis/details/plots/verify_sources를다시실행하지않았다. `recovery/audit_saved.py`, `audit_assets.py`는새무결성검사이며각exit0,새보고서작성과문서누적·최종감사를수행했다. 실제명령은사용Python `D:/CARLA/client-check/Scripts/python.exe -B -X utf8`로분석검사,기존번들Python으로이미지decode검사다. 이번CARLA서버/클라이언트/tick/actual0,추론/설치/기능코드·설정수정/튜닝/commit/push/Notion0.

{link('최종 보존 감사','recovery/preservation-after.json')}에서기존1103파일과복구전분석57파일을대조한다. 승인된5문서누적외변경없음,각문서이전원문전체보존,기존소스·설정·테스트·raw·보고서·고정평가기준은그대로다. 과거FAIL·10/2제한PASS·10/3DEMO·10/10BaselineEndpointPASS·후보offlineA/actual기능PASS·종합D를유지한다. M0/M1/M2정의범위완료,M3전체/M4/M5미완료,curve lead RESEARCH/PAUSED,35km/h미달성목표,환경A/B2개,IN_ODD90%최종목표·본반복횟수파일럿후확정도유지한다.

**다음 승인 요청 하나:** 추천B의 **신호 없는 직선 PI 비교시험을 위한 오프라인 시나리오·설정·검증 구현**. 포함할것은지도정적선정/신호비개입·cap비개입gate,동일조건manifest,평가지표·실패분류의오프라인검사,기존기능회귀다. Controller/Behavior/HSV/GREEN2/freshness정책변경·튜닝·CARLA접속/주행·설치는제외한다. 최소완료기준은정적기하와입력/출력계약검증,두정책차이한키확인,빈결과/미도달/신호개입의FAIL·미평가구분,기존증거보존이다. actual Baseline/Candidate쌍과Urban회귀의실행승인은이구현결과를검토한뒤별도로받는다. **이번에는이설계안까지만작성하고멈춘다.**
'''
# Replace compact drafting artifacts with plain Korean terminology; no data edits.
for old,new in {'候補':'후보','直線':'직선','性能':'성능','提案':'제안','明記':'명시','両run':'두 run','固定':'고정','失敗':'실패','本평가':'본평가','代用':'대용','該当':'해당','介入':'개입'}.items():text=text.replace(old,new)
path=ROOT/'docs/M3_URBAN_PI_INITIAL_A_SIGNAL_SAFETY_STOP_ANALYSIS_2026-10-10.md'
with path.open('x',encoding='utf-8') as f:f.write(text)
print(f'Created report: {len(text.splitlines())} lines; previous analysis outputs unchanged')
