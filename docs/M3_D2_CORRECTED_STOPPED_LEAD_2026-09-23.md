# M3-D2 corrected stopped-lead actual validation — 2026-09-23

**M3-D2 CORRECTED SENSOR-BASED STOPPED-LEAD RESPONSE FAIL. Runtime ABORTED.** Actual exactly one attempt; no retry or threshold change. Original D2 FAIL/ABORTED remains unchanged. Sustained FOLLOW PASS remains valid; stopped-lead response and production car-following remain NOT_VERIFIED. M2 COMPLETE unchanged.

## Checkpoint / fixed scope

Freshness fix checkpoint `bf15cfd96d95edb4cf0e5dcc0127e2b40d9bc5c3` committed/pushed, local main=origin/main, staged0. Seven selected files: m3_follow.py, test_m3_follow_freshness.py, freshness diagnosis report, STATUS/NEXT_ACTIONS/DECISIONS/DEVELOPMENT_LOG selected diagnosis sections. Original uncommitted D2 scenario/harness/report and unrelated files were excluded.

This run adds only diagnostic monotonic timestamps to scheduler result publication, sensor observation assembly, and control consumption. Existing locks are reused; no new waiting, model, threshold, algorithm or scheduling policy. Diagnostic dictionary is not a Behavior input. Simulation timestamps still determine freshness; monotonic seconds only diagnose wall-clock latency. Source hashes were unchanged during the actual run.

Related tests94/94, Windows full1073/1073 PASS(exit0). One new scheduler timestamp test and assertions for adapter assembly/source-frame and runner consumption; prior freshness boundary/stale tests retained. WSL full tests NOT_RUN this turn. WSL actual environment preflight PASS. No Notion update.

## Scenario and fresh session

Run `m3d2-20260923-stopped-lead-02`. Town02 / N0 seed2042 / ClearNoon / ego20km/h / lead15km/h / requested gap10m, actual9.997270921730317m. Lead decel starts7.0s, 1m/s² to0; planned18s observation. No restart. FOLLOW stop allowance3m/headway1.5s/deceleration2m/s²/freshness inclusive0.25s, confidence0.10/support6/P10 gap/eligible median relative speed unchanged.

Before launch: CARLA/project client processes0 and ports2000–2002 listeners0. Canonical launcher started fresh PID31644 once at21:25:59 KST. Independent baseline then explicit Town02 preparation once; 21:26:47.924918 KST independent Town02/async/null/rendered/actor0 confirmed. Camera mount image reviewed; no mount adjustment. Preflight PASS. Independent snapshots include snapshot id/frame/timestamps (not episode ID).

## Actual outcome

All times below are seconds after observation start, unless explicitly monotonic.

| Item | Observed |
|---|---|
| Planned / actual pre-abort window |18s /10.700000159s|
| CRUISE / FOLLOW |87 /123 cycles|
| Other control states |startup WAITING4; freshness INVALID1 → EMERGENCY_STOP|
| Processed / same-frame valid lead observations |105 /105 (includes final drain; not all reached control)|
| Lead deceleration request |+7.000000104s; first affected control frame1561|
| MotionTarget during deceleration before ABORT |4.829919→2.574825m/s|
| Ego GT speed same interval |4.446830→2.006038m/s|
| Lead GT speed same interval |4.163399→0.562243m/s|
| Valid-lead target range |2.574825–5.555556m/s|
| Normal-phase ego / lead speed ranges |0–6.047494 /0–4.167503m/s; includes startup|
| Estimated gap range consumed while valid |6.862237–14.249238m|
| Normal-phase GT gap range |6.487270–14.207970m|
| Whole-run GT gap range |6.167428–14.207970m, includes ABORT stopping|
| Final GT gap |6.177207m|
| Estimated relative speed range |−1.883551–4.165555m/s|
| Maximum accepted age |0.2500000037252903s, frame1633/source1628|
| Maximum age / freshness INVALID |0.30000000447034836s /1, frame1634/source1628|
| Localization INVALID / GT fallback / collision |0 /0 /0|

At abort, egoGT1.972309m/s, leadGT0.523185m/s, GTgap6.414137m. Same-cycle applied safe command throttle0/brake1/steer0. The lead had not stopped and normal FOLLOW had not stopped ego. No GT lead state was a Behavior decision input; GT remained evaluator/safety only.

**Normal lead stop / normal ego stop = NOT_REACHED.** ABORT cleanup disables lead constant velocity and brakes both vehicles. Subsequent lead≤0.2 at+10.750s, lead exact0 at+11.400s; ego≤0.2 at+10.900s, ego exact0 at+11.700s. These are ABORT stops, not stationary-lead FOLLOW success.

