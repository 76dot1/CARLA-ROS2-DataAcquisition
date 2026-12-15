# M3 SIGNAL RGB-ABSENCE ISOLATION — 2026-09-28

**M3 SIGNAL RGB-ABSENCE ISOLATION PASS**

Run `m3signal-20260928-rgb-isolation-01`; actual exactly 1; no retry/repair/full Shadow continuation.

## Source / single-variable scope

Base HEAD `ef35b7533a1157d5beb89fada2f5000e8d6258eb`. Optional new checkpoint was not created; uncommitted source was frozen with `results/m3/m3signal-20260928-rgb-isolation-01-checks/source-before.json` SHA256 manifest. Post-run source hashes all unchanged. No commit/push/staging/Notion.

`SignalShadowAdapter(folder, *, enable_rgb=True)` preserves production RGB ON. Only this runner passes `False`: inherited CarlaAdapter/M2ControlAdapter prepare still creates ego/collision/GNSS/IMU; return occurs before RGB blueprint/spawn/listen. `front_bumper` local geometry read precedes the optional RGB block. Shared M1/M2 code unchanged. Output stays runner-owned root / tap-owned exclusive `sensors/`.

Changed runtime implementation files: `src/autonomy/adapters/m3_signal_adapter.py`, new `scripts/run_m3_signal_rgb_absence.py`; new tests `tests/test_m3_signal_rgb_absence.py`.

Signal target/route/spawn/group freeze/weather/render flags/client/pacer/10s timeout unchanged. Dynamic follow remains OFF; baseline spectator save and restoration ON. Runtime is stationary RED, 20 ticks only. No RGB/Radar/RF-DETR/HSV/Phase B/signal-control/Localization evaluation added. GNSS/IMU same-frame collection uses original ControlTap. Existing inherited brake=1 remains; each runtime tick reissues safe brake. No throttle driving command.

## Offline validation

Command: `D:/CARLA/client-check/Scripts/python.exe -B -m unittest discover -s tests -p 'test_m3_signal*.py'`, `PYTHONPATH=src`.

New 3/3; total signal 45/45 PASS, exit0. Tests exercise production Signal→M2→Carla prepare chain against server doubles (no CARLA import/API): ego/collision/GNSS/IMU spawn/listen, RGB spawn0 when disabled, default RGB spawn/listen preserved, 20 settling ticks and skipped follow20, only initial spectator get, no added sleeps. Runtime test checks exact20 advances/pairs, RED once, no image call/no replacement sleeps. Full Windows/WSL suite not run (not required). No initial failing test.

## Fresh session / environment

Windows Python3.12.14 / CARLA0.9.16; dedicated PID14964 started 10:34:34.007243 KST. Canonical `scripts/start_m1_town02.ps1 -Mode Start`; identical render/default DX settings, no renderer change.

Prelaunch 10:34:23.588504 KST: CARLA process0, ports2000–2002 listener0, related Python/ScenarioRunner/ROS client0. Initial restricted process-detail query was access-denied, then approved read-only OS query confirmed baseline; no inference from denied query.

Fresh actual map Town10HD_Opt; existing explicit Town02 load once. Independent Town02 baseline 10:35:12.060796: async/null/rendered/actor0. No settings repair. Canonical args unchanged: Town02 command argument, windowed1280x720, qualityLow, nosound, RPC2000, NoSplash.

Static target matches whole normalized dictionary exactly; candidates for actor28=1. Road5/lane-1; identical lamp geometry and route, start `(92.082756,191.594452,0.5)` CARLA coordinates, yaw0.026263°.

Group order `[28,29,30]`; saved Red/Green/Red, frozenFalse each, red2/yellow3/green10 seconds. Existing setup queries and freeze(True) returned for all; no individual RPC begin/end timestamps in this runner. Target RED command returned before runtime tick1. Post queries equal saved state/timing/frozen values.

## Actual chronology and measurements

