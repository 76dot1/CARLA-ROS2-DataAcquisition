# M3 SIGNAL RGB-SPAWN-NO-LISTEN ISOLATION — 2026-09-28

**M3 SIGNAL RGB-SPAWN-NO-LISTEN ISOLATION FAIL**

Failure layer: newly added harness telemetry serialization. Server/render failure NOT observed. Runtime isolation window NOT_EXERCISED. Actual attempted exactly1; no repair/retry or Full Shadow continuation.

## Source provenance / implementation

Base HEAD `ef35b7533a1157d5beb89fada2f5000e8d6258eb`. No new checkpoint/commit/push; source SHA256 manifest `results/m3/m3signal-20260928-rgb-spawn-no-listen-01-checks/source-before.json` fixed before actual and all hashes unchanged afterward. Staged0.

`src/autonomy/adapters/m3_signal_adapter.py`: default `enable_rgb=True, listen_rgb=True`. Isolation passes True/False: same RGB blueprint attributes/mount/spawn/ego attachment, returns before callback definition/listen. No callback queue allocated; image() explicitly rejects this mode; finish_camera returns without queue wait. Shared M1/M2 code untouched. Existing shared close still calls sensor.stop; CARLA logged a nonfatal not-listening warning for RGB139.

New `scripts/run_m3_signal_rgb_no_listen.py` copies previous20-tick stationary isolation flow with RGB expected1, listen/callback expected0. Added pre-runtime telemetry parent/alive/listening/attributes. Tests extended `tests/test_m3_signal_rgb_absence.py`.

## Offline tests and coverage gap

`PYTHONPATH=src; D:/CARLA/client-check/Scripts/python.exe -B -m unittest discover -s tests -p test_m3_signal*.py`: **new2 / total47 PASS**, exit0. Production default RGB listen preserved. No-listen production prepare chain on doubles spawned ego/collision/GNSS/IMU/RGB; GNSS/IMU listen retained, RGB listen0;20 settling ticks/no dynamic follow/no added sleep. Runtime-window function test20 passed without queue/image consumption.

**Tests did not exercise main() prepare-metadata JSON serialization against the actual method-shaped is_listening binding.** Offline PASS must not be presented as actual isolation PASS. No fullsuite/WSL needed or executed.

## Actual setup

Run `m3signal-20260928-rgb-spawn-no-listen-01`. Dedicated fresh server PID15896, start10:59:05.471436 KST; unchanged canonical launcher/renderer flags, Windows Python3.12.14/CARLA0.9.16. Prelaunch process0/ports0/related clients0. Fresh Town10HD_Opt; existing Town02 load1, independent baseline Town02/async/null/rendered/actor0. Town02 road5/lane-1 target28 and full static metadata comparison passed, same start/config/group query+freeze prepare path. Group target expectation28/29/30 unchanged, actual saved group values were lost with result.json serialization failure.

## Failure timeline / exact call path

1. Static preflight and signal setup returned; existing base prepare ran20 settling ticks **13880–13899**. Request intervals19: min62 / mean62.473684 / max63ms, <50ms0. FOLLOW_VIEW_SKIPPED20, dynamic spectator RPC0.
2. ControlTap/SensorTap initialized and GNSS137/IMU138 spawned/listen configured (`sensors/sensor-settings.json`). RGB blueprint configured, camera139 spawned with attach_to ego, `listen_rgb=False` returned before listen. Camera139 existence supported by cleanup warning `attempting to unsubscribe ... sensor wasn't listening: Actor139(sensor.camera.rgb)`.
3. a.prepare returned, runner constructs rgb_before_runtime with `listening=a.camera.is_listening`. **The installed CARLA binding exposes Sensor.is_listening as function, not property**; bound method was put in result dictionary. Actor.is_alive is property. Confirmed after run by import-only class inspection, no client/API connection.
4. `write(out/'prepare-metadata.json',result)` invokes json.dumps and fails `TypeError: Object of type method is not JSON serializable`. This is before prepare-snapshot, RED command and runtime_window. First traceback was caught into result.errors but not persisted.
5. Finally safe/cleanup/post observer execute. RGB stop warning is nonfatal. `post.json` saved at **11:00:03.662523 KST**.
6. Final `write(out/'result.json',result)` encounters the same still-present method object and fails again. Console traceback shows runner line80 → write line10 → JSON TypeError. Native exit1 recorded **11:00:03.6946109**. Neither prepare-metadata.json nor result.json exists. Do not fabricate either as original runtime evidence.
7. Normal CloseMainWindow accepted11:00:46.902870; server supervisor **exit0 at11:00:48.312738**. OS after11:01:02.848511: process0/ports0/new crash directories0.

## Recorded / unrecorded values

- RGB139 spawn confirmed; listen0 by executed no-listen branch and warning; callback0 by no registration (final counter JSON NOT_SAVED). Client image/queue consumption NOT_RUN; queue absent.
- GNSS137/IMU138; actual runtime pairs0, collector callbacks0, raw file empty. Settling precedes their spawn. No false claim of received callbacks.
- Ego/collision spawned by completed base prepare; exact IDs **NOT_RECORDED** in durable metadata (do not infer135/136 from expected numbering).
- RGB attached via production spawn `attach_to=self._vehicle`; runtime parent ID/alive boolean were collected in memory but **NOT_SAVED**, independent verification not claimed.
- Runtime **0/20**, stationary RED command **NOT_REACHED**, planned1s window NOT_RUN. No runtime frame range. No RGB image, HSV, Phase A/B or signal driving.
- Crash0 / timeout0 observed; no new crash artifact/signature. Cannot claim targeted render crash was non-reproduced over the planned window because that window never ran.

## Cleanup/restoration evidence limits

Post observer: Town02/async/null/rendered, vehicles0/walkers0/sensors0; snapshot14763. Offline comparison of saved preflight/post confirms settings/weather/view/map restored (errors0).

Per-actor destroy return values and cleanup report existed only inside unserializable result and were not saved; mark **NOT_RECORDED**, not an invented full cleanup PASS. Final actor absence independently confirmed. Signal restoration was attempted in close and subsequent query path exists, but actual values/check verdict not saved → **NOT_VERIFIED**. No extra live query or retry added to recover it.

Separate `assessment.json` records this forensic failure and verified post/exit facts; it does not replace missing original result or change FAIL to PASS.

## Interpretation / next action

This is **a harness telemetry bug introduced in this task**, not signal classifier failure and not evidence that RGB camera existence requires/does not require active listening to trigger crash. Camera actor was created, but planned20 runtime ticks were not exercised. Camera existence vs active capture question remains **UNRESOLVED**. Previous render-crash exact root cause remains **NOT_CONFIRMED**.

Next action ONE: minimum callable/property normalization for telemetry using existing adapter `listening(sensor)` semantics plus JSON serialization regression with method-shaped real-binding doubles and failure finalization coverage. No algorithm/scene/threshold/renderer change. Do not rerun actual until separately approved; no fix performed after this actual FAIL.

Historical Shadow01FAIL/Prepare01FAIL/Prepare02FAIL/Prepare03PASS/Shadow02FAIL/Shadow03FAIL/RGB-absencePASS all retained; **72/72 historical hashes unchanged**. Raw dump/evidence/handoff/unrelated not staged. No Notion.

Evidence root `results/m3/m3signal-20260928-rgb-spawn-no-listen-01/`; console/native exit/source/hash/OS in sibling `...-checks/`; server supervisor in `...-server/`.
