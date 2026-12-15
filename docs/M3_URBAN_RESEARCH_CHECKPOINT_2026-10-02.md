# 도시 연구 보존 및 core 전환

## 2026-10-02 — 도시 곡선 앞차 연구 checkpoint / PAUSED

curve lead perception = RESEARCH / PAUSED. Oracle-width 결론 C를 승인하여 exact rear/side/heading 연구를 core ego-only 도시주행의 선결조건에서 제외한다. 연구 실패나 기존 PASS 재판정이 아니다. control_valid=False, production FOLLOW 연결 아님. Town02 도시 경로/RouteSignals/곡률/panel, split 수집, point/pose/image/surface/temporal/lateral/oracle prototype와 관련 검사·보고서를 보존한다. 실제 raw RGB/Radar 약1.65GB와 분석 입력은 results/m3에 로컬 보존하며 Git 백업 대상이 아니다. Oracle 대조164/200의 gap MAE .104490→.125980m, rear lateral MAE .082967→.100005m; 신규 영상 폭 관측/형상 유지 NOT_RUN. 기존 수집 COMPLETE와 각 실패/정상 종료 판정을 그대로 유지한다.

다음 승인 범위: 앞차 없는 ego-only road5→junction188/road224 좌회전→road8 두 신호 live 구현·오프라인 준비. lead_enabled=False를 명시하며 실제 서버/주행은 사용자 화면 확인 후 별도 승인 전 NOT_RUN. Controller/성공 구성 유지, 신호 자연 주기. 이전 연구 next-action은 현재 실행 승인이 아니다.


Snapshot 검사는 아래에 실제 실행 후 기록한다. 연구 replay/추론/actual은 반복하지 않는다.

검증: HEAD archive+선별78파일만으로 별도 snapshot 구성. Windows 핵심15 unittest PASS(exit0), WSL urban/image/split12모듈 import 및6 config JSON 로딩 PASS(exit0). raw없는 snapshot에서 수행. 전체 연구 replay/fitting/tracking검사/모델추론/actual0. 설치지도 validation은 이번 checkpoint에서 재실행하지 않음.

포함 목록·바이트 hash는 로컬 results/m3/urban-checkpoint-20261002/selection-manifest.json. 상태문서는 HEAD에 PAUSED 요약만 더한 index 내용을 사용하여 기존 working tree의 unrelated 구간은 제외했다. launcher·과거 signal isolation 수정, DAILY_PROGRESS, handoff 제외. 분석 재실행은 보고서에 명시된 로컬 raw와 기존 NumPy/SciPy/WSL 환경 필요.
