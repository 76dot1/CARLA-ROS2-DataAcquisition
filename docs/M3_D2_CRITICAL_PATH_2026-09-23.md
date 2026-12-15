# D2 critical-path latency diagnosis — 2026-09-23

D2 run01 = FAIL (float boundary + delivery delay). D2 run02 = FAIL (actual six-tick/0.300000004470s age). Sustained FOLLOW PASS remains valid. Stopped-lead response NOT_VERIFIED. Neither result nor its evidence was rewritten. CARLA/API/inference/WSL/Notion not run in this diagnosis.

## Checkpoint

`faab0df904e1879dd077fb6ad2a4179c0e6398e5` — `Record stopped-lead failures and timing diagnostics`. After explicit user confirmation,16 selected code/test/Markdown files committed and pushed; main=origin/main, staged0. Raw evidence/unrelated/B3B5/autosave changes excluded. Original/corrected reports and both FAIL verdicts retained. The new diagnosis and pre-tick poll change described below are NOT in that checkpoint and remain uncommitted.

## What the316.517ms interval actually measures

It is **result1628 production → LeadVehicleObservation assembly-start**, not an instrumented single queue wait or selector computation duration.

- Last control1629 consumed at monotonic141.079560805 (still observation1626).
- Detector1628 completed publication preparation at141.090803516, after that control call.
- Next tick1630 began141.118885270: result was already ready **28.081754ms earlier**.
- Radar1630 ingress consume at141.127263337 proves front tick1630 had already been published by then. In this source, world.tick, spectator update and on_tick_snapshot GT work precede this publication.
- Observation1628 assembly began141.407320583 and ended141.410184822; control1630 consumed141.410357609.
- Total production→assembly-start316.517067ms =28.081754ms before next tick +288.435313ms from tick-start to assembly-start. At least280.057246ms lies after the front publication upper bound and before assembly-start.
- Assembly itself2.864239ms; assembled→control-consume0.172787ms.

**There were no intervening completed control cycles that repeatedly ignored a ready result.** The next cycle1630 reached its consume point late. Exact poll-entry, bridge-lock-acquired, GNSS/IMU collect-end and per-write durations were NOT_RECORDED. It would be unsupported to call all316.517ms a lock stall, GPU computation, world.tick wait or sensor wait.

## Frame1628–1634 timeline

All wall columns are same-client monotonic seconds. Simulation time is a separate clock. A Camera row's eventual result may postdate its same-numbered control row.

| Frame | Simulation time | Tick request | RGB arrival | RGB ingress consume | Detector ready | Control consume | Used source / age(s) |
|---|---:|---:|---:|---:|---:|---:|---|
|1628|20.025553860|141.018920606|141.037310832|141.038515032|141.090803516|141.033499458|1626 /0.100000001490|
|1629|20.075553861|141.068791579|141.090907049|141.092564964|cadence|141.079560805|1626 /0.150000002235|
|1630|20.125553861|141.118885270|141.406221384|141.414706584|141.515705078|141.410357609|1628 /0.100000001490|
|1631|20.175553862|141.415583474|141.470112091|141.474694599|cadence|141.436988017|1628 /0.150000002235|
|1632|20.225553863|141.445666355|141.472770085|141.475904478|pending cancelled at stop|141.464052878|1628 /0.200000002980|
|1633|20.275553863|141.471332562|141.492504741|141.497233000|cadence|141.491580206|1628 /0.250000003725 VALID|
|1634|20.325553864|141.498064529|141.531812587|141.539572819|after stop|141.509858876|1628 /0.300000004470 INVALID|

Detector1628 queue/start/end:141.039479136/141.039588245/141.090774386. Detector1630:141.415913460/141.416051629/141.515679345. Next result1630 was produced5.846202ms after abort consumption and assembled141.533315540–141.538157223, during finalization; it was never a normal control input.

RGB1630 arrival delay287.333381ms and detector-wrapper duration99.627716ms are measured. OS/GPU root-cause attribution is outside this task. Their relationship to client stalls is not established merely by similar timestamps.

## Critical path and blocking inventory (current source lines)

