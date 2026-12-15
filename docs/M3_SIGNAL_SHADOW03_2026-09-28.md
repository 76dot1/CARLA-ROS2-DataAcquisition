# M3 Traffic-Signal RGB Shadow03 — 2026-09-28

**M3 TRAFFIC-SIGNAL RGB SHADOW FAIL.** Exactly one actual run, no retry, no repair, no further isolation. Ownership fix works through actual ControlTap/GNSS/IMU/RGB construction, but server RenderThread crash occurred before the first RGB was received. Actual RGB/ROI/HSV calibration/holdout remain NOT_RUN. No RED/GREEN control used.

## Source checkpoint / frozen scope
Actual source checkpoint **ef35b7533a1157d5beb89fada2f5000e8d6258eb**, `Fix signal Shadow output ownership and disable dynamic follow`, pushed main before run; local/remote equal and staged0. Ten selected files/hunks: SignalShadowAdapter,run_m3_signal_shadow,two no-follow/ownership tests,two Shadow02/ownership reports,four status document signal hunks. Raw/handoff/B3B5/autosave/unrelated excluded. Partial patch line endings normalized before applying; working evidence not rewritten. No runtime source modifications after checkpoint; manifest verifies all tracked src/scripts/config hashes unchanged after actual. Prior offline new4/signal42/M3regression727PASS source verified unchanged; no unnecessary test repeat or WSL/fullsuite.

Same WindowsPython3.12.14/CARLA0.9.16,canonical launcher/renderflags,Town02 road5/lane-1,target28,group[28,29,30],same static geometry/startpose/stopboundary,N0seed2042,ClearNoon,sync.05,no-catch-up TickPacer. RGB1280x720/FOV90/mount(1.5,0,2),same calibration/holdout/PhaseB plans. No HSV thresholds/Controller/Behavior/Localization/ROI/schedule changes. Dynamic follow stays disabled throughout signal tick path; initial spectator save and independent observer reads/final restoration remain.

## Actual directory / prepare result
Run **m3signal-20260928-shadow-03-no-follow**. Runroot absent at OSprecheck; runner exclusively created root and selected/. ControlTap/SensorTap exclusively created sensors/ using original exist_ok=False, containing raw-sensors.jsonl,shadow.jsonl,collector.json,sensor-settings.json. raw-sensors contains exactly one GNSS and one IMU record. shadow.jsonl is empty: ControlTap.collect does not call SensorTap.observe writer and main failed before rows append. Empty shadow.jsonl is not successful observation evidence.
Static whole-target comparison passed; setup/group save/freeze returned without exception. Saved group order28/29/30,statesRed/Green/Red,frozenFalse,timingsred2/yellow3/green10each. Setup per-RPC exact timestamps NOT_RECORDED.
Ego135/collision136;GNSS137/IMU138;RGB139 (RGB ownership confirmed from spawn path and cleanup destroy139, not in returned pre-RGB sensor_ids metadata). ControlTap/SensorTap constructors PASS. GNSS/IMU spawn+listen PASS. FrontRGB spawn+listen PASS. Full SignalShadowAdapter.prepare RETURN confirmed by environment assigned and prepare-snapshot.json subsequently written. Actual delivery of RGB is a different condition: no image received.
Base settling20/20:frames12692–12711. Runtime first sensor tick12712 returned. FOLLOW_VIEW_SKIPPED21(total20settling+1runtime);dynamic follow RPC0 by no-opoverride and telemetry. Settling request intervals19:min62/mean62.526316/max63ms,<50ms0. Last settling→runtime request2093ms includes postprepare/newObserver work; no causal blocking-source attribution. No addedticks/retries/sleeps and no general realtime guarantee.

## Failure timeline (KST, separate monotonic clock)
|Time / clock|Evidence|
|---|---|
|10:18:08.291368|OSprecheckprocess0/ports0/newrunrootabsent|
|10:18:13.430472|Fresh dedicated server PID3824 started; same canonical command|
|Before run|FreshTown10HD_Opt→existingexplicitTown02load1회→independentasync/null/rendered/actor0|
|10:19:13.659581|Actual runner entry|
|Monotonic8337703000000ns|20th settlingtick12711 request/return,follow skipped|
|Before10:19:21.216903|Fullsensorprepare returned; independent prepare snapshot written|
|10:19:21.216903|prepare snapshot Town02/sync.05/rendered. IMPORTANT: this observer reports actor lists empty despite spawned IDs and subsequent real GNSS/IMU callbacks; retain as discrepant observation, not proof of absence. It is not post-cleanup evidence. Exact explanation unconfirmed.|
|Monotonic8339796000000ns|First runtime tick12712 returned;follow skipped;GNSS/IMU callbacks delivered frame12712/time25.049542002379894s,collector accepted both|
|10:19:21 (dump header seconds);10:19:21.451936 directorycreation|New Unreal crash artifact created. Cannot order subsecond crash precisely relative to client reads from coarse dump time.|
|First RGB receive boundary|mainline42 adapter.image(frame12712)→rgb.get(timeout up to2s)→_queue.Empty. Exact exception KST NOT_RECORDED. No RGB image/row saved. RED scenario command was issued before runtime tick; evaluator label never reached.|
|10:19:25.514735|Canonical supervisor recorded serverexit3|
|After first failure|cleanup stop/destroy/restore attempts;restoreview/settings2stimeouts;postObserver30stimeout|
|10:20:11.307209|FAIL result saved; native runnerexit1|
|10:20:15.628651|OSprocess0/ports0,newcrashdirectory1. No normal-close request/restart because server already exited.|