- Runner started 10:35:26.778164 KST; result finalized 10:35:38.933589.
- Ego135, collision136, GNSS137, IMU138; RGB actor0 (not spawned), callback0; no replacement camera.
- Base settling **20/20**, frames **13255–13274**; full non-RGB prepare returned.
- Settling request intervals (19): min62 / mean123.368421 / max1219ms; <50ms0. Long interval preserved, not explained as a new root cause.
- Prepared independent observer has snapshot frame0/timestamps0 and empty actor arrays despite actual sensor creation. This is an observation limitation; not used for runtime duration or cleanup success, and not repaired. Actual tick/callback evidence is authoritative for the runtime interval.
- Final settling→runtime request interval2078ms (includes existing prepare observer work); no causation claim.
- Runtime **20/20**, frames **13275–13294**, fixed dt0.05, nominal1.0 simulation second.
- GNSS/IMU same-frame pair **20/20**, callbacks40; timestamps24.710302889347076→25.66030290350318s. First-to-last is 19 intervals/0.950000014156s, not full20-tick duration.
- Runtime request intervals (19): min62 / mean62.473684 / max63ms; <50ms0.
- `FOLLOW_VIEW_SKIPPED`40 = settling20 + runtime20; dynamic spectator get/set0. Initial save/cleanup restoration RPCs remain.
- Collector duplicate/out-of-order/missing/callback-error0, unconsumed0, pending0. Each row records frame/timestamps/request-return/wait/interval/pair/RGB-zero evidence and is flushed to runtime.jsonl.
- Collision0; no RPC exception, crash or timeout. Native runner exit0.

## Cleanup, restoration and server

Destroy138/137/136/135 true; existing close checks exact owned IDs absent from world enumeration and snapshot. Cleanup.ok true; settings/weather/view/map restored. Signal group saved==post-restoration query including all timings and frozen state, no errors. Independent post 10:35:38.930522: **Town02 / async / null / rendered / vehicle0 / walker0 / sensor0**, nonzero snapshot frame14064. Settings/weather/view comparison PASS.

Normal CloseMainWindow sent10:36:31.430591, acceptedTrue; supervisor observed **exit0 at10:36:32.902663**. OS after10:36:42.448530: process0/ports0/new crash directories0. No new XML/minidump, so crash-signature comparison N/A. A first shutdown identity check rejected before sending close due to DateTime re-parsing; read-only process/path/start-time recheck and exact UTC ticks matched, then normal close was sent once. No force termination/restart.

## Interpretation / limitations

Render crash was **not reproduced in one otherwise-matched run with Front RGB sensor absent**. RGB camera/render-capture path becomes a stronger suspect. Exact root cause **NOT_CONFIRMED**. Single short run and timing changes prevent a causal/necessity proof. Do not claim RGB caused prior crashes, root cause resolved, or full RGB Shadow ready/PASS.

Shadow01 FAIL(RenderThread3/null execute), Prepare01 FAIL(structural comparison), Prepare02 FAIL(RenderThread2/null execute), Prepare03 CandidateA PASS, Shadow02 FAIL(output ownership), Shadow03 FAIL(RenderThread2/non-null read) all remain unchanged. Historical58/58 hashes unchanged. RGB acquisition/HSV/RED stop/GREEN restart remain NOT_RUN; M2 COMPLETE and limited first lead integration unchanged.

## Evidence / next action

Run evidence: `results/m3/m3signal-20260928-rgb-isolation-01/` including immutable runner `result.json`, per-tick `runtime.jsonl`, `tick-timings.json`, `follow-view.json`, sensors records, pre/post snapshot, and separate final `assessment.json` (server exit included).
Checks/source/historical manifests: sibling `m3signal-20260928-rgb-isolation-01-checks/`; server logs: sibling `m3signal-20260928-rgb-isolation-01-server/`.

Next action ONE: review/approve a possible **RGB spawn but no listen** single-variable isolation to distinguish camera creation from active capture. It was NOT implemented/executed. Do not rerun Full Shadow automatically.
