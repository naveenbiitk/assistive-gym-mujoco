import unittest,numpy as np
from transfer import feature_blocks,ridge,metrics,evaluate_gate
class TransferTests(unittest.TestCase):
    def test_training_statistics_only(self):
        x=np.array([[0.,4.,1.],[1.,4.,3.],[2.,4.,5.]])
        a,b,n=feature_blocks(x,np.array([[100.,999.,11.]]))
        self.assertEqual(n,2);np.testing.assert_allclose(a.mean(0),0,atol=1e-12)
        self.assertGreater(b[0,0],50)
    def test_ridge_intercept(self):
        x=np.arange(6).reshape(3,2)
        y=np.tile(np.array([.3,.2,-1.]),(3,1))
        a,b=ridge(x,y,x)
        np.testing.assert_allclose(a,y);np.testing.assert_allclose(b,y)
    def test_release_and_bounds_metrics_fail_closed(self):
        target=np.zeros((3,7));target[:,-1]=[-1,-1,1]
        p=target.copy();p[0,0]=1.01;p[0,-1]=1
        r=metrics(p,target)
        self.assertEqual(r["continuous_raw_out_of_range_coordinates"],1)
        self.assertEqual(r["premature_releases"],1)
        self.assertFalse(r["exact_release_schedule"])
        self.assertFalse(r["execution_authorized"])
        gate=evaluate_gate({"state_act_visual":r,"state_only":r,"teacher_mean":r})
        self.assertFalse(gate["pass"])
if __name__=="__main__":unittest.main()
