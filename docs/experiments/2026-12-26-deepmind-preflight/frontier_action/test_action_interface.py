import base64
import io
import json
from types import SimpleNamespace
import unittest
import numpy as np
from PIL import Image
from action_interface import (Action, FixedPilot, TeacherBridge, VisionPilot,
    no_motion_policy, public_observation, wait_or_release, MAX_STEPS)


class FakePictures:
    def __init__(self, scene): self.closed=False
    def take(self): return [np.zeros((256,256,3),np.uint8),np.full((256,256,3),255,np.uint8)]
    def close(self): self.closed=True


def scene():
    return SimpleNamespace(bases=[SimpleNamespace(tip=lambda:[-0.4,-1.,1.]),
                                  SimpleNamespace(tip=lambda:[0.4,-1.,1.])],
        grips=[1,2],sim=SimpleNamespace(data=SimpleNamespace(ne=6,
            efc_type=np.array([0]*6),efc_id=np.array([1,1,1,2,2,2]),efc_force=np.array([3.,4.,0.,0.,0.,6.]))),
        teacher_secret="not permitted",person=SimpleNamespace(seed=441000),area="private")


class TestAction(unittest.TestCase):
    def test_teacher_roundtrip(self):
        for a in ([0.2,-0.123,1.,-1.,0.7,-0.9,-1.],[0]*6+[1.]):
            b=Action.from_json(Action.from_teacher(a).to_json())
            np.testing.assert_allclose(b.to_native(),a,atol=1e-15,rtol=0)
    def test_rejects(self):
        base=json.loads(wait_or_release().to_json())
        for bad in [30.1,-30.1,"2",True,None,float("nan"),float("inf")]:
            x=json.loads(wait_or_release().to_json())
            x["hands"][0]["forward_cm_s"]=bad
            with self.assertRaises(ValueError):
                Action.from_json(json.dumps(x))
        for bad in [{"hands":[],"release":False},{**base,"extra":True},{**base,"release":0},
                    {**base,"hands":[{"forward_cm_s":0},base["hands"][1]]}]:
            with self.assertRaises(ValueError): Action.from_json(json.dumps(bad))
        with self.assertRaises(ValueError): Action.from_json('{"release":false,"release":true}')
    def test_observation(self):
        s=scene()
        a=json.loads(public_observation(s,FakePictures(s),wait_or_release(),0,False))
        b=json.loads(public_observation(s,FakePictures(s),wait_or_release(),0,True))
        self.assertEqual(set(a),{"task","control_step","hand_tip_xyz_m","last_action","camera_jpeg_base64"})
        self.assertEqual(set(b)-set(a),{"hand_pull_n"})
        self.assertEqual(b["hand_pull_n"],[5.,6.])
        self.assertIn("lower legs",a["task"])
        for k in a["camera_jpeg_base64"]:
            im=Image.open(io.BytesIO(base64.b64decode(k)))
            self.assertEqual(im.size,(256,256))
    def test_noop_and_horizon(self):
        s=scene()
        o=[]
        def policy(raw):
            o.append(json.loads(raw))
            return no_motion_policy(raw)
        p=VisionPilot(policy,False,FakePictures)
        for k in range(20):
            self.assertEqual(p(s,[1]*7),[0.]*6+[-1.])
        self.assertEqual(p(s,[1]*7),[0.]*6+[1.])
        self.assertEqual([x["control_step"] for x in o],[0,10,20])
        p.close()
        self.assertTrue(p.pictures.closed)
        p.n=MAX_STEPS
        self.assertEqual(p(s,None),[0.]*6+[1.])
        self.assertTrue(p.forced_release)
    def test_fail_closed(self):
        p=VisionPilot(lambda _:"{}",False,FakePictures)
        self.assertEqual(p(scene(),None),[0.]*6+[1.])
        self.assertTrue(p.invalid)
        p.close()
    def test_fixed_ignores_teacher(self):
        a,b=FixedPilot(),FixedPilot()
        for _ in range(121):
            self.assertEqual(a(None,[1]*7),b(None,[-1]*7))
        self.assertEqual(a(None,None),[0.]*6+[1.])
    def test_bridge_horizon(self):
        p=TeacherBridge()
        self.assertEqual(p(None,[0.]*6+[-1.]),[0.]*6+[-1.])
        p.n=MAX_STEPS
        self.assertEqual(p(None,[0.]*6+[-1.]),[0.]*6+[1.])
        self.assertTrue(p.forced_release)


if __name__=="__main__":unittest.main()
