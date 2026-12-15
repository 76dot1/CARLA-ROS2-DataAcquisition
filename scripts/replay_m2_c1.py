"""Offline trace replay only: no CARLA, no physics, original FAIL unchanged."""
import argparse
from dataclasses import asdict
import io
import json
from pathlib import Path
import sys
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from autonomy.localization import SensorEgoProvider, TimingPolicy
from autonomy.sensor_coordinates import MapGeoReference, PlanarMount
from autonomy.sensor_contract import GnssMeasurement, ImuMeasurement, SimulationClock
from autonomy.types import Point, EgoState, Stamp, Source
from autonomy.m2_entry import assess_entry
from autonomy.m2_closed_loop import drive


class RecordedAdapter:
    def __init__(self, folder):
        read=lambda p:json.loads((folder/p).read_text(encoding='utf-8'))
        self.original=read('run/result.json')
        self.clock_value=SimulationClock(**self.original['arming_clock'])
        self.rows=iter(json.loads(l) for l in (folder/'sensors/shadow.jsonl').read_text().splitlines())
        self.raw={}
        for line in (folder/'sensors/raw-sensors.jsonl').read_text().splitlines():
            r=json.loads(line);key=(r['kind'],r['sensor_frame'])
            if key in self.raw:raise ValueError('Duplicate raw record')
            self.raw[key]=r
        self.gt_samples={s['frame']:s for s in map(json.loads,(folder/'run/samples.jsonl').read_text().splitlines())}
        geo=MapGeoReference(**read('sensors/sensor-settings.json')['georeference'])
        self.provider=SensorEgoProvider(geo,PlanarMount(),TimingPolicy(.1,.1))
        self.tap=SimpleNamespace(rows=io.StringIO())
        self.max_command_difference=0.;self.commands=0

    def prepare(self,*args):return self.original['environment']
    def clock(self):return self.clock_value
    def advance_sensors(self):
        self.current=next(self.rows)
        frame=self.current['simulation_frame'];timestamp=self.current['simulation_time_s']
        self.clock_value=SimulationClock(timestamp,frame)
        g=self.raw[('gnss',frame)];i=self.raw[('imu',frame)]
        gnss=GnssMeasurement(str(g['sensor_id']),g['latitude'],g['longitude'],g['altitude'],
                             Stamp(Source.SENSOR,g['sensor_timestamp_s'],g['sensor_frame'],True))
        imu=ImuMeasurement(str(i['sensor_id']),i['compass'],tuple(i['accelerometer']),tuple(i['gyroscope']),
                           Stamp(Source.SENSOR,i['sensor_timestamp_s'],i['sensor_frame'],True))
        return self.clock_value,gnss,imu,dict(gnss=g,imu=i,collector_violation=False)
    def apply_control(self,command):
        recorded=self.current['control']['command'];self.commands+=1
        self.max_command_difference=max(self.max_command_difference,
            *(abs(getattr(command,k)-recorded[k]) for k in ('steer','throttle','brake')))
    def evaluation_snapshot(self):
        v=self.current['gt'];s=v['stamp']
        truth=EgoState(Point(**v['position']),v['speed_mps'],v['yaw_rad'],
                       Stamp(Source(s['source']),s['timestamp_s'],s['frame'],s['valid']))
        margin=self.gt_samples.get(s['frame'],{}).get('lane_margin_m',1.)
        return truth,margin,dict(other_vehicles=[],walkers=[],relevant_signal=False)
    def save_images(self,*args):pass # No replay PNG fabrication.
    def emergency_brake(self):pass # No actuator exists.
    def events(self):return self.original['collisions']


def execute(folder,output):
    folder=Path(folder).resolve();output=Path(output).resolve()
    if output==folder or folder in output.parents:raise ValueError('Replay must be outside original evidence')
    output.mkdir(parents=True,exist_ok=False)
    evidence=json.loads((ROOT/'docs/M2_B2_EVIDENCE_2026-09-17.json').read_text())
    metric=next(r['metrics'] for r in evidence['records'] if r['dataset']=='holdout' and r['profile']=='N0')
    metric_path=output/'entry-evidence.json';metric_path.write_text(json.dumps(metric),encoding='utf-8')
    frozen=ROOT/'config/m2_entry_gates_v1.json'
    assessment=assess_entry(frozen,metric_path)
    adapter=RecordedAdapter(folder)
    config=json.loads((ROOT/'config/m1_route.json').read_text())
    try:
        result,rows=drive(adapter,config,output/'run',assessment,frozen,sleep=lambda _:None)
        (output/'run/result.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8')
        report=dict(scope='OFFLINE TRACE REPLAY; no new physics/sensor run; original FAIL preserved',
            original_status=adapter.original['status'],replay_status=result['status'],
            sensor_finish=result['sensor_finish'],sensor_stop_ticks=result.get('sensor_stop_ticks'),
            cycle_count=len(rows),commands_compared=adapter.commands,max_command_difference=adapter.max_command_difference,
            last_sensor_progress=rows[-1]['control']['route'],evaluation=result.get('evaluation'),
            actual_retry='NOT_RUN',carla_connections=0)
        report['pass']=(result['status']=='COMPLETED' and result['sensor_finish']
            and result['evaluation']['pass'] and adapter.max_command_difference<=1e-12)
    finally:
        adapter.tap.rows.close()
    (output/'replay-result.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8')
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();r=execute(a.input,a.output);print(json.dumps(r))
    raise SystemExit(0 if r['pass'] else 1)
