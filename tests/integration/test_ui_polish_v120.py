import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QGroupBox

from glsketch.domain import ObjectKind, Point, SceneObject
from glsketch.parsing import parse_code
from glsketch.ui.main_window import MainWindow


def _window() -> MainWindow:
    _app = QApplication.instance() or QApplication([])
    return MainWindow()


def test_properties_are_grouped_and_color_swatches_show_hex_values() -> None:
    window = _window()
    rectangle = SceneObject.rectangle(Point(10, 10), Point(30, 20))
    window._add_object(rectangle)
    sections = {group.title() for group in window.properties.findChildren(QGroupBox)}
    assert sections == {"TRANSFORMAR AVANÇADO", "APARÊNCIA", "GEOMETRIA", "OBJETO"}
    assert rectangle.fill_color.to_hex() in window.fill_button.toolTip()
    assert rectangle.stroke_color.to_hex() in window.stroke_button.toolTip()
    window.dirty = False
    window.close()


def test_layer_rows_expose_visibility_lock_icon_and_operations() -> None:
    window = _window()
    rectangle = SceneObject.rectangle(Point(10, 10), Point(30, 20))
    window._add_object(rectangle)
    item = window.layers.item(0)
    assert "visível" in item.toolTip()
    assert window.layers.itemDelegate() is window.layer_delegate
    window.toggle_selected_visibility()
    assert not rectangle.visible
    assert "oculta" in window.layers.item(0).toolTip()
    window.layers.setCurrentRow(0)
    assert window.canvas.selected_object_id() == rectangle.id
    window.toggle_selected_lock()
    assert rectangle.locked
    assert "bloqueada" in window.layers.item(0).toolTip()
    window.dirty = False
    window.close()


def test_geometry_button_toggles_open_and_closed_paths() -> None:
    window = _window()
    path = SceneObject.create(
        ObjectKind.LINE_STRIP,
        [Point(10, 10), Point(30, 10), Point(20, 30)],
    )
    window._add_object(path)
    assert window.path_button.text() == "Fechar caminho"
    window.toggle_path()
    assert path.kind == ObjectKind.LINE_LOOP
    assert window.path_button.text() == "Abrir caminho"
    window.toggle_path()
    assert path.kind == ObjectKind.LINE_STRIP
    window.dirty = False
    window.close()


def test_toolbox_exposes_complete_labels_for_navigation_and_color_tools() -> None:
    window = _window()
    labels = [window.tools.item(row).text() for row in range(window.tools.count())]
    assert {
        "Selecionar",
        "Mão",
        "Zoom",
        "Círculo / Elipse",
        "Polígono",
        "Lápis livre",
        "Conta-gotas",
    } <= set(labels)
    assert "Linha contínua" not in labels
    assert "Polilinha" not in labels
    assert "Path" not in labels
    assert all(window.tools.item(row).toolTip() for row in range(window.tools.count()))
    window.dirty = False
    window.close()


def test_preview_opengl_is_visible_on_main_toolbar() -> None:
    window = _window()
    preview = window._actions["Preview OpenGL"]
    assert preview in window.main_toolbar.actions()
    assert preview.isVisible()
    window.dirty = False
    window.close()


@pytest.mark.parametrize("size", [(1366, 768), (1440, 900), (1920, 1080)])
def test_layout_preserves_a_dominant_canvas_at_supported_sizes(size: tuple[int, int]) -> None:
    window = _window()
    window.resize(*size)
    window.show()
    QApplication.processEvents()
    assert window.canvas.width() >= window.tools.width() * 2
    assert window.canvas.height() >= 500
    window.dirty = False
    window.close()


def test_properties_rotation_updates_code_and_round_trips_back_to_scene() -> None:
    window = _window()
    rectangle = SceneObject.rectangle(Point(60, 20), Point(80, 30))
    window._add_object(rectangle)
    window.rotation_spin.setValue(37)
    window.stroke_width_spin.setValue(2.5)
    window._apply_properties()
    code = window.code.toPlainText()
    assert "glRotatef(37.0, 0.0, 0.0, 1.0)" in code
    assert "glLineWidth(2.5)" in code
    parsed = parse_code(code)
    assert parsed.valid and parsed.scene
    assert parsed.scene.objects[0].rotation == pytest.approx(37)
    edited = code.replace("glRotatef(37.0", "glRotatef(52.0", 1)
    window.code.setPlainText(edited)
    window._apply_code_edit()
    assert window.scene_model.objects[0].rotation == pytest.approx(52)
    window.dirty = False
    window.close()
