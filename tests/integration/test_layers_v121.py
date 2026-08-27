import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from glsketch.domain import Point, SceneObject
from glsketch.persistence import load_project, save_project
from glsketch.ui.main_window import MainWindow


def test_layer_eye_click_hides_shows_and_persists(tmp_path) -> None:
    _app = QApplication.instance() or QApplication([])
    window = MainWindow()
    rectangle = SceneObject.rectangle(Point(23, 23), Point(47, 41))
    window._add_object(rectangle)
    window.show()
    QApplication.processEvents()
    item = window.layers.item(0)
    item_rect = window.layers.visualItemRect(item)
    eye = QPoint(item_rect.left() + 19, item_rect.center().y())

    QTest.mouseClick(window.layers.viewport(), Qt.MouseButton.LeftButton, pos=eye)
    assert not rectangle.visible
    assert window.canvas.selected_object_id() is None
    assert window.canvas._hit_test(Point(30, 30)) is None
    project = tmp_path / "visibility.glsketch"
    save_project(window.scene_model, project)
    assert not load_project(project).objects[0].visible

    QTest.mouseClick(window.layers.viewport(), Qt.MouseButton.LeftButton, pos=eye)
    assert rectangle.visible
    assert window.canvas._hit_test(Point(30, 30)) is rectangle
    window.dirty = False
    window.close()