Raw collector counts duplicate/outoforder/missing/callbackerror0;callbacks2,unconsumed0,pending0. This only verifies that first GNSS/IMU pair, not camera or overall sensor pipeline. estimate status not persisted on failing first cycle; no inferred READY success. Phase A never acquired a usable frame; Phase B not entered.

## New crash compared only with two authorized historical signatures
New artifact: LocalAppData/CarlaUE4/Saved/Crashes/UE4CC-Windows-605205224A614351A2FCF1B8C8C7EB5F_0000. XML/dump read-only,notcopied/staged. Thread RenderThread2/id20096. Exception0xC0000005, **READ** parameters[0,0x1e30d0168]. Exceptioninstruction/RIP **0x7ff7b5bd3aa9**, executablebase0x7ff7b2d70000 → **CarlaUE4+0x2e63aa9**. RSP0xf25c03c8f0. Do not confuse instructionaddress with accessedaddress0x1e30d0168.
HistoricalA/B: threadRenderThread3/2,exception0xC0000005,EXECUTEparameters[8,0],RIP/address0,firstPCallStackUnknown0,firstnamedCarlaUE4+0x2e63aac.
New PCallStack18 frames vs18old;13common module/offset tuples,8/18same-index matches. Top oldUnknown0vsnewCarla+2e63aa9 differs. Firstnamed offsets differ by3bytes; next2e62c5d,1bcb3a6,1bc1c3a,1bcdc62,1839834 match. Oldmiddle1bde1e1,1bb6b3e,1bc6d16 replaced by new1b97dee,1b980e7,1b43cb8,1b67870. Tail1071cfa,1071f9e,22c58d2,22c6493,120e07b,120bce1,KERNEL32+2cdf7,ntdll+7ee4c matches. ASLRmodulebasesdiffer;relativeoffsetused.
Crashed-threadCallStackold8 vsnew26: first8module/offsetentriesmatch,thennew18framescontinue. These may include exception handling; not independent original-unwind proof. No symbol/functions invented. Fullparsedframe/base/address/offset/context/hashcomparison in -checks/crash-comparison.json.
Classification: **similar render-thread crash, NOT identical recorded signature**. Dynamic spectator-follow was absent and a render-thread crash still occurred. This does not prove the old exact signature recurred, nor identify RGB/freeze/map/observer/renderer/client as cause. Exact source-level trigger remainsNOT_CONFIRMED. No furtherroot-cause investigation performed.
XMLSHA25628ced7ebf2022ed88559fd4ad0c94067529263bbd11eaac275ff8ad85189cd4b;dumpSHA256c45ce875f80b587b2a75c36dbe6e1c650b1fef88ea34fc01d0d24f211f863274.

## Requested collection / calibration fields
PhaseA actualRED/YELLOW/GREEN0/0/0;calibration0/holdout0;ROIvalid/clipped/missing/width/height/area NOT_MEASURED;PhaseB0/stoplinedistancerangeNOT_MEASURED. PNG0/inventory0/rows0 preserved. RGB sensor creation is actual verified here; actual RGB frame acquisition NOT_VERIFIED. No representative frame exists. HSV state/background distributions NOT_RUN;TemporaryColorPolicy INSUFFICIENT_EVIDENCE;holdoutcorrect/UNKNOWN/wrong NOT_RUN,not zero-error success. SignalobservationageNOT_MEASURED;GNSS/IMUsameframe preserved. No online freshness/HSV/temporal changes. No calibration attempted with empty evidence or synthetic substitutes.
GT state only scenario/evaluator by source;gt_decision_input0 but signal observation/control path not exercised. No PhaseB driving,basebrake/finalsafe attempted. Collisionlogempty0,but no completed driving/safestopvalidation.

## Failure lifecycle / final status
Camera finish stop called,drain listempty;activeRGBdelivery/drain success NOT_VERIFIED. destroy139/138/137/136/135 allFalse after server failure. CleanupFAIL;view/settingsrestoretimeout;weather/grouprestore calls lack independent confirmation;signal_restore_errors empty does NOT prove restoration. Post30stimeout,postactor0/restoration NOT_VERIFIED. OSprocess/ports0 after crash cannot substitute for in-session cleanup. Serverexit3,not normalexit0. ResultFAIL retained.
Ownershipbug no longer blocked actual; no historical FAIL regraded. Historical43/43evidencehashesunchanged. Runtime sourcehashesunchanged;no source edits after checkpoint. M2COMPLETE/leadlimitedfirstintegrationunchanged. Staged0/main==origincheckpoint;reports/status/handoffnewworkuncommitted,rawexcluded,Notion0.

Next ONE: user review of this distinct crash at first RGB acquisition and decision on a narrowly scoped next isolation; do not automatically retry, tune, switch renderer/map/client or proceed RED/GREENclosed-loop. TemporaryHSVusableNO;closed-loopreadinessNO.
