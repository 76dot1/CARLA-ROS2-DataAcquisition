# M3 signal prepare-only retry02 — 2026-09-28

**M3 SIGNAL PREPARE-ONLY SMOKE FAIL.** One actual attempt, no retry. Static normalization succeeded; same-class Unreal render-thread access violation reproduced during base prepare without GNSS/IMU/RGB/Radar. Exact trigger NOT_CONFIRMED; not a signal perception failure.

Run m3signal-20260928-prepare-02. WindowsPython3.12.14 AMD64/CARLA0.9.16 existing client-check, same canonical launcher/window1280x720/Low rendering flags. DedicatedPID24496 start01:00:35.392644KST. Fresh map observed and explicitTown02 preparation via existing observer,async/null/rendered/actor0 preflight. No client/DX/view/spawn/freeze configuration change. Existing normalized comparator unchanged; only preflight result logging added. Prior16 core testsPASS; no new fullsuite.

## Static target and signal setup
Candidate count1,semantic whole-target comparisonPASS,actor28/road5/lane-1/stop_s61.383682250976584/lamp vertices8. Numeric tolerance0,container-only normalization.
01:01:06.701682 preflightPASS. targetget01:01:06.703228, group query return01:01:06.706321, ordered **[28,29,30]**. Member28 stateGreen,29Red,30Red; all queried frozenFalse; each red2s/yellow3s/green10s. All individual queries and freeze(True) calls returnedSUCCESS, logged BEGIN/SUCCESS with monotonic/KST. Client return is not independent proof of each asynchronous server-side mutation. No phase color setter reached.

Ego135 and collision136 spawned, as identified from cleanup IDs and base order. No extra sensor created. SameClearNoon/sync.05/substeps/pacer/basebrake/20tick intent. No extra tick/retry/sleep in telemetry; regular cleanup still uses inherited lifecycle ticks.

## Iteration/RPC results
|Iteration|tick frame|snapshot dt|spectator get/set|
|---|---|---|---|
|1|5432|0.05000000074505806|bothSUCCESS,01:01:06.735918|
|2|5433|0.05000000074505806|bothSUCCESS,01:01:06.789107|
|3|5434|0.05000000074505806|getBEGIN01:01:06.851279→EXCEPTION01:01:16.852458;setNOT_RUN|
|4–20|NOT_RUN|NOT_RUN|NOT_RUN|

Thus tick returns3, fully finished settling iterations2/20 (not20/20). Base prepare did not return. Last completed tick frame5434; ego.get_transform and local forward-vector completion recorded before failed get_spectator. Last complete spectator cycle frame5433. Snapshot/actor transform may be cached, not all API completions imply new server RPC acknowledgements.

Pacer request interval two samples62/63ms: min62/mean62.5/max63ms; <50ms0. Only two intervals, not general realtime verification. Request/return/wait/raw clocks all in rpc.jsonl. Windows monotonic measurements have finite observed resolution; zero elapsed values are not proof zero work.

## Crash comparison
PreviousPID14900: RenderThread3/thread11196,0xC0000005,address0x0;dump00:21:53,exit3 observed00:22:15.189929.
NewPID24496: **RenderThread2/thread5880**,0xC0000005,address0x0;dump header01:01:07;exit3 observed01:01:09.539103. New crash directory UE4CC-Windows-7BE6608D460C245534CFF5B85BA748A2_0000 under LocalAppData/CarlaUE4/Saved/Crashes. XML/minidump read only, hash/size in assessment.json; not copied/staged. Different thread index but same rendering-thread exception class/address. Causality spectator/freeze/Windows/GPU remainsNOT_CONFIRMED. Cannot resolve whether spectator query initiated crash or encountered already-failing server solely from this timeline.

## Lifecycle / interpretation
Native runner exit1 at01:01:58.950183. Cleanup destroy136/135 false,cleanup/view/settings RPC timeouts,cleanupokFalse. Signal restore calls reported no error but no independent confirmation. Post snapshot30s timeout; settings/weather/view/group restoration and postactor0 NOT_VERIFIED. No active CARLA/Python or2000–2002listener in subsequent OS read; that does not turn cleanup intoPASS. Server normalexit0 FAILED(actualexit3). No forced termination/restart.

Original ShadowFAIL,prepare01 structuralFAIL and offlinefixPASS remain unchanged/hashesverified. This run actually entered the original prepare boundary, so same-class crash recurrence is supported, not merely speculation. Perception sensors/inference/HSV are excluded from the trigger path. Full RGB Shadow readinessNO.

Next ONE: read-only compare the two crash stacks with this RPC boundary to define a single-variable prepare isolation proposal; do not automatically disable spectator/freeze or change renderer/client. Further actual requires user approval.

GitHEAD78dc12d838ac53719c04a2b4812f6ce91f11b2c5,staged0,commit/pushNO,raw/handoffuncommitted,unrelatedpreserved. M2/leadlimitedintegration unchanged. Evidence: results/m3/m3signal-20260928-prepare-02/{rpc.jsonl,result.json,assessment.json,native-exit.json}; sibling-server/server-observation.json.
