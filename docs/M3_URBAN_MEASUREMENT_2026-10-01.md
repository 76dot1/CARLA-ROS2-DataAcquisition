# Urban left-turn sensor candidate and conditional measurement

2026-10-01. Base main `6cc37db18153d567f232840220f7b2f2a9b4cacc` + uncommitted urban foundation. OFFLINE ONLY. Existing actual PASS/FAIL history unchanged. CARLA server/Client RPC/actual/model inference/TM/install/commit/push/Notion: 0.

## Status

| Contract | Result |
|---|---|
| GEOMETRIC COVERAGE | Selected ideal route/body envelope, nominal gaps 3–20m: camera clipping 0; conditional geometric coverage only |
| CURVED MEASUREMENT CONTRACT | Surface clearance + conditional bumper interval; conditional Doppler intervals; rear-bumper gap not identified |
| OFFLINE IMPLEMENTATION | New 14 tests PASS in Windows and WSL; related 63 tests PASS in WSL |
| ACTUAL SENSOR PERFORMANCE | NOT_RUN |
| URBAN LIVE READINESS | NOT_READY: sampling/detection, rear-surface identity and turn velocity remain unresolved |

## One sensor candidate

`config/m3_urban_sensor_candidate.json`, loaded by `src/autonomy/m3_urban_profile.py`. Existing `front_specs`, selector, P10/median, Behavior and production defaults are unchanged.

| Item | Existing straight | Urban candidate |
|---|---|---|
| RGB resolution / horizontal FOV | 1280×720 / 90° | 1280×720 / 160° |
| Radar horizontal / vertical FOV | 30° / 10° | 160° / 10° |
| Radar forward range / points per second | 60m / 1500 | 60m / 5000 |
| Mounts | RGB (1.5,0,2), Radar (2.5399018288,0,0.8), rotation0 | unchanged |
| Intrinsics fx=fy | 640px | 112.849268px |
| Nominal rays per .05s / packed payload ceiling | 75 / 1200B | 250 / 4000B |

One camera and one Radar only. 250 rays fit the existing 256-detection frame bound at fixed .05s. Upper packed detection traffic is 80,000B/s (16B/detection), about 256KB for 64 frames; Python object overhead is additional. RGB byte size remains 3,686,400B/frame. Render, reflection and inference cost are unmeasured. Radar workload increases 3.33×; wider view reduces central pixel density to 17.63% of the old camera.

