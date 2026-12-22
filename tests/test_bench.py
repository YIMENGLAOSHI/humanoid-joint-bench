# -*- coding: utf-8 -*-
"""humanoid-joint-bench 测试（零依赖 unittest）。"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import torque_density_audit as tda
import bench_score as bs

LEDGER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ledger", "actuators.csv")


class TestTorqueDensityAudit(unittest.TestCase):
    def test_density_math(self):
        self.assertAlmostEqual(tda.density(12.0, 0.3), 40.0)

    def test_j1_recompute_pass(self):
        row = {"id": "X", "vendor": "v", "product": "p", "claim_type": "synth",
               "peak_torque_nm": "12.0", "mass_kg": "0.30",
               "scope_declared": "SCOPE_MOTOR", "claim_density": "40.0",
               "evidence": "E4"}
        r = tda.audit_row(row)
        self.assertEqual(r["violations"], [])
        self.assertAlmostEqual(r["density"], 40.0)

    def test_j1_recompute_mismatch_flagged(self):
        row = {"id": "X", "vendor": "v", "product": "p", "claim_type": "synth",
               "peak_torque_nm": "12.0", "mass_kg": "0.30",
               "scope_declared": "SCOPE_MOTOR", "claim_density": "50.0",
               "evidence": "E4"}
        r = tda.audit_row(row)
        self.assertTrue(any("J1 复算不符" in v for v in r["violations"]))

    def test_j2_missing_scope_e0(self):
        row = {"id": "X", "vendor": "v", "product": "p", "claim_type": "density",
               "peak_torque_nm": "12.0", "mass_kg": "0.30",
               "scope_declared": "", "claim_density": "40.0", "evidence": "E1"}
        r = tda.audit_row(row)
        self.assertEqual(r["grade"], "E0")
        self.assertTrue(any("跨口径不可比" in v for v in r["violations"]))

    def test_other_claims_not_density_audited(self):
        row = {"id": "X", "vendor": "v", "product": "p", "claim_type": "other",
               "peak_torque_nm": "", "mass_kg": "", "scope_declared": "",
               "claim_density": "", "evidence": "E2"}
        r = tda.audit_row(row)
        self.assertEqual(r["violations"], [])
        self.assertEqual(r["grade"], "E2")

    def test_j3_flip_demo_pass(self):
        f = tda.flip_demo()
        self.assertEqual(f["verdict"], "PASS")
        self.assertTrue(f["flip_detected"])
        self.assertEqual(f["winner"]["SCOPE_MOTOR"], "A")
        self.assertEqual(f["winner"]["SCOPE_MODULE"], "B")

    def test_ledger_density_claims_are_e0(self):
        out = tda.audit_file(LEDGER)
        by_id = {r["id"]: r for r in out["results"]}
        self.assertEqual(by_id["H-01"]["grade"], "E0")
        self.assertEqual(by_id["H-08"]["grade"], "E0")
        self.assertEqual(by_id["H-02"]["grade"], "E2")


class TestBenchScore(unittest.TestCase):
    def test_j5_discrimination(self):
        d = bs.discrimination_check()
        self.assertEqual(d["verdict"], "PASS")
        self.assertEqual(d["good_pass"], 5)
        self.assertLessEqual(d["bad_pass"], 2)

    def test_score_good_device(self):
        s = bs.score(bs.SYNTH_GOOD)
        self.assertEqual(s["verdict"], "PASS")
        self.assertEqual(s["pass_count"], 5)

    def test_score_bad_device(self):
        s = bs.score(bs.SYNTH_BAD)
        self.assertEqual(s["verdict"], "FAIL")

    def test_missing_metric_insufficient(self):
        s = bs.score({"grasp_success_pct": 95.0})
        self.assertEqual(s["per_metric"]["cycles"]["verdict"], "INSUFFICIENT_DATA")

    def test_boundary_values(self):
        s = bs.score({"grasp_success_pct": 90.0, "torque_err_pctfs": 5.0,
                      "tactile_snr_db": 20.0, "temp_rise_k": 40.0, "cycles": 10000.0})
        self.assertEqual(s["pass_count"], 5)   # 阈值取等号为过（预注册 >= / <=）


if __name__ == "__main__":
    unittest.main()
