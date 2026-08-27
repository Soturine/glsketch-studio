import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from glsketch.domain import Color, Point, ReferenceImage, SceneObject
from glsketch.ui.main_window import MainWindow


def _window() -> MainWindow:
    _app = QApplication.instance() or QApplication([])
    return MainWindow()


def test_context_toolbar_disables_geometry_without_selection() -> None:
    window = _window()
    assert not window.x_spin.isEnabled()
    assert not window.vertices_button.isEnabled()
    rectangle = SceneObject.rectangle(Point(10, 10), Point(30, 20))
    window._add_object(rectangle)
    assert window.x_spin.isEnabled()
    assert window.vertices_button.isEnabled()
    window.canvas.clear_selection()
    assert not window.x_spin.isEnabled()
    window.dirty = False
    window.close()


def test_quick_palette_updates_scene_code_and_recent_colors() -> None:
    window = _window()
    rectangle = SceneObject.rectangle(Point(10, 10), Point(30, 20))
    window._add_object(rectangle)
    window._apply_palette_color("fill", "#EF4444")
    assert rectangle.fill_color == Color.from_hex("#EF4444")
    assert window._recent_colors[0] == "#EF4444"
    assert "glColor3f(0.937255, 0.266667, 0.266667)" in window.code.toPlainText()
    window.dirty = False
    window.close()


def test_references_have_separate_non_interactive_panel_and_survive_code_sync() -> None:
    window = _window()
    rectangle = SceneObject.rectangle(Point(10, 10), Point(30, 20))
    window._add_object(rectangle)
    reference = ReferenceImage("model.png", visible=True, locked=True)
    window.scene_model.reference_images.append(reference)
    window._refresh_all(rectangle.id)
    assert not window.reference_section.isHidden()
    assert window.references.count() == 1
    assert "molde não interativo" in window.references.item(0).toolTip()

    window.toggle_reference_visibility()
    assert not reference.visible
    code = window.code.toPlainText().replace("glColor3f(0.18", "glColor3f(0.2", 1)
    window.code.setPlainText(code)
    window._apply_code_edit()
    assert len(window.scene_model.reference_images) == 1
    assert not window.scene_model.reference_images[0].visible
    assert window.scene_model.objects[0].fill_color.r == 0.2

    before = window.scene_model.objects[0].to_dict()
    window.remove_reference_image()
    assert not window.scene_model.reference_images
    assert window.scene_model.objects[0].to_dict() == before
    window.dirty = False
    window.close()
