# M3 signal prepare-only smoke — 2026-09-28

**M3 SIGNAL PREPARE-ONLY SMOKE FAIL — harness static-target preflight error.** This is a different incident from the previous RenderThread crash. One dedicated server and one runner invocation; actual prepare attempts0, settling0, no automatic retry. Original Shadow FAIL/hash unchanged.

Run: m3signal-20260928-prepare-01. Server PID8900 started00:49:12.932032KST, canonical Town02 launcher/window1280x720/Low/no-sound/RPC2000, same rendering flags. Existing Windows D:/CARLA/client-check Python3.12.14 AMD64/CARLA0.9.16. Fresh Town10HD_Opt async baseline; explicit Town02 load once, baseline async/null/rendered/actor0. No client/render/map/target/spawn/pacer configuration tuning.

New telemetry-only adapter calls CarlaAdapter.prepare directly (bypasses M2 GNSS/IMU and signal RGB prepare), same pacer and tick/view logic. Logs BEGIN/SUCCESS/EXCEPTION monotonic/KST/seq/iteration, group queries, pacer timing, snapshot/frame, vehicle pose and spectator get/set. Tests10/10 with pacer; relatedM3 regression713/713PASS. Those tests missed the runner's JSON-vs-native static metadata comparison. No subsequent code fix/test/rerun after actual failure.

First failure scripts/run_m3_signal_prepare_smoke.py:20, `match[0] != target`. inspect_target emits lamp_world_points as list of tuples; json.loads historical target is list of lists. Even numerically identical coordinates compare unequal. This is a concrete harness comparison defect introduced in this task. Runtime does not persist fresh candidate list, so other numeric differences cannot be excluded; it is not evidence that CARLA changed the physical target. Never change map/target to bypass it.

Signal setup NOT_RUN; exact group IDs/order/state/timing/freeze NOT_RECORDED. Intended target28/road5/lane-1 only. No ego/collision/GNSS/IMU/RGB/Radar created. No sync change,20 settling iterations0/20, last successful settling tick/frame NOT_RECORDED, spectator settling get/set NOT_RUN, base prepare return false. rpc.jsonl empty because stop occurred before instrumented path. Native runner exit1 recorded. No HSV/ROI/PhaseA/B.

Independent post00:49:47.515220KST Town02/async/null/rendered/actor0; settings/weather/view identical to baseline. Cleanup is no-owned-actors success, not a validation of spawned-actor destruction. No signal freeze to restore. CloseMainWindow requested solely PID8900; supervisor observed normal exit0 at00:50:16.763279KST and RPC ports released. No new crash directory; latest remains old PID14900 RenderThread artifact. Old crash non-reproduction is NOT_ESTABLISHED because target prepare boundary was never exercised.

Existing Signal offline foundation PASS; original Shadow FAIL preserved; actual RGB/HSV/RED-GREEN NOT_RUN. M2 and lead approved statuses unchanged. New3code/test files + this report/status/handoff uncommitted; HEAD remains78dc12d838ac53719c04a2b4812f6ce91f11b2c5, staged0, no commit/push/Notion.

Next ONE: review minimal structural normalization of static-target geometry comparison plus a JSON/native round-trip regression test, then separately approve prepare-only1회. No Full RGB Shadow readiness yet. Do not silently relabel this run PASS or retry it.
