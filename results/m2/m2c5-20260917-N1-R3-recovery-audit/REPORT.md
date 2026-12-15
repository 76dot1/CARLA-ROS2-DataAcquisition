# M2-C5 R3 controlled baseline recovery — BLOCKED

**N1 성능: R1 seed2042 PASS / R2 seed3042 PASS / R3 seed4042 NOT_RUN. C5 3-seed 검증 미완료.**

**Session incident: unexpected stale synchronous baseline. Repeated unexpected synchronous baseline incident remains root-cause unresolved.**

1. 복구 전: PID11004, 생성2026-09-17 19:55:30.056947 KST, 포트2000/2001/2002 동일PID. 20:41:08.048696 독립조회에서 CARLA0.9.16,Town02,sync=true,delta=.05,rendered,vehicle/walker/sensor0 확인.
2. 프로세스: Windows/WSL 관련 Python·ScenarioRunner·ROS2 client 발견0. 후보 PowerShell26500은 기존launcher의 WaitForExit,12004는 이번 읽기 전용 검사. 단일 시점 검사이므로 외부/다른 이름의 클라이언트까지 배제한 것은 아님.
3. 복구: 기존 m1_adapter.close에서 검증된 world.apply_settings(WorldSettings) 방식으로 정확히1회 직접 적용. get_settings의 기존 값을 유지하면서 승인된 sync=false,delta=None,no_rendering=false만 지정. 새 복구 함수/코드파일 없음. load_world/서버restart/weather/spectator 변경0.
4. 적용 기록:20:41:45.414761 시작,20:41:45.423948 반환,returned_frame260165. 목표settings와 기존settings를 recovery-applied.json에 보존. 함수 반환 자체를 복구 성공으로 판정하지 않음.
5. 직후 독립조회:20:41:45.452121에 Town02/sync=true/delta=.05/rendered/actor0. baseline검증 ValueError:Session must be asynchronous and rendered,exit1.
6. 즉시검증 FAIL이므로 30초 stability snapshot과 R3 preflight는 NOT_RUN. 추가 복구 없음.
7. 예정run m2c5-20260917-N1-R3,seed4042. 실제주행0,run디렉터리 미생성.
8. R3 Localization/Driving/throttle/near-stop/stop-duration 모두 미측정. 기존 실행 값으로 대체하지 않음.
9. 신규actor생성0. 주행cleanup/복원 및 post-run observer는 NOT_RUN. 마지막 실제조회는 복구 직후sync/.05/actor0.
10. R1/R2 PASS 유지,R3 NOT_RUN. 3-run 비교/min/mean/max/std는 미완료. R3 N1성능FAIL 또는 R2 cleanup실패로 분류하지 않음.
11. 마지막 성공 단계:apply_settings 반환 및 독립snapshot 저장. 실패 단계:직후baseline검증. 설정이 반영되지 않았는지, 적용 후 다른 주체가 다시 변경했는지는 현재증거로 구분 불가. 이전R2 async독립조회 원본 유지.
12. Git:main/8fa8e16386cee97e45bb53fe7e31e215806c4328,staged0,기존modified4/untracked51유지. 기존file/codehash 변경0,raw보호2359개hash유지. 이번기록은ignored results아래만 추가. commit/push/Notion0.

다음 행동1개: 이번 apply_settings 반환과 직후 독립조회 차이를 읽기 전용으로 검토하여 다음 복구 방침을 정한다. 추가API조회·설정복구·주행은 수행하지 않았다.
