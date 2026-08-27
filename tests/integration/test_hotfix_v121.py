import os
from dataclasses import dataclass

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication

from glsketch.domain import Color, ObjectKind, Point, ReferenceImage, Scene, SceneObject
from glsketch.domain.transforms import bounds, center, transformed_vertices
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


@dataclass
class KeyEvent:
    key_value: Qt.Key

    def key(self):
        return self.key_value


def _app() -> QApplication:
    return QApplication.instance() or QApplication([])


def _screen(canvas: OpenGLCanvas, point: Point) -> QPointF:
    left, right, bottom, top = canvas._view_bounds()
    return QPointF(
        (point.x - left) / (right - left) * canvas.width(),
        (top - point.y) / (top - bottom) * canvas.height(),
    )


def _shape(kind: ObjectKind) -> SceneObject:
    if kind == ObjectKind.RECTANGLE:
        return SceneObject.rectangle(Point(23, 23), Point(47, 41))
    if kind == ObjectKind.STAR:
        return SceneObject.star(Point(23, 23), Point(47, 47))
    return SceneObject.create(
        ObjectKind.POLYGON,
        [Point(23, 23), Point(49, 27), Point(43, 47), Point(27, 43)],
    )


@pytest.mark.parametrize("kind", [ObjectKind.RECTANGLE, ObjectKind.STAR, ObjectKind.POLYGON])
def test_snap_on_rotation_press_matches_hover_and_commits_once(kind: ObjectKind) -> None:
    _app()
    obj = _shape(kind)
    canvas = OpenGLCanvas(Scene(objects=[obj]))
    canvas.resize(600, 600)
    canvas.select_object(obj.id)
    canvas.model.canvas.snap_to_grid = True
    canvas.model.canvas.grid_size = 20
    box = canvas._selection_bounds()
    assert box
    tolerance = canvas._pick_tolerance()
    start = Point(box[1] + tolerance * 2, box[3] + tolerance * 2)
    pivot = Point((box[0] + box[1]) / 2, (box[2] + box[3]) / 2)
    target = Point(pivot.x + (start.y - pivot.y), pivot.y - (start.x - pivot.x))
    original_center = center(transformed_vertices(obj))
    changes: list[bool] = []
    canvas.model_changed.connect(lambda: changes.append(True))

    canvas.mouseMoveEventCursor(start)
    assert canvas._rotation_corner_at(start)
    canvas.mousePressEvent(PointerEvent(_screen(canvas, start)))
    assert canvas._rotate_data is not None
    assert canvas._drag_data is None
    canvas.mouseMoveEvent(PointerEvent(_screen(canvas, target)))
    assert obj.rotation == pytest.approx(-90)
    assert center(transformed_vertices(obj)) == pytest.approx(original_center)
    canvas.mouseReleaseEvent(PointerEvent(_screen(canvas, target)))
    assert changes == [True]
    canvas.close()


def test_rotation_shift_snaps_to_15_and_escape_restores_original() -> None:
    _app()
    obj = SceneObject.rectangle(Point(23, 23), Point(47, 41))
    original = obj.to_dict()
    canvas = OpenGLCanvas(Scene(objects=[obj]))
    canvas.resize(600, 600)
    canvas.select_object(obj.id)
    box = canvas._selection_bounds()
    assert box
    tolerance = canvas._pick_tolerance()
    start = Point(box[1] + tolerance * 2, box[3] + tolerance * 2)
    target = Point(start.x - 7.3, start.y + 5.1)
    shift = Qt.KeyboardModifier.ShiftModifier
    canvas.mousePressEvent(PointerEvent(_screen(canvas, start)))
    canvas.mouseMoveEvent(PointerEvent(_screen(canvas, target), modifiers_value=shift))
    assert obj.rotation % 15 == pytest.approx(0)
    canvas.keyPressEvent(KeyEvent(Qt.Key.Key_Escape))
    assert obj.to_dict() == original
    assert canvas._rotate_data is None
    canvas.close()


def test_multi_selection_rotation_keeps_group_center_and_commits_once() -> None:
    _app()
    first = SceneObject.rectangle(Point(10, 10), Point(20, 20))
    second = SceneObject.rectangle(Point(40, 30), Point(50, 45))
    canvas = OpenGLCanvas(Scene(objects=[first, second]))
    canvas.resize(600, 600)
    canvas._set_selection([first.id, second.id])
    box = canvas._selection_bounds()
    assert box
    tolerance = canvas._pick_tolerance()
    start = Point(box[1] + tolerance * 2, box[3] + tolerance * 2)
    pivot = Point((box[0] + box[1]) / 2, (box[2] + box[3]) / 2)
    target = Point(pivot.x + (start.y - pivot.y), pivot.y - (start.x - pivot.x))
    before_center = center(
        [point for obj in (first, second) for point in transformed_vertices(obj)]
    )
    changes: list[bool] = []
    canvas.model_changed.connect(lambda: changes.append(True))
    canvas.mousePressEvent(PointerEvent(_screen(canvas, start)))
    canvas.mouseMoveEvent(PointerEvent(_screen(canvas, target)))
    canvas.mouseReleaseEvent(PointerEvent(_screen(canvas, target)))
    after_center = center(
        [point for obj in (first, second) for point in transformed_vertices(obj)]
    )
    assert after_center == pytest.approx(before_center)
    assert first.rotation == pytest.approx(-90)
    assert second.rotation == pytest.approx(-90)
    assert changes == [True]
    canvas.close()


