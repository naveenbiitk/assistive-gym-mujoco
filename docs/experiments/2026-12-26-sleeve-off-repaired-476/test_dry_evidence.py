import gzip
import json
import math
from pathlib import Path
import unittest

ROOT=Path(__file__).parent
P=ROOT/'dry_evidence'
PEOPLE={421004,*range(421006,421015)}

class DryEvidence(unittest.TestCase):
    def test_paths_and_matched_start(self):
        prep={r['person']:r for r in json.loads((P/'prep.json').read_text())}
        self.assertEqual(set(prep),PEOPLE)
        for attempt in (1,2):
            with gzip.open(P/f'dry-{attempt}.jsonl.gz','rt') as f:rows=list(map(json.loads,f))
            self.assertEqual({r['person'] for r in rows},PEOPLE)
            self.assertEqual(len(rows),10)
            for r in rows:
                self.assertEqual(r['start_digest'],prep[r['person']]['digest'])
                self.assertEqual(r['dry_sim_seconds_advanced'],0.)
                self.assertLessEqual(r['orders'],59)
                self.assertEqual(len(r['trace']),r['orders'])
                self.assertTrue(all(math.hypot(*a['action']['delta_cm'])<=6+1e-10 for a in r['trace']))
            self.assertEqual(sum(r['pass_path'] for r in rows),9 if attempt==1 else 10)

if __name__=='__main__':unittest.main()
