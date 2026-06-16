import unittest
from src.ab_testing import run_z_test, run_chi_square_test, get_recommendation

class TestABTesting(unittest.TestCase):
    
    def test_run_z_test_proportions(self):
        # Case: Variant B performs much better
        # A: 100 opens out of 1000 sends (10%)
        # B: 200 opens out of 1000 sends (20%)
        lift, z_stat, p_val = run_z_test(100, 1000, 200, 1000)
        self.assertAlmostEqual(lift, 100.0)  # 100% lift
        self.assertTrue(p_val < 0.05)       # statistically significant
        
        # Case: Draw (A and B are identical)
        lift, z_stat, p_val = run_z_test(100, 1000, 100, 1000)
        self.assertAlmostEqual(lift, 0.0)
        self.assertTrue(p_val > 0.05)       # not significant
        
    def test_run_chi_square_conversions(self):
        # Case: B has higher conversion
        # A: 10 conversions out of 500 opens
        # B: 40 conversions out of 500 opens
        lift, chi2_stat, p_val = run_chi_square_test(10, 500, 40, 500)
        self.assertAlmostEqual(lift, 300.0)  # 300% lift
        self.assertTrue(p_val < 0.05)        # statistically significant
        
    def test_get_recommendation(self):
        rec_sig_win = get_recommendation("Open Rate", 25.0, 0.01, True)
        self.assertIn("Adopt Variant B", rec_sig_win)
        
        rec_draw = get_recommendation("CTR", 2.5, 0.45, False)
        self.assertIn("No statistically significant difference", rec_draw)

if __name__ == "__main__":
    unittest.main()