## Timing evidence: real pipeline delay, not another numeric boundary failure

At frame1633 the prior observation1628 was exactly5 ticks old (`0.2500000037252903s`) and remained VALID_LEAD/FOLLOW. At1634 it was6 ticks old (`0.30000000447034836s`) and correctly became INVALID/ABORT. Inclusive numeric fix therefore operated as intended; no sixth tick was allowed.

| Control frame | Source | Sim age(s) | Consume monotonic(s) | Result |
|---|---:|---:|---:|---|
|1630|1628|0.100000001490|141.410357609|VALID_LEAD|
|1631|1628|0.150000002235|141.436988017|VALID_LEAD|
|1632|1628|0.200000002980|141.464052878|VALID_LEAD|
|1633|1628|0.250000003725|141.491580206|VALID_LEAD|
|1634|1628|0.300000004470|141.509858876|INVALID → ABORT|

| Stage | Observation1628 | Next observation1630 |
|---|---:|---:|
| RGB arrival after measurement tick request(ms) |18.387|287.333|
| RGB arrival→ingress consume(ms) |1.204|8.485|
| Detector wrapper duration(ms) |51.186|99.628|
| Detector produced monotonic(s) |141.090803516|141.515705078|
| Production→assembly-start(ms) |316.517|17.610|
| Observation assembly duration(ms) |2.864|4.842|
| Assembled monotonic(s) |141.410184822|141.538157223|
| First control consumption after assembly(ms) |0.173|NOT_CONSUMED_FOR_CONTROL|

Frame1630 RGB arrived at141.406221384 while same-frame Radar arrived141.121583328. Next detector started141.416051629 and produced141.515705078, **5.846202ms after abort control consumption**. That observation was assembled during finalization, so its eventual existence cannot retroactively make the stale control input valid.

Frame1628's result was already produced, but assembly started316.517ms later. This is production-to-assembly waiting, not 316ms of selector computation; assembly itself took2.864ms. Control1630→1634 advanced0.20 simulation seconds in99.501267ms wall time after the delay, consistent with existing catch-up pacing. Sensor arrival delay, late control-side assembly and subsequent inference/delivery delay are measured. The exact source of the RGB stall (server/render/transport/client scheduling/lock or other resource contention) is **not established**; these measurements do not prove a CARLA bug or justify enlarging freshness.

Scheduler105successful/0failure/0superseded/0busy-skip. One pending frame cancelled on shutdown. Camera/Radar raw data and association are valid. This is not evidence of estimator failure or malformed packets.

## Evidence / lifecycle

JSON saved/parseable. Raw front audit PASS:22files, live final bytes81,100,800 = ledger/inventory/actual bytes; final-frame boundary/no-stray/budget PASS. Sensor/detector drain PASS. Partial overlay condition FAIL because observation ended before planned completion; this is retained in original run checks, not reclassified as full evidence-window success.

ABORT sensor/GT stop hold each1.0000000149011612s. Cleanup and exact-owned actor absence PASS. Settings/weather/spectator restoration PASS. Independent post snapshot21:27:39.949910 KST: Town02/async/null/rendered/vehicle0/walker0/sensor0. Normal WM_CLOSE requested21:28:24.0744135 KST for PID31644; server exit0 at21:28:25.2833778, process/port0 confirmed21:28:52.3314625. Server not reused.

Original D2 run60 hashes unchanged and original report preserved. Corrected raw run60files/100,619,871bytes (<200MiB) frozen separately with SHA256 manifest. Runtime/result is kept FAIL/ABORTED. No re-audit PASS, retry, post-failure source fix, tuning, new feature, commit of actual results, or Notion change.

## Evidence paths / next action

Raw: `results/m3/m3d2-20260923-stopped-lead-02/` including run/evaluation.jsonl, detections.jsonl, sensor-lead-observations.jsonl, front/packets.jsonl, result.json, independent-post.json.

Preparation/derived: `results/m3/m3d2-corrected-20260923-preparation/` including frozen-plan.json, related-tests.log, windows-tests.log, source-before.json, failure-timing.csv, final-assessment.json, run-manifest.json, server-close.json, process-port-post.json. Server lifecycle: matching `-server/` folder.

Lead-vehicle functionality should **not yet be declared first-stage complete**: sustained FOLLOW is verified but normal stopped-lead response remains NOT_VERIFIED. Next single action: diagnose the saved RGB1630 delivery stall and control-side observation consumption/catch-up path, retaining0.25s semantics. No new feature or actual run begins automatically.
