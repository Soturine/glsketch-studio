import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from glsketch import __version__
from glsketch.ui.branding import application_icon, icon_path
from glsketch.ui.dialogs import AboutDialog
from glsketch.ui.main_window import MainWindow


def _app() -> QApplication:
    return QApplication.instance() or QApplication([])


def test_central_version_drives_title_and_dirty_state() -> None:
    _app()
    window = MainWindow()
    assert __version__ == "1.3.0"
    assert window.windowTitle() == "GLSketch Studio v1.3.0 — Projeto sem título"
    window.dirty = True
    window._update_title()
    assert window.windowTitle().endswith("Projeto sem título *")
    window.project_path = Path("bandeira.glsketch")
    window._update_title()
    assert window.windowTitle().endswith("bandeira.glsketch *")
    window.dirty = False
    window.close()


def test_about_shows_public_author_version_and_runtime() -> None:
    _app()
    dialog = AboutDialog()
    labels = "\n".join(label.text() for label in dialog.findChildren(type(dialog.version_label)))
    assert "Versão 1.3.0" in labels
    assert "Autor: Soturine" in labels
    assert "QOpenGLWidget + PyOpenGL" in labels
    dialog.close()


def test_fox_assets_code_first_and_properties_tabs_are_available() -> None:
    _app()
    assert icon_path().is_file()
    assert not application_icon().isNull()
    window = MainWindow()
    assert window.code_panel.isVisibleTo(window)
    assert window.inspector_tabs.currentIndex() == 0
    assert window.inspector_tabs.tabText(0) == "Código"
    assert window.inspector_tabs.tabText(1) == "Propriedades"
    window.dirty = False
    window.close()
