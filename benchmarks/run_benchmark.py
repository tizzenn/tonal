#!/usr/bin/env python3
"""Evaluate Tonal against a private, locally stored reference CSV."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

from tonal.analyzer import analyze

PITCH_CLASS = {
    "C": 0, "B#": 0,
    "C#": 1, "DB": 1,
    "D": 2,
    "D#": 3, "EB": 3,
    "E": 4, "FB": 4,
    "F": 5, "E#": 5,
    "F#": 6, "GB": 6,
    "G": 7,
    "G#": 8, "AB": 8,
    "A": 9,
    "A#": 10, "BB": 10,
    "B": 11, "CB": 11,
}


def normalize_mode(value: str) -> str:
    value = value.strip().lower()
    if value in {"major", "mayor", "maj", "m"}:
        return "major"
    if value in {"minor", "menor", "min"}:
        return "minor"
    return ""


def normalize_pitch(value: str) -> int | None:
    value = value.strip().upper().replace("♯", "#").replace("♭", "B")
    return PITCH_CLASS.get(value)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("references", type=Path, help="CSV with audio_path, reference_key, mode and optional reference_bpm")
    parser.add_argument("--output", type=Path, help="Write per-track measurements to this CSV")
    args = parser.parse_args()

    csv_path = args.references.expanduser().resolve()
    with csv_path.open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))

    if not rows:
        parser.error("The reference CSV contains no data rows.")

    results = []
    for line, row in enumerate(rows, start=2):
        audio_value = (row.get("audio_path") or "").strip()
        if not audio_value:
            results.append({"row": line, "audio_path": "", "error": "missing audio_path"})
            continue

        audio_path = Path(audio_value).expanduser()
        if not audio_path.is_absolute():
            audio_path = csv_path.parent / audio_path

        try:
            result = analyze(audio_path)
            expected_pitch = normalize_pitch(row.get("reference_key", ""))
            expected_mode = normalize_mode(row.get("mode", ""))
            detected_pitch = normalize_pitch(result.key.rsplit(" ", 1)[0])
            detected_mode = result.mode
            key_scored = expected_pitch is not None
            mode_scored = bool(expected_mode)
            key_ok = key_scored and detected_pitch == expected_pitch
            mode_ok = mode_scored and detected_mode == expected_mode

            reference_bpm_text = (row.get("reference_bpm") or "").strip()
            bpm_error = ""
            if reference_bpm_text:
                reference_bpm = float(reference_bpm_text)
                if reference_bpm > 0 and result.bpm > 0:
                    bpm_error = round(min(
                        abs(candidate - reference_bpm)
                        for candidate in (result.bpm, result.bpm_half, result.bpm_double)
                        if candidate > 0
                    ), 1)

            results.append({
                "row": line,
                "audio_path": str(audio_path),
                "detected_key": result.key,
                "detected_camelot": result.camelot,
                "detected_bpm": result.bpm,
                "bpm_half": result.bpm_half,
                "bpm_double": result.bpm_double,
                "confidence": result.confidence,
                "key_ok": key_ok if key_scored else "",
                "mode_ok": mode_ok if mode_scored else "",
                "bpm_abs_error": bpm_error,
                "error": "",
            })
        except Exception as exc:
            results.append({"row": line, "audio_path": str(audio_path), "error": str(exc)})

    successful = [item for item in results if item.get("detected_key")]
    failed = [item for item in results if item.get("error")]
    key_items = [item for item in successful if item.get("key_ok") != ""]
    mode_items = [item for item in successful if item.get("mode_ok") != ""]
    bpm_items = [item for item in successful if item.get("bpm_abs_error") != ""]

    print(f"Tracks: {len(rows)} | analyzed: {len(successful)} | errors: {len(failed)}")
    if key_items:
        hits = sum(bool(item["key_ok"]) for item in key_items)
        print(f"Exact key accuracy: {hits}/{len(key_items)} ({hits / len(key_items):.1%})")
    if mode_items:
        hits = sum(bool(item["mode_ok"]) for item in mode_items)
        print(f"Mode accuracy: {hits}/{len(mode_items)} ({hits / len(mode_items):.1%})")
    if bpm_items:
        mean_error = sum(float(item["bpm_abs_error"]) for item in bpm_items) / len(bpm_items)
        print(f"Mean BPM error (allowing half/double time): {mean_error:.1f} BPM")
    for item in failed:
        print(f"ERROR row {item['row']} ({item['audio_path']}): {item['error']}")

    if args.output:
        output_path = args.output.expanduser().resolve()
        output_path.parent.mkdir(parents=True, exist_ok=True)
        columns = [
            "row", "audio_path", "detected_key", "detected_camelot",
            "detected_bpm", "bpm_half", "bpm_double", "confidence",
            "key_ok", "mode_ok", "bpm_abs_error", "error",
        ]
        with output_path.open("w", newline="", encoding="utf-8-sig") as handle:
            writer = csv.DictWriter(handle, fieldnames=columns, delimiter=";")
            writer.writeheader()
            writer.writerows(results)
        print(f"Detailed results: {output_path}")

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
