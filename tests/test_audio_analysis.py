import tempfile
import unittest
from pathlib import Path

import numpy as np
import soundfile as sf

from tonal.analyzer import PITCHES, analyze


SAMPLE_RATE = 22050


def make_chord_progression(root: int, mode: str, duration: float = 8.0) -> np.ndarray:
    """Create a short, clean I-IV-V-I (or i-iv-v-i) audio reference."""
    intervals = (0, 4, 7) if mode == "major" else (0, 3, 7)
    chord_roots = (root, (root + 5) % 12, (root + 7) % 12, root)
    audio = []

    for chord_root in chord_roots:
        count = int(SAMPLE_RATE * duration / len(chord_roots))
        time = np.arange(count, dtype=np.float64) / SAMPLE_RATE
        chord = np.zeros(count, dtype=np.float64)
        for semitone in ((chord_root + interval) % 12 for interval in intervals):
            frequency = 440.0 * 2 ** (((48 + semitone) - 69) / 12)
            for harmonic, amplitude in ((1, 1.0), (2, 0.35), (3, 0.15)):
                chord += amplitude * np.sin(2 * np.pi * frequency * harmonic * time)

        fade = np.minimum(1.0, time / 0.06) * np.minimum(
            1.0, (duration / len(chord_roots) - time) / 0.06
        )
        audio.append(chord * fade / len(intervals))

    return np.concatenate(audio).astype(np.float32)


class AudioAnalysisTests(unittest.TestCase):
    def test_key_detection_on_synthesized_audio(self):
        # These end-to-end cases exercise decoding, harmonic separation,
        # CQT chroma extraction and key ranking together.
        references = (
            (0, "major"),
            (6, "major"),
            (9, "minor"),
            (3, "minor"),
        )
        with tempfile.TemporaryDirectory() as directory:
            for root, mode in references:
                with self.subTest(root=PITCHES[root], mode=mode):
                    path = Path(directory) / f"{PITCHES[root]}-{mode}.wav"
                    sf.write(path, make_chord_progression(root, mode), SAMPLE_RATE)
                    result = analyze(path)
                    self.assertEqual(result.key, f"{PITCHES[root]} {'mayor' if mode == 'major' else 'menor'}")
                    self.assertEqual(result.mode, mode)
                    self.assertNotEqual(result.camelot, "—")


if __name__ == "__main__":
    unittest.main()
