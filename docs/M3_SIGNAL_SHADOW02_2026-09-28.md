# M3 Traffic-Signal RGB Shadow 02 — 2026-09-28

**M3 TRAFFIC-SIGNAL RGB SHADOW FAIL.** Actual attempt exactly 1; no automatic retry, repair-and-rerun, or further isolation. Failure layer: signal harness output-directory ownership. Direct cause: FileExistsError / WinError183 in SensorTap construction. Server crash = NO. Actual RGB / Phase A/B / HSV / holdout = NOT_RUN. This is not a signal color/perception failure.

## Checkpoint and preserved scope
Checkpoint **8f9bad58ea9f0706cdb238027fb26fc30fcba056**, `Preserve signal Shadow failures and prepare isolation evidence`, committed/pushed 16 selected files/hunks before any Full Shadow changes. Included two signal runners, two adapters, signal geometry/schedule module, two tests, five historical signal/prepare reports and signal-only hunks in STATUS/NEXT_ACTIONS/DECISIONS/DEVELOPMENT_LOG. Excluded CHATGPT_HANDOFF, raw results/crash artifacts, B3B5 code/docs/hunks, autosave/DAILY_PROGRESS, models and unrelated files. Initial partial patch rejected due CRLF; normalized patch line endings and applied the same hunks. Working files were not rewritten for staging. Main and remote main equal checkpoint; staged0. Subsequent Full Shadow changes/results are uncommitted.

Historical state preserved: original Shadow RenderThread3 FAIL; prepare01 container comparison FAIL; structural fix offline PASS; prepare02 RenderThread2 FAIL; CandidateA prepare03 PASS. Old crash PCallStack18/18 and crashed-thread8/8 identical remains recorded, trigger NOT_CONFIRMED; spectator caused crash NOT_PROVEN. User-approved operational mitigation: no dynamic spectator-follow for signal experiments. No further prepare/server root-cause investigation this turn.

## Implemented mitigation and offline verification
SignalShadowAdapter overrides follow_view as an in-memory FOLLOW_VIEW_SKIPPED record only. Inherited base tick calls that override during base settling and sensor advances (Phase A/B/stop). No spectator-only ego pose/local forward/get/set RPC, replacement RPC, extra tick or sleep. Base initial spectator save and close restoration unchanged. TickPacer timing is recorded without modifying pacing. Runner adds exact frozen target/container comparison using the existing helper, measurement/assembly/evaluator timing fields and final follow/tick/group records; target, ROI projection, Localization, Controller, Behavior and scenario remain unchanged.
Three new no-follow tests cover 20+180+80 ticks, sensor advance frame/time, and delegation to original cleanup. Signal tests38/38 and M3 regression723/723 PASS (exit0), no full Windows/WSL suite. These mock tests did NOT exercise actual ControlTap construction with an already-created runner output root; this coverage gap allowed the folder ownership defect to remain. The offline PASS is not an actual sensor prepare PASS.

## Frozen scenario and actual timeline
Run **m3signal-20260928-shadow-02-no-follow**. Same WindowsPython3.12.14/CARLA0.9.16, canonical launcher/unchanged render flags, no client/DX/map/target change. Precheck01:24:43.143693KST: process0/listener0. Dedicated server PID17384 start01:24:53.998686KST. Port2000/2001/2002 owned by17384. Fresh map Town10HD_Opt then existing explicit Town02 load once; independent Town02 baseline01:25:37.250782 async/null/rendered/actor0. No settings repair.
Town02 road5/lane-1 actor28, group order[28,29,30]. Whole target exact normalized equality passed before setup. Start world(92.082756,191.594452,0), spawnz+.5, yaw.026263deg; static stop(114.082748,191.604538,0), start22m beforestop/endpoint14m beforestop. Planned N0/seed2042,ClearNoon,sync20Hz,RGB1280x720/FOV90/mount(1.5,0,2),PhaseA60ticks each RED/YELLOW/GREEN,exclusion5/calibration27/holdout28perstate,PhaseB80ticks/4s/2m/s,existingendpointlimiter. These are planned conditions, not completed observations.

|Time / order|Observed evidence|
|---|---|
|01:25:50.276535 KST|Runner started, preflight normal, exact static target gate passed|
|Before settling|Group state/timing/frozen queried and saved; all three freeze calls returned without exception. Saved labels28Red/29Green/30Red, frozenFalse each, red2/yellow3/green10s. No per-RPC KST setup telemetry in this Full adapter.|
|Settling|20/20 ticks14573–14592, FOLLOW_VIEW_SKIPPED20, runtime dynamic spectator RPC0. First request/return12604468000000ns; last12605656000000ns. Do not convert monotonic values into invented KST times.|
|After base prepare returned|MapGeoReference and SensorEgoProvider construction passed, then ControlTap(self.folder,self.provider) failed before sensor actor loops. Exact failure KST NOT_RECORDED.|
|01:25:57.871334 KST|Independent post snapshot Town02/async/null/rendered/vehicle0/walker0/sensor0|
|01:25:57.874356 KST|Result written FAIL; nativeexit1 receipt01:25:57.902145|
|01:26:40.922803 KST|Server normal exit0 observed by canonical launcher|
|01:27:16.625620 KST|OS check process0,ports0,newcrashdirectories0|

