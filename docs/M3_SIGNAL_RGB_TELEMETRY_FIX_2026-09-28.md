# RGB no-listen telemetry fix — 2026-09-28

**RGB NO-LISTEN TELEMETRY FIX = OFFLINE VERIFIED**

## Historical failure remains

`m3signal-20260928-rgb-spawn-no-listen-01` remains FAIL. RGB139 spawned/listen0/callback0, settling20/20 frames13880–13899, runtime0/20. New harness telemetry stored `camera.is_listening` bound method in `rgb_before_runtime.listening`. Initial prepare-metadata write failed before RED/runtime; caught exception remained in result while offending field also remained, so final result.json serialization failed again. Server exited0/postactor0, no new crash; render reproduction NOT_EVALUATED, not a no-listen actual PASS. Prior source-level render trigger remains NOT_CONFIRMED. Missing original result.json is not recreated.

## Minimal change

`SignalShadowAdapter.rgb_telemetry()` reuses `m1_adapter.listening(sensor)` unchanged: property→bool; callable→call→bool. Exception/unavailable propagates to runner's existing FAIL path as traceback text. Method is never published into result.

Telemetry converts actor/parent IDs and counters to int, alive to bool (callable if applicable), listening through existing helper. Parent absence is None. Attribute dictionary is accepted only with str keys/values; unknown objects raise explicitly, never default=str/stringify/drop. Builder must finish before `result['rgb_before_runtime']` assignment, so failure does not publish partial bad telemetry.

Runner uses saved primitive parent/listening values for attachment/listening guard too; fixes the second implicit truthiness-of-method bug. Existing strict `json.dumps(..., allow_nan=False)` remains. No global serializer fallback.

Finally now catches cleanup exceptions into `cleanup.ok=False` plus traceback, and catches auxiliary follow/tick-file write errors individually so final result write is reached. Final result remains strict; actual storage failure on result.json itself cannot be guaranteed away and is not hidden. No shared M1/M2, spawn/listen/blueprint/mount, renderer/map/freeze/pacer, sensor schedule, Controller/Behavior/ROI/HSV changes.

## Offline regression

New **6/6**, all signal **53/53 PASS**, exit0.
Command: `PYTHONPATH=src; D:/CARLA/client-check/Scripts/python.exe -B -m unittest discover -s tests -p test_m3_signal*.py`.
Log: `results/m3/signal-no-listen-telemetry-fix-offline/tests.log`.

Tests call actual runner main, actual production telemetry builder, actual strict writer and temporary files, with only CARLA operations replaced offline. Tests are self-contained (static target read fixture; no dependency on raw historical evidence).

1. Method-shaped is_listening=False: prepare-metadata exists, JSON parse PASS, boolean false/numeric IDs, forced exception before runtime still writes FAIL result.
2. Property-shaped equivalent: same result.
3. Inject prepare-metadata OSError: runtime not called; safe/close/post and final FAIL result preserved with serialized error and valid metadata.
4. Diagnostic method raises: no partial rgb_before_runtime field, explicit error, final FAIL result exists.
5. Cleanup raises after forced runtime-boundary error: both primary and cleanup tracebacks preserved, final result exists/cleanup false.
6. Unexpected attribute object rejected explicitly, final failure persists without broad string conversion.

First run53PASS; fixture independence refinement followed by final53PASS. No failing tests. Full Windows/WSL suite not run (shared contracts unchanged). **CARLA/API actual=0**, no client/server start, no inference, no Notion, no commit/push/staging.

## Readiness and next action

Same RGB spawn/no-listen actual1 is ready for a separately approved retry, with no claim it will avoid render failure. Offline validation only. Next action ONE: review this fix and approve or defer exactly one unchanged-condition actual retry. No automatic actual.

Modified code: `src/autonomy/adapters/m3_signal_adapter.py`, `scripts/run_m3_signal_rgb_no_listen.py`; new test `tests/test_m3_signal_telemetry.py`. Status/next/decisions/development log and uncommitted handoff updated. Historical evidence hashes unchanged; unrelated preserved.

Historical protected files: 191/191 SHA256 unchanged.
