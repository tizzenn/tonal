from __future__ import annotations

import csv
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QLabel,
    QPushButton, QFileDialog, QFrame, QProgressBar, QMessageBox,
    QHBoxLayout
)

from .analyzer import Analysis, analyze

AUDIO_FILTER = "Audio (*.mp3 *.wav *.flac *.ogg *.m4a *.aiff *.aif)"


class Worker(QThread):
    finished_analysis = Signal(object)

    def __init__(self, paths: list[str]):
        super().__init__()
        self.paths = paths

    def run(self):
        results = []
        for path in self.paths:
            try:
                results.append((path, analyze(path), None))
            except Exception as exc:
                results.append((path, None, str(exc)))
        self.finished_analysis.emit(results)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Tonal — análisis musical")
        self.setMinimumSize(680, 580)
        self.setAcceptDrops(True)
        self.worker = None
        self.last_results: list[Analysis] = []
        self.setStyleSheet("""
            QMainWindow, QWidget { background: #111214; color: #f2f2f2; font-family: sans-serif; }
            QLabel#muted { color: #a0a3aa; }
            QFrame#panel { background: #1b1d21; border: 1px solid #30333a; border-radius: 14px; }
            QPushButton { background: #e33b42; color: white; border: 0; border-radius: 9px; padding: 11px 16px; font-weight: 600; }
            QPushButton:hover { background: #f04b52; }
            QPushButton:disabled { background: #555; }
            QPushButton#secondary { background: #30333a; }
        """)
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(30, 28, 30, 28)
        layout.setSpacing(16)

        title = QLabel("TONAL")
        title.setStyleSheet("font-size: 30px; font-weight: 800; letter-spacing: 3px;")
        subtitle = QLabel("Detector local de tonalidad, Camelot y tempo")
        subtitle.setObjectName("muted")
        layout.addWidget(title)
        layout.addWidget(subtitle)

        self.drop = QFrame()
        self.drop.setObjectName("panel")
        drop_layout = QVBoxLayout(self.drop)
        drop_layout.setContentsMargins(22, 24, 22, 24)
        self.drop_label = QLabel("Suelta aquí una canción o selecciona varios archivos\nMP3 · WAV · FLAC · OGG · M4A")
        self.drop_label.setAlignment(Qt.AlignCenter)
        self.drop_label.setStyleSheet("font-size: 16px;")
        drop_layout.addWidget(self.drop_label)

        buttons = QHBoxLayout()
        self.choose = QPushButton("Seleccionar archivo")
        self.choose.clicked.connect(self.choose_file)
        self.choose_many = QPushButton("Analizar varios")
        self.choose_many.setObjectName("secondary")
        self.choose_many.clicked.connect(self.choose_files)
        buttons.addWidget(self.choose)
        buttons.addWidget(self.choose_many)
        drop_layout.addLayout(buttons)
        layout.addWidget(self.drop)

        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.hide()
        layout.addWidget(self.progress)

        self.result = QFrame()
        self.result.setObjectName("panel")
        result_layout = QVBoxLayout(self.result)
        result_layout.setContentsMargins(22, 20, 22, 20)
        self.file_label = QLabel("Esperando una canción")
        self.file_label.setObjectName("muted")
        self.key_label = QLabel("—")
        self.key_label.setStyleSheet("font-size: 32px; font-weight: 750;")
        self.details = QLabel("Tonalidad · Camelot · BPM · Confianza")
        self.details.setObjectName("muted")
        self.details.setWordWrap(True)
        self.alternatives = QLabel("")
        self.alternatives.setObjectName("muted")
        self.alternatives.setWordWrap(True)
        result_layout.addWidget(self.file_label)
        result_layout.addWidget(self.key_label)
        result_layout.addWidget(self.details)
        result_layout.addWidget(self.alternatives)
        layout.addWidget(self.result)

        self.export_button = QPushButton("Exportar resultados a CSV")
        self.export_button.setObjectName("secondary")
        self.export_button.setEnabled(False)
        self.export_button.clicked.connect(self.export_results)
        layout.addWidget(self.export_button)

        note = QLabel("El análisis se realiza en este equipo. La confianza es orientativa, no una probabilidad.")
        note.setObjectName("muted")
        note.setWordWrap(True)
        layout.addWidget(note)
        layout.addStretch()

    def choose_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "Seleccionar canción", str(Path.home()), AUDIO_FILTER)
        if path:
            self.start_analysis([path])

    def choose_files(self):
        paths, _ = QFileDialog.getOpenFileNames(self, "Seleccionar canciones", str(Path.home()), AUDIO_FILTER)
        if paths:
            self.start_analysis(paths)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        paths = [url.toLocalFile() for url in event.mimeData().urls() if url.isLocalFile()]
        paths = [path for path in paths if path]
        if paths:
            self.start_analysis(paths)

    def start_analysis(self, paths: list[str]):
        if self.worker is not None and self.worker.isRunning():
            return
        self.choose.setEnabled(False)
        self.choose_many.setEnabled(False)
        self.export_button.setEnabled(False)
        self.progress.show()
        self.last_results = []
        self.file_label.setText(f"Analizando {len(paths)} archivo(s)…")
        self.key_label.setText("Procesando…")
        self.details.setText("Todo el procesamiento se realiza localmente.")
        self.alternatives.setText("")
        self.worker = Worker(paths)
        self.worker.finished_analysis.connect(self.show_results)
        self.worker.start()

    def show_results(self, outcomes):
        self.progress.hide()
        self.choose.setEnabled(True)
        self.choose_many.setEnabled(True)
        self.last_results = [result for _, result, error in outcomes if result is not None]
        failures = [(Path(path).name, error) for path, result, error in outcomes if error]
        self.export_button.setEnabled(bool(self.last_results))

        if len(outcomes) == 1 and self.last_results:
            result = self.last_results[0]
            self.file_label.setText(f"{result.filename} · {result.duration / 60:.2f} min")
            self.key_label.setText(result.key)
            self.details.setText(
                f"Camelot: {result.camelot}     ·     BPM: {result.bpm:g} "
                f"(medio/doble: {result.bpm_half:g}/{result.bpm_double:g})"
                f"     ·     Confianza: {result.confidence}"
            )
            self.alternatives.setText(
                "Otras estimaciones: " + "  |  ".join(
                    f"{key} ({score:.3f})" for key, score in result.alternatives[1:]
                )
            )
            return

        self.file_label.setText(f"{len(self.last_results)} correctos · {len(failures)} errores")
        self.key_label.setText("Resultados por archivo")
        lines = [
            f"{item.filename} — {item.key} · {item.camelot} · "
            f"{item.bpm:g} BPM ({item.bpm_half:g}/{item.bpm_double:g}) · {item.confidence}"
            for item in self.last_results
        ]
        if failures:
            lines.extend(f"ERROR {name}: {error}" for name, error in failures)
        self.details.setText("\n".join(lines) if lines else "No se pudo analizar ningún archivo.")
        self.alternatives.setText("Puedes exportar los análisis correctos a CSV.")

    def export_results(self):
        if not self.last_results:
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Guardar resultados", str(Path.home() / "tonal-resultados.csv"), "CSV (*.csv)"
        )
        if not path:
            return
        if not path.lower().endswith(".csv"):
            path += ".csv"
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as handle:
                writer = csv.writer(handle, delimiter=";")
                writer.writerow(["archivo", "tonalidad", "modo", "camelot", "bpm", "bpm_medio_tiempo", "bpm_doble_tiempo", "confianza", "duracion_segundos"])
                for item in self.last_results:
                    writer.writerow([
                        item.filename, item.key, item.mode, item.camelot,
                        item.bpm, item.bpm_half, item.bpm_double, item.confidence, round(item.duration, 2),
                    ])
            QMessageBox.information(self, "Tonal", f"CSV guardado en:\n{path}")
        except OSError as exc:
            QMessageBox.warning(self, "Error al exportar", str(exc))


def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
