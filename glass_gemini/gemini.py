"""Gemini chat session that streams replies from a background thread."""

import threading

from google import genai
from google.genai import types
from PySide6.QtCore import QObject, Signal

from glass_gemini.config import MODEL, SYSTEM_PROMPT, THINKING


class GeminiSession(QObject):
    chunk = Signal(str)
    failed = Signal(str)
    finished = Signal()

    def __init__(self, api_key: str):
        super().__init__()
        # Fail after 90s with one retry instead of silently retrying for minutes.
        self.client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(
                timeout=90_000,
                retry_options=types.HttpRetryOptions(attempts=2),
            ),
        )
        self.reset()

    def reset(self) -> None:
        config = types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT)
        # Gemini 3 models "think" before answering; default is high = slow first token.
        if THINKING:
            config.thinking_config = types.ThinkingConfig(thinking_level=THINKING)
        self.config = config
        self.chat = self.client.chats.create(model=MODEL, config=config)

    def _drop_old_images(self) -> None:
        """Keep only the newest screenshot in history; every turn resends history, so
        auto mode would otherwise upload every past screenshot again each time."""
        history = self.chat.get_history()
        image_turns = [i for i, c in enumerate(history) if any(p.inline_data for p in c.parts or [])]
        if len(image_turns) <= 1:
            return
        for i in image_turns[:-1]:
            history[i].parts = [
                types.Part.from_text(text="[earlier screenshot]") if p.inline_data else p
                for p in history[i].parts
            ]
        self.chat = self.client.chats.create(model=MODEL, config=self.config, history=history)

    def send(self, text: str, image: bytes | None = None) -> None:
        """Send text, optionally with a JPEG screenshot attached."""
        message = text
        if image:
            message = [types.Part.from_bytes(data=image, mime_type="image/jpeg"), text]
        threading.Thread(target=self._run, args=(message,), daemon=True).start()

    def _run(self, message) -> None:
        try:
            for part in self.chat.send_message_stream(message):
                if part.text:
                    self.chunk.emit(part.text)
            self._drop_old_images()
        except Exception as e:  # network, quota, bad key, ...
            self.failed.emit(str(e))
        finally:
            self.finished.emit()