1. `m3_detector_run.py:50–73`: old order was scenario RPC → advance_sensors → provider/readiness → consume_sensor_lead. Old once-per-control-tick consumption was never skipped intentionally. New pre-tick poll at57 is described below; old post-advance poll remains73.
2. `adapters/m2_control_adapter.py:89–94`: tick then GNSS/IMU collect. `m1_adapter.py:107–123`: world.tick(timeout10), get_snapshot, spectator get/set RPC. `m3_front_adapter.py:190–201`: on_tick_snapshot then front clock publication/summary. No explicit RGB-arrival wait here.
3. `m3_detector_adapter.py:167–192`: same-frame GT camera projection/waypoint/bbox/velocity evaluation occurs before result consumption. It is not a decision input, but is synchronous. At1630 it had completed by front publication (no later than141.127263337), so it cannot alone account for the later280ms interval. No per-RPC durations available.
4. `m2_control_adapter.py:17–43` waits for GNSS/IMU pair (up to2s). `m2_shadow_adapter.py:54–58` serializes/writes/flushes every raw GNSS/IMU record synchronously before returning sensor pair. Callbacks already arrived near141.121s, but collect-end/write durations are unknown. No evidence permits labeling a particular flush as the cause.
5. `m3_detector_adapter.py:76–114`: obtains bridge RLock; scheduler.results obtains Condition briefly and copies bounded results; association.consume processes new completed results; selection uses saved same-frame sensor EgoState. All new records are processed in that invocation and **latest** becomes latest_sensor_lead, not one-old-result-per-cycle FIFO. Missing same-frame Radar can hold association ordering (radar_camera.py:97–119);1628 Radar was already retained, so no observed missing-Radar explanation here. No model inference/RPC/disk IO inside selector assembly. Lock entry/exit durations unknown.
6. Background `m3_front_adapter.py:84–113`: callback JSON write/flush → consume packet → packet JSON write/flush → selected raw evidence drain → on_front_packet. `m3_detector_adapter.py:151–164` shares bridge lock for startup bookkeeping/Radar history/association, then schedules RGB. Writes occur outside bridge lock, though background GIL/resource contention remains possible. Evidence drain is synchronous on that worker, not on the main control thread.
7. `m3_detector_scheduler.py:285–318,371–374`: inference outside scheduler Condition, completed bounded result retention under it; results() does not await inference. Produced timestamp is taken immediately before append under that lock; lock-release timestamp absent. Normal publication tail contains only bounded bookkeeping, no disk/GPU work.
8. `m3_detector_run.py:85–114`: freshness → Behavior/Controller → apply_control → control JSON write/flush → evaluation. Later evaluation JSON/GT/supervisors run before next cycle. Same-cycle logging is already after command; previous-cycle logging could delay the next iteration. Durations not recorded, no deletion/move justified from this evidence.
9. GPU sampling calls nvidia-smi synchronously after command/evaluation at configured window frames. Recorded labels observation1/80/159 correspond1421/1500/1579, not1628–1634. It is a potential blocking path generally but not an observed call in this interval.
10. PNG mount preview and overlays are preparation/finalization work. Selected raw image writes run in ingress worker. Shutdown sensor/detector drain runs after stop, not as a normal pre-control step. No evidence that encoding/drain caused316ms here. `sleep(max(...))` pacing after cycle has catch-up behavior;1630→1634 controls advance0.20sim seconds in99.501267ms wall time after delay.

## Decision and minimal change

**Client-side ordering issue confirmed; the full316.517ms blocking culprit remains unresolved.** A completed result existed before next advance but the runner offered no consume opportunity until after potentially blocking advance/collection. Case A applies to that avoidable ordering, while upstream latency also exists. Case B (everything immediately consumed) is not supported.

Only `m3_detector_run.py` adds a FOLLOW-only `consume_sensor_lead(None,adapter.clock())` at cycle entry before scenario RPC/tick. Existing post-advance poll stays to pick up results arriving during advance, and current EgoState is still updated before freshness/Behavior. No extra thread, waits, restamping, policy change or dropping of diagnostic records. No inference is requested by this call. It reuses current same-frame sensor-Ego history.

Multiple ready records are already assembled in one bounded call and latest completed appropriate record is the control input. No FIFO redesign or diagnostic-history removal was necessary. No-result, failure, valid absence and genuine stale semantics are unchanged. Freshness remains0.25s inclusive; gain/scenario/confidence/support/estimators/scheduler rate unchanged.

This change can consume1628 at the next cycle entry rather than after tick1630's later work, but **does not make1630 inference finish sooner and does not prove that the recorded6-tick abort would disappear**. It does not guarantee a hard wall-clock deadline or eliminate all earlier-cycle IO/shared-lock waits.

## Offline tests / evidence preservation

New `tests/test_m3_follow_handoff.py`:2 tests. A ready mailbox is consumed before potentially blocking next advance/evaluation; old source frame/time remain intact. Multiple completed records retain diagnostic history but latest is selected; repeated polling does not duplicate records. Existing boundary/stale/no-result/safe-path tests remain in related suite.

Related96/96 PASS; all M3 regression677/677 PASS(exit0). These are offline tests, not CARLA or wall-clock latency certification. Windows/WSL full suites not rerun in this minimal diagnosis; prior checkpoint records1073 Windows PASS. No source edits during the prior actual run, original/corrected raw evidence60+60 SHA256 unchanged.

Preparation evidence: `results/m3/m3d2-critical-path-20260923/critical-timeline.csv`, critical-timeline.json, related-tests.log, m3-regression.log, evidence-preservation.json. No raw evidence staged.

## Next

Minimal handoff fix is offline-ready for a separately approved single actual D2 attempt, but actual stopped-lead validation remains NOT_VERIFIED and success is not predicted. Next one action: review this bounded ordering fix and decide whether to authorize that one run. No extra offline milestone, scheduling rewrite, freshness increase, actual run or Notion work was performed.