Tick intervals19: min62/mean62.526316/max63ms,below50ms0. Pacer unchanged; no general real-time claim. Ego135/collision136 are confirmed by cleanup destroy IDs. No GNSS/IMU/RGB actors created. Base settling prepare completed; full M2/Signal prepare did not return, so environment assignment and prepare-snapshot.json were not reached.

## Exact failure path / first cause
1. scripts/run_m3_signal_shadow.py: main creates `out` and `out/selected` with exist_ok=False.
2. It constructs `SignalShadowAdapter(out)`; SignalShadowAdapter passes the same root to M2ControlAdapter.
3. SignalShadowAdapter.prepare line51 calls M2ControlAdapter.prepare.
4. Base CarlaAdapter.prepare completes ego/collision spawn and20settling ticks.
5. M2ControlAdapter.prepare line66 calls ControlTap(self.folder,self.provider).
6. ControlTap inherits SensorTap.__init__; m2_shadow_adapter.py line23 calls folder.mkdir(parents=True,exist_ok=False).
7. The same runner root already exists -> FileExistsError WinError183.
8. Exception reaches runner -> statusFAIL -> camera finish(no camera),actor cleanup,restoration,independent post,normal server close.

This folder ownership mismatch already existed in original Full Shadow harness. Earlier crashes occurred before this boundary; CandidateA prepare-only calls CarlaAdapter.prepare directly and never constructs ControlTap. Therefore prepare-only PASS did not cover the failed integration. It is neither a RenderThread recurrence nor HSV/ROI failure. No directory correction was applied after actual; no reattempt.
Suggested next ONE: separate the sensor tap output into a new child directory while retaining exclusive creation/no overwrite, and add a regression using a real temporary runner root and ControlTap construction. Do not broadly replace exist_ok=False withTrue, delete/reuse old evidence, or restart CARLA automatically. This is a proposed offline harness fix, not implemented here.

## Required measurements / limitations
PhaseA acquired RED/YELLOW/GREEN0/0/0; calibration0/holdout0; PhaseB0;rows0;PNG0/inventory0. ROI valid/clipped/missing ratios,area,stop-distance range NOT_MEASURED. Empty counts are not successful validation. Actual HSV distributions NOT_RUN,temporary ColorPolicy INSUFFICIENT_EVIDENCE (not calibrated),per-state holdout correct/UNKNOWN/wrong NOT_RUN. No representative image exists. No signal observation timing/age distribution exists; only prepare tick timings are available. No online freshness policy added. No RF-DETR/Radar/neural model/temporal filtering/signal-controlled motion.
GT state remains evaluator/scenario-only by source design. Actual signal/ROI/motion path was not reached, so GT decision input0 is not proof of actual perception success. PhaseA color commands themselves NOT_RUN; group save/freeze/restore were executed.

## Safety / lifecycle
Safe brake used for base settling and finalization. No PhaseB driving. Collision0. Camera drain empty because camera never created; active RGB stream drain NOT_EXERCISED. destroy136/135True;ownedactorabsenceTrue;cleanupPASS. Settings/weather/view/map restorationPASS,viewposition/angleerrors0. Signal restoration noerrors; post independent read confirmed group statesRed/Green/Red,frozenFalse,timings2/3/10 each (state may subsequently advance naturally). Post actor0. NormalcloseMainWindowTrue,serverexit0,portsreleased. No new Unreal artifact,so no new signature comparison needed. Original31protected evidence hashes unchanged.

## Final / next boundary
**M3 TRAFFIC-SIGNAL RGB SHADOW FAIL — harness directory ownership defect after successful base prepare.**
Temporary HSV policy usable? NO,actualimage0. RED stop/GREEN restart ready? NO. No change to existing M2COMPLETE/leadlimitedfirstintegration status. Next action only: minimal sensor-output directory separation + offline construction regression for this harness. Another actual requires user review/approval.
Evidence: results/m3/m3signal-20260928-shadow-02-no-follow (originalresult,rows,inventory,follow-view,tick-timings,post,signal-post,assessment); sibling -checks (tests/nativeexit/process/baseline/hashrecords), -server (start/exit receipts). Raw and handoff not staged. Commit/push only pre-run checkpoint,subsequent work uncommitted.
