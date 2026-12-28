import unittest

import numpy as np

from tonal.analyzer import MAJOR, MINOR, _active_frames, _camelot, _estimate_key, _normalize_bpm


class CamelotTests(unittest.TestCase):
    def test_common_major_and_minor_keys(self):
        self.assertEqual(_camelot(0, "major"), "8B")   # C major
        self.assertEqual(_camelot(9, "minor"), "8A")   # A minor
        self.assertEqual(_camelot(5, "minor"), "4A")   # F minor
        self.assertEqual(_camelot(7, "major"), "9B")   # G major

    def test_enharmonic_keys(self):
        self.assertEqual(_camelot(1, "minor"), "12A")  # C-sharp minor
        self.assertEqual(_camelot(1, "major"), "3B")   # D-flat major
        self.assertEqual(_camelot(3, "major"), "5B")   # E-flat major
        self.assertEqual(_camelot(3, "minor"), "2A")   # E-flat minor
        self.assertEqual(_camelot(8, "major"), "4B")   # A-flat major
        self.assertEqual(_camelot(10, "minor"), "3A")  # B-flat minor

    def test_every_major_and_minor_key_has_a_camelot_code(self):
        codes = [
            _camelot(index, mode)
            for index in range(12)
            for mode in ("major", "minor")
        ]
        self.assertNotIn("—", codes)
        self.assertEqual(len(set(codes)), 24)

    def test_all_24_key_profiles(self):
        for index in range(12):
            for mode, template in (("major", MAJOR), ("minor", MINOR)):
                with self.subTest(index=index, mode=mode):
                    chroma = np.tile(np.roll(template, index)[:, None], (1, 80))
                    score, found_index, found_mode = _estimate_key(chroma)[0]
                    self.assertEqual((found_index, found_mode), (index, mode))
                    self.assertAlmostEqual(score, 1.0, places=6)

    def test_invalid_and_silent_chroma_are_rejected(self):
        with self.assertRaises(ValueError):
            _estimate_key(np.zeros((12, 20)))
        with self.assertRaises(ValueError):
            _estimate_key(np.zeros((10, 20)))

    def test_half_and_double_time_are_exposed(self):
        self.assertEqual(_normalize_bpm(60), (120.0, 60.0, 240.0))
        self.assertEqual(_normalize_bpm(200), (100.0, 50.0, 200.0))
        self.assertEqual(_normalize_bpm(0), (0.0, 0.0, 0.0))

    def test_activity_mask_is_aligned(self):
        mask = _active_frames(np.array([0.0, 0.5, 1.0]), 5)
        self.assertEqual(mask.shape, (5,))
        self.assertTrue(mask.any())


if __name__ == "__main__":
    unittest.main()
