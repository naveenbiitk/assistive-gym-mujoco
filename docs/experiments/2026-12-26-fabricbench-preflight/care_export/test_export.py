"""Schema and actual capture integration checks. Set CARE_DATASET to run local dataset checks."""
import io
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest

import numpy as np
from PIL import Image
from schema import *
from reader import CareDataset,decode_image

class SchemaTests(unittest.TestCase):
    def test_no_fabricated_piper_shape(self):
        self.assertEqual((STATE_SIZE,ACTION_SIZE),(38,7))
        self.assertEqual(len(set(k for k,*_ in STATE_FIELDS)),38)
        self.assertEqual(canonical_features(False)['observation.state']['shape'],(38,))
        self.assertEqual(canonical_features(True)['observation.state']['shape'],(41,))
        self.assertEqual(canonical_features()['action']['shape'],(7,))
        self.assertEqual(canonical_features()['observation.images.overhead']['shape'],(256,256,3))

    def test_actions_fail_closed(self):
        self.assertEqual(valid_action([0]*6+[-1]).dtype,np.float32)
        for action in [[],[0]*14,[0]*7,[1.1]*6+[-1],[0]*5+[float('nan'),-1],['0']*6+['1']]:
            with self.assertRaises(ValueError):valid_action(action)

    def test_camera_contract(self):
        a=np.zeros((256,256,3),np.uint8);a[0,0]=[200,100,50]
        b=io.BytesIO();Image.fromarray(a).save(b,'PNG');np.testing.assert_array_equal(decode_image(b.getvalue()),a)
        b=io.BytesIO();Image.fromarray(a[:20]).save(b,'PNG')
        with self.assertRaises(ValueError):decode_image(b.getvalue())
        b=io.BytesIO();Image.fromarray(a).save(b,'JPEG')
        with self.assertRaises(ValueError):decode_image(b.getvalue())


@unittest.skipUnless(os.environ.get('CARE_DATASET'),'set CARE_DATASET to actual local capture')
class CaptureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source=Path(os.environ['CARE_DATASET']);cls.data=CareDataset(cls.source)
        cls.force_data=CareDataset(cls.source,with_grip_force=True,validate_images=False)

    def test_all_rgb_and_actions(self):
        d=self.data
        self.assertEqual(len(d.ranges),2)
        for start,stop in d.ranges:
            first=d.frame(start);last=d.frame(stop-1,chw=True)
            self.assertEqual(set(first),{'observation.state','action','task',*CAMERAS})
            self.assertEqual(first['observation.state'].shape,(38,));self.assertEqual(first['action'][6],-1)
            self.assertEqual(last['action'][6],1)
            for c in CAMERAS:
                self.assertEqual(first[c].shape,(256,256,3));self.assertEqual(last[c].shape,(3,256,256))
                self.assertEqual(last[c].dtype,np.float32);self.assertTrue(0<=last[c].min()<=last[c].max()<=1)
            self.assertTrue(d.manifest['episodes'][d.frames[start]['episode_index']]['native_outcome']['success_10n'])

    def test_force_ablation_only_grip(self):
        d,fd=self.data,self.force_data
        for start,stop in d.ranges:
            for k in (start,start+1,stop-1):
                a,b=d.frame(k),fd.frame(k);self.assertEqual(set(a),set(b))
                np.testing.assert_array_equal(a['observation.state'],b['observation.state'][:38]);self.assertEqual(b['observation.state'].shape,(41,))
                self.assertEqual(b['observation.state'][-1],float(k!=start))
                for key in CAMERAS:np.testing.assert_array_equal(a[key],b[key])
                np.testing.assert_array_equal(a['action'],b['action'])
                np.testing.assert_array_equal(b['observation.state'][-3:-1],np.array([fd.pre[k]['hand0_grip_n'],fd.pre[k]['hand1_grip_n']],np.float32))

    def test_chunk_never_crosses_episode(self):
        for start,stop in self.data.ranges:
            act,mask=self.data.chunk(stop-2,6)
            np.testing.assert_array_equal(act[0],self.data.frame(stop-2)['action'])
            self.assertEqual(mask.tolist(),[False,False,True,True,True,True]);self.assertTrue(np.all(act[1:,6]==1))
            np.testing.assert_array_equal(act[1:],np.repeat(act[1:2],5,axis=0))

    def test_manifest_fails_on_tamper(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Path(tmp);m=json.loads((self.source/'manifest.json').read_text());m['episodes'][0]['seed']=500000
            (t/'manifest.json').write_text(json.dumps(m))
            with self.assertRaises(ValueError):CareDataset(t)
            # Hash mismatch detected before trying to decode Parquet.
            m=json.loads((self.source/'manifest.json').read_text());(t/'manifest.json').write_text(json.dumps(m))
            folder=t/'episode-000';folder.mkdir();orig=self.source/'episode-000'/'frames.parquet'
            copy=folder/'frames.parquet';shutil.copyfile(orig,copy)
            with copy.open('r+b') as f:f.write(b'xxxx')
            with self.assertRaisesRegex(ValueError,'modified dataset table'):CareDataset(t)

if __name__=='__main__':unittest.main()
