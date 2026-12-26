"""Independent read-only recount of actual physical and observation records."""
import gzip
import hashlib
import json
from pathlib import Path
import unittest

from score import summarize

P=Path(__file__).parent

class PhysicalEvidence(unittest.TestCase):
    def test_strict_gate_and_counts(self):
        f=P/'rows.jsonl.gz'
        self.assertEqual(hashlib.sha256(f.read_bytes()).hexdigest(),(P/'rows-sha256.txt').read_text().split()[0])
        with gzip.open(f,'rt') as g:rows=list(map(json.loads,g))
        s=summarize(rows)
        self.assertEqual(s,json.loads((P/'summary.json').read_text()))
        self.assertTrue(s['comparator_valid'])
        self.assertFalse(s['bridge_gate_pass'])
        self.assertEqual([s['methods'][m]['strict_retained10'] for m in ('native_script','bounded_teacher','fixed_path','no_motion')],[10,5,2,0])
        self.assertEqual([s['methods'][m]['strict_retained15'] for m in ('native_script','bounded_teacher','fixed_path','no_motion')],[10,6,6,0])
        self.assertTrue(all(not r['error'] and r['final']['active_grab_constraints']==0 for r in rows))
        self.assertTrue(all(r['stop_reason']=='path_complete' for r in rows if r['method']=='bounded_teacher'))

    def test_actual_camera_envelopes(self):
        d=P/'camera_samples';c=json.loads((d/'envelopes.json').read_text())
        self.assertEqual(c['errors'],[])
        self.assertEqual(len(c['observations']),10)
        base={'task','decision_step','hand_tip_xyz_m','last_action','camera_files','camera_sha256'}
        for row in c['observations']:
            o=row['observation']
            self.assertEqual(set(o),base|({'gripper_reaction_force_n'} if row['force_visible'] else set()))
            self.assertEqual(len(o['camera_files']),2)
            for f,h in zip(o['camera_files'],o['camera_sha256']):
                self.assertEqual(hashlib.sha256((d/f).read_bytes()).hexdigest(),h)

if __name__=='__main__':unittest.main()
