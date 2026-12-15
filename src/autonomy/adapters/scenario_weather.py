"""M4's single SR weather-application boundary. No CARLA/ROS imports or ticks.

OSC 1.0/SR 0.9.16 cannot represent the complete recorded M3 weather. The
runtime XOSC declares its representable part; this adapter canonicalizes the
one official initial application to the full, evidence-backed contract.
"""
import hashlib
import json
import math
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from .scenario_lifecycle import LifecycleJournal

FIELDS = ('cloudiness', 'precipitation', 'precipitation_deposits', 'wind_intensity',
          'sun_azimuth_angle', 'sun_altitude_angle', 'fog_density', 'fog_distance',
          'fog_falloff', 'wetness', 'scattering_intensity', 'mie_scattering_scale',
          'rayleigh_scattering_scale', 'dust_storm')
CONFIG = 'config/scenarios/m4_m3_clear_noon.json'
# Serialization/float32 round-off tolerance only, not an ODD tolerance.
ABS_TOL = 1e-5


def values(weather):
    data = {k: weather[k] if isinstance(weather, dict) else getattr(weather, k) for k in FIELDS}
    if any(type(v) not in (int, float) or not math.isfinite(v) for v in data.values()):
        raise ValueError('NONFINITE_OR_NONNUMERIC_WEATHER')
    for k, v in data.items():
        low, high = ((-1., 360.) if k == 'sun_azimuth_angle' else
                     (-90., 90.) if k == 'sun_altitude_angle' else
                     (0., 100.) if k in ('cloudiness', 'precipitation', 'precipitation_deposits',
                         'wind_intensity', 'fog_density', 'wetness', 'dust_storm') else (0., math.inf))
        if not low <= v <= high: raise ValueError('OUT_OF_RANGE_WEATHER:' + k)
    return data


def load_weather_contract(root):
    try:
        return _load_weather_contract(root)
    except Exception as exc:
        raise ValueError('WEATHER_NOT_VERIFIED:CONFIG:' + str(exc)) from exc


def _load_weather_contract(root):
    root = Path(root)
    contract = json.loads((root / CONFIG).read_text(encoding='utf8'))
    target = values(contract['weather'])
    if set(contract['weather']) != set(FIELDS) or len(contract['evidence']) != 2:
        raise ValueError('INCOMPLETE_M3_WEATHER_CONTRACT')
    for item in contract['evidence']:
        raw = (root / item['path']).read_bytes()
        if hashlib.sha256(raw).hexdigest() != item['sha256']:
            raise ValueError('M3_WEATHER_EVIDENCE_CHANGED')
        saved = json.loads(raw)['environment']['weather']
        parsed = {k: float(v) for k, v in re.findall(r'(\w+)=([-+\d.eE]+)', saved)}
        if values(parsed) != target: raise ValueError('M3_WEATHER_EVIDENCE_MISMATCH')
    return contract


def add_runtime_environment(tree, contract):
    """Only the generated copy; reject any second weather action/catalog path."""
    if tree.findall('.//EnvironmentAction') or tree.findall('.//CatalogReference'):
        raise ValueError('WEATHER_NOT_VERIFIED:UNEXPECTED_XOSC_ENVIRONMENT_WRITER')
    w = values(contract['weather'])
    action = ET.Element('GlobalAction')
    env = ET.SubElement(ET.SubElement(action, 'EnvironmentAction'), 'Environment', name='M3RecordedClearNoon')
    params = ET.SubElement(env, 'ParameterDeclarations')
    # Complete provenance in the run artifact. These are declarations, not
    # unsupported Weather attributes; the adapter loads the same JSON contract.
    for k, v in w.items():
        ET.SubElement(params, 'ParameterDeclaration', name='m3_' + k, parameterType='double', value=str(v))
    # animation=false: the date is OSC structural metadata, not measured M3 time.
    ET.SubElement(env, 'TimeOfDay', animation='false', dateTime='2026-10-02T12:00:00')
    weather = ET.SubElement(env, 'Weather', cloudState='free')
    ET.SubElement(weather, 'Sun', intensity=str(1 - w['cloudiness']/100),
                  azimuth=str(math.radians(w['sun_azimuth_angle'])),
                  elevation=str(math.radians(w['sun_altitude_angle'])))
    ET.SubElement(weather, 'Fog', visualRange=str(w['fog_distance']))
    ET.SubElement(weather, 'Precipitation', precipitationType='dry', intensity='0')
    # Preserve the official no-EnvironmentAction friction default (1.0).
    ET.SubElement(env, 'RoadCondition', frictionScaleFactor='1.0')
    tree.find('Storyboard/Init/Actions').insert(0, action)


