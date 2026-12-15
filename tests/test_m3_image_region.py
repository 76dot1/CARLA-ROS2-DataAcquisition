import json
from pathlib import Path
import tempfile
from types import SimpleNamespace as NS
import unittest
import numpy as np
from autonomy.m3_image_region import roi_for,extract,projected_box,containment_score,minimum_width


class ImageRegionTests(unittest.TestCase):
    def test_partial_bbox_uses_context_without_identity_merge(self):
        a=dict(index=0,bbox=[20,20,100,80]);b=dict(index=1,bbox=[60,30,90,60])
        c=roi_for(b,[a,b],120,100)
        self.assertEqual(c['donor_index'],0);self.assertLess(c['roi'][0],20)
        self.assertFalse(c['identity_proven'])

    def test_roi_clipping_and_coordinate_restore(self):
        c=dict(index=0,bbox=[0,0,20,20]);ctx=roi_for(c,[c],40,40)
        self.assertTrue(ctx['clipped']);self.assertEqual(ctx['roi'][:2],[0,0])
        rgb=np.full((40,40,3),200,np.uint8);rgb[3:20,3:20]=20
        mask,boundary,meta=extract(rgb,ctx)
        self.assertEqual(mask.shape,(40,40));self.assertFalse(mask[30:,30:].any())
        self.assertEqual(meta['rear_status'],'REAR_NOT_IDENTIFIED')
        self.assertTrue(np.all(boundary<=mask))

    def test_intrinsics_and_directional_extrinsic(self):
        w=dict(center_world_xy_m=[10,0],yaw_rad=0,length_m=4)
        spec=NS(width=1280,height=720,horizontal_fov_deg=90)
        mat=np.eye(4);box,p=projected_box(w,2,2,0,mat,spec)
        self.assertAlmostEqual((min(x for x,y in p)+max(x for x,y in p))/2,640)
        # Rotate sensor view left in y-right camera coordinates.
        angle=np.pi/4;mat[:2,:2]=[[np.cos(angle),-np.sin(angle)],[np.sin(angle),np.cos(angle)]]
        box2,p2=projected_box(w,2,2,0,mat,spec)
        self.assertGreater(min(x for x,y in p2),640)

    def test_volume_empty_space_not_penalized(self):
        mask=np.zeros((20,20),bool);mask[8:12,8:12]=True
        score=containment_score(mask,np.ones_like(mask))
        self.assertEqual(score['coverage'],1);self.assertFalse(score['impossibility_proven'])
        self.assertEqual(containment_score(np.zeros_like(mask),mask)['status'],'NOT_EVALUATED')

    def test_width_is_interval_not_measured_max(self):
        w=dict(length_m=4,residuals=[dict(longitudinal_m=0,lateral_m=1)])
        self.assertAlmostEqual(minimum_width(w),1.7)

    def test_real_json_no_gt_input(self):
        rgb=np.full((50,60,3),180,np.uint8);rgb[15:35,20:40]=30
        c=dict(index=0,bbox=[19,14,41,36]);ctx=roi_for(c,[c],60,50)
        _,_,meta=extract(rgb,ctx)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'region.json'
            with p.open('x') as f:json.dump(meta,f,allow_nan=False)
            self.assertEqual(json.loads(p.read_text())['rear_status'],'REAR_NOT_IDENTIFIED')
        self.assertNotIn('gt',meta)


if __name__=='__main__':unittest.main()
