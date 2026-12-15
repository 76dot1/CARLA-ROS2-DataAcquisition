# M3-D2 no-catch-up pacing / stopped-lead actual validation — 2026-09-27

**M3-D2 SENSOR-BASED STOPPED-LEAD RESPONSE PASS.** Actual exactly1, `m3d2-20260927-stopped-lead-04`, runtime COMPLETED_WINDOW, runner exit0, server exit0. This is a limited first integration PASS under the existing stop criterion ≤0.2m/s held≥1s, not production real-time or exact standstill certification. Sustained FOLLOW PASS and M2 COMPLETE remain valid. Original D2 three FAILs remain unchanged.

## Checkpoint and change boundary

Retry03 diagnostics checkpoint **ff78f541a2cfcb7ff6667d6c142ff18998d08127** pushed to origin/main. Eight selected files: m3_detector_run.py, m3_follow.py, test_m3_follow_handoff.py, retry03 report, STATUS/NEXT_ACTIONS/DECISIONS/DEVELOPMENT_LOG (only D2-related hunks). Historical B3B5 hunks, autosave, raw and CHATGPT_HANDOFF.md excluded. Staged0 after push; local/remote equal. New pacing code and this result are not committed/pushed.

New `m3_tick_pacing.TickPacer` uses monotonic_ns and a rechecked remaining wait. Each real request becomes the next anchor; no accumulated deadline/catch-up. First request immediate;≥50ms elapsed requires no additional wait. After200ms stall, next request is immediate but subsequent request must again wait until50ms. An early-returning sleeper is rechecked; backward clock is rejected. No busy loop or real sleeping in unit tests.

Exact boundary: default CarlaAdapter._request_tick delegates unchanged to world.tick(10); M3DetectorAdapter overrides only when follow_control=True. Thus base M1/M2 has only a dispatch seam, not a pacing policy change. M3 FOLLOW prepare/control/finalization ticks are all paced. Front tick publication uses the exact RPC request timestamp, not a timestamp taken before pacing. Tick request/return ns, previous interval, pacer elapsed wait, frame and simulation time are saved in front/shutdown.json and control rows. Pacer wait field includes tiny clock/call overhead even when no sleep was requested. Timing is immediate before/after the Python world.tick call, not server receipt time.

Existing early/pre-control consume preserved. FOLLOW runner's absolute `(step+1)*.05-wall_elapsed` catch-up sleep removed; non-FOLLOW path unchanged. Shared sensor/localization/route/controller, dt=.05/sync, freshness inclusive.25, confidence.10/support6, P10/eligible median, RF-DETR/cadence, lead scenario unchanged.

## Offline verification

Pacer8/8, M3 related685/685, Windows full1083/1083 PASS, exit0. No WSL full-suite rerun. Eight fake-clock cases include first/20ms/50ms/stall/reanchor/short-sleeper/backward-clock/slow-RPC/enabled-vs-disabled boundary checks. Existing M3 tests cover meaningful stale→safe path and early consume. No failures in those test runs. A post-run analysis script initially addressed a top-level request timestamp in control rows (nested under exact_tick_timing), raised KeyError, and was corrected offline; it did not alter runtime/evidence or cause another actual run.

## Scenario / lifecycle

Town02/N0/seed2042/ClearNoon, ego/lead MKZ2020 same lane road12/lane−1. Initial requested gap10m / actual9.997270922m. Ego20km/h, lead15km/h. Lead request decel+7s at1m/s² to0, observation18s, no restart. FOLLOW3m/1.5s/2m/s² unchanged. GT decision/fallback0.

Read-only process check initially hit sandbox access denial; elevated confirmed check found Windows CARLA/project Python/ports0. WSL listed OS Python services only, no project client. Fresh canonical launcher once, PID19728. Start2026-09-27 23:40:41.409667 KST. Fresh snapshot→explicit Town02→independent baseline23:41:25.644644 KST confirmed async/null/rendered/actor0. Camera preview visually checked; no mount changes. No setting repair/retry.

Runtime all28 checks true, no errors. Front stream unsubscribe warnings occurred during termination, but destroy results, exact actor enumeration, drain and independent post all PASS; warnings are preserved in console log. Independent post Town02/async/null/rendered/actor0. Normal close requested23:42:48.2126471 KST, launcher EXIT_OBSERVED/exit0 at23:42:49.3860169. Process/ports0 independently confirmed23:43:25.4217355. CloseMainWindow caller's ExitCode was null; authoritative exit0 is launcher server-observation.json. No restart or further run.

## Exact tick pacing