class WeatherGate:
    def __init__(self, root, output, run_id, world, current_world, weather_factory):
        self.contract = load_weather_contract(root)
        self.target = values(self.contract['weather'])
        self.run_id, self.world_id = run_id, world.id
        self.current_world, self.weather_factory = current_world, weather_factory
        self.journal = LifecycleJournal(output, 'weather-readbacks.jsonl')
        self.applied = False
        self.failure = None
        self.initial = self._observe('INITIAL_WORLD')
        (Path(output)/'weather-contract.json').write_text(json.dumps(self.contract, indent=2), encoding='utf8')

    def fail(self, reason, stage):
        self.failure = self.failure or ('WEATHER_NOT_VERIFIED:' + reason)
        self.journal.record(stage, 'FAIL', run_id=self.run_id,
                            classification='ENVIRONMENT_PRECHECK_FAILURE', reason=self.failure)
        raise RuntimeError(self.failure)

    def _observe(self, stage, expected=None):
        try:
            world = self.current_world()
            if world.id != self.world_id: raise ValueError('WORLD_ID_CHANGED')
            snapshot = world.get_snapshot()
            if type(snapshot.frame) is not int or snapshot.frame < 0 or not math.isfinite(snapshot.timestamp.elapsed_seconds):
                raise ValueError('INVALID_WEATHER_OBSERVATION_CLOCK')
            actual = values(world.get_weather())
            mismatch = [] if expected is None else [k for k in FIELDS if abs(actual[k]-expected[k]) > ABS_TOL]
            self.journal.record(stage, 'FAIL' if mismatch else 'PASS', run_id=self.run_id,
                world_id=world.id, frame=snapshot.frame, simulation_time_s=snapshot.timestamp.elapsed_seconds,
                actual=actual, expected=expected, mismatch=mismatch, absolute_tolerance=ABS_TOL)
            if mismatch: raise ValueError('READBACK_MISMATCH:' + ','.join(mismatch))
            return actual
        except Exception as exc:
            self.fail(type(exc).__name__ + ':' + str(exc), stage)

    def apply_initial(self, world, requested, *, verified_call, animation, callsite=None, environment_status=None):
        try:
            snapshot=world.get_snapshot()
            self.journal.record('SR_WEATHER_DISPATCH', 'OBSERVED', run_id=self.run_id,
                world_id=world.id,frame=snapshot.frame,simulation_time_s=snapshot.timestamp.elapsed_seconds,
                callsite=callsite,verified_call=verified_call,animation=animation,environment_status=environment_status)
        except Exception as exc:
            self.fail('CALL_EVIDENCE:' + str(exc), 'SR_WEATHER_DISPATCH')
        if self.failure: raise RuntimeError(self.failure)
        if self.applied: self.fail('UNEXPECTED_SUBSEQUENT_WEATHER_CALL', 'SR_WEATHER_CALL')
        if not verified_call or type(animation) not in (bool, int) or animation != 0:
            self.fail('UNVERIFIED_OFFICIAL_INITIAL_WEATHER_CALL', 'SR_WEATHER_CALL')
        if environment_status != {'InitialWeather':True,'InitialEnvironmentSettings':True}:
            self.fail('INITIAL_ENVIRONMENT_NOT_COMPLETE', 'SR_WEATHER_CALL')
        if world.id != self.world_id or self.current_world().id != self.world_id:
            self.fail('WORLD_ID_CHANGED', 'SR_WEATHER_CALL')
        try:
            self.journal.record('SR_WEATHER_CALL', 'STARTED', run_id=self.run_id,
                parser_requested=values(requested), canonical_target=self.target,
                owner='SR_OSCWeatherBehavior_via_project_adapter', application_count=1)
            # One underlying call only, at SR's own initial weather application.
            world.set_weather(self.weather_factory(**self.target))
            self._observe('AFTER_SR_ENVIRONMENT', self.target)
            self.applied = True
        except Exception as exc:
            self.fail(type(exc).__name__ + ':' + str(exc), 'SR_WEATHER_CALL')

    def check(self, stage):
        if self.failure: raise RuntimeError(self.failure)
        if not self.applied: self.fail('INITIAL_SR_APPLICATION_NOT_OBSERVED', stage)
        return self._observe(stage, self.target)

    def restored(self):
        # A failed trial may still restore successfully; never clear its latch.
        return self._observe('RESTORED_INITIAL', self.initial)

    def summary(self):
        return dict(status='FAIL' if self.failure else 'PASS' if self.applied else 'NOT_VERIFIED',
                    classification='ENVIRONMENT_PRECHECK', reason=self.failure,
                    actual_carla='DETERMINED_BY_EXECUTION_CONTEXT')
