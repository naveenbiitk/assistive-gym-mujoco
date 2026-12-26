import json
import math
import os
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import numpy as np
from bridge import Action,SharedGrasp,Pilot,observation,MAX_ACTIVE,BudgetReached
if os.environ.get("SLEEVE476_BASE"):
    sys.path.insert(0,os.environ["SLEEVE476_BASE"])


class FakeSleeve:
    N_AROUND=4
    def __init__(self):
        self.events=[]
        self.grab_eq={k:k for k in range(8)}
        self.p=np.array([[.03,0,0],[.04,0,0],[.05,0,0],[.06,0,0],
                         [.12,0,0],[.13,0,0],[.14,0,0],[.15,0,0]])
    def edge_points(self):return list(range(8))
    def positions(self):return self.p.copy()
    def release(self):self.events.append("release_shoulder")
    def hold(self,points,gripper):self.events.append(("hold",list(points)))
    def let_go(self):self.events.append("open")


def scene():
    return SimpleNamespace(ee_site=0,action_robot_len=3,sleeve=FakeSleeve(),person=421004,
                           sim=SimpleNamespace(data=SimpleNamespace(site_xpos=np.zeros((1,3)),time=0.)))


class BridgeTest(unittest.TestCase):
    def test_norm_and_schema(self):
        a=Action.toward([0.,0.,0.],[1.,1.,1.],"closed")
        self.assertAlmostEqual(math.hypot(*a.delta_cm),6.)
        self.assertEqual(Action.from_json(a.to_json()),a)
        for val in [[6.,6.,0.],[float("nan"),0.,0.],[True,0,0.],["6",0.,0.],[0.,0.]]:
            with self.assertRaises(ValueError):Action.from_json(json.dumps({"delta_cm":val,"fingers":"open"}))
        for val in ["close",True,None]:
            with self.assertRaises(ValueError):Action((0.,0.,0.),val)
        for raw in ['{"delta_cm":[0,0,0],"fingers":"open","fingers":"closed"}',
                    '{"delta_cm":[0,0,0],"fingers":"open","seed":421004}']:
            with self.assertRaises(ValueError):Action.from_json(raw)
    def test_shared_grasp_explicit(self):
        u=scene();h=SharedGrasp(u)
        self.assertEqual(u.sleeve.events,[])
        r=h.command("closed")
        self.assertTrue(r["acquired"]);self.assertEqual(h.held,[3,0,1]);self.assertEqual(len(u.sleeve.events),2)
        h.command("closed");self.assertEqual(len(u.sleeve.events),2)
        h.command("open");self.assertFalse(h.held);self.assertEqual(u.sleeve.events[-1],"open")
        u.sleeve.p+=1.
        self.assertFalse(h.command("closed")["acquired"])
        self.assertEqual(len(u.sleeve.events),3)
    def test_observation_positive_list(self):
        u=scene();a=Action((0.,0.,0.),"open")
        blind=json.loads(observation(u,0,a,[],None,False))
        self.assertEqual(set(blind),{"task","decision_step","hand_tip_xyz_m","last_action"})
        pics=json.loads(observation(u,0,a,[],[b"view0",b"view1"],False))
        self.assertEqual(set(pics)-set(blind),{"camera_jpeg_base64"})
        with patch("bridge.grip_reaction",return_value=np.array([1,2,3])):
            both=json.loads(observation(u,0,a,[],[b"view0",b"view1"],True))
        self.assertEqual(set(both)-set(pics),{"gripper_reaction_force_n"})
        self.assertEqual(both["gripper_reaction_force_n"],[1.,2.,3.])
    @unittest.skipUnless(os.environ.get("SLEEVE476_BASE"),"needs pinned native imports")
    def test_interpolated_target_not_reapplied(self):
        from tools.sleeve_off import run as off
        u=scene();t=SimpleNamespace(phase="reach")
        goals=[]
        def native(_u,_t,g):
            goals.append(g.copy());return np.zeros(3)
        def go(x):
            u.sim.data.time+=.1
            u.sim.data.site_xpos[0]+=np.array([.001,0,0])
        with patch.object(off,"toward",native):
            p=Pilot(u,t,go)
        with patch.object(p,"_sample_tick",return_value=None):
            p.apply(Action((6.,0.,0.),"open"))
        self.assertEqual(len(goals),10)
        for i,g in enumerate(goals,1):np.testing.assert_allclose(g,[.006*i,0,0])
        self.assertEqual(t.slow,.03)
        np.testing.assert_allclose(p.trace[0]["interpolated_goals_xyz_m"],goals)
        self.assertAlmostEqual(p.trace[0]["seconds"],1.)
        p.n=MAX_ACTIVE
        with self.assertRaises(BudgetReached):p.apply(Action((0.,0.,0.),"closed"))
        self.assertTrue(p.budget_reached)
        p.hold_after_release();self.assertEqual(p.n,MAX_ACTIVE+1)
        self.assertEqual(p.trace[-1]["action"]["fingers"],"open")


if __name__=="__main__":unittest.main()