|Scope|Intervals|min/mean/P50/P95/max(ms)|<50ms|Sim elapsed / wall elapsed(s)|RTF|
|---|---:|---|---:|---|---:|
|All prepare/control/stop|431|50.025766 /122.635147 /50.086010 /55.575924 /31002.543650|0|21.550000321 /52.855748446|0.407713465|
|Control loop incl. final stop|381|50.025766 /50.458991 /50.084396 /50.111752 /181.968698|0|19.050000284 /19.224875429|0.990903705|
|Observation window|360|50.027617 /50.481438 /50.084639 /50.111927 /181.968698|0|18.000000268 /18.173317562|0.990463090|

RTF=simulation elapsed / wall request elapsed between the same endpoints. All-session31s gap includes preparation/visual-review/model-warmup pause and is not a control stall statistic. Preparation average alone would hide local behavior.

Largest observation interval: frame5664 request129.010145297→frame5665 request129.192113995 (181.968698ms). Next requests5666/5667/5668/5669:129.242209707/129.292344120/129.342408964/129.392482538s, intervals50.095712/50.134413/50.064844/50.073574ms. Simulation advances.05s each. **No post-stall catch-up burst observed; all exact intervals≥50ms.** Monotonic domain differs from simulation/KST. This does not identify the old230ms stall root cause or guarantee every future run.

## Perception / behavior / stop

Observation18.000000268s completed. Processed179, control valid lead357, startup waiting3, FOLLOW275/CRUISE82 (observation phase only), no freshness INVALID. Maxage0.150000002235s; 5tick0/≥6tick0. GNSS/IMU localization INVALID0, collision0, GTfallback0. Sensor-only target reflects lead deceleration.

|Measure|Result|
|---|---|
|Lead first≤0.2m/s after decel|+11.050000165s/frame5678,0.162342m/s|
|Lead exact0|+11.650000174s/frame5690|
|Ego first≤0.2m/s under FOLLOW|+14.950000223s/frame5756,0.193442m/s|
|Final continuous normal sensor+GT hold|+15.100000225→17.950000267s,2.850000042s each|
|Ego exact0 before finalization|NOT_REACHED; normal last0.038634559m/s|
|MotionTarget during decel→last normal|4.794361472→0.104557220m/s, not exactly0|
|Ego speed at same endpoints|4.420659782→0.038634559m/s|
|Lead speed at same endpoints|4.167484756→0m/s|
|Estimated gap range|3.156835829–14.050519394m|
|Entire GT gap range|min3.136827358–max13.999728692m|
|Final GT gap|3.136949250m|
|Observation ego/lead GT speed range|0–5.722081643 /0–4.167502724m/s|
|Target speed range with valid lead|0.104557220–5.555555556m/s|

The first≤.2 sample and final continuous hold start differ; no first-sample-only stop claim. Existing evaluator requires sensor/GT≤.2 continuously≥1s before window-end braking; actual normal hold2.85s passed. Exact zero was not achieved under normal FOLLOW; final GT0 and the additional1.000000015s sensor/GT hold occur after intentional window-end braking. Do not mislabel that zero as normal FOLLOW exact standstill. No ABORT occurred and acceptance was not changed after seeing the result.

Control-sample-weighted assembly elapsed min/mean/P95/max0.806842/2.788584/4.640383/6.436808ms; result-ready→control min/mean/P95/max4.108863/56.389442/118.335323/225.082970ms. Repeated use of one observation appears in multiple control samples; these are not independent inference samples. Simulation freshness stayed≤.15 despite occasional wall latency. Raw detector/callback/assembly/consume diagnostics remain available.

## Evidence and preservation

Raw front22files/81,100,800bytes: live counter=ledger=inventory=actual, hash/count/final-frame/no-stray/budget PASS. Detector/sensor drain PASS, scenario-owned8actors absent, unexpected0, settings/weather/spectator restoration PASS. Existing D2 run01/02/03 **180 original files rehashed unchanged**. Frozen source hashes unchanged through actual run. New run-manifest separately freezes original output; result.json retains RUNTIME_PASS_PENDING_SERVER_EXIT as originally written, final-assessment records combined PASS after server exit and exact pacing audit. No rewrite of raw result.

Paths: results/m3/m3d2-20260927-stopped-lead-04/ (result, control/evaluation JSONL, front/shutdown exact ticks, detections/observations, independent-post, overlays); results/m3/m3d2-pacing-20260927-preparation/ (plan, tests, final-assessment, manifests, analysis, server-close); corresponding -server directory (launcher exit).

## Interpretation / next one action

Current ODD lead-vehicle function can be treated as **M3 first integration complete under the existing≤0.2m/s stop criterion**, subject to user result review. Production following, exact standstill, stop-and-go, general latency guarantees, multi-seed reproducibility remain unverified. Do not tune residual creep/undershoot automatically. Next one action: **review this PASS and confirm the limited lead-vehicle completion scope**, before choosing any signal implementation/run. No further feature or actual run starts automatically.