Installed Python package is CARLA0.9.16. Official [camera attributes](https://github.com/carla-simulator/carla/blob/0.9.16/Unreal/CarlaUE4/Plugins/Carla/Source/Carla/Actor/ActorBlueprintFunctionLibrary.cpp#L301) and [Radar attributes](https://github.com/carla-simulator/carla/blob/0.9.16/Unreal/CarlaUE4/Plugins/Carla/Source/Carla/Actor/ActorBlueprintFunctionLibrary.cpp#L796) define these configurable keys; recommended values are not exclusive. Actual server blueprint acceptance/readback of this candidate is NOT_QUERIED. Strict offline blueprint doubles check the actual profile attribute-writing path, not a server.

`UrbanProfile.project_radar` reuses the existing extrinsic/pinhole projection; `signal_roi` reuses `m3_signal_shadow.sensor_roi` with the same explicit 160° RgbSpec. Existing live front adapter and signal-control helpers still assume their old specs. A future urban adapter must pass the profile consistently into actor configuration, association and ROI; this task does not silently replace those live defaults. Both actual signal actor bindings/stop boundaries/lamp geometry remain null. No fake lamp coordinates or synthetic wide-angle image was installed.

## Route, gap and sampling envelope

Unchanged saved route: Town02 road5/+1 → road224/+1/junction188 left → road8/+1, 109.140m, minimum radius8.1066m. Static MKZ prior front2.43990m/rear2.45248m/half-width0.91837m/height1.49m. Ideal body follows the route tangent; actual tracking deviations and occluders are not simulated.

Existing moving FOLLOW spacing 3+1.5v gives 7.271m at turn2.8472m/s and 11.333m at straight20km/h. Gap3m is a stopped-spacing sensitivity case, not a reduced moving-gap policy. Transient16/20m cases are examined; natural signal separation can exceed20m, so this is not a guaranteed dynamic upper bound.

`scripts/analyze_m3_urban_sensor.py` samples body vertices and ray/body intersections. It uses 2048 fixed-seed rays per pose matching the source's uniform radius/angle distribution; results below scale to250 rays/tick. Camera visibility is tested at the hit. This is an ideal geometric expectation, not measured support or statistical assurance.

| Nominal gap m | Route poses | Minimum bbox W×H px | Expected common hits min / median | Poses with expected hits <6 |
|---|---:|---|---|---:|
| 3 |192|51.70×50.77|30.40 / 38.82|0|
| 7.3 |183|25.15×23.01|13.06 / 21.36|0|
| 11.333 |175|16.88×15.04|7.32 / 14.40|0|
| 16 |166|12.23×10.69|3.91 / 9.77|9|
| 20 |158|9.90×8.55|2.93 / 7.93|14|

Maximum body azimuth is camera74.0209° / Radar76.5058°, leaving horizontal half-FOV margins5.9791° /3.4942°. Camera body clipping was0. Actual Radar angular support is elliptical in the endpoint plane; the ray intersection calculation includes that constraint rather than assuming a rectangular FOV. Small distant boxes and expected support below6 at16–20m remain substantive limitations. No confidence/support adjustment, extra sensor or old-image padding was applied.

## Curved distance contract

`m3_urban_measurement.measure` takes same-frame Camera/Radar stamps, sensor-derived ego poses and candidate Radar points. It accepts no target actor pose/heading/bbox. Radar y-right is transformed into project world y-left using the fixed mount and ego pose. World points and ego front bumper are projected onto static route arc length s.

`surface_clearance_m = P10(s_hit - s_ego_front)` is the distance along the nominal path to observed surfaces. It is not Euclidean closest-body distance or automatically the lead rear bumper. Global projection rejects remote-branch ties, endpoint clipping and out-of-corridor points. Same-frame/freshness, common FOV, support and finite-value checks precede measurement.

Under the explicit single-body path-extent bound L=5.5m, rear s can only be bounded as `[max(s_hit)-L, min(s_hit)]`. The corresponding bumper interval subtracts ego-front s. L is a config prior, not an actual validated bound under tracking error. Support spanning more than L is rejected; a wrong object within L can still escape this check. Side/front-only reflections can overstate a point estimate by metres. A synthetic side hit shifted2m gives surface clearance +2m while `gap_m=None`, `gap_valid=False` remains. No lower bound is silently presented as a validated bumper measurement.

## One velocity prototype: interval route-tangent Doppler

Official [Radar.cpp lines93–97,110–173,179–189](https://github.com/carla-simulator/carla/blob/0.9.16/Unreal/CarlaUE4/Plugins/Carla/Source/Carla/Sensor/Radar.cpp#L93) computes sensor velocity from successive sensor positions; radial velocity is `(hit actor GetVelocity - sensor velocity) dot LOS`. It does not add target rotating-surface velocity. This refines earlier foundation discussion of possible target rotation effects. Ray endpoints use forward Range plus FOV-dependent offsets, with depth from hit distance.

Sensor velocity uses consecutive same-clock ego poses plus rotated mount positions, including mount translation during ego yaw. This is a finite difference, with uncalibrated pose error. Assume target velocity `u*t(s_center)` along the route tangent; do not infer a single center from the hit. The static prior gives center interval `[max(s_hit)-L/2, min(s_hit)+L/2]`.

For every allowed tangent, solve `u=(v_radial+n·v_sensor)/(n·t)`, propagating an explicit ±0.1m/s radial-error assumption. This is not an arbitrary cosine correction: all admissible tangents are retained. Reject coefficient magnitude below0.35, sign changes, incompatible hit intervals or resulting interval width above0.5m/s. These are prototype conditioning assumptions, not production error guarantees. Use velocity-eligible support only; missing velocity never becomes0.

Return separate path-speed-difference and ego-axis-relative-speed intervals/midpoints only when observable. Equal path speeds around a bend can have nonzero ego-axis relative speed. The existing M3 relative-speed field means ego longitudinal difference; path-relative speed cannot be substituted. Candidate indices are never persistent IDs; changed candidates are independently measured without history reuse or timestamp renewal.

Selected-route synthetic examples (not actual reflections):

| Ego route s | Surface clearance | Velocity result |
|---|---:|---|
|60|7.2473m|UNOBSERVABLE_SPEED_INTERVAL|
|70|7.3291m|UNOBSERVABLE_EGO_AXIS_INTERVAL|
|79|7.3432m|conditional valid; path interval approximately [-0.1000,+0.1000]m/s|
|90|7.3000m|conditional valid; path interval approximately [-0.1000,+0.1000]m/s|

Thus this prototype explicitly does NOT solve continuous turn FOLLOW. `follow_connection` returns no observation and SAFE_HOLD; it preserves timestamp. Live selector/Behavior remain untouched. Before connecting, rear-gap identification/bound validity and the curved FOLLOW distance/velocity definition must be resolved; unsupported measurements must enter the existing safe path rather than CRUISE/absence.

## Verification and evidence

New tests14/14 PASS Windows and WSL. Earlier WSL combined run76/76 = then-new13 + related63; the final additional boundary test and config checks were followed by14/14 again. These overlapping runs are not summed as unique tests. Related modules: radar-camera, gap, signal-shadow. No full suite, actual, model or benchmark.

Coverage: independent straight/elbow analytic velocity examples; same/closing/opening/stopped target; mount rotation; selected-route entry/middle/exit; surface bias; poor LOS; missing/ineligible/support/stale/candidate ambiguity; wrong branch/endpoint; common projection/intrinsics; strict blueprint and JSON round-trip; existing front defaults unchanged. Synthetic truth generates measurements only, not estimator target inputs.

Local evidence: `results/m3/urban-measurement-20261001/{geometry-final.json,curve-synthetic-examples.json,windows-final.log,wsl-tests.log,wsl-final.log,receipt.json}`. Re-run pure tests with existing WSL perception Python and `PYTHONPATH=src:tests ... -B -m unittest test_m3_urban_measurement -v`. This command does not start CARLA or inference.

Next required measurement work is rear-surface/center uncertainty sufficient for curved gap and velocity; widening FOV alone has not solved it. Future separately approved collection must check actual blueprint settings, wide-angle detection/support at7–20m, reflection identity and pose/Doppler errors. Two actual signal bindings and live urban adapter/TM connection still remain. 20km/h urban actual is not ready. No new actual approval is implied.
