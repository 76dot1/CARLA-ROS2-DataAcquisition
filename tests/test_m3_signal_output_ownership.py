"""Real tap construction/writers; only CARLA operations are replaced offline."""
import json
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock, patch

from autonomy.adapters.m1_adapter import CarlaAdapter
from autonomy.adapters.m2_control_adapter import M2ControlAdapter, ControlTap
from autonomy.adapters.m3_signal_adapter import SignalShadowAdapter
from autonomy.sensor_contract import SimulationClock


class OutputOwnershipTests(unittest.TestCase):
    def runner_root(self, temporary):
        root=Path(temporary)/'run'
        root.mkdir();(root/'selected').mkdir()
        (root/'selected'/'keep.png').write_bytes(b'original selected evidence')
        (root/'unrelated').mkdir();(root/'unrelated'/'keep.txt').write_text('keep')
        (root/'result.json').write_text('{"existing": true}')
        return root

    def configure_server_double(self, adapter):
        adapter._road_map=Mock()
        adapter._road_map.name='Town02'
        adapter._road_map.to_opendrive.return_value='<OpenDRIVE><header><geoReference>+lat_0=0 +lon_0=0</geoReference></header></OpenDRIVE>'
        adapter._world=Mock();adapter._carla=Mock()
        adapter._vehicle=NS(bounding_box=NS(location=NS(x=0),extent=NS(x=2)))
        actors=[]
        for number in (10,11,12):
            actor=Mock();actor.id=number;actor.attributes={};actors.append(actor)
        adapter._world.spawn_actor.side_effect=actors

    def files(self, root):
        return {str(p.relative_to(root)):p.read_bytes() for p in root.rglob('*') if p.is_file()}

    def prepare(self, adapter):
        self.configure_server_double(adapter)
        # Real Signal/M2 prepare, georeference, provider, ControlTap and SensorTap.
        # Base vehicle/server setup is the only prepare method replaced.
        with patch.object(CarlaAdapter,'prepare',return_value={}),patch('time.sleep') as sleep:
            result=adapter.prepare({'map':'Town02','dt':.05})
            sleep.assert_not_called()
            return result

    def test_old_root_argument_reproduces_failure_and_m2_default_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            root=self.runner_root(d);before=self.files(root)
            adapter=M2ControlAdapter(root)
            self.assertEqual(adapter.folder,root)
            with self.assertRaises(FileExistsError):self.prepare(adapter)
            self.assertEqual(before,self.files(root))
            adapter._world.spawn_actor.assert_not_called()

    def test_existing_root_selected_and_siblings_real_constructor_and_writers(self):
        with tempfile.TemporaryDirectory() as d:
            root=self.runner_root(d);before=self.files(root)
            a=SignalShadowAdapter(root)
            self.assertEqual(a.folder,root/'sensors')
            self.assertFalse(a.folder.exists())
            try:
                self.prepare(a)
                self.assertIs(type(a.tap),ControlTap)
                self.assertEqual(a.tap.folder,root/'sensors')
                a.tap.push('gnss',10,NS(frame=42,timestamp=2.1,latitude=0,longitude=0,altitude=0))
                vector=NS(x=0,y=0,z=0)
                a.tap.push('imu',11,NS(frame=42,timestamp=2.1,compass=0,accelerometer=vector,gyroscope=vector))
                g,i,raw=a.tap.collect(SimulationClock(2.1,42),time.monotonic())
                self.assertFalse(raw['collector_violation'])
                self.assertIsNotNone(g);self.assertIsNotNone(i)
            finally:
                if a.tap is not None:a.tap.close()
            for name,contents in before.items():self.assertEqual((root/name).read_bytes(),contents)
            child=root/'sensors'
            self.assertEqual({p.name for p in child.iterdir()}, {'raw-sensors.jsonl','shadow.jsonl','collector.json','sensor-settings.json'})
            rows=[json.loads(line) for line in (child/'raw-sensors.jsonl').read_text().splitlines()]
            self.assertEqual([r['kind'] for r in rows],['gnss','imu'])
            self.assertEqual(json.loads((child/'collector.json').read_text())['callback_count'],2)
            self.assertEqual(json.loads((child/'sensor-settings.json').read_text())['map'],'Town02')
            self.assertFalse((root/'raw-sensors.jsonl').exists())

    def test_second_construction_rejects_without_overwriting_first(self):
        with tempfile.TemporaryDirectory() as d:
            root=self.runner_root(d);first=SignalShadowAdapter(root)
            try:self.prepare(first)
            finally:
                if first.tap is not None:first.tap.close()
            before=self.files(root)
            second=SignalShadowAdapter(root)
            with self.assertRaises(FileExistsError):self.prepare(second)
            self.assertEqual(before,self.files(root))
            second._world.spawn_actor.assert_not_called()

    def test_preexisting_child_rejected_and_sentinel_preserved(self):
        with tempfile.TemporaryDirectory() as d:
            root=self.runner_root(d);(root/'sensors').mkdir()
            (root/'sensors'/'raw-sensors.jsonl').write_text('protected evidence\n')
            before=self.files(root)
            with self.assertRaises(FileExistsError):self.prepare(SignalShadowAdapter(root))
            self.assertEqual(before,self.files(root))

if __name__=='__main__':unittest.main()
