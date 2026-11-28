"""The main glass chat window."""

import html

import markdown
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QKeySequence, QPainter, QPainterPath, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizeGrip,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from glass_gemini.config import IS_WIN
from glass_gemini.gemini import GeminiSession
from glass_gemini.styles import CHAT_CSS, STYLE
from glass_gemini.widgets import InputBox, TitleBar, tool_button
from glass_gemini.win32 import enable_acrylic, set_topmost

MD_EXT = ["fenced_code", "tables", "sane_lists", "nl2br"]


class GlassChat(QWidget):
    def __init__(self, api_key: str):
        super().__init__()
        self.setWindowTitle("Glass Gemini")
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Tool | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setStyleSheet(STYLE)
        self.setMinimumSize(300, 320)
        self.resize(420, 620)

        self.blur_ok = False
        self.busy = False
        self.messages: list[list[str]] = []  # [role, text]

        self.session = GeminiSession(api_key)
        self.session.chunk.connect(self.on_chunk)
        self.session.failed.connect(self.on_failed)
        self.session.finished.connect(self.on_finished)

        self._build_ui()
        QShortcut(QKeySequence("Esc"), self, self.hide)
        QShortcut(QKeySequence("Ctrl+L"), self, self.new_chat)

        self.render()
        self.place_default()

    def _build_ui(self) -> None:
        # --- title bar
        bar = TitleBar()
        hb = QHBoxLayout(bar)
        hb.setContentsMargins(4, 0, 0, 0)
        hb.setSpacing(2)
        title = QLabel(f"")
        title.setObjectName("title")
        self.pin_btn = tool_button("", "", checkable=True)
        self.pin_btn.setChecked(True)
        self.pin_btn.toggled.connect(self.set_pinned)
        new_btn = tool_button("⟲", "New chat (Ctrl+L)")
        new_btn.clicked.connect(self.new_chat)
        close_btn = tool_button("✕", "Quit", name="tb")
        close_btn.setObjectName("close")
        close_btn.setStyleSheet("QPushButton{background:transparent;border:none;border-radius:6px;"
                                "padding:2px 8px;font-size:11pt;}")
        close_btn.clicked.connect(QApplication.quit)
        hb.addWidget(title, 1)
        for b in (self.pin_btn, new_btn, close_btn):
            hb.addWidget(b)

        # --- chat view
        self.view = QTextBrowser()
        self.view.setOpenExternalLinks(True)
        self.view.document().setDefaultStyleSheet(CHAT_CSS)

        # --- input row
        self.input = InputBox()
        self.input.setPlaceholderText("(Enter to send, Shift+Enter for new line)")
        self.input.setFixedHeight(64)
        self.input.submitted.connect(self.send)
        self.send_btn = QPushButton("➤")
        self.send_btn.setObjectName("send")
        self.send_btn.setCursor(Qt.PointingHandCursor)
        self.send_btn.setFixedHeight(64)
        self.send_btn.clicked.connect(self.send)
        row = QHBoxLayout()
        row.setSpacing(6)
        row.addWidget(self.input, 1)
        row.addWidget(self.send_btn)

        grip_row = QHBoxLayout()
        grip_row.setContentsMargins(0, 0, 0, 0)
        grip_row.addStretch(1)
        grip_row.addWidget(QSizeGrip(self))

        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 6, 10, 2)
        lay.setSpacing(6)
        lay.addWidget(bar)
        lay.addWidget(self.view, 1)
        lay.addLayout(row)
        lay.addLayout(grip_row)

    # ----- window behaviour
    def place_default(self) -> None:
        geo = QApplication.primaryScreen().availableGeometry()
        self.move(geo.right() - self.width() - 24, geo.bottom() - self.height() - 24)

    def showEvent(self, e):
        super().showEvent(e)
        self.blur_ok = enable_acrylic(int(self.winId()))
        if IS_WIN:
            set_topmost(int(self.winId()), self.pin_btn.isChecked())
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        path = QPainterPath()
        path.addRoundedRect(self.rect().adjusted(0, 0, -1, -1), 8, 8)
        # Light sheen over acrylic; solid-ish fallback if blur is unavailable.
        p.fillPath(path, QColor(30, 30, 44, 40 if self.blur_ok else 215))
        p.setPen(QColor(255, 255, 255, 45))
        p.drawPath(path)

    def set_pinned(self, on: bool) -> None:
        if IS_WIN:
            set_topmost(int(self.winId()), on)
        else:
            self.setWindowFlag(Qt.WindowStaysOnTopHint, on)
            self.show()

    def toggle(self) -> None:
        if self.isVisible():
            self.hide()
        else:
            self.show()
            self.raise_()
            self.activateWindow()
            self.input.setFocus()

    # ----- chat
    def render(self) -> None:
        if not self.messages:
            self.view.setHtml(
                '<p class="hint">Ctrl+Alt+G show/hide · Esc hide · Ctrl+L new chat'
            )
            return
        out = []
        for role, text in self.messages:
            if role == "user":
                out.append(f'<p class="you">You</p><div>{html.escape(text).replace(chr(10), "<br>")}</div>')
            elif role == "ai":
                out.append('<p class="ai">Gemini</p>' + markdown.markdown(text or "…", extensions=MD_EXT))
            else:
                out.append(f'<p class="err">⚠ {html.escape(text)}</p>')
        self.view.setHtml("".join(out))
        sb = self.view.verticalScrollBar()
        sb.setValue(sb.maximum())

    def send(self) -> None:
        text = self.input.toPlainText().strip()
        if not text or self.busy:
            return
        self.input.clear()
        self.busy = True
        self.send_btn.setEnabled(False)
        self.messages += [["user", text], ["ai", ""]]
        self.render()
        self.session.send(text)

    def on_chunk(self, s: str) -> None:
        self.messages[-1][1] += s
        self.render()

    def on_failed(self, err: str) -> None:
        if self.messages and self.messages[-1] == ["ai", ""]:
            self.messages.pop()
        self.messages.append(["err", err])
        self.render()

    def on_finished(self) -> None:
        self.busy = False
        self.send_btn.setEnabled(True)
        self.input.setFocus()

    def new_chat(self) -> None:
        if self.busy:
            return
        self.session.reset()
        self.messages.clear()
        self.render()
