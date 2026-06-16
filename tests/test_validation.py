import unittest
import pandas as pd
import numpy as np
from src.validation import clean_email, is_valid_email, standardize_city, clean_subscribers

class TestValidation(unittest.TestCase):
    
    def test_clean_email(self):
        self.assertEqual(clean_email(" USER@gmail.com "), "user@gmail.com")
        self.assertEqual(clean_email("user @gmail.com"), "user@gmail.com")
        self.assertEqual(clean_email(np.nan), "")
        self.assertEqual(clean_email(None), "")
        
    def test_is_valid_email(self):
        self.assertTrue(is_valid_email("user@domain.com"))
        self.assertTrue(is_valid_email("first.last@company.co.uk"))
        self.assertFalse(is_valid_email("user@"))
        self.assertFalse(is_valid_email("@domain.com"))
        self.assertFalse(is_valid_email("user.domain.com"))
        self.assertFalse(is_valid_email(""))
        
    def test_standardize_city(self):
        self.assertEqual(standardize_city("nyc"), "New York")
        self.assertEqual(standardize_city("NYC"), "New York")
        self.assertEqual(standardize_city("new york city"), "New York")
        self.assertEqual(standardize_city("la"), "Los Angeles")
        self.assertEqual(standardize_city("L.A."), "Los Angeles")
        self.assertEqual(standardize_city("chi"), "Chicago")
        self.assertEqual(standardize_city("boston"), "Boston")  # capitalizes standard cities
        self.assertEqual(standardize_city(np.nan), "Unknown")

if __name__ == "__main__":
    unittest.main()
