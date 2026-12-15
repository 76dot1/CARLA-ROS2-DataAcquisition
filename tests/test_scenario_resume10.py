"""Only new same-World diagnostic boundaries. No CARLA or inference."""
import copy,json,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from autonomy.adapters.scenario_lifecycle import LifecycleJournal,SameWorldClient,record_world_boundary,restore_world
from autonomy.adapters.scenario_runtime import validate_approval
from test_scenario_resume09 import world
from test_scenario_runtime import approved


class Resume10Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.j=LifecycleJournal(self.temp.name);self.rows={}
    def tearDown(self):self.temp.cleanup()
    def write(self,n,d):self.rows[n]=copy.deepcopy(d)
    def test_client_records_and_blocks_all_map_changes_without_forwarding(self):
        w=world()
        c=SameWorldClient(NS(get_world=lambda:w),self.j,self.write)
        self.assertIs(w,c.get_world())
        for method in ('load_world','reload_world','generate_opendrive_world'):
            with self.assertRaisesRegex(RuntimeError,'MAP_TRANSITION_FORBIDDEN'):getattr(c,method)('Town02')
        row=self.rows['map-api-calls.json']
        self.assertEqual(3,len(row['attempts']));self.assertEqual(0,row['forwarded_map_calls'])
    def test_identity_records_then_rejects_invalid_or_changed_id_and_map(self):
        for w,expected,error in [(world(identity=None),None,'INVALID_WORLD'),
                (world(identity=0),None,'INVALID_WORLD'),(world(identity=True),None,'INVALID_WORLD'),
                (world(identity=18),17,'EPISODE_CHANGED'),(world('Town10HD_Opt'),17,'MAP_CHANGED')]:
            with self.assertRaisesRegex(ValueError,error):
                record_world_boundary(NS(get_world=lambda:w),self.j,'BOUNDARY',expected_id=expected,expected_map='Town02')
        d=record_world_boundary(NS(get_world=lambda:world()),self.j,'BOUNDARY_OK',expected_id=17,expected_map='Town02')
        self.assertEqual((17,100,5.),(d['world_id'],d['frame'],d['simulation_time_s']))
    def test_final_identity_is_required_after_settings_restore(self):
        for changed in (False,True):
            w=world();current=[w]
            if changed:w.set_weather=lambda _:current.__setitem__(0,world(identity=18))
            c=SameWorldClient(NS(get_world=lambda:current[0]),self.j,self.write)
            r=restore_world(c,{'map':'Town02'},('s','w','v'),self.write,self.j,
                lambda:{'map':'Town02'},lambda a,b:{'ok':a==b},expected_world_id=17)
            self.assertEqual(not changed,r['ok']);self.assertEqual(0,r['map_load_calls'])
            if not changed:
                self.assertEqual(17,r['world_boundary_d']['world_id']);self.assertEqual(17,r['world_boundary_e']['world_id'])
            else:self.assertIn('EPISODE_CHANGED',r['error'])
    def test_fresh_approval_cannot_enable_legacy_or_positive_throttle(self):
        a=dict(approved(),approval_id='m4-resume10',scope='BRAKE_ONLY',initial_map_profile='M4Town02',
               run_id='m4sr-20261013-town02-brake-only-10',max_server_starts=1,
               max_positive_throttle_applications=0,normal_driving_authorized=False)
        validate_approval(a)
        for k,v in [('run_id','m4sr-old'),('scope','FOLLOW'),('initial_map_profile','Legacy'),
                    ('max_server_starts',2),('max_positive_throttle_applications',1),('normal_driving_authorized',True)]:
            with self.assertRaises(ValueError):validate_approval(dict(a,**{k:v}))


if __name__=='__main__':unittest.main()
