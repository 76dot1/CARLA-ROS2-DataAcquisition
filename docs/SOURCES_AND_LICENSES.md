# 출처와 라이선스

확인일: 2026-09-06, Asia/Seoul. 외부 코드 복사 없이 사용자 요구에 맞춰 Codex가 M0 Python 코드·테스트·문서를 작성했다. AI 사용 및 공개 수업 규정은 확인 대기다. 학생/팀 소유권과 프로젝트 배포 라이선스는 임의로 지정하지 않았다.

| 출처 URL/파일 | 적용 버전 / 실제 확인 내용 | 검증 수준 |
|---|---|---|
| ../Orientation.pdf | 로컬31쪽, 텍스트 및 p5~6/28~30 시각 확인 | 수업 PDF 직접 확인; 요청 PPTX 동일성 미확인 |
| https://github.com/carla-simulator/carla/releases | 릴리스 목록, UE4/UE5 계열 분리 필요 | 웹 읽기 |
| https://github.com/carla-simulator/carla/releases/tag/0.9.15 | 0.9.15 릴리스 존재 | 웹 읽기, 다운로드 없음 |
| https://carla.readthedocs.io/en/0.9.15/start_quickstart/ | 0.9.15 서버와 클라이언트 구분, GPU/디스크 안내, wheel 선택 | 버전 문서 읽기; Python 조합 실증 아님 |
| https://github.com/carla-simulator/ros-bridge | 별도 bridge 저장소 | 웹 읽기; 채택 tag 미선정 |
| https://carla.readthedocs.io/projects/ros-bridge/en/latest/ros_installation_ros2/ | Linux, Ubuntu20.04/Foxy, CARLA>=0.9.11 안내 | latest 문서; 현재 버전 호환 전체 검증 아님 |
| https://carla-ue5.readthedocs.io/en/latest/ros2_native/ | UE5 native interface와 센서/제어 연결 | 별도 계열 참고; 실제 실행 없음 |
| https://docs.ros.org/en/humble/Installation.html | Humble 설치 확인 시도 | 차단 페이지 반환; 본문 미확인 |
| https://github.com/carla-simulator/scenario_runner | ScenarioRunner 공식 저장소 | 웹 읽기 |
| https://github.com/carla-simulator/scenario_runner/releases/tag/v0.9.15 | v0.9.15 릴리스 존재 | tag 확인 |
| https://scenario-runner.readthedocs.io/en/latest/getting_scenariorunner/ | CARLA와 대응하는 SR 릴리스 사용 원칙 | 웹 읽기 |
| https://github.com/carla-simulator/scenario_runner/blob/v0.9.15/Docs/openscenario_support.md | 특정 tag의 OpenSCENARIO 지원 표 접근 | 시나리오 요소별 채택 검토 및 실행은 대기 |

수업자료 p30에는 CARLA 코드 MIT/에셋 CC-BY 언급이 있지만 이번에 배포할 CARLA 파일의 LICENSE를 직접 감사하지 않았다. 향후 채택하는 각 tag의 LICENSE, 에셋 조건, bridge/ScenarioRunner 의존성, 재사용 파일별 의무를 확인한다. 이 문서는 법적 판정이 아니다.
현재 외부 CARLA/ROS2 코드를 복사하거나 포함하지 않았다. M0 실행은 Python 표준라이브러리만 사용하며 번들 Python/Git 실행 파일은 저장소에 넣지 않는다. PDF 확인에는 번들 pypdf/Poppler를 도구로 사용했고 프로젝트 실행 의존성에 추가하지 않았다.

수업 원본은 로컬 참고자료이며 재배포 허락을 확인하지 않았다. 원본과 렌더 이미지/추출 원문은 Git에 넣지 않는다. .gitignore가 수업 원본, 비밀 파일, 대용량 결과/바이너리를 제외한다. 향후 GitHub 공개 전 추적 파일 목록을 검토해야 한다.

## AI 사용 기록

2026-09-06: Codex가 M0 설계 문서, 최소 코드, mock 단위 테스트를 작성하고 로컬 실행/오류 수정을 수행함. 사람이 실행 원리를 이해하도록 README와 ARCHITECTURE 작성. 모델 세부 명칭·학생 신원은 추정하지 않음. 최종 보고서의 AI 공개 형식은 수업 규정 확인 후 반영.

## 2026-09-10: 방향 선택과 조교 답변 출처

현재 대화의 사용자 전달 조교 답변, 사용자 직접 구현·평가 목표, A 방향 문서 반영 요청에 근거한다. 원본 메일/답변 작성일은 직접 확인하지 않았다. COURSE_REQUIREMENTS의 현재 표에서 출처와 한계를 구분한다.
Humble 권장은 조교 의견이며 공식 호환성 자료를 이번 작업에서 새로 확인하지 않았다. AI 사용/공개 규정은 답변에 없어 미정이다. Codex가 기존 Markdown 목표/계획을 갱신했으며 외부 코드 도입·설치·웹 재조사는 하지 않았다.

## 2026-09-10T18:31:11.177759+09:00 설치 없는 호환성 조사

이번 공식 URL·확인일·적용 태그·확인 내용은 COMPATIBILITY_RESEARCH.md의 S1~S15에 기록했다. ROS docs 직접 접근 차단은 공식 저장소 원본으로 보완했다. 외부 코드를 복사/설치하지 않았다. 배포물/지도/전체 의존성 라이선스 확정은 실제 채택 전에 필요하다.

## 2026-09-10T19:20:54.365739+09:00 집 데스크톱 검토

COMPATIBILITY_RESEARCH.md의 집 데스크톱 절에 CARLA/ROS/SR 재확인 및 Microsoft WSL 네트워크/GPU 계산 공식 URL, 확인일과 적용 범위 기록. 문서만 요약, 코드/배포물 재사용 및 설치 없음.
