"""Small offline tests; no source data needed."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

import replay
from summarize import summarize


class PreflightTests(unittest.TestCase):
    def test_parser_preserves_force_and_normalizes_time_displacement(self):
        with TemporaryDirectory() as d:
            path=Path(d)/'trace.txt'
            path.write_text('1 2 -3 4 -5\n1.01 2.001 -6 7 -8\n')
            a=replay.load_trace(path)
            np.testing.assert_allclose(a, [[0,0,-3,4,-5],[.01,.001,-6,7,-8]])
            path.write_text('1 2 -3 4 -5\n1 2.001 -6 7 -8\n')
            with self.assertRaises(ValueError): replay.load_trace(path)

    def test_variants_do_not_mutate_canonical_sleeve(self):
        self.assertEqual(replay.Sleeve.FRICTION,.39)
        os.environ['ASSISTIVE_FRICTION']='true'
        sleeve,sim,holds,_,_=replay.fixture('friction_high',False)
        self.assertEqual(replay.Sleeve.FRICTION,.39)
        self.assertAlmostEqual(sim.model.flex_friction[sleeve.flex_id,0],.65)
        self.assertEqual(sim.model.opt.impratio,100.)
        self.assertEqual(len(holds),3)
        self.assertEqual(len(sleeve.vertices),108)

    def test_gate_is_per_single_variant_not_pooled(self):
        rs=[]
        for n in range(13):
            for v,p in [('a',8 if n<6 else 1),('b',8 if n>=6 else 1)]:
                rs.append(dict(variant=v,trace=str(n),error='',warnings=0,pull_peak_n=p,
                               real_pull_peak_n=10,pull_rmse_n=2,real_vertical_peak_n=.8,
                               vertical_peak_n=.5,vertical_rmse_n=.3,skin_peak_n=.9,runtime_s=1))
        s=summarize(rs)
        self.assertFalse(s['a']['gate_pass']);self.assertTrue(s['b']['gate_pass'])
        rs[-1]['error']='bad'; self.assertFalse(summarize(rs)['b']['gate_pass'])
        with self.assertRaises(ValueError): summarize(rs[:-1])


if __name__=='__main__': unittest.main()
