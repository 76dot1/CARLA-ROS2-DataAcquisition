# M3 Signal Prepare Isolation A — 2026-09-28

**M3 SIGNAL PREPARE ISOLATION A PASS.** Actual prepare attempt exactly1; no retry, no Full RGB Shadow continuation. Perception actual/HSV/RED stop/GREEN restart remain NOT_RUN.

## Single changed variable and offline verification
Only PrepareSmokeAdapter.tick in src/autonomy/adapters/m3_signal_prepare_smoke.py replaces the settling self.follow_view() call with FOLLOW_VIEW_SKIPPED telemetry. The spectator-only ego pose/local forward/get_spectator/set_transform block is not entered. Baseline spectator save and close restoration remain inherited and unchanged. No added runtime RPC/tick/sleep; no target/number tolerance/config/controller change. Existing runner unchanged. New test simulates20iterations: follow0,skip20,worldtick20,snapshot20,only40worldcalls,no extra sleep; production TickPacer unchanged. Signal tests35/35 and pacing8/8 PASS,exit0. Prepare subset9 tests included. Full Windows/WSL suites not run,not needed for this isolated override.

## Actual environment and timeline (KST)
Run m3signal-20260928-prepare-03-no-follow. Python3.12.14 AMD64 / CARLA client-server0.9.16. Precheck01:14:17.967368:CARLA/client/related process0,listeners2000-2002zero. Canonical start_m1_town02.ps1 once;dedicatedPID2772 start01:14:45.292052. Same executable, Town02 launcher argument,windowed1280x720,qualityLow,nosound,RPC2000,NoSplash. No renderer/DX option changed; D3D12 is inherited existing default, this run's renderer initialization log was not independently located/verified. All three ports owned by2772 before actual.
Fresh01:15:25.359940 observedTown10HD_Opt/async/null/rendered/actor0. Existing explicitTown02 preparation once. IndependentTown02baseline01:15:31.995477 async/null/rendered/actor0. No settings repair.
Static preflight01:15:34.156451 PASS:exactly1candidate,actor28/road5/lane-1,stop_s61.383682250976584,8lampvertices,whole target container-normalized match, numeric tolerance0.
Groupquery01:15:34.159488 returned ordered[28,29,30]. StatesGreen/Red/Red,each frozenFalse,red2/yellow3/green10seconds. All queries and3freeze(True) calls SUCCESS; raw BEGIN/SUCCESS/monotonic records inrpc.jsonl. SameClearNoon,sync.05,substeps,10s timeout,TickPacer/basebrake. Spawn ego135/collision136. No GNSS/IMU/RGB/Radar created. Startpose x92.082756,y191.594452,z.5,yaw.026263deg.

## Settling results
20/20ticks and iterations complete,frames8670–8689 inclusive;every snapshot matches frame,dt0.05000000074505806. FOLLOW_VIEW_SKIPPED20,settling spectatorget/set0,ego pose for follow0. BaseprepareSUCCESS01:15:35.365330. Tick intervals19 samples:min62ms/mean62.473684ms/max63ms;below50ms0. Rawrequest/return/pacerwait retained. Timerresolution means zero recorded call elapsed is not proof of zero work; no general realtime guarantee.

## Lifecycle
Native runner exit0. Ego135/collision136 destroyTrue,exactownedabsenceTrue,collision0,cleanupPASS. Settings/weather/spectator/map restorationPASS;viewposition/angleerrors0. Signal restore noerrors. Additional independent read-only signal postcheck confirmed[28,29,30] statesGreen/Red/Red,frozenFalse,timing2/3/10each. No additionaltick/mutation in postcheck; this observation cannot guarantee an unfrozen dynamic state remains fixed afterward.
IndependentSessionObserverpost01:15:37.467474 Town02/async/null/rendered/vehicle0/walker0/sensor0. Snapshot identifier/frame/timestamps preserved infresh/baseline/postJSON.
NormalcloseMainWindowTrue. ServerlauncherEXIT_OBSERVED/exit0at01:16:37.220218. OSpost01:17:15.228518 CARLA/clientprocess0,portsreleased,newcrashdirectories0. No timeout/crash/exception inactual;no new signature to compare.
First OSclose wrapper guard rejected comparison before issuing any close request because PowerShell JSON auto-converted the timestamp; comparing UTCticks+executable resolved wrapper identity check. One actual run/one actual close request,no serverrestart. This bookkeeping issue did not affect settling or simulate another trial.

## Interpretation and preserved history
Identical crash was not reproduced in one otherwise-matched prepare isolation with settling spectator-follow removed. Spectator/view-follow path becomes a stronger suspect; timing change remains a confound; exact root cause NOT_CONFIRMED. PASS does not prove spectator-follow necessary or sufficient for crash, nor does it prove spectator RPC caused the prior crash.
OriginalShadowFAIL(RenderThread3/0xC0000005@0),prepare01FAIL(containerstructuraldefect;prepareNOT_EXERCISED),prepare02FAIL(RenderThread2/sameexception) remain unchanged. Priorrecordedsignature PCallStack18/18,crashedthread8/8match remains. Historicalfiles22/22SHA256unchanged. Originalsmoke/offlinefixnotregraded.
Next ONE: user review of this isolation result and decision on a separately authorized Full Signal RGB Shadow with settling-follow omission retained. Do not automatically run it or CandidateB/C. Additional sensors/calibration require the next explicit scope; this prepare-only result is not perception readiness validation by itself.

## Evidence/Git
results/m3/m3signal-20260928-prepare-03-no-follow:rpc.jsonl,result.json,assessment.json,fresh.json,baseline.json,post.json,signal-post.json,frozen-config.json.
Sibling -server/server-started.json/server-observation.json; -checks/signal-tests.log,pacing-tests.log,os-before.json,os-after.json,server-identity.json,native-exit.json,server-close.json,protected-before.json.
HEAD78dc12d838ac53719c04a2b4812f6ce91f11b2c5 unchanged;staged0,commitNO,pushNO,NotionNO. Rawandhandoffuncommitted,unrelatedpreserved. M2COMPLETE/leadlimitedfirstintegrationunchanged.
