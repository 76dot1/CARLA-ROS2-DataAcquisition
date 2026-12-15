import sys,json,unittest
from pathlib import Path
sys.path[:0]=['src','tests']
names=['test_m3_combined_red.RedTests','test_m3_combined_runner.RunnerBoundaryTests',
 'test_m3_combined.CombinedTests','test_m3_signal_control.SignalControlTests',
 'test_m3_signal_natural.NaturalTests','test_m3_sensor_lead.SensorLeadTests',
 'test_m3_sensor_lead.MinimumSupportTests','test_m3_follow.FollowTests','test_m3_follow.FollowRunnerTests']
suite=unittest.defaultTestLoader.loadTestsFromNames(names)
def flat(s):
 for x in s:
  if isinstance(x,unittest.TestSuite):yield from flat(x)
  else:yield x
tests={t.id():t for t in flat(suite)}
folder=Path(__file__).parent
env='wsl' if sys.platform=='linux' else 'windows'
(folder/(env+'-test-inventory.json')).write_text(json.dumps(list(tests),indent=2))
with (folder/(env+'-core-tests.txt')).open('w') as log:
 result=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.TestSuite(tests.values()))
print(env,len(tests),'PASS' if result.wasSuccessful() else 'FAIL')
sys.exit(not result.wasSuccessful())
