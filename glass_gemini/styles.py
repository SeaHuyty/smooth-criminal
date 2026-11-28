"""Qt stylesheet for widgets and CSS for the chat transcript."""

STYLE = """
QWidget { color: #ECECF4; font-family: 'Segoe UI'; font-size: 10pt; }
QLabel#title { font-weight: 600; color: #DADAF0; padding-left: 4px; }
QTextBrowser, QPlainTextEdit {
    background: rgba(255,255,255,14);
    border: 1px solid rgba(255,255,255,28);
    border-radius: 8px;
    padding: 6px;
    selection-background-color: rgba(138,180,255,120);
}
QPlainTextEdit:focus { border: 1px solid rgba(138,180,255,140); }
QPushButton#tb {
    background: transparent; border: none; border-radius: 6px;
    padding: 2px 8px; font-size: 11pt; color: #DADAF0;
}
QPushButton#tb:hover   { background: rgba(255,255,255,30); }
QPushButton#tb:checked { background: rgba(138,180,255,80); }
QPushButton#close:hover { background: #C42B1C; }
QPushButton#send {
    background: rgba(138,180,255,90); border: none; border-radius: 8px;
    font-size: 13pt; min-width: 40px;
}
QPushButton#send:hover    { background: rgba(138,180,255,150); }
QPushButton#send:disabled { background: rgba(255,255,255,20); color: #888; }
QScrollBar:vertical { background: transparent; width: 8px; margin: 2px; }
QScrollBar::handle:vertical { background: rgba(255,255,255,60); border-radius: 3px; min-height: 24px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: none; }
"""

CHAT_CSS = """
body { color: #ECECF4; font-family: 'Segoe UI'; font-size: 10.5pt; }
.you  { color: #8AB4FF; font-weight: 600; margin-top: 10px; margin-bottom: 2px; }
.ai   { color: #C9A2FF; font-weight: 600; margin-top: 10px; margin-bottom: 2px; }
.err  { color: #FF8A8A; }
.hint { color: #9A9AB0; font-size: 9pt; }
pre  { background-color: #1C1C26; font-family: Consolas; font-size: 9.5pt; }
code { background-color: #2A2A38; font-family: Consolas; }
a { color: #8AB4FF; }
"""
