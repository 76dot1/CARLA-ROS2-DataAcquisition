# M2-C5R fresh session — BLOCKED (2026-09-17)

- checkpoint 8fa8e16386cee97e45bb53fe7e31e215806c4328, main, staged0. Tested code hashes unchanged.
- Windows CARLA/Python/ScenarioRunner/ROS2 project processes0, 2000~2002 listeners0. WSL started for read-only process inspection; only OS services, no project clients. OS Python services are not CARLA clients.
- Existing scripts/start_m1_town02.ps1 used unmodified once. Server PID11004, start19:55:30.056947KST. Exact executable/command/ports in server-identity.json; all ports owned by11004.
- Fresh independent snapshot19:56:22.581858KST BEFORE any prepare: CARLA0.9.16, Town10HD_Opt, sync=false, delta=null, no_rendering=false, vehicle/walker/sensor0. Spectator stored in fresh-world.json.
- Canonical command contained /Game/Carla/Maps/Town02 but actual map differed. The existing validate_snapshot rejected map (ValueError: Session version/map mismatch, exit1).
- Previous sync=true condition was NOT observed in the fresh baseline. Do not mislabel this as a repeated sync failure.
- R2 m2c5-20260917-N1-R2 seed3042 NOT_RUN. R3 seed4042 NOT_RUN. No preflight2, prepare, drive, cleanup/restoration trial, postrun API, or metrics.
- Server start1, drive0, load_world0, apply_settings0, restart0, retry0. Server left running; existing launcher supervisor remains waiting for its exit. No simulator-owned project actors were created.
- C4 R1 seed2042 PASS remains historical. R2 has no measured localization/driving/throttle/near-stop/stop metrics; no two-run comparison or repeated PASS claim.
- All pre-existing source/config/test/docs/untracked file contents and Git status preserved. No commit/push/Notion. This report and JSON are local ignored result artifacts.
- Next action: review a bounded use of the ALREADY EXISTING Town02 explicit preparation on PID11004, followed by an independent async/rendered snapshot, before authorizing R2. Not performed here.

Status: M2-C5R fresh server asynchronous baseline observed; unexpected map blocked R2; R2/R3 NOT_RUN.
