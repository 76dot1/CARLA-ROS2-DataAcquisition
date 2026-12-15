"""Create new dedicated configs, only after local Map validation. No network."""
from pathlib import Path
import sys,json,hashlib
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];sys.path.insert(0,str(ROOT/'src'))
import carla
def forbidden(*a,**k):raise AssertionError('CLIENT_FORBIDDEN_OFFLINE')
carla.Client=forbidden
from autonomy.adapters.pi_straight_map import build_document,validate_geometry
from autonomy.pi_trial_io import write_json_new
from autonomy.m3_pi_straight import validate_plan,compare_plans
xodr_path=Path('D:/CARLA/0.9.16/CarlaUE4/Content/Carla/Maps/OpenDrive/Town02.xodr')
xodr=xodr_path.read_text();m=carla.Map('Town02-local',xodr)
body_path=ROOT/'results/m3/m3urban-20261010-endpoint-01/front/config.json'
body=json.loads(body_path.read_text())['bounding_box_corners']
doc=build_document(m,xodr,body);gate=validate_geometry(m,doc,carla.Location,xodr)
write_json_new(ROOT/'config/m3_pi_straight_route.json',doc)
plan=dict(schema_version=1,map='Town02',blueprint='vehicle.lincoln.mkz_2020',dt=.05,request_mps=20/3.6,
    profile='N0',seed=2042,startup_control_ticks=4,lead_enabled=False,detector_enabled=False,
    signal_mode='STATIC_ABSENCE_WITH_LIVE_GUARD',tick_policy='NO_CATCH_UP',renderer_override=None,
    stop_speed_mps=.2,stop_hold_s=1.,endpoint_position_tolerance_m=.5,max_ticks=1200,
    wall_timeout_s=180,display_stride=10,evidence_budget_bytes=199229440,
    controller_integral_policy='baseline',route_file='config/m3_pi_straight_route.json',criteria_file='config/m3_pi_straight_criteria.json')
validate_plan(plan);write_json_new(ROOT/'config/m3_pi_straight_baseline.json',plan)
candidate={**plan,'controller_integral_policy':'release_positive_on_target'}
pair=compare_plans(plan,candidate);write_json_new(ROOT/'config/m3_pi_straight_candidate.json',candidate)
criteria=dict(schema_version=1,status='PROPOSED_FOR_ACTUAL_REVIEW_NOT_ACTUAL_APPROVAL',
    distance_m=40.1,time_s=15.,late_window_s=[10.,15.],target_kmh=20.,
    peak_limit_kmh=21.,overspeed_limit_s=1.,reach_limit_s=5.,
    unnecessary_brake_below_kmh=19.5,meaningful_command_min=.01,
    max_direct_switches_per_1s_exclusive=4,max_sensor_crossing_boundaries=2,
    settling_band_kmh=.5,settling_hold_s=1.,comparison_round_digits=6,
    settling_is_performance_gate=False,require_both_windows=True,
    definitions=dict(origin='first successfully applied positive normal throttle; pre-command same-frame state',
      distance='sensor route progress minus progress at origin; GT progress evaluated independently',
      spatial_end='first sensor distance >=40.1; crossing state is closure only, previous ZOH interval retained; no interpolation',
      time_end='t0+15.0; final held interval clipped exactly at this time; no invented tail',
      weights='time-weighted ZOH of logged state until next real timestamp',
      tracking='GT first target reach through window end; both sensor and GT errors on same interval',
      settling='first simultaneous sensor+GT within 0.5km/h for observed consecutive 1s; diagnostic, not mandatory',
      late='fixed [t0+10,t0+15) regardless of reach; never called settled without dwell evidence',
      switches='adjacent effective throttle>=0.01 <-> brake>=0.01; neutral breaks adjacency; strict >0 also reported',
      no_reach='valid completed window without GT target reach is PERFORMANCE_FAIL, tracking undefined',
      common_safety='existing collision/corridor/traffic/sensor/apply/timeout/cleanup guards; 21km/h is NOT a limiter or abort'))
write_json_new(ROOT/'config/m3_pi_straight_criteria.json',criteria)
write_json_new(HERE/'geometry-check.json',dict(**gate,source_sha256=hashlib.sha256(xodr_path.read_bytes()).hexdigest(),
    body_source_sha256=hashlib.sha256(body_path.read_bytes()).hexdigest(),pair=pair,client_calls=0,actual_runs=0))
print(json.dumps(gate,indent=2))
