from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import librosa
import numpy as np

PITCHES = ["C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B"]
HOP_LENGTH = 512

# Krumhansl-Kessler profiles. Scores rank hypotheses; they are not probabilities.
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

# Spellings needed by the Camelot wheel, indexed by detected pitch class.
CAMELOT_SPELLINGS = {
    ("C♯", "major"): "Db", ("C♯", "minor"): "C#",
    ("D♯", "major"): "Eb", ("D♯", "minor"): "Eb",
    ("F♯", "major"): "F#", ("F♯", "minor"): "F#",
    ("G♯", "major"): "Ab", ("G♯", "minor"): "Ab",
    ("A♯", "major"): "Bb", ("A♯", "minor"): "Bb",
}


@dataclass
class Analysis:
    filename: str
    key: str
    mode: str
    camelot: str
    bpm: float
    bpm_half: float
    bpm_double: float
    confidence: str
    alternatives: list[tuple[str, float]]
    duration: float


def _key_name(index: int) -> str:
    return PITCHES[index % 12]


def _camelot(index: int, mode: str) -> str:
    name = _key_name(index)
    spelling = CAMELOT_SPELLINGS.get((name, mode), name)
    return CAMELOT.get((spelling, mode), "—")


def _estimate_key(chroma: np.ndarray) -> list[tuple[float, int, str]]:
    """Rank the 24 key hypotheses from a 12-by-frames chromagram."""
    chroma = np.asarray(chroma, dtype=np.float64)
    if chroma.ndim != 2 or chroma.shape[0] != 12 or chroma.shape[1] == 0:
        raise ValueError("El cromagrama debe tener 12 notas y al menos un frame.")

    chroma = np.nan_to_num(chroma, nan=0.0, posinf=0.0, neginf=0.0)
    chroma = np.maximum(chroma, 0.0)
    profile = np.mean(chroma, axis=1)
    if not np.all(np.isfinite(profile)) or np.linalg.norm(profile - profile.mean()) < 1e-8:
        raise ValueError("No se ha detectado suficiente contenido tonal en el audio.")

    profile = (profile - profile.mean()) / (profile.std() + 1e-9)
    candidates = []
    for index in range(12):
        for mode, template in (("major", MAJOR), ("minor", MINOR)):
            rotated = np.roll(template, index)
            rotated = (rotated - rotated.mean()) / (rotated.std() + 1e-9)
            score = float(np.dot(profile, rotated) / (np.linalg.norm(profile) * np.linalg.norm(rotated)))
            candidates.append((score, index, mode))
    return sorted(candidates, key=lambda item: item[0], reverse=True)


def _normalize_bpm(raw_bpm: float) -> tuple[float, float, float]:
    """Return display tempo plus half-time and double-time interpretations."""
    bpm = float(raw_bpm)
    if not np.isfinite(bpm) or bpm < 1:
        return 0.0, 0.0, 0.0
    while bpm < 70:
        bpm *= 2
    while bpm > 180:
        bpm /= 2
    return round(bpm, 1), round(bpm / 2, 1), round(bpm * 2, 1)


def _confidence(best: float, second: float) -> str:
    # A heuristic margin, deliberately not presented as a probability.
    gap = best - second
    return "Alta" if gap >= 0.08 else ("Media" if gap >= 0.035 else "Baja")


def _active_frames(energy: np.ndarray, frame_count: int) -> np.ndarray:
    """Return an activity mask aligned to the chroma frame count."""
    energy = np.asarray(energy, dtype=np.float64).reshape(-1)
    if energy.size == 0 or frame_count <= 0:
        return np.ones(max(frame_count, 0), dtype=bool)
    if energy.size != frame_count:
        old_positions = np.linspace(0.0, 1.0, energy.size)
        new_positions = np.linspace(0.0, 1.0, frame_count)
        energy = np.interp(new_positions, old_positions, energy)
    peak = float(np.max(energy))
    if not np.isfinite(peak) or peak <= 1e-8:
        return np.ones(frame_count, dtype=bool)
    active = energy > max(peak * 0.08, 1e-5)
    return active if np.any(active) else np.ones(frame_count, dtype=bool)


def analyze(path: str | Path) -> Analysis:
    path = Path(path)
    y, sr = librosa.load(path, sr=22050, mono=True)
    if y.size < sr * 3:
        raise ValueError("El audio es demasiado corto: hacen falta al menos 3 segundos.")
    if not np.all(np.isfinite(y)):
        raise ValueError("El archivo contiene muestras de audio no válidas.")

    harmonic = librosa.effects.harmonic(y)
    chroma = librosa.feature.chroma_cqt(
        y=harmonic, sr=sr, hop_length=HOP_LENGTH, n_chroma=12
    )
    energy = librosa.feature.rms(
        y=harmonic, frame_length=2048, hop_length=HOP_LENGTH, center=True
    )[0]
    # Align RMS and chroma before applying the same activity mask to both.
    if energy.size != chroma.shape[1] and energy.size:
        energy = np.interp(
            np.linspace(0.0, 1.0, chroma.shape[1]),
            np.linspace(0.0, 1.0, energy.size),
            energy,
        )
    active = _active_frames(energy, chroma.shape[1])
    selected = chroma[:, active]

    # Down-weight very quiet frames while retaining quieter sustained notes.
    frame_energy = energy[active] if energy.size else np.ones(selected.shape[1])
    weights = np.sqrt(np.maximum(frame_energy, 1e-8))
    profile_chroma = selected * weights[np.newaxis, :]
    candidates = _estimate_key(profile_chroma)

    best_score, best_index, best_mode = candidates[0]
    confidence = _confidence(best_score, candidates[1][0])

    tempo, _ = librosa.beat.beat_track(
        y=y, sr=sr, hop_length=HOP_LENGTH, units="beat"
    )
    bpm_value, bpm_half, bpm_double = _normalize_bpm(
        float(np.asarray(tempo).reshape(-1)[0])
    )

    return Analysis(
        filename=path.name,
        key=f"{_key_name(best_index)} {'mayor' if best_mode == 'major' else 'menor'}",
        mode=best_mode,
        camelot=_camelot(best_index, best_mode),
        bpm=bpm_value,
        bpm_half=bpm_half,
        bpm_double=bpm_double,
        confidence=confidence,
        alternatives=[
            (f"{_key_name(index)} {'mayor' if mode == 'major' else 'menor'}", round(score, 3))
            for score, index, mode in candidates[:3]
        ],
        duration=float(librosa.get_duration(y=y, sr=sr)),
    )
