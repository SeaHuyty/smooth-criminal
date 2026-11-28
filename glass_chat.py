"""Launcher: `python glass_chat.py` (or `pythonw glass_chat.py` for no console)."""

import sys

from glass_gemini.app import main

if __name__ == "__main__":
    sys.exit(main())
