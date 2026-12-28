from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import numpy as np
import librosa

PITCHES = ["C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B"]
# Krumhansl-Kessler profiles; scores are comparative, not calibrated probabilities.
MAJOR = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
MINOR = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
CAMELOT = {
    ("Ab", "minor"): "1A", ("B", "major"): "1B",
    ("Eb", "minor"): "2A", ("F#", "major"): "2B",
    ("Bb", "minor"): "3A", ("Db", "major"): "3B",
    ("F", "minor"): "4A", ("Ab", "major"): "4B",
    ("C", "minor"): "5A", ("Eb", "major"): "5B",
    ("G", "minor"): "6A", ("Bb", "major"): "6B",
    ("D", "minor"): "7A", ("F", "major"): "7B",
    ("A", "minor"): "8A", ("C", "major"): "8B",
    ("E", "minor"): "9A", ("G", "major"): "9B",
    ("B", "minor"): "10A", ("D", "major"): "10B",
    ("F#", "minor"): "11A", ("A", "major"): "11B",
    ("C#", "minor"): "12A", ("E", "major"): "12B",
}

@dataclass
class Analysis:
    filename: str
    key: str
    mode: str
    camelot: str
    bpm: float
    confidence: str
    alternatives: list[tuple[str, float]]
    duration: float

def _key_name(index: int) -> str:
    return PITCHES[index]

def _camelot(index: int, mode: str) -> str:
    name = _key_name(index)
    # Choose the spelling required by the Camelot wheel for each mode.
    enharmonic = {
        ("C♯", "major"): "Db", ("C♯", "minor"): "C#",
        ("D♯", "minor"): "Eb", ("F♯", "major"): "F#",
        ("F♯", "minor"): "F#", ("G♯", "minor"): "Ab",
        ("G♯", "major"): "Ab", ("A♯", "minor"): "Bb",
        ("A♯", "major"): "Bb",
    }
    return CAMELOT.get((enharmonic.get((name, mode), name), mode), "—")

def analyze(path: str | Path) -> Analysis:
    path = Path(path)
    y, sr = librosa.load(path, sr=22050, mono=True)
    if y.size < sr * 3:
        raise ValueError("El audio es demasiado corto: hacen falta al menos 3 segundos.")

    harmonic = librosa.effects.harmonic(y)
    chroma = librosa.feature.chroma_cqt(y=harmonic, sr=sr)
    energy = librosa.feature.rms(y=harmonic, frame_length=2048, hop_length=512)[0]
    active = energy > max(float(np.max(energy)) * 0.08, 1e-5)
    if active.size == chroma.shape[1] and np.any(active):
        profile = np.mean(chroma[:, active], axis=1)
    else:
        profile = np.mean(chroma, axis=1)
    profile = (profile - profile.mean()) / (profile.std() + 1e-9)

    candidates = []
    for i in range(12):
        for mode, template in (("major", MAJOR), ("minor", MINOR)):
            rotated = np.roll(template, i)
            rotated = (rotated - rotated.mean()) / (rotated.std() + 1e-9)
            score = float(np.corrcoef(profile, rotated)[0, 1])
            candidates.append((score, i, mode))
    candidates.sort(reverse=True)
    best_score, best_i, best_mode = candidates[0]
    gap = best_score - candidates[1][0]
    confidence = "Alta" if gap >= 0.08 else ("Media" if gap >= 0.035 else "Baja")

    bpm, _ = librosa.beat.beat_track(y=y, sr=sr, units="beat")
    bpm_value = float(np.asarray(bpm).reshape(-1)[0])
    while bpm_value and bpm_value < 70:
        bpm_value *= 2
    while bpm_value > 180:
        bpm_value /= 2

    return Analysis(
        filename=path.name,
        key=f"{_key_name(best_i)} {'mayor' if best_mode == 'major' else 'menor'}",
        mode=best_mode,
        camelot=_camelot(best_i, best_mode),
        bpm=round(bpm_value, 1),
        confidence=confidence,
        alternatives=[(f"{_key_name(i)} {'mayor' if m == 'major' else 'menor'}", round(s, 3))
                      for s, i, m in candidates[:3]],
        duration=float(librosa.get_duration(y=y, sr=sr)),
    )
