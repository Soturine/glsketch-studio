import os
from dataclasses import dataclass

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import QPointF, Qt
from PySide6.QtWidgets import QApplication

from glsketch.codegen import generate_code
from glsketch.domain import Color, ObjectKind, Point, Scene, SceneObject, bounds, center
from glsketch.domain.transforms import transformed_vertices
from glsketch.parsing import parse_code
from glsketch.ui.canvas import OpenGLCanvas
from glsketch.ui.main_window import MainWindow


@dataclass
class PointerEvent:
    position_value: QPointF
    button_value: Qt.MouseButton = Qt.MouseButton.LeftButton
    modifiers_value: Qt.KeyboardModifier = Qt.KeyboardModifier.NoModifier

    def position(self) -> QPointF:
        return self.position_value

    def button(self):
        return self.button_value

    def modifiers(self):
        return self.modifiers_value


def _app() -> QApplication:
    return QApplication.instance() or QApplication([])


def _screen(canvas: OpenGLCanvas, point: Point) -> QPointF:
    left, right, bottom, top = canvas._view_bounds()
    return QPointF(
        (point.x - left) / (right - left) * canvas.width(),
        (top - point.y) / (top - bottom) * canvas.height(),
    )


@pytest.mark.parametrize("point", [Point(20, 20), Point(10, 20)])
def test_existing_object_wins_over_active_square_tool(point: Point) -> None:
    _app()
    square = SceneObject.rectangle(Point(10, 10), Point(30, 30), name="Quadrado")
    scene = Scene(objects=[square])
    canvas = OpenGLCanvas(scene)
    canvas.resize(600, 600)
    canvas.set_tool("square")
    created = []
    canvas.object_created.connect(created.append)
    event = PointerEvent(_screen(canvas, point))
    canvas.mousePressEvent(event)
    canvas.mouseReleaseEvent(event)
    assert created == []
    assert canvas.selected_object_id() == square.id
    canvas.close()


def test_creation_auto_selects_and_returns_to_select_tool() -> None:
    _app()
    window = MainWindow()
    window.tools.setCurrentRow(3)
    square = SceneObject.rectangle(Point(10, 10), Point(30, 30), name="Quadrado")
    window._add_object(square)
    assert window.tools.currentItem().data(Qt.ItemDataRole.UserRole) == "select"
    assert window.canvas.selected_object_id() == square.id
    window.dirty = False
    window.close()


def test_selection_has_eight_resize_handles_and_rotation_corner_zone() -> None:
    _app()
    rectangle = SceneObject.rectangle(Point(10, 20), Point(30, 40))
    canvas = OpenGLCanvas(Scene(objects=[rectangle]))
    canvas.resize(600, 600)
    canvas.select_object(rectangle.id)
    handles = canvas._handle_points((10, 30, 20, 40))
    assert set(handles) == {
        "top_left",
        "top_center",
        "top_right",
        "middle_left",
        "middle_right",
        "bottom_left",
        "bottom_center",
        "bottom_right",
    }
    tolerance = canvas._pick_tolerance()
    assert canvas._rotation_corner_at(
        Point(30 + tolerance * 2, 40 + tolerance * 2)
    ) == "top_right"
    canvas.close()


def test_rotation_uses_object_center_in_code_and_canvas_math() -> None:
    rectangle = SceneObject.rectangle(Point(60, 20), Point(80, 30))
    original_center = center(rectangle.vertices)
    rectangle.rotation = 90
    code = generate_code(Scene(objects=[rectangle]))
    assert "glTranslatef(70.0, 25.0, 0.0)" in code
    assert "glRotatef(90.0, 0.0, 0.0, 1.0)" in code
    assert "glTranslatef(-70.0, -25.0, 0.0)" in code
    assert center(transformed_vertices(rectangle)) == pytest.approx(original_center)
    parsed = parse_code(code)
    assert parsed.valid and parsed.scene
    assert parsed.scene.objects[0].vertices == rectangle.vertices
    assert parsed.scene.objects[0].rotation == 90


