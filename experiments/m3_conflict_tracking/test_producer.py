import unittest
from dataclasses import replace
from producer import ContinuityProducer, Footprint, FreeSpace
from test_m3_conflict_observations import adapter, inputs
from test_m3_conflict_core import core, ZONE
from autonomy.types import Source


def producer():
    return ContinuityProducer(adapter(),max_displacement_m=2.,min_iou=.1,
        footprint_producers=('shape-sensor',),free_space_producers=('space-sensor',))


def packets(values, x):
    w,d,r,e,c=values
    shape=Footprint(f'camera/{c.frame}/0','shape-sensor',f'shape/{c.frame}',('camera','radar'),
        d.origin.stamp,ZONE.coordinates,x,0.,.2,.2,.05)
    clear=FreeSpace(ZONE.identity,'space-sensor',f'coverage/{c.frame}',('coverage-camera',),
        d.origin.stamp,ZONE.coordinates,(9.,13.,-3.,3.),4.,True,False)
    return shape,clear


def collect(p,values,**kw):
    _,d,r,e,c=values;return p.collect(d,r,e,c,**kw)


class ProducerTests(unittest.TestCase):
    def test_sensor_continuity_keeps_id_not_radial_velocity_or_footprint(self):
        p=producer();collect(p,inputs());first=p.reports['pedestrian']['tracks'][0]['id']
        collect(p,inputs(101,depth=11.1));row=p.reports['pedestrian']['tracks'][0]
        self.assertEqual(first,row['id']);self.assertEqual(2,row['count'])
        self.assertIsNone(row['footprint']);self.assertIsNone(row['velocity'])
        self.assertEqual('NOT_PROVEN',row['exit']);self.assertFalse(p.actual_ready)

    def test_no_detection_is_not_exit_even_with_external_clearance(self):
        p=producer();collect(p,inputs());v=list(inputs(101));s,f=packets(v,11.)
        v[1]=replace(v[1],raw_detections=())
        out=collect(p,v,free_space=(f,))['pedestrian']
        self.assertFalse(out.coverage_complete);self.assertIsNone(out.free_space_evidence)
        self.assertTrue(p.reports['pedestrian']['unresolved_occupied_ids'])

    def test_real_core_stop_then_explicit_observed_exit_hold_release(self):
        p=producer();c=core();states=[]
        for frame,x in enumerate((11.,11.1,12.6,13.,13.1,13.2,13.3),100):
            w,d,r,e,clock=inputs(frame,depth=x);s,f=packets((w,d,r,e,clock),x)
            (target,command,decisions),report=p.step(c,w,detection=d,radar=r,estimate=e,clock=clock,
                footprints=(s,),free_space=(f,) if frame>=102 else (),curve_cap_mps=5.,remaining_m=30.)
            states.append(decisions['pedestrian'].state)
            if frame<105:self.assertEqual((0.,1.),(command.throttle,command.brake))
        self.assertEqual('UNKNOWN',states[0]);self.assertIn('HOLD',states)
        self.assertEqual('RELEASE',states[-1])
        self.assertEqual('OBSERVED',report['pedestrian']['exit'])
        self.assertFalse(p.actual_ready) # synthetic packets do not authorize actual driving

    def test_gap_and_class_change_never_reuse_identity(self):
        for frame,label in ((105,'person'),(101,'car')):
            p=producer();collect(p,inputs());old=p.reports['pedestrian']['tracks'][0]['id']
            out=collect(p,inputs(frame,label=label))
            self.assertFalse(out['pedestrian'].coverage_complete)
            self.assertIn(old,p.occupied['pedestrian'])

    def test_partial_box_cannot_claim_complete_object(self):
        p=producer();v=inputs();s,_=packets(v,20.)
        out=collect(p,v,footprints=(s,))['pedestrian']
        self.assertFalse(out.stamp.valid)
        self.assertIn('INVALID_OR_UNBOUND_FOOTPRINT',p.reports['pedestrian']['errors'])

    def test_stale_gt_wrong_producer_and_small_coverage_rejected(self):
        v=inputs();s,f=packets(v,11.)
        variants=(replace(f,stamp=replace(f.stamp,frame=99)),
            replace(f,stamp=replace(f.stamp,source=Source.GROUND_TRUTH)),
            replace(f,producer_id='unknown'),replace(f,bounds=(10.5,11.5,-1.,1.)))
        for bad in variants:
            out=collect(producer(),v,free_space=(bad,))['pedestrian']
            self.assertFalse(out.stamp.valid);self.assertFalse(out.coverage_complete)

    def test_occlusion_and_missing_footprint_stop_existing_core(self):
        p=producer();c=core()
        for frame in (100,101,102):
            w,d,r,e,clock=inputs(frame);s,f=packets((w,d,r,e,clock),11.)
            (_,command,decisions),_=p.step(c,w,detection=d,radar=r,estimate=e,clock=clock,
                free_space=(replace(f,occluded=True),),curve_cap_mps=5.,remaining_m=30.)
            self.assertEqual((0.,1.),(command.throttle,command.brake))
            self.assertEqual('UNKNOWN',decisions['pedestrian'].state)

    def test_duplicate_shape_and_missing_actual_producers_fail_closed(self):
        p=producer();v=inputs();s,f=packets(v,11.)
        self.assertFalse(collect(p,v,footprints=(s,s))['pedestrian'].stamp.valid)
        with self.assertRaisesRegex(RuntimeError,'NOT_VALIDATED'):p.require_actual_ready()

    def test_car_and_pedestrian_identities_separate(self):
        p=producer();collect(p,inputs(label='car'))
        first=p.reports['crossing']['tracks'][0]['id']
        collect(p,inputs(101,label='person'))
        self.assertNotEqual(first,p.reports['pedestrian']['tracks'][0]['id'])
        self.assertIn(first,p.occupied['crossing'])


if __name__=='__main__':unittest.main()
