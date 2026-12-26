import unittest
import numpy as np
import preflight as p


class Tests(unittest.TestCase):
    def test_development_seeds_only(self):
        self.assertEqual(p.SEEDS, {"blanket":441003,"towel":441004})
        for seed in p.SEEDS.values():
            self.assertFalse(500000<=seed<=500299 or 620000<=seed<=620299)

    def test_coincident_pairs_not_same_geom_only(self):
        k=(21,-1,-1,0,-1,2,-1,4)
        other=(21,-1,-1,0,-1,3,-1,5)
        r=(k,np.zeros(3),np.array([1,0,0]),1.0)
        same=(k,np.array([1e-7,0,0]),np.array([1,0,0]),2.0)
        spatially_distinct=(k,np.array([0.01,0,0]),np.array([1,0,0]),1.0)
        neighboring=(other,np.zeros(3),np.array([1,0,0]),1.0)
        rows=[r,same,spatially_distinct,neighboring]
        self.assertEqual(p.duplicate_pairs(rows),[(0,1)])
        self.assertEqual(set(p.duplicate_pairs(rows,False)),{(0,1),(0,3),(1,3)})

    def test_warp_device_input_and_overflow_kernels_on_cpu(self):
        # CUDA entry point will use these same kernels; CPU test is NOT CUDA.
        from pathlib import Path
        import tempfile
        import os
        with tempfile.TemporaryDirectory() as tmp:
            wp,mjw,d,ref,controls,guard=p.warp_setup(Path(os.environ.get("WARP_TEST_CACHE",tmp)),"cpu")
            u=wp.array(np.array([[.5,1.0],[2.0,3.0]],dtype=np.float32))
            e=wp.array(np.array([[False,True],[True,False]],dtype=bool))
            ctrl=wp.zeros((2,2),dtype=wp.float32)
            active=wp.zeros((2,2),dtype=wp.bool)
            wp.launch(controls,dim=(2,2),inputs=[1,2,2,u,e],outputs=[ctrl,active])
            np.testing.assert_allclose(ctrl.numpy(),[[2,3],[2,3]])
            np.testing.assert_array_equal(active.numpy(),[[True,False],[True,False]])
            flags=wp.zeros(2,dtype=wp.int32);largest=wp.zeros(2,dtype=wp.int32)
            wp.launch(guard,dim=2,inputs=[wp.array([0,2],dtype=wp.int32),wp.array([30,60],dtype=wp.int32),
                      wp.array([47],dtype=wp.int32),50,55],outputs=[flags,largest])
            np.testing.assert_array_equal(flags.numpy(),[0,1])
            np.testing.assert_array_equal(largest.numpy(),[60,47])
            # A later clean step must not erase an earlier overflow.
            wp.launch(guard,dim=2,inputs=[wp.array([0,0],dtype=wp.int32),wp.array([20,20],dtype=wp.int32),
                      wp.array([2],dtype=wp.int32),50,55],outputs=[flags,largest])
            np.testing.assert_array_equal(flags.numpy(),[0,1])
            np.testing.assert_array_equal(largest.numpy(),[60,47])


if __name__=="__main__":
    unittest.main()
