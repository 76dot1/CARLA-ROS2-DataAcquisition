# D1 1C 실제 연결 시험 — 2026-09-12

결론: **1C 최소 시험 PASS**. Windows CARLA ↔ WSL2 Python API·차량 제어·RGB 스트림·반복·정리·재시작 재접속을 확인했다. D1 우선 유지, 최종 확정은 보류한다. M1 직접 경로 추종, ROS2, ScenarioRunner는 미실행이다.

## 승인과 변경

사용자의 “그럼 이제 슬슬 1C 시작하자”에 따라 기존 1C 계획을 실행했다. D:에 위치한 Ubuntu22.04의 `/home/taeho/.venvs/carla-project`에 `carla==0.9.16` Linux cp310 wheel(다운로드 표시34.2MB)을 pip로 설치(exit0). 별도 wheel 해시 검증은 이번 설치에서 수행하지 않았다. pip check 정상. 방화벽·네트워크·드라이버·WSL 설정 변경이나 ROS2/SR 설치는 하지 않았다.

시작 Git HEAD `f1c04a3d41a29e921aa58fe8ad0b6f8b8009a835`, 이전 시각자료 방침의 미커밋 문서를 보존했다. 이번 진단 스크립트는 해당 커밋 이후 로컬 변경이다. commit/push 없음.

## 환경과 실행

- Windows 서버/클라이언트0.9.16, WSL Ubuntu22.04.5/Python3.10.12/carla0.9.16.
- NAT: WSL172.29.86.81 → Windows172.29.80.1:2000. 이 주소는 재시작 등에 따라 변할 수 있다. API와 카메라 수신 성공을 확인했으며 포트별 별도 TCP 점검은 수행하지 않았다.
- Windows 서버 `D:\CARLA\0.9.16\CarlaUE4\Binaries\Win64\CarlaUE4-Win64-Shipping.exe`.
- 실행 인수 `-quality-level=Low -RenderOffScreen -nosound -carla-rpc-port=2000 -unattended -NoSplash`.
- 초기 Town10HD_Opt 지도 API 조회는 Windows와 WSL 모두 성공. 전용 서버를 Town02로 로드한 뒤 시험했다.
- 진단 어댑터 `scripts/carla_wsl_probe.py`: 첫 spawn point, Lincoln MKZ2020, 고정0.05s, 단일 tick 주체. 정착20/가속60/제동220 tick. 무작위 선택 없음(seed null); 동일 조건이 완전한 재현성을 뜻하지는 않는다.
- 각 tick의 Ground Truth 위치/속도·명령·카메라 frame/시각을 저장한다. RGB320×180은 관찰용이며 센서 인식 기능으로 계산하지 않는다. 벽시계 제한180초, RPC 및 센서 대기10초.

## 결과와 실패 보존

| 실행 | 판정 | 차량/카메라 일치 frame | 벽시계 초 | 정리/설정 복원 |
|---|---|---:|---:|---|
| run-1 | FAIL | 300 | 2.851 | 객체 삭제 성공, 문자열 복원 비교 실패 |
| verified-1 | PASS | 300 | 3.473 | PASS |
| verified-2 | PASS | 300 | 3.552 | PASS |
| verified-3 | PASS | 300 | 3.429 | PASS |
| interruption | EXPECTED_INTERRUPT | 50 | 1.064 | PASS |
| restarted | PASS | 300 | 5.426 | PASS |

첫 시험도 이동1.225m, 최고1.719m/s, 최종0m/s였지만 전체 PASS로 처리하지 않았다. Linux binding의 WorldSettings 문자열에서 `fixed_delta_seconds=5.07376e-310`이 관측됐다. 후속 속성 조회는 `fixed_delta_seconds=None`, `synchronous_mode=False`로 복원돼 있었다. 문자열 대신 11개 실제 설정 속성을 비교하도록 수정했다. 최초 실행의 모든 속성을 사후 증명할 수는 없으므로 FAIL은 유지한다. 수정 후 반복과 재시작 시험에서는 원본/복원 속성을 모두 보존했다. verified-1 및 restarted 이동1.284m, 최고1.719m/s, 최종0m/s.

중단 시험은 50개 관측 이후 코드에서 KeyboardInterrupt를 주입해 finally 정리를 검증한 것이다. OS 강제 종료나 서버 연결 단절 복구를 시험한 것은 아니다. 정상 종료를 확인한 후 자신의 서버 PID27424를 종료·재실행(PID20196)해 별도300tick을 통과했고, 마지막 서버도 종료했다.

기존 테스트를 `python -m unittest discover -s tests -v`로 실행한 첫 시도는 src 경로 누락으로 import 오류3개/exit1. 기존 실행기 `python scripts/run_tests.py`로 재실행하여25개 PASS/0.749초/exit0. git diff --check는 exit0(CRLF 경고만). 마지막 서버 종료/공간 검사 묶음 명령의 exit1은 종료 후 프로세스 부재 조회에서 발생했으며, 서버 WaitForExit=True와 pip check 정상 출력을 별도로 확인했다.

## 화면·로그 증거

`results/1c-20260912/`에 실행별 원본 JSON과 PNG16장 저장(기존 Git 제외 정책 적용). 카메라 GPU 렌더링은 켰지만 데스크톱 창을 띄운 촬영이나 영상은 아니다. 가속 시점 이미지1장을 직접 열어 차량·도로가 정상 보이는지 확인했다. 파일명과 sample의 frame이 연결된다. 촬영/저장 비용은 벽시계 시간에 포함되며 대조 실행으로 분리 측정하지 않았다.

`docs/D1_1C_EVIDENCE.json`은 실패 포함6개 원본 JSON 내용과 원본 SHA256을 로컬에 보존한다(Git 제외). Git 인계용 `docs/D1_1C_SUMMARY.json`에는 실행별 결과·설정·원본 해시·표본 수와 범위만 담고 프레임별 전체 샘플/이미지는 제외한다. 원본 이미지와 로그를 발표에 사용할 때 run ID, scripted diagnostic, Ground Truth, 카메라 관찰용이라는 범위를 표시한다. 300tick은 시뮬레이션15초이며 벽시계15초 영상으로 해석하지 않는다.

마감 공간 C:64,562,876,416 bytes / D:143,231,873,024 bytes. 이는 시점의 여유 공간이며 설치 크기나 변화 원인을 단정하지 않는다.

## 다음 단계

이번 작은 부하에서 Windows↔WSL 경계의 중대한 호환성 문제는 확인하지 못했다. D2 전환 조건은 기존 D1_VALIDATION_PLAN.md를 유지한다. 다음은 승인 범위 내 M1 실제 폐루프 경로 추종 구현 범위를 정하는 일이다. ROS2/SR 호환성, 다중 센서 부하, 장시간 안정성은 아직 검증하지 않았다. M1의 첫 안정 실행에서는 실제 창을 통한 렌더링 주행 장면과 동기 로그를 확보할 계획이다.
