# Working Memory Trainer
# Copyright (C) 2026 Aria Jafari
# SPDX-License-Identifier: GPL-3.0-only

"""Central resource paths for the GUI and CLI."""

import sys
from pathlib import Path


# In a PyInstaller build, bundled resources live under sys._MEIPASS.
RESOURCE_ROOT = Path(
    getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2])
).resolve()

AUDIO_FOLDER = RESOURCE_ROOT / "audio" / "words"
ASSETS_FOLDER = RESOURCE_ROOT / "assets"
FONT_FOLDER = ASSETS_FOLDER / "fonts"
IMAGE_FOLDER = ASSETS_FOLDER / "img"

# Keep a single model shared by the GUI and CLI in an installed build.
# The executables will live in separate subfolders of the installation root.
if getattr(sys, "frozen", False):
    INSTALL_ROOT = Path(sys.executable).resolve().parent.parent
else:
    INSTALL_ROOT = RESOURCE_ROOT

MODEL_FOLDER = INSTALL_ROOT / "models" / "Nava-ct2"
