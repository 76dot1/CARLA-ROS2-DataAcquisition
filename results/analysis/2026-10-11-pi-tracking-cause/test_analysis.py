import unittest
from analyze import attribution,trace,read,HERE,ROOT,Controller,ego,target

class AnalysisTests(unittest.TestCase):
    def test_clipped_zoh_partition(self):
        rows=[dict(relative_s=0.,gt_kmh=22.,sensor_kmh=21.,gt_accel_before_mps2=1.),
              dict(relative_s=.7,gt_kmh=18.,sensor_kmh=19.,gt_accel_before_mps2=-1.),
              dict(relative_s=1.4,gt_kmh=20.,sensor_kmh=20.,gt_accel_before_mps2=1.)]
        out=attribution(rows,.2,1.,'sensor_kmh')
        self.assertAlmostEqual(out['duration_s'],.8)
        self.assertAlmostEqual(out['mae_kmh'],1.)
        self.assertAlmostEqual(out['rmse_kmh'],1.)
        self.assertAlmostEqual(out['bins']['above_accelerating']['duration_s'],.5)
        self.assertAlmostEqual(out['bins']['below_decelerating']['duration_s'],.3)

    def test_rms_uses_square_contributions(self):
        rows=[dict(relative_s=0.,gt_kmh=23.,sensor_kmh=23.,gt_accel_before_mps2=1.),
              dict(relative_s=1.,gt_kmh=19.,sensor_kmh=19.,gt_accel_before_mps2=-1.),
              dict(relative_s=2.,gt_kmh=20.,sensor_kmh=20.,gt_accel_before_mps2=1.)]
        out=attribution(rows,0.,2.,'gt_kmh')
        self.assertEqual(out['mae_kmh'],2.)
        self.assertAlmostEqual(out['rmse_kmh'],5**.5)

    def test_stored_integral_not_trial_integral_on_saturation(self):
        row=read(HERE/'summary.json')['candidate']['switches'][0]['current']
        import json
        r=json.loads((ROOT/'results/m3/m3pi-20261011-straight-candidate-05/control.jsonl').read_text().splitlines()[4])
        c=Controller();cmd,t=trace(c,r)
        self.assertGreater(t['effort'],1.)
        self.assertEqual(t['i_before'],0.)
        self.assertGreater(t['i_used'],0.)
        self.assertEqual(t['i_after'],0.)
        self.assertEqual(cmd.throttle,1.)

    def test_actual_reconstruction_and_metrics_gate(self):
        checks=read(HERE/'checks.json')
        self.assertEqual(checks['commands_reconstructed'],1119)
        self.assertEqual(checks['command_mismatches'],0)
        self.assertTrue(checks['frozen_metrics_exact_match'])
        self.assertTrue(checks['initial_90_rows_equal'])
        self.assertEqual(checks['runtime_imports'],[])

    def test_five_meaningful_not_six_strict_switches(self):
        s=read(HERE/'summary.json')['candidate']
        self.assertEqual(len(s['switches']),5)
        self.assertEqual(s['metrics']['windows']['temporal']['strict_switches']['count'],6)
        self.assertAlmostEqual(s['first_reacceleration_after_release']['relative_s'],4.95,places=5)
        self.assertLess(s['first_reacceleration_after_release']['throttle'],.01)

    def test_eight_partition_conservation(self):
        s=read(HERE/'summary.json')
        for run in s.values():
            for win in ['spatial','temporal']:
                for source in ['gt','sensor']:
                    a=run['attribution'][win][source];m=run['metrics']['windows'][win]['tracking_after_gt_reach'][source]
                    self.assertAlmostEqual(sum(x['duration_s'] for x in a['bins'].values()),a['duration_s'],places=10)
                    self.assertAlmostEqual(a['mae_kmh'],m['mae_kmh'],places=12)
                    self.assertAlmostEqual(a['rmse_kmh'],m['rmse_kmh'],places=12)

if __name__=='__main__':unittest.main(verbosity=2)