def test_closed_path_fill_and_bucket_semantics() -> None:
    _app()
    path = SceneObject.create(
        ObjectKind.LINE_STRIP,
        [Point(10, 10), Point(30, 10), Point(20, 30)],
    )
    scene = Scene(objects=[path])
    canvas = OpenGLCanvas(scene)
    canvas.resize(600, 600)
    canvas.current_fill_color = Color(1, 0, 0)
    canvas.set_tool("bucket")
    canvas.mousePressEvent(PointerEvent(_screen(canvas, Point(20, 15))))
    assert not path.fill_enabled
    path.set_closed_path(True)
    canvas.mousePressEvent(PointerEvent(_screen(canvas, Point(20, 15))))
    assert path.fill_enabled and path.fill_color == Color(1, 0, 0)
    assert "GL_TRIANGLES" in generate_code(scene) or "GL_POLYGON" in generate_code(scene)
    path.set_closed_path(False)
    assert not path.fill_enabled and path.kind == ObjectKind.LINE_STRIP
    canvas.close()


def test_multi_selection_rotate_flip_and_alignment_are_single_history_steps() -> None:
    _app()
    window = MainWindow()
    first = SceneObject.rectangle(Point(10, 10), Point(20, 20))
    second = SceneObject.rectangle(Point(40, 30), Point(50, 40))
    window.scene_model.objects = [first, second]
    window.canvas._set_selection([first.id, second.id])
    before = window.history._index
    window.rotate_selected(90)
    assert window.history._index == before + 1
    before = window.history._index
    window.flip_selected(True)
    assert window.history._index == before + 1
    window.align_selected("top")
    assert max(point.y for point in first.vertices) == pytest.approx(
        max(point.y for point in second.vertices)
    )
    window.dirty = False
    window.close()


@pytest.mark.parametrize(
    ("handle", "target", "boundary", "expected"),
    [
        ("top_left", Point(5, 35), 0, 5),
        ("top_center", Point(20, 35), 3, 35),
        ("top_right", Point(35, 35), 1, 35),
        ("middle_left", Point(5, 20), 0, 5),
        ("middle_right", Point(35, 20), 1, 35),
        ("bottom_left", Point(5, 5), 2, 5),
        ("bottom_center", Point(20, 5), 2, 5),
        ("bottom_right", Point(35, 5), 1, 35),
    ],
)
def test_each_resize_handle_updates_its_boundary(
    handle: str, target: Point, boundary: int, expected: float
) -> None:
    _app()
    rectangle = SceneObject.rectangle(Point(10, 10), Point(30, 30))
    canvas = OpenGLCanvas(Scene(objects=[rectangle]))
    canvas.resize(600, 600)
    canvas.select_object(rectangle.id)
    start = canvas._handle_points((10, 30, 10, 30))[handle]
    ctrl = Qt.KeyboardModifier.ControlModifier
    canvas.mousePressEvent(PointerEvent(_screen(canvas, start), modifiers_value=ctrl))
    canvas.mouseMoveEvent(PointerEvent(_screen(canvas, target), modifiers_value=ctrl))
    canvas.mouseReleaseEvent(PointerEvent(_screen(canvas, target), modifiers_value=ctrl))
    assert bounds(rectangle.vertices)[boundary] == pytest.approx(expected)
    canvas.close()


def test_resize_shift_preserves_ratio_alt_uses_center_and_ctrl_disables_snap() -> None:
    _app()
    rectangle = SceneObject.rectangle(Point(10, 10), Point(30, 20))
    canvas = OpenGLCanvas(Scene(objects=[rectangle]))
    canvas.resize(600, 600)
    canvas.select_object(rectangle.id)
    start = canvas._handle_points((10, 30, 10, 20))["middle_right"]
    modifiers = (
        Qt.KeyboardModifier.ShiftModifier
        | Qt.KeyboardModifier.AltModifier
        | Qt.KeyboardModifier.ControlModifier
    )
    canvas.mousePressEvent(PointerEvent(_screen(canvas, start), modifiers_value=modifiers))
    canvas.mouseMoveEvent(PointerEvent(_screen(canvas, Point(37.3, 15)), modifiers_value=modifiers))
    left, right, bottom, top = bounds(rectangle.vertices)
    assert (left + right) / 2 == pytest.approx(20)
    assert (bottom + top) / 2 == pytest.approx(15)
    assert (right - left) / (top - bottom) == pytest.approx(2)
    assert right == pytest.approx(37.3)
    canvas.close()


