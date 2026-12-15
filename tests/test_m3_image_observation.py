import json
import tempfile
import unittest
from pathlib import Path
import numpy as np
from autonomy.m3_image_observation import choose,image_loss,quality,write_json,archived_poses,source_observation

class ObservationTests(unittest.TestCase):
    def test_empty_mask_defers(self):
        m=np.zeros((20,20),bool)
        q=quality([m]*5,[dict(status='EXTRACTION_COLLAPSED',roi_fraction=0)]*5,dict(roi=[0,0,20,20],clipped=False,donor_index=0))
        self.assertEqual(q['image_weight'],0);self.assertIsNone(image_loss(m,m,10))
    def test_tie_not_forced(self):
        o=choose([dict(id='a',gap_m=4,s=.1),dict(id='b',gap_m=8,s=.12)],'s')
        self.assertEqual(o['status'],'AMBIGUOUS');self.assertIsNone(o['gap_m']);self.assertFalse(o['control_valid'])
    def test_large_box_not_rewarded(self):
        m=np.zeros((40,60),bool);m[10:30,20:40]=True
        large=np.ones_like(m)
        self.assertLess(image_loss(m,m,20)['loss'],image_loss(m,large,20)['loss'])
        self.assertFalse(image_loss(m,large,20)['empty_interior_penalty'])
    def test_unsearched_single_pose_not_bound(self):
        o=choose([dict(id='a',gap_m=20,s=0)],'s')
        self.assertTrue(o['single_saved_pose']);self.assertTrue(o['unsearched']);self.assertFalse(o['range_is_bound'])
    def test_no_candidate_votes(self):
        p=dict(center_world_xy_m=[0,0],yaw_rad=0,length_m=4,width_m=2,residuals=[dict(point_id=1)])
        self.assertEqual(len(archived_poses(dict(extremes=[p,p],hypotheses=[dict(extremes=[p])]))),1)
    def test_gt_free_real_writer(self):
        o=choose([dict(id='a',gap_m=4,s=0)],'s')
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'observation.json';write_json(path,o)
            v=json.loads(path.read_text());self.assertEqual(v['gap_m'],4);self.assertIsNone(v['relative_speed_mps'])
            with self.assertRaises(FileExistsError):write_json(path,o)
    def test_missing_hypotheses(self):
        self.assertEqual(choose([],'s')['status'],'NO_ESTIMATE')

    def test_donor_duplicate_does_not_add_votes_or_erase_close_candidate(self):
        def c(i,gap,score):
            return dict(index=i,point_ids=[1,2,3,4,5,6],image_on=dict(status='TEMPORARY_ARCHIVE_ESTIMATE'),
                hypotheses=[dict(id=str(i),gap_m=gap,radar_score=score,image_score=score)])
        a=source_observation([c(0,4,.1),c(1,10,.11)])
        b=source_observation([c(0,4,.1),c(1,10,.11),c(2,10,.11)])
        self.assertEqual(a['image_on']['status'],b['image_on']['status'])
        self.assertEqual(b['image_on']['status'],'AMBIGUOUS')
        self.assertEqual(b['image_on']['competitive_gap_range_m'],[4,10])
        self.assertEqual(len(b['candidate_alternatives']),3)

    def test_seed_instability_reduces_image_influence(self):
        a=np.zeros((30,30),bool);a[10:15,10:15]=True
        b=np.zeros_like(a);b[17:22,17:22]=True
        q=quality([a,b,a,a,a],[dict(status='REGION_CANDIDATE_UNVERIFIED',roi_fraction=.03)]*5,
                  dict(roi=[0,0,30,30],clipped=False,donor_index=0))
        self.assertEqual(q['image_weight'],0);self.assertFalse(q['calibrated_probability'])

if __name__=='__main__':unittest.main()
