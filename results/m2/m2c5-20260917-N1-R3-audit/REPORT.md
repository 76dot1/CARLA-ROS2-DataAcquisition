# M2-C5 N1 R3 준비 차단 — 2026-09-17

**R3 BLOCKED / actual R3 NOT_RUN. C5 3-seed 반복 검증 미완료.**

- 예정 run:m2c5-20260917-N1-R3,seed4042. 실제 주행0회,실제 run output 디렉터리 생성0.
- PID11004,생성19:55:30.056947 KST,20:16:08.8104393조회에서RPC2000/2001/2002 모두동일PID. 서버 재시작 없음.
- 20:16:53.537404 KST 독립 SessionObserver:CARLA client/server0.9.16,Town02,vehicle/walker/sensor0,rendered.
- 기대와 달리 synchronous_mode=true,fixed_delta_seconds=0.05. baseline 검사 ValueError:Session must be asynchronous and rendered,exit1.
- 마지막 성공 단계:조회결과 파일 저장. 차단 단계:closed-loop prepare 이전 baseline검사.
- R2 사후20:03:28.511778 KST에는실제독립조회async/null. 현재같은PID에서sync/.05관측. 상태변경주체/시각은미확정.
- spectator도R2사후(108.279999,307.859985,4.31),yaw-5.801944에서현재위치/회전모두0으로다름. 원인으로단정하지않는다.
- 이번조회는prepare_town02 옵션없이수행. apply_settings/load_world/prepare/차량센서생성/실제주행/테스트0회. 자동복구·재시도없음.
- 실제R3미실행이므로Localization/Driving/stop/capture/cleanup 성능지표는NOT_RUN. 이번프로세스가actor나settings를변경하지않았으므로cleanup/복원시도도없음.
- R1seed2042 PASS,R2seed3042 PASS유지. R3seed4042 NOT_RUN. 3회비교및3회min/mean/max/std는산출하지않는다. N1성능FAIL로집계하지않는다.
- main/8fa8e16386cee97e45bb53fe7e31e215806c4328,staged0,modified4/untracked51기존상태유지. 현재file/codehash변경0. 과거raw 및R2원본239파일포함2359개보호증거hash유지.
- Git/Notion/기존문서변경없음. 결과만ignored results아래별도저장. commit/push0.

다음행동1개: R3재개전예상밖sync상태의처리방침을별도승인받는다. 현재상태를자동repair하거나서버를재시작하지않는다.

상태: M2-C5 R3 preflight BLOCKED by unexpected synchronous world state; R1/R2 PASS preserved; R3 NOT_RUN.
