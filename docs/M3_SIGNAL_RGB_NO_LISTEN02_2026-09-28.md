# M3 RGB spawn/no-listen retry02 — 2026-09-28

**M3 SIGNAL RGB-SPAWN-NO-LISTEN ISOLATION FAIL**

Run `m3signal-20260928-rgb-spawn-no-listen-02`; actual exactly1. Failure layer CARLA/Unreal RenderThread, not telemetry. No repair/retry, no Full Shadow/HSV/control.

## Provenance / setup

HEAD `ef35b7533a1157d5beb89fada2f5000e8d6258eb`; source manifest sibling `...-02-checks/source-before.json`, all source hashes unchanged postrun. No new source changes or tests this turn; preceding offline53/53PASS approved. No commit/push/stage. Historical191/191 hashes unchanged including original no-listen01FAIL/runtime0.

Windows Python3.12.14/CARLA0.9.16, canonical fresh PID19420 start11:24:31.585862 KST, same render flags/DX/client/pacer10s timeout. Process/ports/client0 before start. Fresh Town10HD_Opt; existing explicit Town02 load1 then independent async/null/rendered/actor0. Same road5/lane-1 target28/static whole-dict equality PASS; group28/29/30 save/query/freeze returned. Saved states Red/Green/Red, frozenFalse, timing red2/yellow3/green10. Same start pose/blueprint/weather.

## Durable preparation evidence

`prepare-metadata.json` saved successfully using fixed rgb_telemetry, plain numeric/boolean fields. Ego135/collision136/GNSS137/IMU138/RGB139. RGB parent135, aliveTrue, listeningFalse, listen_calls0, callbacks0. Actual production1280x720/FOV90/sensor_tick0/lens_k0/lens_kcube0, mountx1.5/z2 attached to ego. enable_rgbTrue/listen_rgbFalse; no callback queue/no image()/image consumption. No added per-tick camera-alive RPC; alive verified before runtime only.

Settling20/20 frames14375–14394, skipped20; request intervals19 min62/mean62.473684/max63ms, <50ms0. Full prepare returned. Prepare independent observer limitation (frame0 snapshot/empty actor arrays) remains preserved; not interpreted as absence or elapsed time.

## Runtime / failure timeline

- Runner started11:25:24.101532 KST.
- RED command returned before runtime.
- Runtime tick1 frame14395, simulation24.892165437340736s, request/return12310218000000ns; GNSS137+IMU138 same-frame callbacks.
- Runtime tick2 frame14396, simulation24.942165438085794s, request/return12310281000000ns; same-frame pair2. Interval63ms; prepare→tick1 interval2078ms includes existing prepare observation. No <50ms interval among returned ticks.
- Tick3 `world.tick(10)` timed out10000ms. No returned frame/monotonic completion record for this failed tick; do not fabricate frame14397 as returned. runtime2/20, not1-second completion.
- New crash dump header11:25:31 KST (seconds precision), directory created11:25:31.812382. Exact RPC→crash causal timing unresolved.
- FOLLOW_VIEW_SKIPPED22=20+2; dynamic spectator RPC0. Listen0/callback0 maintained in rows/final result. No RGB stream client handling.
- Collector acquired2 same-frame pairs; no missing/duplicate violation in recorded rows. Frame14396 IMU accelerometer contains large raw values [-36868.22265625,-76620.8828125,-75.15418243408203]; retained without normalization or causal claim. GNSS/IMU transport pairs are not claimed as normal Localization performance.
- Finally attempted cleanup; five destroy returns false; restoration RPC2s timeouts; independent post30s timeout. Result saved FAIL11:26:31.889383, native runner exit1. Telemetry/failure persistence fix actually worked.

## New crash signature / comparison

Raw directory `UE4CC-Windows-B77D80304BBC043D090C09AC8D4288CE_0000` in CARLA Saved/Crashes, read-only; not copied/staged. RenderThread1 / thread21564. Exception0xC0000005, **EXECUTE address0**, parameters[8,0], RIP0, RSP0x2529e7c908. RIP is in no module; first named PCallStack return frame is CarlaUE4+0x2e63aac (do not call this the fault RIP). No symbols/function guesses.

Compared by module-relative offsets (ASLR bases ignored):

| Prior | PCallStack | Crashed-thread stack | Exception |
|---|---|---|---|
| Shadow01 PID14900 RenderThread3 | old18/new19, first7 same; first divergence zero-based7; common15 | 8/8 identical | same null EXECUTE/RIP0 |
| Prepare02 PID24496 RenderThread2 | same as Shadow01 comparison | 8/8 identical | same null EXECUTE/RIP0 |
| Shadow03 PID3824 RenderThread2 | old18/new19, common17, first divergence0 | old26/new8, first8 same | old READ0x1e30d0168/RIP Carla+0x2e63aa9, differs |

Thus similar RenderThread access-violation family, NOT identical full stack signature. New PCallStack19:
Unknown+0; Carla+2e63aac,2e62c5d,1bcb3a6,1bc1c3a,1bcdc62,1839834,1b97dee,1b980e7,1b43cb8,1b67870,1071cfa,1071f9e,22c58d2,22c6493,120e07b,120bce1; KERNEL32+2cdf7; ntdll+7ee4c.
Full parsed stack/context/hashes in checks/crash-comparison.json.

## Lifecycle outcome

Collision events recorded0; no completed safety performance claim. CleanupFAIL, destroy139/138/137/136/135 false, owned absence NOT_VERIFIED. Signal restore call errors[] but post check unavailable: signal restoration NOT_VERIFIED. Settings/weather/spectator restoration NOT_VERIFIED; independent postactor0 unavailable, not inferred from OS exit.

CloseMainWindow accepted11:27:12.597970 after runner ended. Crashed process lingered without a window. Later guarded termination was considered/requested, but Get-Process found PID already absent, so **Stop-Process was NOT executed**. Supervisor recorded own exit **-1073741819 / 0xC0000005 at11:28:18.545346**, not normalexit0. OS11:28:51.480467 process0/ports0. No restart.

## Decision / next action

**Active listen is NOT NECESSARY for reproduction**: a similar render crash happened with actual RGB actor present, listen0/callback0/no image consumption. Camera creation/render-resource initialization becomes a stronger candidate in this scenario; this does not prove it is the root cause or exclude freeze/location/renderer interactions. Exact source-level trigger NOT_CONFIRMED. The earlier RGB-absence1PASS and no-listen01harnessFAIL remain as recorded.

Next action ONE: review a read-only comparison of the RGB actor creation/render-resource initialization path and choose the next single-variable isolation scope. No further actual automatically authorized/executed. Full RGB Shadow/HSV/RED-GREEN remains NOT_RUN.

Evidence root `results/m3/m3signal-20260928-rgb-spawn-no-listen-02/`: prepare-metadata, result, runtime2 rows, tick/follow, sensor logs, separate assessment. Checks and server records in corresponding sibling directories. Handoff/doc/status updated only; unrelated preserved.
