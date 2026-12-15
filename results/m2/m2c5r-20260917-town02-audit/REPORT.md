# M2-C5R 명시적 Town02 준비 및 N1 R2 단일 실행

**M2-C5 N1 R2 PASS after explicit Town02 preparation; R3 NOT_RUN**

1. PID/port:11004 유지,생성2026-09-17 19:55:30.056947 KST.2000/2001/2002 owner11004. 마지막 신원확인20:04:35.6443181. 실행파일 D:/CARLA/0.9.16/CarlaUE4/Binaries/Win64/CarlaUE4-Win64-Shipping.exe. 전체명령 server-identity-after.json. 이번 서버시작/재시작0회.
2. load전20:00:32.141217:CARLA0.9.16,Town10HD_Opt,async,null,rendered,actor0. weather/spectator 포함 before-load.json.
3. 기존 src/autonomy/adapters/m1_session_adapter.py SessionObserver.snapshot(prepare_town02=True) 경로로 client.load_world('Town02') 사용. 새 구현/settings repair 없음.
4. load1회,20:00:54.595279~20:00:57.907148 성공. town02-preparation.json에 단계별 시각/결과 보존.
5. 독립 load후20:01:25.899452:Town02,async,null,rendered,actor0. after-load-independent.json.
6. preflight20:01:25.968926:동일baseline PASS. 여기까지 closed-loop prepare/차량·센서생성0.
7. prepare:기존adapter가 sync=true,delta0.05,rendered 적용. run/result.json environment.settings는 실제 get_settings 재조회. 별도 wall timestamp는 기존코드에서 미기록.
8. R2:m2c5-20260917-N1-R2,seed3042,실제1회,exit0.20:01:50.538445시작~20:03:31.764550최상위결과완료. runtime FIRST_RUN_PASS,offline assessment RETRY_PASS,errors[]. Town02,약90m,20km/h,offset0,GNSS+IMU,N1,20Hz,every-frame,2Dspeed,elapsedstop>=1s,capturetrue. INITIALIZING1/READY434(99.770115%),INVALID0,GTfallback0,supervisor개입0. 초기화arming부터0.10000000149s/첫측정부터0.050000000745s. state age0,frame차0,missing/duplicate/out-of-order/callbackerror0. control-cycles의 SENSOR input과 measured EgoState/command 연결 audit PASS.
9. Localization 및 Driving:아래 비교표. 고정Gate와 기존주행기준 모두PASS.
10. 제어변동:기존C4의 순항 mask 및 GT정지subset을 동일 적용. GTspeed<=0.001m/s,sensor progress>85m인 종점subset. R2 sensor stop timer reset2회(step391/413,sensor speed0.269831498/0.213950762m/s). filter/tuning/threshold 변경없음.
11. 정지:Sensor78.44092023000121~79.44092024490237s,1.0000000149011612s/21samples PASS. GT77.89092022180557~79.44092024490237s,1.5500000230967999s/32samples PASS. 독립timer. 종료cycle435/frame75200/segment44,progress89.76124398595503m.
12. Evidence:PNG/inventory227일치,107884957bytes<200MiB. collision0. 종료후새frame0,maxPNGframe75199<75200. finalizer queue-drain호출은 있으나 추가bytes0. result JSON parse/status일관PASS. actor135~139삭제,cleanup/settings/weather/view/map복원PASS,view오차0. raw239파일SHA256 manifest별도보존/재확인.
13. 사후독립조회20:03:28.511778:Town02/async/null/rendered/vehicle·walker·sensor0. 최상위 after.json. 별도SessionObserver의 실제 재조회.
14. 상태흐름:Town10async -> 명시적load -> Town02async -> adapterprepare sync0.05 -> close자체get_settings비교PASS -> 독립observer async확인. 여섯지점 world-state-provenance.json. prepare/close는 별도시각/full snapshot형식은 아니며 실제재조회 값/동등성 결과와 독립postcheck로 연결했다. 지속감시를 수행한 것은 아니다. 이전C4후sync변경주체는 여전히미확정.
15. R1/R2비교:서로다른seed2회 관측값이며 통계적일반화/새합격기준 아님.