def test_bucket_and_eyedropper_use_raw_hit_test_with_snap_on() -> None:
    _app()
    rectangle = SceneObject.rectangle(Point(7, 7), Point(13, 13))
    rectangle.stroke_color = Color.from_hex("#172333")
    canvas = OpenGLCanvas(Scene(objects=[rectangle]))
    canvas.resize(600, 600)
    canvas.model.canvas.snap_to_grid = True
    canvas.model.canvas.grid_size = 20
    click = _screen(canvas, Point(10, 10))

    canvas.current_fill_color = Color.from_hex("#2F86F6")
    canvas.set_tool("bucket")
    canvas.mousePressEvent(PointerEvent(click))
    assert rectangle.fill_enabled
    assert rectangle.fill_color.to_hex() == "#2F86F6"

    canvas.current_fill_color = Color.from_hex("#FFFFFF")
    canvas.current_stroke_color = Color.from_hex("#FFFFFF")
    canvas.set_tool("eyedropper")
    canvas.mousePressEvent(PointerEvent(click))
    assert canvas.current_fill_color.to_hex() == "#2F86F6"
    canvas.mousePressEvent(PointerEvent(click, button_value=Qt.MouseButton.RightButton))
    assert canvas.current_stroke_color.to_hex() == "#172333"
    canvas.close()


def test_bucket_updates_code_and_is_one_undo_step() -> None:
    _app()
    window = MainWindow()
    rectangle = SceneObject.rectangle(Point(7, 7), Point(13, 13))
    window._add_object(rectangle)
    window.canvas.resize(600, 600)
    window.scene_model.canvas.grid_size = 20
    window.scene_model.canvas.snap_to_grid = True
    window.canvas.current_fill_color = Color.from_hex("#2F86F6")
    window.canvas.set_tool("bucket")
    before = window.history._index
    window.canvas.mousePressEvent(PointerEvent(_screen(window.canvas, Point(10, 10))))
    assert window.history._index == before + 1
    assert "glColor3f(0.184314, 0.52549, 0.964706)" in window.code.toPlainText()
    window.undo()
    restored = window.scene_model.objects[0]
    assert restored.fill_color.to_hex() != "#2F86F6"
    window.dirty = False
    window.close()


def test_reference_does_not_block_move_resize_rotate_bucket_or_eyedropper(tmp_path) -> None:
    _app()
    image_path = tmp_path / "reference.png"
    image = QImage(8, 8, QImage.Format.Format_RGBA8888)
    image.fill(Qt.GlobalColor.white)
    assert image.save(str(image_path))
    rectangle = SceneObject.rectangle(Point(23, 23), Point(47, 41))
    scene = Scene(
        objects=[rectangle],
        reference_images=[ReferenceImage(str(image_path), locked=True)],
    )
    canvas = OpenGLCanvas(scene)
    canvas.resize(600, 600)
    scene.canvas.snap_to_grid = True
    scene.canvas.grid_size = 5

    canvas.mousePressEvent(PointerEvent(_screen(canvas, Point(30, 30))))
    canvas.mouseMoveEvent(PointerEvent(_screen(canvas, Point(35, 35))))
    canvas.mouseReleaseEvent(PointerEvent(_screen(canvas, Point(35, 35))))
    assert bounds(rectangle.vertices) == pytest.approx((28, 52, 28, 46))

    canvas.select_object(rectangle.id)
    box = canvas._selection_bounds()
    assert box
    right = canvas._handle_points(box)["middle_right"]
    canvas.mousePressEvent(PointerEvent(_screen(canvas, right)))
    canvas.mouseMoveEvent(PointerEvent(_screen(canvas, Point(57, 37))))
    canvas.mouseReleaseEvent(PointerEvent(_screen(canvas, Point(57, 37))))
    assert bounds(rectangle.vertices)[1] == pytest.approx(55)

    box = canvas._selection_bounds()
    assert box
    tolerance = canvas._pick_tolerance()
    rotate = Point(box[1] + tolerance * 2, box[3] + tolerance * 2)
    pivot = Point((box[0] + box[1]) / 2, (box[2] + box[3]) / 2)
    target = Point(pivot.x + (rotate.y - pivot.y), pivot.y - (rotate.x - pivot.x))
    canvas.mousePressEvent(PointerEvent(_screen(canvas, rotate)))
    canvas.mouseMoveEvent(PointerEvent(_screen(canvas, target)))
    canvas.mouseReleaseEvent(PointerEvent(_screen(canvas, target)))
    assert rectangle.rotation == pytest.approx(-90)

    target_point = center(transformed_vertices(rectangle))
    canvas.current_fill_color = Color.from_hex("#2F86F6")
    canvas.set_tool("bucket")
    canvas.mousePressEvent(PointerEvent(_screen(canvas, target_point)))
    assert rectangle.fill_color.to_hex() == "#2F86F6"
    canvas.set_tool("eyedropper")
    canvas.mousePressEvent(PointerEvent(_screen(canvas, target_point)))
    assert canvas.current_fill_color.to_hex() == "#2F86F6"

    before = scene.objects[0].to_dict()
    scene.reference_images[0].visible = False
    scene.reference_images.clear()
    assert scene.objects[0].to_dict() == before
    canvas.close()
