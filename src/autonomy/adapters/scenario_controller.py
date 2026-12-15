"""Official OSC BasicControl hook. Import only in the isolated SR environment.

Actuation defaults off; a matching approved in-process session is mandatory.
"""
from srunner.scenariomanager.actorcontrols.basic_control import BasicControl
import py_trees

from .scenario_session import claim_session


class ScenarioController(BasicControl):
    def __init__(self, actor, args=None):
        args=args or {}
        if args.get('actuation_enabled') not in ('false','true'):
            raise RuntimeError('EXPLICIT_ACTUATION_MODE_REQUIRED')
        super().__init__(actor)
        self.loop=claim_session(args.get('session_id'),actor,
            actuation_enabled=args['actuation_enabled']=='true')

    def run_step(self):
        controllers=getattr(py_trees.blackboard.Blackboard(),'ActorsWithController',{})
        wrapper=controllers.get(self._actor.id)
        if getattr(wrapper,'control_instance',None) is not self:
            self.loop.close('DUPLICATE_CONTROL_OWNER')
            raise RuntimeError('DUPLICATE_CONTROL_OWNER')
        return self.loop.step()

    def reset(self):
        # Borrowed vehicle is never destroyed or controlled here.
        try:return self.loop.close('OSC_CONTROLLER_RESET')
        finally:self._actor=None

    def update_target_speed(self, speed):
        raise RuntimeError('OSC_EGO_SPEED_OVERRIDE_FORBIDDEN')

    def update_waypoints(self, waypoints, times=None, start_time=None):
        raise RuntimeError('OSC_EGO_ROUTE_OVERRIDE_FORBIDDEN')

    def update_offset(self, offset, start_time=None):
        raise RuntimeError('OSC_EGO_OFFSET_OVERRIDE_FORBIDDEN')

    def set_init_speed(self):
        raise RuntimeError('OSC_EGO_INITIAL_SPEED_OVERRIDE_FORBIDDEN')
