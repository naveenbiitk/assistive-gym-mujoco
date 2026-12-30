import unittest
import numpy as np
from adapter import *
def stats():
    out={}
    for k in (STATE,ACTION,*CAMERAS):
        shape=(3,1,1) if k in CAMERAS else (14,)
        for n,val in (("mean",0.25),("std",0.5),("min",0),("max",1)):
            out[k+"."+n]=np.full(shape,val,np.float32)
    return out
class Tests(unittest.TestCase):
    def setUp(self):
        self.a=Adapter(stats(),stats())
        self.images={k:np.zeros((H,W,3),np.uint8) for k in CAMERAS}
        self.q=np.full(14,.25,np.float32)
    def test_names_and_rgb_and_shape(self):
        self.images[CAMERAS[0]][0,0,:]=[255,0,128]
        x=self.a.encode(self.q,self.images,NAMES)
        self.assertEqual(tuple(x), (STATE,*CAMERAS))
        self.assertEqual(x[CAMERAS[0]].shape,(1,3,H,W))
        np.testing.assert_allclose(x[CAMERAS[0]][0,:,0,0],[(1-.25)/.5,-.5,(128/255-.25)/.5],rtol=1e-5)
        np.testing.assert_allclose(x[STATE],0)
    def test_state_mismatch(self):
        for q,n in ((self.q,NAMES[::-1]),(self.q[:13],NAMES),(np.full(14,np.nan),NAMES)):
            with self.assertRaises(ValueError): self.a.encode(q,self.images,n)
    def test_camera_mismatch(self):
        for images in ({CAMERAS[0]:self.images[CAMERAS[0]]},
                       {**self.images,CAMERAS[0]:self.images[CAMERAS[0]].astype(np.float32)},
                       {**self.images,CAMERAS[0]:self.images[CAMERAS[0]].transpose(2,0,1)}):
            with self.assertRaises(ValueError): self.a.encode(self.q,images,NAMES)
    def test_decode_and_audit_no_execution(self):
        x=self.a.decode(np.ones((1,CHUNK,14),np.float32))
        np.testing.assert_allclose(x,.75)
        self.assertFalse(self.a.audit(x)["execution_authorized"])
        x[0,6]=1.1
        self.assertEqual(self.a.audit(x)["gripper_samples_outside_0_1"],1)
    def test_invalid_chunk(self):
        for x in (np.zeros((1,CHUNK,13)),np.zeros((CHUNK,14)),np.full((1,CHUNK,14),np.nan),np.zeros((1,CHUNK,14),int)):
            with self.assertRaises(ValueError):self.a.decode(x)
    def test_invalid_stats(self):
        s=stats();s[STATE+".std"][0]=0
        with self.assertRaises(ValueError):Adapter(s,s)
if __name__=="__main__":unittest.main()
