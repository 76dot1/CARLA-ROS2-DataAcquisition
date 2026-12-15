# Urban ego-only corrected-actual checkpoint

## Current status (supersedes historical LIVE_READY wording)

- m3urban-20261002-ego-only-01 = original FAIL. Frame13919 B activation encountered missing observation; no retrospective PASS.
- B pre-observation boundary = A / OFFLINE FIX VERIFIED. corrected actual = NOT_RUN.
- Actual frame13918 RGB is absent: B pre-observation visibility/availability remains unverified.
- Full90-degree turn, normal B handling and endpoint stop remain unverified.
- Straight GT maximum22.040094km/h at20km/h request = OPEN ISSUE; no tuning here.
- Curve lead perception = RESEARCH / PAUSED; M3 is not complete. Prior limited lead/signal/RED512 PASS remains valid.

## Selected closure and reproducibility

Base main0d5dee73e12009b3255bcfd6e84f3e332c3d849d. New urban configs, control/adapter/runner, explicit lead-disabled shared connection, tests and reports included. Existing route213points/validator, B2B/Natural acquisition, localization, Behavior/Controller and signal policy are reused from HEAD. No research prototypes re-added. Old DX11/isolation adapter/launcher changes excluded; canonical HEAD launcher default arguments equal actual default arguments (no override). Runtime does not import ignored analysis scripts.

Clean HEAD archive plus selected snapshot:14 core tests PASS/exit0;47 autonomy modules import from snapshot and3 referenced JSON configs load. Original urban raw results/BGRA absent. Historical small results already tracked in HEAD remain; the initial overly broad assertion that no results directory exists was corrected to test absence of urban raw. No actual, detector, model inference or perception replay. Prior28PASS/1mapSKIP is historical; no summing with14.

Verified boundaries: preactivation B has no control cap influence; fresh target-B cache only afteractivation; A/actor/static mismatch/missing/stale/future reject; UNKNOWN/GREEN1 conservative stop; distinct GREEN2; real runner startup/normal/inherited apply_control and success/failure JSON persistence. These are offline contracts, not sensor-performance PASS.

## Provenance limits and local evidence

Actual source manifest and boundary unchanged-boundaries receipt confirm preserved shared runtime/config. Boundary-modified files were inspected against latest report and tested. No complete post-fix SHA manifest existed before this task, so byte-for-byte identity of every file since yesterday cannot be proven; current selected content is now hashed. No unexplained new functional change was identified. LF normalization in Git is representational, not tuning.

Local evidence remains under results/m3/m3urban-20261002-ego-only-01, its -checks/-server siblings and results/m3/urban-b-boundary-20261002. Original server exit0/cleanup receipts are historical; server not launched to recheck. Current checkpoint receipts/snapshot are local results/m3/urban-live-checkpoint-20261003 (receipt directory label only). Raw/temporal1.65GB/weights/environments/handoff/unrelated not uploaded.

## Resume, only after separate actual approval

Windows existing D:/CARLA/client-check/Scripts/python.exe and external CARLA0.9.16 installation are required for actual. RF-DETR/weights/WSL are not required for this ego-only path. Use config/m3_urban_ego_only.json, its versioned route/signal reference/HSV files. Fresh session rebinds XODR467/461; historical actor IDs are not reused.

Canonical launcher: scripts/start_m1_town02.ps1, default options. Before future launch confirm process/ports and new output; verify owned process identity and show its actual window before runner. Existing OS visibility/closure receipts are local operational evidence, not runtime Python dependencies. Follow docs/M3_URBAN_EGO_ONLY_2026-10-02.md for visibility and identity-scoped normal closure; no blanket force termination.

    & D:/CARLA/client-check/Scripts/python.exe -u -B scripts/run_m3_urban_ego.py results/m3/<NEW_RUN_ID> --config config/m3_urban_ego_only.json

This command is documentation, not execution authorization. Next step requires separate approval: corrected ego-only urban fresh actual1.
