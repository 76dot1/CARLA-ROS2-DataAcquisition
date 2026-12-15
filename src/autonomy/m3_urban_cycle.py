"""Finite offline urban cycle harness; intentionally no server/tick/model entrypoint.

The live urban adapter is blocked on signal bindings and curved lead perception.
This exercises the actual Controller -> adapter.apply_control -> writer boundary.
"""
from dataclasses import asdict
import json

from .m3_combined import validate_lead
from .m3_follow import follow_stamp_fresh
from .m3_urban import constrained_target, panel, straight_lead_guard
from .sensor_contract import SimulationClock
from .types import Behavior, MotionTarget, Source


def run_offline_cycles(adapter, controller, cases, output, display=None):
    output.mkdir(exist_ok=False)
    result=dict(status='FAIL',scope='OFFLINE_SCRIPTED_INPUTS',completed_control_cycles=0,
                errors=[],secondary_errors=[])
    try:
        with (output/'control.jsonl').open('x',encoding='utf-8') as stream:
            for world, selection, curve_cap, remaining, yaw_change, mode in cases:
                clock=SimulationClock(world.stamp.timestamp_s,world.stamp.frame)
                error=validate_lead(selection,clock)
                if world.ego.stamp.source not in (Source.SENSOR,Source.DERIVED):error='NON_SENSOR_EGO'
                if selection is not None and selection.observation!=world.lead:error='LEAD_INPUT_MISMATCH'
                if not follow_stamp_fresh(world.signal.stamp,clock):error='SIGNAL_FRESHNESS'
                if world.signal.stamp.source not in (Source.SENSOR,Source.DERIVED):error='NON_SENSOR_SIGNAL'
                if world.lead is not None:
                    error=error or straight_lead_guard(world.lead,yaw_change)
                if mode not in ('STARTUP','NORMAL'):raise ValueError('Unknown cycle mode')
                if mode=='STARTUP' or error:
                    target=MotionTarget(None,0.,True,Behavior.EMERGENCY_STOP,
                                        (error or 'startup',),world.stamp)
                    caps={};binding=list(target.reasons);actual_mode='STARTUP' if mode=='STARTUP' else 'SAFETY'
                else:
                    target,caps,binding=constrained_target(world,curve_cap,remaining)
                    actual_mode='SAFETY' if target.behavior is Behavior.EMERGENCY_STOP else 'NORMAL'
                command=controller.step(world.ego,target)
                row=dict(frame=clock.frame,mode=actual_mode,command=asdict(command),
                         target=asdict(target),caps=caps,binding=binding,
                         attempted=True,returned=False,cycle_completed=False)
                result['last_cycle']=row
                try:
                    adapter.apply_control(command)
                    row['returned']=True;row['cycle_completed']=True
                    result['completed_control_cycles']+=1
                except Exception as exc:
                    row['exception']=f'{type(exc).__name__}: {exc}'
                    raise
                finally:
                    stream.write(json.dumps(row,allow_nan=False)+'\n')
                if display is not None:
                    try:display(panel(world.ego,'fixture',world.signal,world.lead,target,caps,binding,actual_mode))
                    except Exception as exc:result['secondary_errors'].append('display: '+str(exc))
                if error and mode!='STARTUP':raise RuntimeError(error)
        result['status']='OFFLINE_PASS'
    except Exception as exc:
        result['errors'].append(f'{type(exc).__name__}: {exc}')
    finally:
        for name in ('emergency_brake','close'):
            try:getattr(adapter,name)()
            except Exception as exc:result['secondary_errors'].append(f'{name}: {exc}')
        if result['secondary_errors'] and any(not s.startswith('display:') for s in result['secondary_errors']):
            result['status']='FAIL'
        with (output/'result.json').open('x',encoding='utf-8') as f:
            json.dump(result,f,indent=2,allow_nan=False)
    return result
