import os
import sys
from PyQt6.QtCore import Qt, QEvent, QPoint, QThread, QTimer, QUrl, pyqtSignal
from PyQt6.QtGui import QKeySequence, QShortcut
from PyQt6.QtMultimedia import QAudioOutput, QMediaMetaData, QMediaPlayer
from PyQt6.QtMultimediaWidgets import QVideoWidget
from PyQt6.QtWidgets import (
    QApplication, QComboBox, QFileDialog, QHBoxLayout, QLabel,
    QMainWindow, QPushButton, QSlider, QStyle, QVBoxLayout, QWidget,
)

from cache_db import VocabCache
from dictionary_ai import MeaningWorker
from overlay_card import OverlayCard
from subtitle_reader import SubtitleReader
from word_filter import WordFilter


def format_time(ms: int) -> str:
    s = max(0, ms // 1000)
    h, rem = divmod(s, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02}:{m:02}:{s:02}" if h else f"{m:02}:{s:02}"


class ClickableSlider(QSlider):
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            val = QStyle.sliderValueFromPosition(
                self.minimum(), self.maximum(), int(event.position().x()), self.width()
            )
            self.setValue(val)
            self.sliderMoved.emit(val)
        super().mousePressEvent(event)


class SubtitleExtractWorker(QThread):
    finished_extract = pyqtSignal(str)

    def __init__(self, video_path: str):
        super().__init__()
        self.video_path = video_path

    def run(self):
        srt = SubtitleReader.find_matching_srt(self.video_path)
        if not srt:
            srt = SubtitleReader.extract_embedded_srt(self.video_path)
        self.finished_extract.emit(srt or "")


class VideoPlayerWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("AI Hard-Word Meaning Player")
        self.resize(1100, 680)
        self.setStyleSheet("background-color: #0E0E10; color: #FFFFFF;")

        self.sub_reader = None
        self.word_filter = WordFilter(threshold=4.2)
        self.cache = VocabCache("vocab.db")
        self.movie_name = ""
        self.last_sentence = ""
        self.shown_words = set()
        self.active_workers = []
        self.extract_worker = None

        self.audio_output = QAudioOutput()
        self.audio_output.setVolume(0.8)
        self.player = QMediaPlayer()
        self.player.setAudioOutput(self.audio_output)

        self.video_widget = QVideoWidget()
        self.video_widget.installEventFilter(self)
        self.player.setVideoOutput(self.video_widget)
        self.overlay = OverlayCard(self)

        self.open_btn = QPushButton("Open Video")
        self.srt_btn = QPushButton("Load .srt")
        self.play_btn = QPushButton("Play")
        self.full_btn = QPushButton("Fullscreen (F)")
        style = "QPushButton{background:#232329;border:1px solid #3A3A44;border-radius:6px;padding:6px 12px;color:#FFF;}QPushButton:hover{background:#32323C;}"
        for b in (self.open_btn, self.srt_btn, self.play_btn, self.full_btn):
            b.setStyleSheet(style)

        self.audio_combo = QComboBox()
        self.audio_combo.setMinimumWidth(110)
        self.audio_combo.setStyleSheet("QComboBox{background:#232329;border:1px solid #3A3A44;border-radius:6px;padding:5px 10px;color:#FFF;}")

        self.position_slider = ClickableSlider(Qt.Orientation.Horizontal)
        self.position_slider.setRange(0, 0)
        self.time_label = QLabel("00:00 / 00:00")
        self.volume_slider = ClickableSlider(Qt.Orientation.Horizontal)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(80)
        self.volume_slider.setFixedWidth(90)

        self.controls_widget = QWidget()
        bar = QHBoxLayout(self.controls_widget)
        bar.setContentsMargins(10, 8, 10, 10)
        for w in (self.open_btn, self.srt_btn, self.play_btn):
            bar.addWidget(w)
        bar.addWidget(self.position_slider, stretch=1)
        for w in (self.time_label, QLabel("Vol"), self.volume_slider, self.audio_combo, self.full_btn):
            bar.addWidget(w)

        central = QWidget()
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self.video_widget, stretch=1)
        root.addWidget(self.controls_widget)
        self.setCentralWidget(central)

        self.open_btn.clicked.connect(self.open_file)
        self.srt_btn.clicked.connect(self.open_srt)
        self.play_btn.clicked.connect(self.toggle_play)
        self.full_btn.clicked.connect(self.toggle_fullscreen)
        self.position_slider.sliderMoved.connect(self.seek_to)
        self.volume_slider.valueChanged.connect(lambda v: self.audio_output.setVolume(v / 100.0))
        self.audio_combo.currentIndexChanged.connect(lambda i: self.player.setActiveAudioTrack(i) if i >= 0 else None)

        self.player.positionChanged.connect(self.on_position_changed)
        self.player.durationChanged.connect(lambda d: self.position_slider.setRange(0, d))
        self.player.playbackStateChanged.connect(self.on_state_changed)
        self.player.tracksChanged.connect(self.load_audio_tracks)
        self.player.errorOccurred.connect(lambda e, s: print(f"[Player Error]: {s}"))

        self.vocab_timer = QTimer(self)
        self.vocab_timer.setInterval(500)
        self.vocab_timer.timeout.connect(self.check_current_words)
        self.vocab_timer.start()

        QShortcut(QKeySequence(Qt.Key.Key_Space), self).activated.connect(self.toggle_play)
        QShortcut(QKeySequence("F"), self).activated.connect(self.toggle_fullscreen)
        QShortcut(QKeySequence(Qt.Key.Key_Escape), self).activated.connect(self.exit_fullscreen)
        QShortcut(QKeySequence(Qt.Key.Key_Right), self).activated.connect(lambda: self.skip_ms(5000))
        QShortcut(QKeySequence(Qt.Key.Key_Left), self).activated.connect(lambda: self.skip_ms(-5000))

    def open_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select Movie", "", "Videos (*.mp4 *.mkv *.avi *.mov);;All (*)")
        if not path:
            return
        self.movie_name = os.path.basename(path)
        self.shown_words.clear()
        self.last_sentence = ""
        self.sub_reader = None
        self.overlay.hide()
        self.player.setSource(QUrl.fromLocalFile(path))
        self.player.play()
        self.setWindowTitle(f"{self.movie_name} — Scanning subtitles...")
        self.extract_worker = SubtitleExtractWorker(path)
        self.extract_worker.finished_extract.connect(self.on_subtitles_extracted)
        self.extract_worker.start()

    def on_subtitles_extracted(self, srt_path: str):
        if srt_path:
            try:
                self.sub_reader = SubtitleReader(srt_path)
                self.setWindowTitle(f"{self.movie_name} — Hard-Word Assistant Ready")
                print(f"[Subtitles loaded]: {srt_path}")
                return
            except Exception as e:
                print(f"[Subtitle load error]: {e}")
        self.setWindowTitle(f"{self.movie_name} — No subtitles found (Click 'Load .srt')")

    def open_srt(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select Subtitle", "", "Subtitles (*.srt);;All (*)")
        if path:
            self.sub_reader = SubtitleReader(path)
            self.shown_words.clear()
            self.last_sentence = ""
            self.setWindowTitle(f"{self.movie_name or 'Player'} — Hard-Word Assistant Ready")

    def load_audio_tracks(self):
        self.audio_combo.blockSignals(True)
        self.audio_combo.clear()
        tracks = self.player.audioTracks()
        eng_idx = -1
        for i, t in enumerate(tracks):
            lang = t.stringValue(QMediaMetaData.Key.Language) or f"Track {i + 1}"
            title = t.stringValue(QMediaMetaData.Key.Title)
            self.audio_combo.addItem(f"{lang} ({title})" if title else lang, i)
            if "eng" in lang.lower() and eng_idx == -1:
                eng_idx = i
        if eng_idx != -1:
            self.player.setActiveAudioTrack(eng_idx)
            self.audio_combo.setCurrentIndex(eng_idx)
        elif tracks:
            self.audio_combo.setCurrentIndex(max(0, self.player.activeAudioTrack()))
        self.audio_combo.blockSignals(False)

    def toggle_play(self):
        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.player.pause()
        else:
            self.player.play()

    def seek_to(self, pos: int):
        self.last_sentence = ""
        self.player.setPosition(pos)

    def skip_ms(self, delta: int):
        self.seek_to(max(0, min(self.player.duration(), self.player.position() + delta)))

    def toggle_fullscreen(self):
        if self.isFullScreen():
            self.exit_fullscreen()
        else:
            self.controls_widget.hide()
            self.showFullScreen()
            QTimer.singleShot(100, self.reposition_overlay)

    def exit_fullscreen(self):
        if self.isFullScreen():
            self.showNormal()
            self.controls_widget.show()
            QTimer.singleShot(100, self.reposition_overlay)

    def check_current_words(self):
        if not self.sub_reader or self.player.playbackState() != QMediaPlayer.PlaybackState.PlayingState:
            return
        sec = self.player.position() / 1000.0
        sentence = self.sub_reader.get_text_at(sec, lookahead_sec=1.5)
        if sentence and sentence != self.last_sentence:
            self.last_sentence = sentence
            hard = self.word_filter.find_hard_words(sentence)
            print(f"[{sec:.1f}s] {sentence} | Hard: {hard}")
            for w in hard:
                if w.lower() not in self.shown_words:
                    self.shown_words.add(w.lower())
                    worker = MeaningWorker(w, sentence, self.movie_name, self.cache)
                    worker.meaning_ready.connect(self.display_meaning)
                    worker.finished.connect(lambda wk=worker: self.active_workers.remove(wk))
                    self.active_workers.append(worker)
                    worker.start()
                    break

    def display_meaning(self, word: str, english: str, hindi: str):
        print(f"SHOWING CARD -> {word}: {english} | {hindi}")
        self.reposition_overlay()
        self.overlay.show_meaning(word, english, hindi, duration_ms=7000)

    def reposition_overlay(self):
        pos = self.video_widget.mapToGlobal(QPoint(self.video_widget.width() - self.overlay.width() - 24, 24))
        self.overlay.move(pos)

    def eventFilter(self, obj, event):
        if obj is self.video_widget and event.type() == QEvent.Type.MouseButtonDblClick:
            self.toggle_fullscreen()
            return True
        return super().eventFilter(obj, event)

    def moveEvent(self, e):
        super().moveEvent(e)
        self.reposition_overlay()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.reposition_overlay()

    def closeEvent(self, e):
        self.overlay.close()
        self.player.stop()
        super().closeEvent(e)

    def on_position_changed(self, pos: int):
        if not self.position_slider.isSliderDown():
            self.position_slider.setValue(pos)
        self.time_label.setText(f"{format_time(pos)} / {format_time(self.player.duration())}")

    def on_state_changed(self, state):
        if state == QMediaPlayer.PlaybackState.PlayingState:
            self.play_btn.setText("Pause")
            self.overlay.resume_auto_hide()
        else:
            self.play_btn.setText("Play")
            self.overlay.pause_auto_hide()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = VideoPlayerWindow()
    window.show()
    sys.exit(app.exec())