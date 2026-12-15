"""Accumulate recovery and offline-analysis completion, preserving every prior byte."""
from pathlib import Path
import hashlib,json
HERE=Path(__file__).resolve().parent;A=HERE.parent;ROOT=A.parents[2]
block='''# 2026-10-10 최신 — 초기 A 신호 오프라인 분석 복구·완료 / 원인 분석 B

사용자가 전원 종료를 알린 뒤 기존 분석 파일 57개와 입력·소스·기존 근거 1,103개를 확인했다. 누락·예상 밖 변경·손상 발견 0, JSON 19개 파싱 및 그림 4개/자산 20개 읽기 검증 완료. 기존 명령 재구성·픽셀 계산·그래프를 다시 실행하지 않았다. 저장되지 않았던 최종 보고서와 다음 실험 설계안, 이번 상태 기록·종료 감사를 새로 완성했다. 21:10:56 KST 새 환경 확인에서 Python/CARLA 프로세스와 TCP/UDP 2000–2002 점유 0. 과거 서버 receipt를 전원 종료 증거로 사용하지 않았고 OneDrive 동기화는 NOT_VERIFIED다.

**원인 분석 B — 부분 확인.** 초기 안전정지 13개는 GREEN1 확인 대기 3개(35245/35262/35280), 유효 RGB UNKNOWN 10개(35257–61/35275–79)다. 모두 fresh/valid, A XODR467/actor33, 목표0·throttle0/brake1. RGB source는12개이며, source35277을 두 번 소비해 control35279의 age는0.10초다. 같은 frame BGRA가 있는 UNKNOWN 4개 source/5개 제어 표본에서는 ROI 내부 녹색 지지 부족을 재현했다. source35274는1/112<1%,35275–77은ROI 안0/밖7개 녹색 픽셀로 ROI 아래의 전구를 놓쳤다. 첫 UNKNOWN source35256–60의 픽셀이 없고 정확한 카메라 pitch/roll·독립 GT 신호 위상도 없어 배경 원인은 미확정이다. threshold/ROI/GREEN2 정책을 변경하지 않았다.

저장 입력의 신호→판단→제어 재구성은 Baseline1691행/Candidate1956행의16개필드와 일치했다(STARTUP 제외 Controller3639호출). 후보 입력→Baseline 명령의 첫 차이는35355, 그 이전119호출은 동일하며 초기13표본은 모두 그 이전이다. 따라서 초기 안전정지를 후보 적분 해제의 직접 결과로 볼 근거가 없다. 이는 저장 궤적을 고정한 명령 비교이며 새로운 실제 궤적 예측이 아니다.

첫 정상 throttle 뒤0.45초에 연속 비교 구간이 끊겼다. 안전정지 명령 ZOH합0.65초와 실제 도달시간 차이1.45초를 동일시하지 않는다. **기존 actual 기능 PASS / 공식 성능 NOT_EVALUATED / 종합 D 유지.** GT최고21.668653km/h>21, 도달5.95초, MAE1.914301/RMSE2.119610km/h를 보존한다. 분석 B와 actual D를 구별한다. Baseline 기본값·후보 미채택·overshoot OPEN·곡선 lead RESEARCH/PAUSED·M3전체/M4/M5 미완료, 기존 PASS/FAIL 원본을 유지한다.

다음 실험의 **미승인 설계 제안**은 신호 없는 직선의 Baseline/Candidate 속도시험과 기존 Urban Endpoint 기능 회귀를 분리하는 것이다. 새 대표 평가환경을 추가하지 않는다. 정확한 직선 위치는 미검증이며, 새 시나리오·설정 구현과 actual 실행은 하지 않았다. 다음 승인 요청 하나는 이 전용 시험의 오프라인 시나리오·설정·검증 구현이며 Controller/Behavior/HSV 정책 수정·튜닝·CARLA 접속/주행은 제외한다.

이번 전체 분석 및 복구의 신규 CARLA/Client/tick/actual·추론·설치·기능 코드/설정 변경·튜닝·commit/push·Notion은0이다. 복구 검사는 새 결과 경로에 기록했다. 과거 분석도구 진단 실패 로그3개와 차트 생성 실패 로그1개도 그대로 보존했고, 이를 전원 종료 손상이나 actual 실패로 재분류하지 않았다.

'''
edits=[]
for n in ['STATUS.md','NEXT_ACTIONS.md','CHATGPT_HANDOFF.md','docs/DEVELOPMENT_LOG.md','docs/DECISIONS.md']:
    p=ROOT/n;old=p.read_bytes();assert old==(A/'documents-before'/n).read_bytes(),n
    link=('docs/' if '/' not in n else '')+'M3_URBAN_PI_INITIAL_A_SIGNAL_SAFETY_STOP_ANALYSIS_2026-10-10.md'
    addition=(block+f'[13표본 전체·복구 근거·그림·비교실험 설계·보존 감사]({link})\n\n---\n\n').encode('utf-8')
    new=old+b'\n\n'+addition.rstrip(b'\n')+b'\n' if n.startswith('docs/') else addition+old
    p.write_bytes(new)
    edits.append(dict(path=n,old_sha256=hashlib.sha256(old).hexdigest(),new_sha256=hashlib.sha256(new).hexdigest(),old_bytes_preserved=old in new))
with (HERE/'documentation-edits.json').open('x',encoding='utf-8') as f:json.dump(edits,f,ensure_ascii=False,indent=2)
print('5 documents accumulated; every previous byte preserved')
