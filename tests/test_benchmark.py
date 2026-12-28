import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "benchmarks" / "run_benchmark.py"
SPEC = importlib.util.spec_from_file_location("tonal_benchmark", SCRIPT)
benchmark = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(benchmark)


class BenchmarkNormalizationTests(unittest.TestCase):
    def test_major_and_minor_aliases(self):
        for alias in ("major", "Major", "mayor", "maj"):
            with self.subTest(alias=alias):
                self.assertEqual(benchmark.normalize_mode(alias), "major")
        for alias in ("minor", "Minor", "menor", "min", "m"):
            with self.subTest(alias=alias):
                self.assertEqual(benchmark.normalize_mode(alias), "minor")

    def test_enharmonic_pitch_names(self):
        pairs = (("C#", "Db"), ("D#", "Eb"), ("F#", "Gb"),
                 ("G#", "Ab"), ("A#", "Bb"), ("B", "Cb"))
        for sharp, flat in pairs:
            with self.subTest(sharp=sharp, flat=flat):
                self.assertEqual(
                    benchmark.normalize_pitch(sharp),
                    benchmark.normalize_pitch(flat),
                )

    def test_unicode_accidentals_and_invalid_values(self):
        self.assertEqual(benchmark.normalize_pitch("C♯"), 1)
        self.assertEqual(benchmark.normalize_pitch("D♭"), 1)
        self.assertIsNone(benchmark.normalize_pitch("H"))
        self.assertEqual(benchmark.normalize_mode("unknown"), "")


if __name__ == "__main__":
    unittest.main()
