import unittest

from tonal.analyzer import _camelot

class CamelotTests(unittest.TestCase):
    def test_common_major_and_minor_keys(self):
        self.assertEqual(_camelot(0, "major"), "8B")   # C major
        self.assertEqual(_camelot(9, "minor"), "8A")   # A minor
        self.assertEqual(_camelot(5, "minor"), "4A")   # F minor
        self.assertEqual(_camelot(7, "major"), "9B")   # G major

    def test_enharmonic_sharp_keys(self):
        self.assertEqual(_camelot(1, "minor"), "12A")  # C-sharp minor
        self.assertEqual(_camelot(1, "major"), "3B")   # D-flat major

if __name__ == "__main__":
    unittest.main()
