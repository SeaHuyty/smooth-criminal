"""Settings loaded from .env in the project root."""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(ENV_PATH)

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
# minimal | low | medium | high  (empty = model default). Lower = faster replies.
THINKING = os.getenv("GEMINI_THINKING", "").strip().lower()
SYSTEM_PROMPT = os.getenv(
    "GEMINI_SYSTEM_PROMPT",
    "You are a concise, helpful assistant shown in a small overlay window. "
    "Prefer short answers and use Markdown when it helps.",
)
# Acrylic tint, AABBGGRR. Lower alpha = more see-through.
TINT = int(os.getenv("GLASS_TINT", "0x50201A18"), 16)

IS_WIN = sys.platform == "win32"
