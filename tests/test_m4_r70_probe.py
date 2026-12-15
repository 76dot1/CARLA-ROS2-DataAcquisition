import unittest
import hashlib
import json
import tempfile
from pathlib import Path
from types import SimpleNamespace as NS
from scripts.m4_readonly_rpc_probe import probe
from autonomy.adapters.scenario_runtime import validate_preparation


class Client:
    def __init__(self):self.calls=[];self.version='0.9.16';self.map='Town02';self.ids=[123,123]
    def set_timeout(self,x):self.calls.append(('timeout',x))
    def get_client_version(self):self.calls.append('client_version');return '0.9.16'
    def get_server_version(self):self.calls.append('server_version');return self.version
    def get_world(self):
        self.calls.append('get_world');return NS(id=self.ids.pop(0),get_map=lambda:NS(name=self.map))


class ProbeTests(unittest.TestCase):
    def test_exact_readonly_calls(self):
        c=Client();r=probe(c,'run','172.29.80.1',2000)
        self.assertEqual(r['status'],'PASS');self.assertEqual(r['mutation_calls'],[])
        self.assertEqual(c.calls,[('timeout',2.),'client_version','server_version','get_world','get_world'])
    def test_wrong_version(self):
        c=Client();c.version='0.9.15';self.assertEqual(probe(c,'r','h',2000)['status'],'NOT_VERIFIED')
        self.assertNotIn('get_world',c.calls)
    def test_wrong_map(self):
        c=Client();c.map='Town01';self.assertIn('MAP_MISMATCH',probe(c,'r','h',2000)['error'])
    def test_changed_world(self):
        c=Client();c.ids=[1,2];self.assertIn('WORLD_CHANGED',probe(c,'r','h',2000)['error'])
    def test_rpc_exception_preserved(self):
        c=Client();c.get_server_version=lambda:(_ for _ in ()).throw(RuntimeError('connection timeout'))
        r=probe(c,'r','h',2000);self.assertEqual(r['error'],'RuntimeError:connection timeout')
        self.assertEqual(r['status'],'NOT_VERIFIED')

    def test_actual_runtime_requires_new_rpc_gate_and_same_world_receipt(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);run='m4sr-live3-'+'a'*32
            checks=root/'results/m4'/(run+'-checks');server=root/'results/m4'/(run+'-server')
            (checks/'preparation-invocation').mkdir(parents=True);server.mkdir()
            a=dict(run_id=run,host='172.29.80.1',port=2000,initial_map_profile='M4Town02')
            ap=root/'approval.json';ap.write_text(json.dumps(a))
            p=dict(run_id=run,host=a['host'],port=2000,server_pid=123,server_created_utc='2026-11-02T00:00:00Z',
                   preparation_gate_pass=True,window_visible=True,diagnostics_verified=True,rpc_preparation_world_id=456,
                   approval_sha256=hashlib.sha256(ap.read_bytes()).hexdigest())
            path=checks/'runtime-dispatch.json';path.write_text(json.dumps(p))
            (server/'server-started.json').write_text(json.dumps(dict(ServerPid=123,CreatedAt=p['server_created_utc'],Plan=dict(InitialMapProfile='M4Town02'))))
            gate=dict(Status='RPC_PREPARATION_GATE_PASS',AllowRpcProbe=True,Last=dict(ApprovedServerPid=123),
                      RpcStatus='PASS',RunId=run,Rpc=dict(world_id=456))
            gp=checks/'preparation-invocation/gate.json';gp.write_text(json.dumps(gate))
            self.assertEqual(validate_preparation(root,path,a,ap),p)
            for changed in (dict(gate,Status='PREPARATION_GATE_PASS'),dict(gate,RpcStatus='NOT_VERIFIED'),dict(gate,Rpc=dict(world_id=457))):
                gp.write_text(json.dumps(changed))
                with self.assertRaises(ValueError):validate_preparation(root,path,a,ap)
