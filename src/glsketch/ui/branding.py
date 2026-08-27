from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtGui import QIcon


def icon_path() -> Path:
    return Path(__file__).parents[1] / "resources" / "icons" / "glsketch.svg"


def application_icon() -> QIcon:
    """Load the packaged fox icon; an empty QIcon remains safe in headless tests."""
    return QIcon(str(icon_path()))


def configure_windows_taskbar() -> None:
    """Give Windows a stable identity so the packaged taskbar icon is respected."""
    if sys.platform != "win32":
        return
    try:
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            "Soturine.GLSketchStudio"
        )
    except (AttributeError, OSError):
        pass
