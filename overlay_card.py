from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import QLabel, QVBoxLayout, QWidget


class OverlayCard(QWidget):
    """Frameless, click-through card that floats over the top-right of the video."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(
            Qt.WindowType.Tool
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.WindowTransparentForInput
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)

        # Rounded dark card container
        self.container = QWidget(self)
        self.container.setStyleSheet("""
            QWidget {
                background-color: rgba(18, 18, 22, 220);
                border: 1px solid rgba(255, 255, 255, 45);
                border-radius: 12px;
            }
        """)

        self.word_label = QLabel("")
        self.word_label.setStyleSheet(
            "color: #FFD166; font-family: 'Segoe UI'; font-size: 18px; "
            "font-weight: bold; background: transparent; border: none;"
        )

        self.meaning_label = QLabel("")
        self.meaning_label.setWordWrap(True)
        self.meaning_label.setStyleSheet(
            "color: #FFFFFF; font-family: 'Segoe UI', 'Nirmala UI'; "
            "font-size: 14px; background: transparent; border: none;"
        )

        inner = QVBoxLayout(self.container)
        inner.setContentsMargins(16, 12, 16, 12)
        inner.setSpacing(4)
        inner.addWidget(self.word_label)
        inner.addWidget(self.meaning_label)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(self.container)

        self.setFixedWidth(320)

        # Auto-hide timer (7 seconds)
        self.hide_timer = QTimer(self)
        self.hide_timer.setSingleShot(True)
        self.hide_timer.timeout.connect(self.hide)

    def show_meaning(self, word: str, english: str, hindi: str, duration_ms: int = 7000):
        self.word_label.setText(word)
        self.meaning_label.setText(f"{english}\n{hindi}")
        self.adjustSize()
        self.show()
        self.raise_()
        if duration_ms > 0:
            self.hide_timer.start(duration_ms)
        else:
            self.hide_timer.stop()

    def pause_auto_hide(self):
        self.hide_timer.stop()

    def resume_auto_hide(self, duration_ms: int = 5000):
        if self.isVisible():
            self.hide_timer.start(duration_ms)