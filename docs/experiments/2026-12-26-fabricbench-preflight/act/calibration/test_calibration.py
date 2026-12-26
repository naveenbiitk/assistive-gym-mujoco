import copy, unittest
import numpy as np
from calibration import *
def fixture(kind="synthetic_fixture"):
    channels=[]
    for i,name in enumerate(NAMES):
        isg=i in GRIPPERS
        scale=.07 if isg else (-1. if i==2 else 1.)
        channels.append(Channel(name,"target/"+name,"normalized_open_fraction" if isg else "rad",
                                "m" if isg else "rad",scale,0. if isg else -2.,.07 if isg else 2.,
                                2.,5.,.8 if isg else .5,.001))
    def pack(steps):
        x=np.asarray(steps)[:,None]*np.ones((1,14));x[:,GRIPPERS]=(x[:,GRIPPERS]+1)/2
        y=x*np.array([c.expected_scale for c in channels]);return x,y
    st,tt=pack(np.linspace(-1,1,10)); sh,th=pack([-.75,-.25,.25,.75])
    t=np.arange(10)*.04;h=1+np.arange(4)*.04
    e={"kind":kind,"source_model_revision":MODEL_REV,"target_model_sha256":"a"*64,
       "kinematic_equivalence_reference":"test fixture, not actual robot","unit_and_zero_reference":"test fixture",
       "measurement_provenance":"synthetic test data to exercise branch","reviewer":"test harness"}
    return channels,st,tt,sh,th,e,np.stack([t,t],axis=1),np.stack([h,h],axis=1)
class CalibrationTests(unittest.TestCase):
    def test_identity_affine_negative_sign_and_gripper(self):
        m=fit_manifest(*fixture())
        self.assertTrue(m["numerical_pass"])
        np.testing.assert_allclose([f["scale"] for f in m["fits"]],[c.expected_scale for c in fixture()[0]],atol=1e-12)
        self.assertFalse(m["ready_for_offline_review"])
        self.assertFalse(m["execution_authorized"])
        q=np.zeros(14);q[GRIPPERS]=.5
        self.assertEqual(propose(np.tile(q,(100,1)),q,m)["status"],"rejected_unverified_calibration")
    def test_degenerate_and_holdout_failure(self):
        f=list(fixture()); f[1]=f[1].copy();f[1][:,0]=.2
        with self.assertRaises(ValueError):fit_manifest(*f)
        f=list(fixture());f[4]=f[4].copy();f[4][0,0]+=.03
        self.assertFalse(fit_manifest(*f)["numerical_pass"])
    def test_unpaired_time_and_unknown_units(self):
        f=list(fixture());f[6]=f[6].copy();f[6][:,1]+=.05
        with self.assertRaises(ValueError):fit_manifest(*f)
        f=list(fixture());f[0]=f[0].copy()
        from dataclasses import replace
        f[0][0]=replace(f[0][0],source_unit="unknown")
        with self.assertRaises(ValueError):fit_manifest(*f)
    def test_hypothetical_review_interface_and_stale_reject(self):
        # Mock measurements exercise protocol branches only, not evidence of actual mapping.
        m=fit_manifest(*fixture("paired_independent_measurements"))
        q=np.zeros(14);q[GRIPPERS]=.5
        y=q*np.array([c.expected_scale for c in fixture()[0]])
        a=np.tile(q,(100,1))
        self.assertEqual(propose(a,q,m,y,np.zeros(14))["status"],"rejected_missing_timestamp")
        self.assertEqual(propose(a,q,m,y,np.zeros(14),0,.2,.2)["status"],"rejected_stale_or_unpaired_state")
        r=propose(a,q,m,y,np.zeros(14),0,0,0)
        self.assertTrue(r["ready_for_offline_review"]);self.assertFalse(r["execution_authorized"])
        result=approve_offline_review(r,r["proposal_sha256"])
        self.assertTrue(result["offline_review_confirmed"]);self.assertFalse(result["execution_authorized"])
        with self.assertRaises(ValueError):approve_offline_review(r,"fake")
        bad=a.copy();bad[1,0]=1.
        self.assertEqual(propose(bad,q,m,y,np.zeros(14),0,0,0)["status"],"rejected_target_limit_or_extrapolation")
        m["fits"][0]["scale"]=0
        with self.assertRaises(ValueError):propose(a,q,m,y,np.zeros(14),0,0,0)
    def test_source_and_reference_screen_not_authorization(self):
        q=np.zeros(14); q[GRIPPERS]=.5; a=np.tile(q,(100,1)); a[3,6]=1.01
        r=source_audit(a,q,np.full(14,-1),np.ones(14),np.ones(14))
        self.assertEqual(r["source_gripper_position_rejected_steps"],1)
        self.assertFalse(r["execution_authorized"])
        s=np.ones(14);lo=np.full(14,-2);hi=np.full(14,2);v=np.ones(14);acc=np.ones(14)
        self.assertGreater(reference_screen(a,q,s,lo,hi,v,acc)["combined_conditionally_rejected_steps"],0)
        self.assertEqual(propose(a,q,None)["status"],"rejected_missing_calibration_manifest")
if __name__=="__main__":unittest.main()
