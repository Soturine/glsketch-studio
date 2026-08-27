"""Cheap, centralized application identity used by UI and packaging."""

from __future__ import annotations

import sys

__version__ = "1.3.0"


def display_version() -> str:
    """Return the stable public version label without spawning Git."""
    return __version__


def runtime_mode() -> str:
    """Report only the reliable packaged/development distinction."""
    return "Packaged" if getattr(sys, "frozen", False) else "Development"
