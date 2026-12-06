#!/usr/bin/env python3
"""Entrypoint for the news-image-20261206 entry (stdlib only).

The front page is rendered at build time by render.py into entry.png
beside this file. This program just copies that image to the output
directory the grader provides, so it runs in a fresh container with
no third-party packages and no network.

Usage: python3 main.py
"""

import os
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT_DIR = Path(os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output")

OUT_DIR.mkdir(parents=True, exist_ok=True)
shutil.copyfile(HERE / "entry.png", OUT_DIR / "entry.png")
print("wrote", OUT_DIR / "entry.png")