def test_rotation_remains_available_during_vertex_edit_as_one_history_step() -> None:
    _app()
    window = MainWindow()
    rectangle = SceneObject.rectangle(Point(60, 20), Point(80, 30))
    window.scene_model.objects = [rectangle]
    window.canvas.set_model(window.scene_model)
    window.canvas.resize(600, 600)
    window.canvas.select_object(rectangle.id)
    window.canvas.enter_vertex_mode()
    box = window.canvas._selection_bounds()
    assert box is not None
    pivot = center(rectangle.vertices)
    tolerance = window.canvas._pick_tolerance()
    rotation = Point(box[1] + tolerance * 2, box[3] + tolerance * 2)
    target = Point(
        pivot.x + (rotation.y - pivot.y),
        pivot.y - (rotation.x - pivot.x),
    )
    ctrl = Qt.KeyboardModifier.ControlModifier
    before = window.history._index
    window.canvas.mousePressEvent(
        PointerEvent(_screen(window.canvas, rotation), modifiers_value=ctrl)
    )
    window.canvas.mouseMoveEvent(
        PointerEvent(
            _screen(window.canvas, target),
            modifiers_value=ctrl,
        )
    )
    window.canvas.mouseReleaseEvent(
        PointerEvent(
            _screen(window.canvas, target),
            modifiers_value=ctrl,
        )
    )
    assert window.canvas._vertex_mode
    assert rectangle.rotation == pytest.approx(-90)
    assert center(transformed_vertices(rectangle)) == pytest.approx(pivot)
    assert window.history._index == before + 1
    assert "glRotatef(-90.0, 0.0, 0.0, 1.0)" in window.code.toPlainText()
    parsed = parse_code(window.code.toPlainText())
    assert parsed.valid and parsed.scene
    assert parsed.scene.objects[0].rotation == pytest.approx(rectangle.rotation)
    window.dirty = False
    window.close()


def test_vector_eyedropper_copies_object_colors_without_mutating_scene() -> None:
    _app()
    rectangle = SceneObject.rectangle(Point(10, 10), Point(30, 30))
    rectangle.fill_color = Color.from_hex("#E94D25")
    rectangle.stroke_color = Color.from_hex("#172033")
    scene = Scene(objects=[rectangle])
    before = scene.to_dict()
    canvas = OpenGLCanvas(scene)
    canvas.resize(600, 600)
    canvas.current_stroke_color = Color.from_hex("#FFFFFF")
    canvas.set_tool("eyedropper")
    canvas.mousePressEvent(PointerEvent(_screen(canvas, Point(20, 20))))
    assert canvas.current_fill_color == rectangle.fill_color
    assert canvas.current_stroke_color == Color.from_hex("#FFFFFF")
    canvas.mousePressEvent(
        PointerEvent(
            _screen(canvas, Point(20, 20)),
            button_value=Qt.MouseButton.RightButton,
        )
    )
    assert canvas.current_stroke_color == rectangle.stroke_color
    assert canvas.selected_object_id() == rectangle.id
    assert scene.to_dict() == before
    canvas.close()


def test_bucket_changes_fill_on_regular_shape_and_reports_feedback() -> None:
    _app()
    rectangle = SceneObject.rectangle(Point(10, 10), Point(30, 30))
    canvas = OpenGLCanvas(Scene(objects=[rectangle]))
    canvas.resize(600, 600)
    canvas.current_fill_color = Color.from_hex("#E94D25")
    messages: list[str] = []
    canvas.feedback.connect(messages.append)
    canvas.set_tool("bucket")
    canvas.mousePressEvent(PointerEvent(_screen(canvas, Point(20, 20))))
    assert rectangle.fill_enabled
    assert rectangle.fill_color == Color.from_hex("#E94D25")
    assert messages[-1] == "Preenchimento aplicado: #E94D25"
    canvas.close()


def test_rotation_hover_zone_is_outside_corner_and_pivot_is_transient() -> None:
    _app()
    rectangle = SceneObject.rectangle(Point(10, 10), Point(30, 30))
    canvas = OpenGLCanvas(Scene(objects=[rectangle]))
    canvas.resize(600, 600)
    canvas.select_object(rectangle.id)
    tolerance = canvas._pick_tolerance()
    hover = Point(30 + tolerance * 2, 30 + tolerance * 2)
    assert canvas._rotation_corner_at(hover) == "top_right"
    assert canvas._handle_at(hover) == "rotation"
    assert not canvas._pivot_is_visible()
    canvas.mousePressEvent(
        PointerEvent(
            _screen(canvas, hover),
            modifiers_value=Qt.KeyboardModifier.ControlModifier,
        )
    )
    assert canvas._pivot_is_visible()
    canvas.close()
