"""Verify machine-readable captured results; no additional simulation."""
import gzip
import json
from pathlib import Path
import unittest

ROOT=Path(__file__).parent

class Evidence(unittest.TestCase):
    def test_matched_baseline_and_failed_mount(self):
        data=[json.loads((ROOT/a/'results.json').read_text()) for a in ('attempt_v1','attempt_v2')]
        self.assertEqual(data[0]['baseline'],data[1]['baseline'])
        for r in data:
            self.assertEqual(r['seed'],441000)
            self.assertEqual(r['stage_match']['cloth_vertices'],104)
            self.assertEqual(r['stage_match']['wrist_equalities_initial'],[False,False])
            self.assertEqual(r['stage_match']['initial_cloth_max_m'],0)
            self.assertEqual(r['stage_match']['initial_tip_max_m'],0)
            self.assertEqual(r['stage_match']['initial_human_geom_max_m'],0)
            self.assertTrue(r['baseline']['combined_good_10'])
            self.assertEqual(r['baseline']['cover_min'],1.0)
            self.assertGreater(-r['physical']['own_stock_min_distance_m'],r['gates']['pen_m'])
            self.assertEqual(r['physical']['abort']['stage'],'initial')
            self.assertFalse(r['physical']['strict_physical_good_10'])
            self.assertFalse(r['physical']['strict_physical_good_15'])
            self.assertFalse(r['physical']['confirmed'])
            self.assertFalse(r['physical']['transfer_complete'])
        self.assertEqual(data[1]['physical']['steps'],0)
        self.assertEqual(data[1]['physical']['accepted_samples'],0)

    def test_unmeasured_fields_and_actual_frame_count(self):
        summary=json.loads((ROOT/'measurement_summary.json').read_text())
        for name,r in summary.items():
            with gzip.open(ROOT/name/'contact_trace.jsonl.gz','rt') as f:
                self.assertEqual(f.read(),'')
            self.assertEqual(r['accepted_physics_contact_samples'],0)
            self.assertIsNone(r['physical_combined_person_peak_N'])
            self.assertIsNone(r['physical_retained_coverage'])
            self.assertIsNone(r['physical_slip_m'])
            frames=json.loads((ROOT/name/'physical.frames.json').read_text())
            self.assertEqual(len(frames),2)
            self.assertEqual(frames[0]['phase'],'initial')
            self.assertIn('FAILED',frames[-1]['phase'])

if __name__=='__main__':unittest.main()
