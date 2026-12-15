# Signal sensor-output ownership fix — 2026-09-28

**SIGNAL SENSOR-OUTPUT OWNERSHIP FIX = OFFLINE VERIFIED.** CARLA/API actual0. No commit/push/Notion/WSL or full suite. Historical Shadow02 remains FAIL; no repair-and-rerun.

## Original failure and minimal change
Runner main creates run root and selected/. SignalShadowAdapter previously passed that root to M2ControlAdapter.__init__, which stores self.folder. After base prepare20ticks, M2ControlAdapter.prepare calls real ControlTap(self.folder,provider); inherited SensorTap.__init__ mkdir(parents=True,exist_ok=False) fails on existing root with WinError183. GNSS/IMU spawn loop and RGB spawn had not been reached.

Only production change this turn: SignalShadowAdapter.__init__ now calls super().__init__(folder/'sensors'). Name follows existing run_m2_closed_loop.py output/'sensors' convention. No shared M1/M2/SensorTap code changed; M2 default folder argument remains exact caller value. Signal prepare-smoke still writes telemetry at runner root using its own folder argument and bypasses sensor preparation. Dynamic follow mitigation, pacer, target/ROI/colors, sensor config, PhaseA/B, Controller/Behavior unchanged.

Ownership:
- run root and selected/: runner owns; existing directories allowed when adapter constructed.
- <run-root>/sensors/: real ControlTap/SensorTap exclusively creates; must not exist.
- sensors/raw-sensors.jsonl, shadow.jsonl, collector.json, sensor-settings.json: inherited writers all use the child.
- root rows/result/inventory/selected images: runner output paths unchanged.

Global mkdir(exist_ok=False) retained. No deletion, overwrite allowance, existing evidence reuse or broad exist_ok=True change.

## Tests (all offline, exit0)
New4/4; signal-related42/42; M3 regression727/727. No initial unexpected test failure. Logs in results/m3/m3signal-20260928-output-ownership-fix/.
1. Existing root passed to unchanged M2 default reproduces FileExistsError; sibling bytes unchanged.
2. Existing root+selected+sibling evidence, missing sensors child: SignalShadowAdapter.prepare → actual M2ControlAdapter.prepare → real georeference/provider → real ControlTap/SensorTap constructors PASS. Only base CARLA prepare/world actors are test doubles; tap/provider/filesystem are NOT mocked. Real GNSS/IMU callback-like data through push/collect produce two raw records; close emits collector callback_count2; sensor-settings.json points to Town02. All4 sensor files under sensors; root sibling bytes unchanged.
3. First full construction then second same child: FileExistsError expected; original sensor evidence bytes preserved and no sensor spawn reached on second call.
4. Preexisting child with raw sentinel: reject and preserve every file byte.
This covers the actual directory constructor chain absent from prior tick-only mock tests. It does not claim actual sensor callbacks/renderer/RGB have succeeded.

## History / readiness
OriginalShadow01FAIL(RenderThread),prepare01FAIL(structure),prepare02FAIL(RenderThread),prepare03CandidateAPASS,Shadow02FAIL(directory) all preserved. Protected evidence43/43 hashes unchanged. Historical reports unmodified. Prior rendered crash exact trigger remains NOT_CONFIRMED; no diagnosis expansion.
Same Full Signal RGB Shadow1회 is ready for separately approved actual revalidation of this correction, subject to the existing fresh process/port/map baseline. It is not an actual PASS guarantee; RGB/HSV/RED-GREEN remain NOT_RUN, and STOP_SIGNAL actual control remains outside scope.
Next ONE: review this fix and authorize one same-scenario Full Signal RGB Shadow if desired. No actual this turn.

## Git / files
HEAD main8f9bad58ea9f0706cdb238027fb26fc30fcba056 unchanged, staged0. This turn changed production adapter one constructor argument+comment, added tests/test_m3_signal_output_ownership.py, this report and current-state/log/handoff updates. Previous uncommitted FullShadow mitigation/runner/timing changes retained; not newly attributed to ownership fix. Raw/handoff/unrelated preserved; no commit/push.
