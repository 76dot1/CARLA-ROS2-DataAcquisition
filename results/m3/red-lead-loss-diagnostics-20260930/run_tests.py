import sys,unittest,json
from pathlib import Path
sys.path[:0]=['src','tests']
names=['test_m3_lead_loss_evidence','test_m3_combined_red.RedTests',
 'test_m3_combined_runner.RunnerBoundaryTests','test_m3_combined.CombinedTests',
 'test_m3_sensor_lead.SensorLeadTests','test_m3_sensor_lead.MinimumSupportTests',
 'test_m3_detector_scheduler','test_m3_radar_camera','test_m3_vehicle_detection',
 'test_m3_signal_control.SignalControlTests']
def flatten(s):
 for t in s:
  if isinstance(t,unittest.TestSuite):yield from flatten(t)
  else:yield t
unique={t.id():t for t in flatten(unittest.defaultTestLoader.loadTestsFromNames(names))}
folder=Path(__file__).parent;env='wsl' if sys.platform=='linux' else 'windows'
(folder/(env+'-test-inventory.json')).write_text(json.dumps(list(unique),indent=2))
with (folder/(env+'-regression.txt')).open('w') as log:
 result=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.TestSuite(unique.values()))
print(env,len(unique),'PASS' if result.wasSuccessful() else 'FAIL')
sys.exit(not result.wasSuccessful())
