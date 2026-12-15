"""R67 checkpoints: disk verification outside the active request deadline."""
import tempfile,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
from autonomy.adapters import scenario_live3_authority as auth
from autonomy.adapters.scenario_live3_process import process_verified_once
from test_ros2_scenario_contract import request
from test_scenario_backend import SteadyDouble


class SourceCheckpointTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        (self.root/'scripts').mkdir();self.file=self.root/'scripts/core.py';self.file.write_bytes(b'# original\n')
        self.clock=SteadyDouble();self.clock.value=0.
        self.binding=request().binding
        self.a=auth.LiveAuthority(auth._SEAL,self.root,{'source_manifest':{'scripts/core.py':auth.sha(self.file)}},
            'approval',auth.Lease(580.,600.,self.clock),'core',self.binding)
    def tearDown(self):self.tmp.cleanup()
    def test_startup_mismatch_rejected(self):
        self.file.write_bytes(b'# changed\n')
        with self.assertRaisesRegex(ValueError,'SOURCE_CHANGED'):auth.SessionSourceCheckpoint(self.a)
    def test_final_disk_mismatch_is_failure_not_retroactive_success(self):
        p=auth.SessionSourceCheckpoint(self.a);self.file.write_bytes(b'# changed\n')
        # Explicit limitation: no filesystem read at request admission.
        p.check()
        with self.assertRaisesRegex(ValueError,'SOURCE_CHANGED'):p.audit()
        self.assertEqual('FAIL',p.events[-1]['status'])
        with self.assertRaisesRegex(ValueError,'CLOSED'):p.check()
    def test_manifest_changed_rejected(self):
        p=auth.SessionSourceCheckpoint(self.a);self.a.approval['source_manifest']['scripts/core.py']='0'*64
        with self.assertRaisesRegex(ValueError,'MANIFEST_CHANGED'):p.check()
    def test_foreign_binding_role_closed_and_expired(self):
        from dataclasses import replace
        for change in [lambda:setattr(self.a,'binding',replace(self.binding,world_id=self.binding.world_id+1)),
                       lambda:setattr(self.a,'role','peer'),lambda:setattr(self.a,'closed',True),lambda:setattr(self.clock,'value',581.)]:
            p=auth.SessionSourceCheckpoint(self.a);change()
            with self.assertRaises((ValueError,RuntimeError)):p.check()
            self.a.binding=self.binding;self.a.role='core';self.a.closed=False;self.clock.value=0.
    def test_old_slow_hash_blocks_new_boundary_no_request_io(self):
        verify=auth.verify_sources;steps=[];trace=[]
        def slow(root,manifest):verify(root,manifest);self.clock.advance(.25)
        def compute():
            if self.clock()>deadline[0]:raise RuntimeError('CYCLE_DEADLINE')
            steps.append(1)
        child=NS(io=NS(rx=NS(empty=lambda:False),record=lambda *a,**k:trace.append(a)),service=NS(process_once=compute))
        deadline=[.2]
        with patch.object(auth,'verify_sources',side_effect=slow):
            self.a.sources()
            with self.assertRaisesRegex(RuntimeError,'CYCLE_DEADLINE'):child.service.process_once()
            self.assertEqual([],steps)
            p=auth.SessionSourceCheckpoint(self.a,clock=self.clock)
        with patch.object(auth,'verify_sources',side_effect=AssertionError('disk IO in cycle')):
            for _ in range(3):
                deadline[0]=self.clock()+.2;process_verified_once(child,p);self.clock.advance(.05)
        self.assertEqual(3,len(steps));self.assertEqual(3,len(trace))
        p.audit();self.assertEqual(['BEFORE_READY','AFTER_RESOURCE_CLOSE'],[e['stage'] for e in p.events])
    def test_expired_cycle_is_not_extended_by_checkpoint(self):
        p=auth.SessionSourceCheckpoint(self.a)
        child=NS(io=NS(rx=NS(empty=lambda:False),record=lambda *a:None),
            service=NS(process_once=lambda:(_ for _ in ()).throw(RuntimeError('CYCLE_DEADLINE'))))
        with self.assertRaisesRegex(RuntimeError,'CYCLE_DEADLINE'):process_verified_once(child,p)


if __name__=='__main__':unittest.main()
