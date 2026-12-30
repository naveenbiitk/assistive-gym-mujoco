import csv
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
import numpy as np
import fixture as f
from grip_monitor import GripMonitor,GripSpec
import material_calibrator as c

class ToolTests(unittest.TestCase):
    def test_synthetic_csv_reproduces_coupon_estimates(self):
        data=json.loads(Path("calibration_results.json").read_text())
        r=c.estimate_csv("calibration_trace.csv.gz")
        self.assertEqual(data["source_kind"],"synthetic_native_mujoco_known_weights")
        self.assertEqual(r["valid"],6)
        self.assertEqual(r["expected"],6)
        self.assertEqual(data["code_sha256"],hashlib.sha256(Path(c.__file__).read_bytes()).hexdigest())
        for x,y in zip(data["rows"],r["estimates"]):
            self.assertAlmostEqual(x["estimated_mu"],y["mu_estimate"],places=12)
            self.assertAlmostEqual(x["measured_gap_m"],y["loaded_gap_m"],places=12)

    def test_bad_csv_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"bad.csv";p.write_text("trial,pull_N\n1,1\n")
            with self.assertRaises(ValueError):c.estimate_csv(p)

    def test_unconfirmed_grasp_reference_rejected(self):
        m,d,ids=f.build(f.PROFILES["v3"],f.PLACEMENTS[0],"pinch")
        o=GripMonitor(m,GripSpec(("pad_lo0","pad_hi0"),"sheet","carriage0",tuple(map(int,ids[0]))))
        row=o.observe(d)
        self.assertFalse(row["bilateral_confirmed"])
        self.assertIsNone(row["slip_m"])
        with self.assertRaises(RuntimeError):o.latch_reference()

    def test_invalid_flex_or_identical_pad_rejected(self):
        m,d,ids=f.build(f.PROFILES["v3"],f.PLACEMENTS[0],"pinch")
        with self.assertRaises(ValueError):
            GripMonitor(m,GripSpec(("pad_lo0","pad_lo0"),"sheet","carriage0",tuple(map(int,ids[0]))))
        with self.assertRaises(ValueError):
            GripMonitor(m,GripSpec(("pad_lo0","pad_hi0"),"missing","carriage0",tuple(map(int,ids[0]))))
        with self.assertRaises(ValueError):
            GripMonitor(m,GripSpec(("pad_lo0","pad_hi0"),"sheet","carriage0",(9999,)))

if __name__=="__main__":unittest.main()
