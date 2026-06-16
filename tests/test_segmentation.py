import unittest
from src.segmentation import compute_age_group

class TestSegmentation(unittest.TestCase):
    
    def test_compute_age_group(self):
        # Boundaries: 18-25, 26-35, 36-50, 50+
        self.assertEqual(compute_age_group(18), "18-25")
        self.assertEqual(compute_age_group(25), "18-25")
        self.assertEqual(compute_age_group(26), "26-35")
        self.assertEqual(compute_age_group(35), "26-35")
        self.assertEqual(compute_age_group(36), "36-50")
        self.assertEqual(compute_age_group(50), "36-50")
        self.assertEqual(compute_age_group(51), "50+")
        self.assertEqual(compute_age_group(80), "50+")

if __name__ == "__main__":
    unittest.main()
