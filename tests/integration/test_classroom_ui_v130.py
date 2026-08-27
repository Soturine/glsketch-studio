import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from glsketch.classroom import CLASSROOM_NAMES
from glsketch.ui.main_window import MainWindow


def test_classroom_menu_loads_editable_code_and_preview_uses_it(monkeypatch) -> None:
    _app = QApplication.instance() or QApplication([])
    window = MainWindow()
    name = "Bandeira animada"
    window.load_classroom_example(name)
    assert window.scene_model.title == name
    assert "glutTimerFunc" in window.code.toPlainText()
    assert window.inspector_tabs.currentIndex() == 0
    assert window.dirty

    captured: list[str] = []

    class FakeSignal:
        def connect(self, _slot):
            return None

    class FakePreview:
        finished = FakeSignal()

        def __init__(self, code, _parent):
            captured.append(code)

        def show(self):
            return None

    monkeypatch.setattr("glsketch.ui.main_window.PreviewDialog", FakePreview)
    window.preview()
    assert captured and "glutTimerFunc" in captured[0]
    assert set(CLASSROOM_NAMES) <= set(window._actions)
    window.dirty = False
    window.close()
