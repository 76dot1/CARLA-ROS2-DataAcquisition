# M3 traffic-signal Front RGB Shadow — 2026-09-28

**M3 TRAFFIC-SIGNAL RGB SHADOW FAIL — prepare RPC timeout / server exit3.** Actual attempt1, Phase A/B0, RGB0, control observation rows0. RED stop/GREEN restart NOT_RUN. No retry, repair, threshold change, model inference, Notion update. M2 COMPLETE / lead LIMITED FIRST INTEGRATION COMPLETE unchanged.

## Checkpoint / implementation

Signal foundation checkpoint **78dc12d838ac53719c04a2b4812f6ce91f11b2c5**, `Add traffic-signal RGB observation foundation`, 7 files commit/push. Main=origin/main;staged0. Foundation module/test/report and four status docs signal hunks only. Initial partial staging patch failed due line endings, normalized LF and applied successfully; unrelated hunk excluded. Raw/handoff/autosave/B3B5 excluded.

New uncommitted files: `src/autonomy/m3_signal_shadow.py`, `src/autonomy/adapters/m3_signal_adapter.py`, `scripts/run_m3_signal_shadow.py`, `tests/test_m3_signal_shadow.py`. Existing Controller/Behavior/Localization/Route algorithms unchanged. Pure transform accepts static lamp world vertices + sensor-derived ego + fixed mount; it does not accept evaluator signal state. Flat straight approach assumption; world y-right/internal y-left conversion explicit. Same-frame/time check before projection. ROI clipped/missing is not absence. Static stop boundary and existing Route front-bumper projection reused. Actual colors never feed motion. Evaluator labels are only written to rows after the fixed-motion command. Signal group timing/state/frozen values saved for restoration.

New9 + existing signal17 =26/26 PASS; M3 regression711/711 PASS exit0. World→camera mount/projection, same-frame, GT ego rejection, transition exclusion schedule, missing/clipped ROI, RGB extraction covered. These tests do not establish actual actor lifecycle or real image color accuracy. No full Windows/WSL suite rerun. Existing WSL project venv import checked only; actual client used existing Windows `D:/CARLA/client-check` CARLA0.9.16, no install. Windows client reuse differs from prior WSL detector runs; no evidence establishes it as failure cause.

## Frozen scenario / selected approach

Run **m3signal-20260928-shadow-01**. Town02, road5/lane-1, target light actor28. Read-only selection examined all24 lights; simple candidates stored in candidates.json, selected single stop waypoint / single lamp box, nonjunction same-lane straight8m route. Preferred road5 based on inspected long straight approach; no target change during attempt. Visual overlap suitability remains UNVERIFIED because no image was collected.

Static stop waypoint: OpenDRIVE s61.383682250976584; CARLA world(114.082748,191.604538,0). Start s39.383682250976584,world(92.082756,191.594452,0), yaw0.026263deg. Endpoint s47.383682250976584,world(100.082756,191.598114,0). Thus route starts22m before stop and ends14m before stop before subtracting front bumper. Existing map validator's8m stop-boundary exclusion remains unchanged. Static lamp actor transform/world box vertices preserved in selected-target.json; housing uses get_light_boxes/get_world_vertices, not dynamic color.

Planned Phase A: 60ticks/3s per RED,YELLOW,GREEN; first5ticks transition excluded; offsets5–31 calibration,32–59 holdout. Phase B: GREEN fixed,80ticks/4s,2m/s request,existing Controller/endpoint limiter; then safe stop max5s, sensor+GT≤0.2m/s21samples. Fixed6m sensor stop-boundary safety margin would abort, not signal-driven braking. Front RGB1280x720/FOV90/every-frame/mount(1.5,0,2), N0/seed2042,ClearNoon,sync20Hz,no-catch-up pacer. No synthetic HSV policy used online. Planned ROI pixels each frame +12 selected PNGs, no unlimited raw image capture.

## Failure timeline (KST)

|Time|Evidence/event|
|---|---|
|00:16:29.917798|Canonical launcher started dedicated PID14900, ports initially free|
|00:17:53.268687|Independent fresh snapshot Town10HD_Opt/async/null/rendered/actor0;frame14296,snapshot identifier12124515755101142892 (NOT episode ID)|
|00:17:59.850980|Explicit Town02 load once then independent Town02/async/null/rendered/actor0;frame15577,snapshot identifier12724253795086532729|
|00:21:48.424607|Run entry, preflight snapshot verified again before prepare|
|00:21:52 approximately|Static candidate/target/scenario saved; signal group freeze before prepare; actual_attempts1|
|prepare settling|Base M1 prepare spawned ego135/collision136, then20 settling ticks. tick→follow_view→world.get_spectator raised10s timeout. No exact failing frame or server stall onset recorded|
|cleanup|destroy136/135 false, cleanup tick timeout, view/settings restore timeout, settings requery unavailable|
|00:22:15.1899289|Launcher observed server exit code3; no agent restart/forced kill/manual termination inferred|
|00:22:44.911497|Result saved FAIL; independent post RPC also timeout30s|

Main exception: run main→SignalShadowAdapter.prepare→M2ControlAdapter.prepare→CarlaAdapter.prepare line104→tick line113→follow_view line125→get_spectator timeout. M2 GNSS/IMU creation occurs after base prepare, RGB after M2 prepare: neither was reached. No perception/calibration failure can be inferred from this attempt. Root cause of server exit3 NOT_CONFIRMED. No engine log found at the two usual LocalAppData/installation Saved/Logs locations checked. No broad OS/GPU root-cause search or repair performed.

PowerShell command wrapper ended0 after printing tail; Python return expression is1 for FAIL, but native exit code was not separately persisted: native exit receipt NOT_RECORDED. Do not equate wrapper0 with run PASS. Original result remains FAIL. Server supervisor exit3 is directly recorded.

## Required results

- Phase A RED/YELLOW/GREEN frames0/0/0; Phase B0; PNG0; rows0.
- ROI valid ratio/area/clipping/missing: NOT_MEASURED (not zero-error success).
- Actual HSV distributions / temporary ColorPolicy / holdout correct-UNKNOWN-wrong-color: NOT_RUN; policy INSUFFICIENT_EVIDENCE.
- Sensor stop-line distance / timing age: NOT_MEASURED. Only static route margin exists.
- GT decision input0 by path design; no actual image-derived observation or motion cycle to validate isolation online.
- Collision list empty during prepare, but no completed safety validation. Safe stop/drain collection NOT_VERIFIED; camera was never created.
- Cleanup FAIL; restoration NOT_VERIFIED; independent post actor0 NOT_VERIFIED. Signal restore calls reported no error but full independent restoration was unavailable.
- Server exit3, not normal exit0. Subsequent OS query found no CARLA/Python process and no2000–2002 listener. Process disappearance is not proof that in-session cleanup/restoration succeeded.

Original result/rows/inventory preserved; SHA256 manifest stored outside run directory. Preexisting unrelated content hash changes0. New harness/report/status/handoff uncommitted. Only foundation checkpoint was pushed.

## Next action

**Diagnose the prepare-stage spectator RPC timeout/server exit3 from retained evidence before another actual approval.** No automatic retry. Temporary HSV usability and RED/GREEN closed-loop readiness remain NOT_VERIFIED/NO. Do not tune ROI/colors based on a zero-image failure.

Evidence: `results/m3/m3signal-20260928-shadow-01/`, `results/m3/m3signal-20260928-shadow-01-server/`, `results/m3/m3-signal-shadow-20260928-prep/` (fresh/town02/static geometry/regression/runtime/assessment/hash manifest).
