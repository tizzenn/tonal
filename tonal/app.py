from __future__ import annotations
import sys
from pathlib import Path
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QLabel,
    QPushButton, QFileDialog, QFrame, QProgressBar, QMessageBox
)
from .analyzer import analyze

AUDIO_FILTER = "Audio (*.mp3 *.wav *.flac *.ogg *.m4a *.aiff *.aif)"

class Worker(QThread):
    finished_analysis = Signal(object)
    failed = Signal(str)
    def __init__(self, path: str):
        super().__init__()
        self.path = path
    def run(self):
        try:
            self.finished_analysis.emit(analyze(self.path))
        except Exception as exc:
            self.failed.emit(str(exc))

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Tonal — análisis musical")
        self.setMinimumSize(620, 520)
        self.setAcceptDrops(True)
        self.worker = None
        self.setStyleSheet("""
            QMainWindow, QWidget { background: #111214; color: #f2f2f2; font-family: sans-serif; }
            QLabel#muted { color: #a0a3aa; }
            QFrame#panel { background: #1b1d21; border: 1px solid #30333a; border-radius: 14px; }
            QPushButton { background: #e33b42; color: white; border: 0; border-radius: 9px; padding: 12px 20px; font-weight: 600; }
            QPushButton:hover { background: #f04b52; }
            QPushButton:disabled { background: #555; }
        """)
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(30, 28, 30, 28)
        layout.setSpacing(18)

        title = QLabel("TONAL")
        title.setStyleSheet("font-size: 30px; font-weight: 800; letter-spacing: 3px;")
        subtitle = QLabel("Detector local de tonalidad y tempo")
        subtitle.setObjectName("muted")
        layout.addWidget(title)
        layout.addWidget(subtitle)

        self.drop = QFrame()
        self.drop.setObjectName("panel")
        drop_layout = QVBoxLayout(self.drop)
        drop_layout.setContentsMargins(22, 28, 22, 28)
        self.drop_label = QLabel("Suelta aquí una canción\nMP3 · WAV · FLAC · OGG · M4A")
        self.drop_label.setAlignment(Qt.AlignCenter)
        self.drop_label.setStyleSheet("font-size: 16px;")
        drop_layout.addWidget(self.drop_label)
        self.choose = QPushButton("Seleccionar archivo")
        self.choose.clicked.connect(self.choose_file)
        drop_layout.addWidget(self.choose, alignment=Qt.AlignCenter)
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
        self.key_label.setStyleSheet("font-size: 34px; font-weight: 750;")
        self.details = QLabel("Tonalidad · Camelot · BPM · Confianza")
        self.details.setObjectName("muted")
        self.alternatives = QLabel("")
        self.alternatives.setObjectName("muted")
        result_layout.addWidget(self.file_label)
        result_layout.addWidget(self.key_label)
        result_layout.addWidget(self.details)
        result_layout.addWidget(self.alternatives)
        layout.addWidget(self.result)
        note = QLabel("El análisis se realiza en este equipo. La confianza es orientativa, no una probabilidad.")
        note.setObjectName("muted")
        note.setWordWrap(True)
        layout.addWidget(note)
        layout.addStretch()

    def choose_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "Seleccionar canción", str(Path.home()), AUDIO_FILTER)
        if path:
            self.start_analysis(path)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        urls = event.mimeData().urls()
        if urls:
            path = urls[0].toLocalFile()
            if path:
                self.start_analysis(path)

    def start_analysis(self, path):
        self.choose.setEnabled(False)
        self.progress.show()
        self.file_label.setText(Path(path).name)
        self.key_label.setText("Analizando…")
        self.details.setText("Procesamiento local")
        self.alternatives.setText("")
        self.worker = Worker(path)
        self.worker.finished_analysis.connect(self.show_result)
        self.worker.failed.connect(self.show_error)
        self.worker.start()

    def show_result(self, result):
        self.progress.hide()
        self.choose.setEnabled(True)
        self.file_label.setText(f"{result.filename} · {result.duration/60:.2f} min")
        self.key_label.setText(result.key)
        self.details.setText(f"Camelot: {result.camelot}     ·     BPM: {result.bpm:g}     ·     Confianza: {result.confidence}")
        self.alternatives.setText("Otras estimaciones: " + "  |  ".join(f"{k} ({s:.3f})" for k, s in result.alternatives[1:]))

    def show_error(self, message):
        self.progress.hide()
        self.choose.setEnabled(True)
        self.key_label.setText("No se pudo analizar")
        self.details.setText(message)
        QMessageBox.warning(self, "Error de análisis", message)

def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
