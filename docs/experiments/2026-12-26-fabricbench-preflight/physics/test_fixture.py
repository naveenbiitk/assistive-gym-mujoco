"""Fast structural and native-step checks; full trial evidence in evaluation.json."""
import unittest
import numpy as np
import mujoco
import fixture as f


class FixtureTests(unittest.TestCase):
    def test_freeze_and_pair_design(self):
        f.verify_freeze("v3")
        self.assertEqual(len(f.PLACEMENTS),10)
        self.assertEqual(len({x[0] for x in f.PLACEMENTS}),10)
        self.assertEqual(f.GATES["lift_m"],.10)

    def test_models_share_material_and_initial_geometry(self):
        p=f.PROFILES["v3"]
        a,b,ga=f.build(p,f.PLACEMENTS[1],"pinch")
        c,d,gc=f.build(p,f.PLACEMENTS[1],"attach")
        self.assertEqual(a.nflex,1)
        self.assertEqual(c.nflex,1)
        self.assertEqual(a.nq,c.nq)
        self.assertEqual(a.nv,c.nv)
        self.assertEqual(a.neq+6,c.neq)
        np.testing.assert_array_equal(ga,gc)
        np.testing.assert_allclose(b.flexvert_xpos,d.flexvert_xpos,rtol=0,atol=1e-10)
        np.testing.assert_allclose(a.body_mass,c.body_mass,rtol=0,atol=1e-10)
        self.assertEqual(a.opt.cone,c.opt.cone)
        self.assertEqual(a.opt.impratio,c.opt.impratio)
        self.assertTrue(all(not d.eq_active[c.equality(f"attach{i}_{j}").id] for i in range(2) for j in range(3)))
        for mode,m in (("pinch",a),("attach",c)):
            for i in range(2):
                for side in ("lo","hi"):
                    geom=m.geom(f"pad_{side}{i}")
                    compatible=bool(int(geom.contype[0]) & int(m.flex_conaffinity[0]) or int(geom.conaffinity[0]) & int(m.flex_contype[0]))
                    self.assertEqual(compatible,mode=="pinch")

    def test_native_mj_step_finite(self):
        m,d,_=f.build(f.PROFILES["v3"],f.PLACEMENTS[0],"pinch")
        n0=np.array([w.number for w in d.warning])
        for _ in range(16):
            f.init_ctrl(m,d,f.PROFILES["v3"],0,0)
            mujoco.mj_step(m,d)
        self.assertAlmostEqual(d.time,16*f.DT,places=9)
        self.assertTrue(np.isfinite(d.qpos).all())
        np.testing.assert_array_equal([w.number for w in d.warning],n0)
        n,mag,pen,tab,ct,cf,pp=f.contacts(m,d)
        self.assertTrue(np.isfinite(mag).all())
        self.assertTrue(np.all(mag>=n-1e-10))
        self.assertEqual(m.nu,12)  # 2*(two jaws, three carriage slides, bottom tilt)
        self.assertTrue(np.all(m.actuator_forcelimited))

    def test_both_modes_have_finite_actuator_limits(self):
        for mode in ("pinch","attach"):
            m,d,_=f.build(f.PROFILES["v3"],f.PLACEMENTS[-1],mode)
            self.assertTrue(np.all(m.actuator_forcelimited))
            self.assertTrue(np.all(m.actuator_forcerange[:,1]>0))
            for i in range(2):
                # Finger actuator is force-limited, not a direct qpos change.
                self.assertAlmostEqual(m.actuator(f"servo_lo{i}").forcerange[1],12.0)
                self.assertAlmostEqual(m.actuator(f"servo_tilt{i}").forcerange[1],2.0)


if __name__=="__main__":
    unittest.main()
