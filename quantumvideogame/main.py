"""Spooky Exam: a CHSH game.

Run with:    python main.py
Options:     python main.py --scale 3     (force the window to 3x size)
"""
from __future__ import annotations

import argparse
import os
import sys

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

if sys.platform == "win32":
    # Ask Windows not to stretch the window on scaled (125%, 150%...) displays,
    # which would blur the pixel art.
    try:
        import ctypes
        ctypes.windll.user32.SetProcessDPIAware()
    except (AttributeError, OSError):
        pass

from chsh import flow          # noqa: E402  (import after the environment tweak above)
from chsh.app import App       # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Spooky Exam: a CHSH game")
    parser.add_argument("--scale", type=int, default=None, help="window size as a multiple of 480x270")
    args = parser.parse_args()
    app = App(window_scale=args.scale)
    flow.start(app)
    app.run()


if __name__ == "__main__":
    main()
