import math
import unittest
from autonomy.route import Route
from autonomy.controller import Controller,endpoint_target
from autonomy.evaluation import evaluate
from autonomy.adapters.m1_adapter import internal_pose,listening
from autonomy.types import Point,EgoState,MotionTarget,Behavior,Stamp,Source


class M1Tests(unittest.TestCase):
    def setUp(self):
        self.stamp=Stamp(Source.GROUND_TRUTH,1.,20,True)

    def test_projection_signed_progress_and_target(self):
        route=Route([Point(0,0),Point(10,0),Point(10,10)])
        a=route.project(Point(5,2))
        self.assertAlmostEqual(a.s,5)
        self.assertAlmostEqual(a.lateral,2)
        self.assertEqual(route.at(15),Point(10,5))
        self.assertAlmostEqual(route.project(Point(10,12),1).s,22)
        with self.assertRaises(ValueError):Route([Point(0,0),Point(0,0)])

    def test_coordinate_handedness(self):
        p,yaw=internal_pose(1,2,3,90)
        self.assertEqual(p,Point(1,-2,3))
        self.assertAlmostEqual(yaw,-math.pi/2)

    def test_steering_recovers_both_sides(self):
        for y in (-.5,.5):
            ego=EgoState(Point(0,y),2,0,self.stamp)
            target=MotionTarget(Point(5,0),3,False,Behavior.CRUISE,(),self.stamp)
            command=Controller().step(ego,target)
            self.assertLess(command.steer*y,0)

    def test_brake_and_invalid_target(self):
        ego=EgoState(Point(0,0),5,0,self.stamp)
        target=MotionTarget(Point(5,0),2,False,Behavior.CRUISE,(),self.stamp)
        command=Controller().step(ego,target)
        self.assertGreater(command.brake,0)
        self.assertEqual(command.throttle,0)
        target=MotionTarget(None,2,False,Behavior.CRUISE,(),self.stamp)
        self.assertEqual(Controller().step(ego,target).brake,1)

    def test_endpoint_is_constraint_not_early_finish(self):
        target=MotionTarget(Point(10,0),5,False,Behavior.CRUISE,('cruise_limit',),self.stamp)
        near=endpoint_target(target,1)
        self.assertLess(near.speed_mps,target.speed_mps)
        self.assertIn('endpoint_limit',near.reasons)
        self.assertEqual(near.behavior,Behavior.CRUISE)
        self.assertTrue(endpoint_target(target,0).stop_required)

    def test_empty_result_not_pass(self):
        self.assertFalse(evaluate([],5)['pass'])

    def test_subscription_binding_returns_plain_bool(self):
        class MethodSensor:
            def is_listening(self):return False
        class PropertySensor:
            is_listening=True
        self.assertIs(listening(MethodSensor()),False)
        self.assertIs(listening(PropertySensor()),True)

    def test_pi_does_not_discard_integral_on_small_overspeed(self):
        controller=Controller()
        controller.integral=1
        target=MotionTarget(Point(5,0),5,False,Behavior.CRUISE,(),self.stamp)
        controller.step(EgoState(Point(0,0),5.11,0,self.stamp),target)
        self.assertGreater(controller.integral,.9)
        slowed=MotionTarget(Point(5,0),2,False,Behavior.CRUISE,(),self.stamp)
        command=controller.step(EgoState(Point(0,0),5.11,0,self.stamp),slowed)
        self.assertGreater(command.brake,0)

    def test_evaluation_requires_full_stop_and_cruise_data(self):
        samples=[dict(elapsed_s=i*.05,target_speed_mps=5,speed_mps=5,
                      remaining_m=10,endpoint_distance_m=10,cross_track_m=0,
                      lane_margin_m=1,frame=i+1,input_frame=i) for i in range(220)]
        self.assertFalse(evaluate(samples,5)['pass'])
        for s in samples[-20:]:s.update(target_speed_mps=0,speed_mps=0,remaining_m=.2,endpoint_distance_m=.2)
        self.assertTrue(evaluate(samples,5)['pass'])
        samples[10]['frame']=999
        self.assertFalse(evaluate(samples,5)['pass'])
