"""Reproduce two execution-contract gaps without CARLA/SR imports or live calls.

Uses the existing explicit actuator doubles and the exact pinned SR timer class.
An observed contract gap is FAIL, even when the reproduction script exits zero.
"""
import ast
import hashlib
import json
import operator
from pathlib import Path
from types import SimpleNamespace as NS
import xml.etree.ElementTree as ET

ROOT = Path.cwd()
OUT = Path(__file__).parent

# The existing normal actuation test fixture has no CARLA connection, tick or
# borrowed-vehicle destroy. Supply the currently approved numerical criteria.
import test_scenario_actuation as fixture
case = fixture.ScenarioActuationTests()
case.setUp()
calls = []
try:
    criteria = fixture.ActuationCriteria(1., 2.5, 4.5, 2., True, 9.5, 10.5)
    boundary = case.create(criteria=criteria)
    observed_wrong_control = NS(throttle=.9, brake=0., steer=.8)
    def read_wrong_control():
        calls.append(True)
        return observed_wrong_control
    case.world.ego.get_control = read_wrong_control
    boundary.arm('explicit-test')
    inputs = case.inputs()
    result = boundary.step(*inputs, ready=True)
    readback_gap = {
        'requirement_status': 'FAIL',
        'input': 'Explicit synthetic valid EgoEstimate/LeadSelection, matching session and actual requested trial gap criteria',
        'requested_control': result['final_command'],
        'synthetic_control_available_for_readback': vars(observed_wrong_control),
        'get_control_calls': len(calls),
        'api_returned': result['applied'],
        'normal_sensor_control': result['normal_sensor_control'],
        'abort_reason': result['abort_reason'],
        'result': 'NORMAL_PATH_HAS_NO_CONTROL_READBACK_OR_MISMATCH_ABORT',
        'scope': 'Offline boundary reproduction; not evidence any actual CARLA command mismatched',
    }
    assert not calls and result['normal_sensor_control'] and result['applied']
    assert result['abort_reason'] is None
finally:
    case.tearDown()

# Execute only SimulationTimeCondition from the pinned official source. Its
# py_trees/GameTime dependencies are explicit doubles; no SR runtime is loaded.
timer_path = ROOT / 'results/dependencies/scenario_runner-v0.9.16/srunner/scenariomanager/timer.py'
tree = ast.parse(timer_path.read_text(encoding='utf8'))
node = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'SimulationTimeCondition')
class Behavior:
    def __init__(self, name):
        self.status = 'INVALID'
        self.logger = NS(debug=lambda *args: None)
class GameTime:
    value = 0.
    @classmethod
    def get_time(cls):
        return cls.value
env = {'operator': operator, 'GameTime': GameTime,
       'py_trees': NS(behaviour=NS(Behaviour=Behavior),
                      common=NS(Status=NS(RUNNING='RUNNING', SUCCESS='SUCCESS')))}
exec(compile(ast.Module(body=[node], type_ignores=[]), str(timer_path), 'exec'), env)
timer = env['SimulationTimeCondition'](18.)
timer.initialise()
follow_activation = 1.4  # A synthetic example, not a resume17 actual measurement.
GameTime.value = follow_activation
assert timer.update() == 'RUNNING'
GameTime.value = 18.05
status = timer.update()
assert status == 'SUCCESS'
session_path = ROOT / 'src/autonomy/adapters/scenario_session.py'
session_tree = ast.parse(session_path.read_text(encoding='utf8'))
normal_start_reads = [n.lineno for n in ast.walk(session_tree)
                      if isinstance(n, ast.Attribute) and n.attr == 'normal_start'
                      and isinstance(n.ctx, ast.Load)]
normal_start_mentions = [n.lineno for n in ast.walk(session_tree)
                         if isinstance(n, ast.Attribute) and n.attr == 'normal_start']
xosc_path = ROOT / 'config/scenarios/m4_town02_stationary_lead.xosc'
xosc = ET.parse(xosc_path)
stop_conditions = [dict(x.attrib) for x in xosc.findall('.//StopTrigger//SimulationTimeCondition')]
assert len(stop_conditions) == 2
assert all(x == {'value': '18', 'rule': 'greaterThan'} for x in stop_conditions)
window_gap = {
    'requirement_status': 'FAIL',
    'xosc_stop_conditions': stop_conditions,
    'official_timer_origin': 'SimulationTimeCondition.initialise() captures GameTime.get_time()',
    'project_normal_start_attribute_lines': normal_start_mentions,
    'project_normal_start_read_lines': normal_start_reads,
    'project_normal_start_usage': 'Only checked for None then assigned; not used to drive timeout/stop',
    'synthetic_timer_initialise_s': 0.,
    'synthetic_follow_activation_s': follow_activation,
    'synthetic_condition_evaluation_s': GameTime.value,
    'official_stop_condition_status': status,
    'elapsed_since_follow_activation_s': GameTime.value - follow_activation,
    'result': 'EXISTING_STOP_CLOCK_IS_NOT_BOUND_TO_FOLLOW_ACTIVATION',
    'scope': 'Exact pinned timer with synthetic time; no claim of measured resume17 window duration',
}
report = {
    'run_id': 'm4sr-20261013-town02-follow-17',
    'preflight_status': 'BLOCKED', 'actual_follow': 'NOT_RUN',
    'server_starts': 0, 'uac_requests': 0, 'client_rpc_calls': 0,
    'positive_throttle_to_actual_vehicle': 0,
    'checks': {'normal_command_readback': readback_gap, 'follow_window_origin': window_gap},
    'reproduction_status': 'Both saved-source gaps reproduced; no code correction or live retry',
    'source_sha256': {str(p.relative_to(ROOT)).replace('\\', '/'): hashlib.sha256(p.read_bytes()).hexdigest()
                      for p in [ROOT/'src/autonomy/adapters/scenario_actuation.py', session_path,
                                timer_path, xosc_path,
                                ROOT/'results/dependencies/scenario_runner-v0.9.16/srunner/scenarios/open_scenario.py']},
}
with (OUT / 'preflight-result.json').open('x', encoding='utf8') as stream:
    json.dump(report, stream, ensure_ascii=False, indent=2)
print(json.dumps(report, ensure_ascii=False, indent=2))
