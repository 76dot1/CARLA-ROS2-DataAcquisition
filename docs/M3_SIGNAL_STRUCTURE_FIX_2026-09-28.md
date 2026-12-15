# Prepare-smoke static target structure fix — 2026-09-28

**PREPARE-SMOKE HARNESS FIX = OFFLINE VERIFIED.** CARLA/API actual0; no commit/push/Notion.

Only the whole-dict comparison in scripts/run_m3_signal_prepare_smoke.py now normalizes both operands through normalize_json_structure in adapters/m3_signal_prepare_smoke.py. Tuple/list recursively become lists; dict keys and all values retained; scalars unchanged. No numeric tolerance, rounding, field removal, target/map/road/lane/ROI changes. Existing candidate count==1 requirement remains. Python scalar equality semantics otherwise unchanged.

New6 regression cases + existing2 prepare tests =8PASS. JSON dumps/loads test first proves old native equality FAIL then normalized equality PASS without input mutation. Nested containers PASS;1.001 and1.0000000000000002 vs1.0, stop coordinate difference, actor/road/lane/transform difference, missing/extra key, sequence order changes all rejected. Scalar values retained. Signal-related total34/34PASS exit0; M3 regression719/719PASS exit0. No full Windows/WSL suite, no actual. Test outputs in results/m3/m3-signal-structure-fix-20260928/.

m3signal-20260928-prepare-01 remains FAIL: setup/freeze/spawn NOT_RUN,settling0/20,previous RenderThread path NOT_EXERCISED. m3signal-20260928-shadow-01 remains FAIL with confirmed RenderThread3 access violation0x0, trigger NOT_CONFIRMED. Original evidence and unrelated file hashes unchanged. Offline fix does not retrospectively pass either run or establish crash non-reproduction.

Same-condition prepare-only1회 can be considered for separately approved revalidation; server/client/target baseline still must pass and no success guarantee. Full Signal RGB Shadow not yet ready. Next one action: approve/review one unchanged-condition prepare-only actual retry. No retry executed in this task.