| 지표 | R1 seed2042 | R2 seed3042 |
|---|---:|---:|
| position rmse (m) | 0.003148850 | 0.003109625 |
| position p95 (m) | 0.005376156 | 0.005406118 |
| position max (m) | 0.007999235 | 0.008233228 |
| estimated speed mae (m/s) | 0.066138178 | 0.064810336 |
| estimated speed bias (m/s) | 0.007866990 | 0.006290019 |
| estimated speed p95 (m/s) | 0.157826175 | 0.162241705 |
| estimated speed max_abs (m/s) | 0.439062698 | 0.441525164 |
| heading mean (rad) | 1.71849203e-07 | 1.76165601e-07 |
| heading p95 (rad) | 4.25896161e-07 | 4.16202665e-07 |
| heading max (rad) | 6.9542915e-07 | 6.20420246e-07 |
| cruise_speed_mae_mps | 0.396179240 | 0.403657730 |
| cross_track_rmse_m | 0.001206360 | 0.001084347 |
| cross_track_max_m | 0.004390149 | 0.004841900 |
| endpoint_distance_m | 0.249076890 | 0.249092298 |
| final_speed_mps | 0.000027428 | 0.000028633 |
| termination cycle | 435 | 435 |
| final sensor progress (m) | 89.754425100 | 89.761243986 |
| sensor_stop duration (s) | 1.000000015 | 1.000000015 |
| gt_stop duration (s) | 1.350000020 | 1.550000023 |
| throttle absolute cycle change mean | 0.071258964 | 0.072902787 |
| throttle absolute cycle change p95 | 0.190857489 | 0.186356090 |
| throttle absolute cycle change max | 0.291904407 | 0.270366461 |
| brake absolute cycle change mean | 0.000536529 | 0.000386388 |
| brake absolute cycle change p95 | 0.000000000 | 0.000000000 |
| brake absolute cycle change max | 0.044527642 | 0.024560232 |
| near-stop estimated speed mean | 0.105222726 | 0.094711694 |
| near-stop estimated speed p95 | 0.186600138 | 0.161877278 |
| near-stop estimated speed max | 0.194615632 | 0.164947264 |
| sensor stop timer reset | 2 | 2 |

16. 최종 **R2 PASS**. R1+R2두성공,R3 NOT_RUN. M2-C5 3/3 또는 M2전체완료 아님. 기존 raw kind의 C4명칭 및 started.json의 시작시 fail-closed FAIL은 수정하지 않았다. 최종판정은 run_id/seed/final result/assessment 기준이다.
17. 남은위험:다음R3승인후현재world/actor상태재조회. 이번snapshot이 미래상태를 보장하지 않는다. N1은프로젝트synthetic조건,현실센서정확도주장아님. accel/gyro noise가 compass에 적용되지 않아 heading noise robustness 미검증. N1편차,N2,fault,Ctrl+C미실행. 다음행동은 R2검토후R3(seed4042)별도승인.
18. Git:main/8fa8e16386cee97e45bb53fe7e31e215806c4328,staged0,기존modified4/untracked51. 기존filemanifest변경0,실행코드변경0,immutable evidence2120hash변경0. 상속before.json의da880c5는과거보호목록시점,현재실행기준은execution-baseline.json의8fa8e1이다. 과거개발파일7개는raw보호와분리하여checkpoint/hash추적,기존승인m2_readiness차이는이번수정아님. 이번결과는ignored results에만추가. 코드/설정/테스트/기존문서변경0,commit/push/Notion0.

N1 raw attributes: GNSS lat/lon stddev2e-8deg,alt0.02m; IMU accel각축0.01m/s2,gyro각축0.001rad/s; bias0,sensor_tick0,양센서noise_seed3042. 실제적용metadata는원본sensor-settings.json/result.json 참조.

보고서 작성 보조단계에서 준비JSON key를 observation_events로 잘못 참조하여 KeyError가 1회 있었다. 실제 schema의 events를 읽어 보고서만 생성했으며, 주행/원본/production code 변경·재시도는 없었다. 이는 CARLA 또는 R2실패가 아니다.
