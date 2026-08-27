import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QGroupBox

from glsketch.domain import ObjectKind, Point, SceneObject
from glsketch.ui.main_window import MainWindow


def _window() -> MainWindow:
    _app = QApplication.instance() or QApplication([])
    return MainWindow()


def test_properties_are_grouped_and_color_swatches_show_hex_values() -> None:
    window = _window()
    rectangle = SceneObject.rectangle(Point(10, 10), Point(30, 20))
    window._add_object(rectangle)
    sections = {group.title() for group in window.properties.findChildren(QGroupBox)}
    assert sections == {"TRANSFORMAR", "APARÊNCIA", "GEOMETRIA", "OBJETO"}
    assert rectangle.fill_color.to_hex() in window.fill_button.text()
    assert rectangle.stroke_color.to_hex() in window.stroke_button.text()
    window.dirty = False
    window.close()


def test_layer_rows_expose_visibility_lock_icon_and_operations() -> None:
    window = _window()
    rectangle = SceneObject.rectangle(Point(10, 10), Point(30, 20))
    window._add_object(rectangle)
    item = window.layers.item(0)
    assert "visível" in item.toolTip()
    assert not item.icon().isNull()
    window.toggle_selected_visibility()
    assert not rectangle.visible
    assert "oculta" in window.layers.item(0).toolTip()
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
    assert {"Selecionar", "Mão", "Zoom", "Elipse", "Path", "Conta-gotas"} <= set(labels)
    assert all(window.tools.item(row).toolTip() for row in range(window.tools.count()))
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
