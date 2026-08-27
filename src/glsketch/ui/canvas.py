from __future__ import annotations

from math import atan2, cos, degrees, hypot, pi, sin
from pathlib import Path

from OpenGL.GL import (
    GL_BLEND,
    GL_COLOR_BUFFER_BIT,
    GL_CURRENT_BIT,
    GL_ENABLE_BIT,
    GL_LINE_LOOP,
    GL_LINE_SMOOTH,
    GL_LINE_STRIP,
    GL_LINES,
    GL_MODELVIEW,
    GL_NEAREST,
    GL_ONE_MINUS_SRC_ALPHA,
    GL_POINTS,
    GL_POLYGON,
    GL_PROJECTION,
    GL_QUAD_STRIP,
    GL_QUADS,
    GL_RGBA,
    GL_SRC_ALPHA,
    GL_TEXTURE_2D,
    GL_TEXTURE_BIT,
    GL_TEXTURE_MAG_FILTER,
    GL_TEXTURE_MIN_FILTER,
    GL_TRIANGLE_FAN,
    GL_TRIANGLE_STRIP,
    GL_TRIANGLES,
    GL_UNSIGNED_BYTE,
    glBegin,
    glBindTexture,
    glBlendFunc,
    glClear,
    glClearColor,
    glColor3f,
    glColor4f,
    glDeleteTextures,
    glEnable,
    glEnd,
    glGenTextures,
    glLineWidth,
    glLoadIdentity,
    glMatrixMode,
    glPopAttrib,
    glPopMatrix,
    glPushAttrib,
    glPushMatrix,
    glRotatef,
    glScalef,
    glTexCoord2f,
    glTexImage2D,
    glTexParameteri,
    glTranslatef,
    glVertex2f,
    glViewport,
)
from OpenGL.GLU import gluOrtho2D
from OpenGL.GLUT import (
    GLUT_BITMAP_8_BY_13,
    GLUT_BITMAP_9_BY_15,
    GLUT_BITMAP_HELVETICA_10,
    GLUT_BITMAP_HELVETICA_12,
    GLUT_BITMAP_HELVETICA_18,
    GLUT_BITMAP_TIMES_ROMAN_10,
    GLUT_BITMAP_TIMES_ROMAN_24,
    glutBitmapCharacter,
)
from PySide6.QtCore import QPointF, Qt, Signal
from PySide6.QtGui import QColor, QImage
from PySide6.QtOpenGLWidgets import QOpenGLWidget

from glsketch.domain.geometry import is_convex, triangulate
from glsketch.domain.objects import Color, ObjectKind, Point, SceneObject
from glsketch.domain.scene import ReferenceImage, Scene
from glsketch.domain.transforms import bounds, center, transformed_vertices
from glsketch.text import DEFAULT_GLUT_BITMAP_FONT
from glsketch.ui.tool_icons import rotation_cursor

_PRIMITIVES = {
    ObjectKind.POINTS: GL_POINTS,
    ObjectKind.LINE: GL_LINES,
    ObjectKind.LINE_STRIP: GL_LINE_STRIP,
    ObjectKind.LINE_LOOP: GL_LINE_LOOP,
    ObjectKind.RECTANGLE: GL_QUADS,
    ObjectKind.TRIANGLE: GL_TRIANGLES,
    ObjectKind.TRIANGLE_STRIP: GL_TRIANGLE_STRIP,
    ObjectKind.QUAD_STRIP: GL_QUAD_STRIP,
    ObjectKind.POLYGON: GL_POLYGON,
    ObjectKind.ELLIPSE: GL_TRIANGLE_FAN,
    ObjectKind.STAR: GL_POLYGON,
}

_BITMAP_FONTS = {
    "GLUT_BITMAP_8_BY_13": GLUT_BITMAP_8_BY_13,
    "GLUT_BITMAP_9_BY_15": GLUT_BITMAP_9_BY_15,
    "GLUT_BITMAP_TIMES_ROMAN_10": GLUT_BITMAP_TIMES_ROMAN_10,
    "GLUT_BITMAP_TIMES_ROMAN_24": GLUT_BITMAP_TIMES_ROMAN_24,
    "GLUT_BITMAP_HELVETICA_10": GLUT_BITMAP_HELVETICA_10,
    "GLUT_BITMAP_HELVETICA_12": GLUT_BITMAP_HELVETICA_12,
    "GLUT_BITMAP_HELVETICA_18": GLUT_BITMAP_HELVETICA_18,
}


def _distance_to_segment(point: Point, start: Point, end: Point) -> float:
    dx, dy = end.x - start.x, end.y - start.y
    if dx == 0 and dy == 0:
        return hypot(point.x - start.x, point.y - start.y)
    amount = max(
        0.0,
        min(1.0, ((point.x - start.x) * dx + (point.y - start.y) * dy) / (dx * dx + dy * dy)),
    )
    closest = Point(start.x + amount * dx, start.y + amount * dy)
    return hypot(point.x - closest.x, point.y - closest.y)


def _point_in_polygon(point: Point, vertices: list[Point]) -> bool:
    inside = False
    previous = vertices[-1] if vertices else point
    for current in vertices:
        crosses = (current.y > point.y) != (previous.y > point.y)
        if crosses:
            intersection = (previous.x - current.x) * (point.y - current.y) / (
                previous.y - current.y
            ) + current.x
            if point.x < intersection:
                inside = not inside
        previous = current
    return inside


class OpenGLCanvas(QOpenGLWidget):
    """Interactive scene adapter rendered exclusively with PyOpenGL."""

    object_created = Signal(object)
    model_changed = Signal()
    object_selected = Signal(str)
    selection_changed = Signal(object)
    tool_changed = Signal(str)
    feedback = Signal(str)
    color_sampled = Signal(str, object)
    cursor_position = Signal(float, float)
    zoom_changed = Signal(int)
    text_requested = Signal(float, float)

    def __init__(self, model: Scene, parent=None) -> None:
        super().__init__(parent)
        self.model = model
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._tool = "select"
        self._selected_id: str | None = None
        self._selected_ids: list[str] = []
        self._vertex_mode = False
        self._active_vertex: int | None = None
        self._keep_tool_active = False
        self.current_fill_color = Color(0.18, 0.55, 0.96)
        self.current_stroke_color = Color(0.08, 0.12, 0.18)
        self._start: Point | None = None
        self._hover: Point | None = None
        self._pending_points: list[Point] = []
        self._pan_start: QPointF | None = None
        self._pan_origin = (0.0, 0.0)
        self._pan_x = 0.0
        self._pan_y = 0.0
        self._zoom = 1.0
        self._drag_data: tuple[Point, dict[str, list[Point]]] | None = None
        self._resize_data: (
            tuple[str, tuple[float, float, float, float], dict[str, list[Point]]] | None
        ) = None
        self._rotate_data: tuple[float, Point, dict[str, tuple[list[Point], float]]] | None = None
        self._vertex_data: tuple[str, int, list[Point]] | None = None
        self._marquee_start: Point | None = None
        self._space_down = False
        self._temporary_tool: str | None = None
        self._close_pending = False
        self._hover_rotation_corner: str | None = None
        self._textures: dict[str, tuple[int, int, int, int, int]] = {}

    def initializeGL(self) -> None:  # noqa: N802
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glEnable(GL_LINE_SMOOTH)
        context = self.context()
        if context:
            context.aboutToBeDestroyed.connect(self._cleanup_textures)

    def resizeGL(self, width: int, height: int) -> None:  # noqa: N802
        glViewport(0, 0, max(1, width), max(1, height))

    def paintGL(self) -> None:  # noqa: N802
        background = QColor(self.model.canvas.background)
        glClearColor(background.redF(), background.greenF(), background.blueF(), 1.0)
        glClear(GL_COLOR_BUFFER_BIT)
        left, right, bottom, top = self._view_bounds()
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluOrtho2D(left, right, bottom, top)
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()
        self._render_grid(left, right, bottom, top)
        self._render_reference_images()
        for obj in self.model.objects:
            if obj.visible:
                self._render_object(obj)
        self._render_pending()
        self._render_drag_preview()
        self._render_selection()

    def _view_bounds(self) -> tuple[float, float, float, float]:
        canvas = self.model.canvas
        span_x = (canvas.right - canvas.left) / self._zoom
        span_y = (canvas.top - canvas.bottom) / self._zoom
        widget_aspect = max(1, self.width()) / max(1, self.height())
        world_aspect = span_x / max(span_y, 1e-9)
        if widget_aspect > world_aspect:
            span_x = span_y * widget_aspect
        else:
            span_y = span_x / widget_aspect
        center_x = (canvas.left + canvas.right) / 2 + self._pan_x
        center_y = (canvas.bottom + canvas.top) / 2 + self._pan_y
        return (
            center_x - span_x / 2,
            center_x + span_x / 2,
            center_y - span_y / 2,
            center_y + span_y / 2,
        )

    def _screen_to_world(self, position: QPointF, *, snap: bool = False) -> Point:
        left, right, bottom, top = self._view_bounds()
        x = left + position.x() / max(1, self.width()) * (right - left)
        y = top - position.y() / max(1, self.height()) * (top - bottom)
        if snap and self.model.canvas.snap_to_grid and self.model.canvas.grid_size > 0:
            size = self.model.canvas.grid_size
            x, y = round(x / size) * size, round(y / size) * size
        return Point(float(x), float(y))

    def _render_grid(self, left: float, right: float, bottom: float, top: float) -> None:
        canvas = self.model.canvas
        if canvas.show_grid and canvas.grid_size > 0:
            glColor3f(0.86, 0.89, 0.92)
            glLineWidth(1.0)
            glBegin(GL_LINES)
            x = int(left // canvas.grid_size) * canvas.grid_size
            while x <= right:
                glVertex2f(x, bottom)
                glVertex2f(x, top)
                x += canvas.grid_size
            y = int(bottom // canvas.grid_size) * canvas.grid_size
            while y <= top:
                glVertex2f(left, y)
                glVertex2f(right, y)
                y += canvas.grid_size
            glEnd()
        glColor3f(0.55, 0.62, 0.70)
        glBegin(GL_LINES)
        glVertex2f(left, 0.0)
        glVertex2f(right, 0.0)
        glVertex2f(0.0, bottom)
        glVertex2f(0.0, top)
        glEnd()

    def _render_reference_images(self) -> None:
        active_paths = {str(Path(item.path).resolve()) for item in self.model.reference_images}
        stale_paths = set(self._textures) - active_paths
        if stale_paths:
            glDeleteTextures([self._textures[path][0] for path in stale_paths])
            for path in stale_paths:
                self._textures.pop(path, None)
        for reference in self.model.reference_images:
            if not reference.visible:
                continue
            texture = self._texture_for(reference)
            if texture is None:
                continue
            glPushAttrib(GL_CURRENT_BIT | GL_ENABLE_BIT | GL_COLOR_BUFFER_BIT | GL_TEXTURE_BIT)
            glMatrixMode(GL_MODELVIEW)
            glPushMatrix()
            try:
                glEnable(GL_TEXTURE_2D)
                glBindTexture(GL_TEXTURE_2D, texture)
                glColor4f(1.0, 1.0, 1.0, reference.opacity)
                glBegin(GL_QUADS)
                for u, v, x, y in (
                    (0.0, 0.0, reference.x, reference.y),
                    (1.0, 0.0, reference.x + reference.width, reference.y),
                    (1.0, 1.0, reference.x + reference.width, reference.y + reference.height),
                    (0.0, 1.0, reference.x, reference.y + reference.height),
                ):
                    glTexCoord2f(u, v)
                    glVertex2f(x, y)
                glEnd()
            finally:
                glBindTexture(GL_TEXTURE_2D, 0)
                glPopMatrix()
                glPopAttrib()
                glMatrixMode(GL_MODELVIEW)

    def _texture_for(self, reference: ReferenceImage) -> int | None:
        path = str(Path(reference.path).resolve())
        source = Path(path)
        try:
            stat = source.stat()
        except OSError:
            return None
        cached = self._textures.get(path)
        if cached and cached[3:] == (stat.st_mtime_ns, stat.st_size):
            return cached[0]
        if cached:
            glDeleteTextures([cached[0]])
        image = QImage(path).convertToFormat(QImage.Format.Format_RGBA8888).mirrored()
        if image.isNull():
            return None
        texture = int(glGenTextures(1))
        glBindTexture(GL_TEXTURE_2D, texture)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST)
        glTexImage2D(
            GL_TEXTURE_2D,
            0,
            GL_RGBA,
            image.width(),
            image.height(),
            0,
            GL_RGBA,
            GL_UNSIGNED_BYTE,
            image.bits().tobytes(),
        )
        self._textures[path] = (
            texture,
            image.width(),
            image.height(),
            stat.st_mtime_ns,
            stat.st_size,
        )
        return texture

    def _cleanup_textures(self) -> None:
        if not self._textures:
            return
        self.makeCurrent()
        glDeleteTextures([item[0] for item in self._textures.values()])
        self._textures.clear()
        self.doneCurrent()

    def _render_object(self, obj: SceneObject) -> None:
        glPushMatrix()
        pivot = center(obj.vertices)
        glTranslatef(pivot.x, pivot.y, 0.0)
        if obj.rotation:
            glRotatef(obj.rotation, 0.0, 0.0, 1.0)
        if obj.scale_x != 1.0 or obj.scale_y != 1.0:
            glScalef(obj.scale_x, obj.scale_y, 1.0)
        glTranslatef(-pivot.x, -pivot.y, 0.0)
        if obj.kind == ObjectKind.TEXT:
            if obj.fill_enabled:
                glColor3f(obj.fill_color.r, obj.fill_color.g, obj.fill_color.b)
                self._render_text(obj)
        else:
            line_kind = obj.kind in {
                ObjectKind.POINTS,
                ObjectKind.LINE,
                ObjectKind.LINE_STRIP,
            }
            if obj.fill_enabled and not line_kind:
                glColor3f(obj.fill_color.r, obj.fill_color.g, obj.fill_color.b)
                fill_vertices = obj.vertices
                primitive = _PRIMITIVES[obj.kind]
                if obj.kind == ObjectKind.LINE_LOOP:
                    primitive = GL_POLYGON
                if obj.kind in {
                    ObjectKind.POLYGON,
                    ObjectKind.STAR,
                    ObjectKind.LINE_LOOP,
                } and not is_convex(obj.vertices):
                    primitive = GL_TRIANGLES
                    fill_vertices = [
                        point for triangle in triangulate(obj.vertices) for point in triangle
                    ]
                glBegin(primitive)
                if obj.kind == ObjectKind.ELLIPSE and obj.vertices:
                    center_x = sum(point.x for point in obj.vertices) / len(obj.vertices)
                    center_y = sum(point.y for point in obj.vertices) / len(obj.vertices)
                    glVertex2f(center_x, center_y)
                for point in fill_vertices:
                    glVertex2f(point.x, point.y)
                if obj.kind == ObjectKind.ELLIPSE and obj.vertices:
                    glVertex2f(obj.vertices[0].x, obj.vertices[0].y)
                glEnd()
            if obj.stroke_enabled:
                glColor3f(obj.stroke_color.r, obj.stroke_color.g, obj.stroke_color.b)
                glLineWidth(max(1.0, obj.stroke_width))
                glBegin(_PRIMITIVES[obj.kind] if line_kind else GL_LINE_LOOP)
                for point in obj.vertices:
                    glVertex2f(point.x, point.y)
                glEnd()
        glPopMatrix()

    @staticmethod
    def _render_text(obj: SceneObject) -> None:
        if not obj.vertices:
            return
        from OpenGL.GL import glRasterPos2f

        glRasterPos2f(obj.vertices[0].x, obj.vertices[0].y)
        try:
            font = _BITMAP_FONTS.get(
                str(obj.metadata.get("glut_font", DEFAULT_GLUT_BITMAP_FONT)),
                GLUT_BITMAP_HELVETICA_18,
            )
            for character in obj.text:
                glutBitmapCharacter(font, ord(character))
        except Exception:
            width = max(2.0, len(obj.text) * 1.5)
            x, y = obj.vertices[0].x, obj.vertices[0].y
            glBegin(GL_LINE_LOOP)
            glVertex2f(x, y)
            glVertex2f(x + width, y)
            glVertex2f(x + width, y + 3.0)
            glVertex2f(x, y + 3.0)
            glEnd()

    def _render_pending(self) -> None:
        if not self._pending_points:
            return
        glColor3f(0.15, 0.39, 0.92)
        glLineWidth(2.0)
        glBegin(GL_LINE_STRIP)
        for point in self._pending_points:
            glVertex2f(point.x, point.y)
        if self._hover:
            glVertex2f(self._hover.x, self._hover.y)
        glEnd()
        if self._close_pending:
            first = self._pending_points[0]
            size = self._pick_tolerance() * 0.8
            glColor3f(0.10, 0.70, 0.35)
            glBegin(GL_QUADS)
            glVertex2f(first.x - size, first.y - size)
            glVertex2f(first.x + size, first.y - size)
            glVertex2f(first.x + size, first.y + size)
            glVertex2f(first.x - size, first.y + size)
            glEnd()

    def _render_drag_preview(self) -> None:
        if self._start is None or self._hover is None or self._start == self._hover:
            return
        start, end = self._start, self._hover
        factory = {
            "rectangle": lambda: SceneObject.rectangle(start, end),
            "square": lambda: SceneObject.rectangle(start, self._proportional_end(start, end)),
            "triangle": lambda: SceneObject.triangle(start, end),
            "line": lambda: SceneObject.create(ObjectKind.LINE, [start, end]),
            "ellipse": lambda: SceneObject.ellipse(start, end),
            "star": lambda: SceneObject.star(start, end),
        }.get(self._tool)
        if not factory:
            return
        obj = factory()
        glColor3f(0.11, 0.30, 0.85)
        glLineWidth(2.0)
        glBegin(GL_LINES if obj.kind == ObjectKind.LINE else GL_LINE_LOOP)
        for point in obj.vertices:
            glVertex2f(point.x, point.y)
        glEnd()

    @staticmethod
    def _proportional_end(start: Point, end: Point) -> Point:
        size = max(abs(end.x - start.x), abs(end.y - start.y))
        return Point(
            start.x + size * (1 if end.x >= start.x else -1),
            start.y + size * (1 if end.y >= start.y else -1),
        )

    def _render_selection(self) -> None:
        if self._marquee_start and self._hover:
            glColor3f(0.25, 0.50, 0.95)
            glBegin(GL_LINE_LOOP)
            for point in (
                self._marquee_start,
                Point(self._hover.x, self._marquee_start.y),
                self._hover,
                Point(self._marquee_start.x, self._hover.y),
            ):
                glVertex2f(point.x, point.y)
            glEnd()
        selected = self.selected_objects()
        if not selected:
            return
        vertices = [point for obj in selected for point in self._transformed_vertices(obj)]
        left, right, bottom, top = bounds(vertices)
        glColor3f(0.11, 0.30, 0.85)
        glLineWidth(1.5)
        glBegin(GL_LINE_LOOP)
        for x, y in ((left, bottom), (right, bottom), (right, top), (left, top)):
            glVertex2f(x, y)
        glEnd()
        size = self._pick_tolerance() * 0.55
        pivot = Point((left + right) / 2, (bottom + top) / 2)
        if self._pivot_is_visible():
            glBegin(GL_LINES)
            glVertex2f(pivot.x - size * 1.5, pivot.y)
            glVertex2f(pivot.x + size * 1.5, pivot.y)
            glVertex2f(pivot.x, pivot.y - size * 1.5)
            glVertex2f(pivot.x, pivot.y + size * 1.5)
            glEnd()
            glBegin(GL_LINE_LOOP)
            for index in range(16):
                angle = index * 2 * pi / 16
                glVertex2f(pivot.x + cos(angle) * size, pivot.y + sin(angle) * size)
            glEnd()
        if self._hover_rotation_corner:
            corner = self._handle_points((left, right, bottom, top))[self._hover_rotation_corner]
            start = {
                "top_right": 0,
                "top_left": 90,
                "bottom_left": 180,
                "bottom_right": 270,
            }[self._hover_rotation_corner]
            radius = size * 3.1
            glBegin(GL_LINE_STRIP)
            for index in range(13):
                angle = (start + index * 7.5) * pi / 180
                glVertex2f(corner.x + cos(angle) * radius, corner.y + sin(angle) * radius)
            glEnd()
        handles = (
            self._transformed_vertices(selected[0])
            if self._vertex_mode and len(selected) == 1
            else list(self._handle_points((left, right, bottom, top)).values())
        )
        for point in handles:
            glBegin(GL_QUADS)
            glVertex2f(point.x - size, point.y - size)
            glVertex2f(point.x + size, point.y - size)
            glVertex2f(point.x + size, point.y + size)
            glVertex2f(point.x - size, point.y + size)
            glEnd()

    def _transformed_vertices(self, obj: SceneObject) -> list[Point]:
        return transformed_vertices(obj)

    def _pick_tolerance(self) -> float:
        left, right, _bottom, _top = self._view_bounds()
        return (right - left) * 8 / max(1, self.width())

    def _object_hit(self, obj: SceneObject, point: Point) -> bool:
        if not obj.visible or not obj.vertices:
            return False
        tolerance = self._pick_tolerance()
        vertices = self._transformed_vertices(obj)
        if obj.kind == ObjectKind.POINTS:
            return any(
                hypot(point.x - vertex.x, point.y - vertex.y) <= tolerance for vertex in vertices
            )
        if obj.kind in {ObjectKind.LINE, ObjectKind.LINE_STRIP, ObjectKind.LINE_LOOP}:
            if obj.kind == ObjectKind.LINE_LOOP and _point_in_polygon(point, vertices):
                return True
            pairs = list(zip(vertices, vertices[1:], strict=False))
            if obj.kind == ObjectKind.LINE_LOOP and len(vertices) > 2:
                pairs.append((vertices[-1], vertices[0]))
            return any(_distance_to_segment(point, start, end) <= tolerance for start, end in pairs)
        if obj.kind == ObjectKind.TEXT:
            anchor = vertices[0]
            return hypot(point.x - anchor.x, point.y - anchor.y) <= tolerance * 3
        return _point_in_polygon(point, vertices)

    def _hit_test(self, point: Point) -> SceneObject | None:
        for obj in reversed(self.model.objects):
            if self._object_hit(obj, point):
                return obj
        return None

    def _interaction_hit_test(self, point: Point) -> SceneObject | None:
        """Prefer the current selection before the remaining scene z-order."""
        for obj in reversed(self.selected_objects()):
            if self._object_hit(obj, point):
                return obj
        selected_ids = set(self._selected_ids)
        for obj in reversed(self.model.objects):
            if obj.id not in selected_ids and self._object_hit(obj, point):
                return obj
        return None

    @staticmethod
    def _handle_points(box: tuple[float, float, float, float]) -> dict[str, Point]:
        left, right, bottom, top = box
        center_x, center_y = (left + right) / 2, (bottom + top) / 2
        return {
            "bottom_left": Point(left, bottom),
            "bottom_center": Point(center_x, bottom),
            "bottom_right": Point(right, bottom),
            "middle_left": Point(left, center_y),
            "middle_right": Point(right, center_y),
            "top_left": Point(left, top),
            "top_center": Point(center_x, top),
            "top_right": Point(right, top),
        }

    def _selection_bounds(self) -> tuple[float, float, float, float] | None:
        vertices = [
            point for obj in self.selected_objects() for point in self._transformed_vertices(obj)
        ]
        return bounds(vertices) if vertices else None

    def _pivot_is_visible(self) -> bool:
        return self._rotate_data is not None

    def _handle_at(self, point: Point) -> str | None:
        box = self._selection_bounds()
        if not box:
            return None
        tolerance = self._pick_tolerance() * 1.4
        resize = next(
            (
                name
                for name, handle in self._handle_points(box).items()
                if hypot(point.x - handle.x, point.y - handle.y) <= tolerance
            ),
            None,
        )
        return resize or ("rotation" if self._rotation_corner_at(point) else None)

    def _rotation_corner_at(self, point: Point) -> str | None:
        box = self._selection_bounds()
        if not box:
            return None
        tolerance = self._pick_tolerance()
        left, right, bottom, top = box
        corners = {
            "top_left": (Point(left, top), point.x <= left and point.y >= top),
            "top_right": (Point(right, top), point.x >= right and point.y >= top),
            "bottom_left": (Point(left, bottom), point.x <= left and point.y <= bottom),
            "bottom_right": (Point(right, bottom), point.x >= right and point.y <= bottom),
        }
        for name, (corner, outside) in corners.items():
            distance = hypot(point.x - corner.x, point.y - corner.y)
            if outside and tolerance * 1.7 <= distance <= tolerance * 4.2:
                return name
        return None

    def set_tool(self, tool: str) -> None:
        self._tool = tool
        self._vertex_mode = False
        self._pending_points.clear()
        self._close_pending = False
        cursor = (
            Qt.CursorShape.ArrowCursor
            if tool == "select"
            else Qt.CursorShape.OpenHandCursor
            if tool == "pan"
            else Qt.CursorShape.CrossCursor
        )
        self.setCursor(cursor)
        self.tool_changed.emit(tool)
        self.update()

    def set_model(self, model: Scene) -> None:
        self.model = model
        self._selected_ids = [
            object_id for object_id in self._selected_ids if model.find(object_id)
        ]
        self._selected_id = self._selected_ids[-1] if self._selected_ids else None
        self.update()

    def refresh(self, select_id: str | None = None) -> None:
        if select_id is not None:
            self._selected_id = select_id
            self._selected_ids = [select_id]
            if self.model.find(select_id):
                self.object_selected.emit(select_id)
        self.update()

    def selected_object_id(self) -> str | None:
        return self._selected_id

    def selected_object_ids(self) -> list[str]:
        return list(self._selected_ids)

    def selected_objects(self) -> list[SceneObject]:
        return [obj for object_id in self._selected_ids if (obj := self.model.find(object_id))]

    def select_object(self, object_id: str) -> None:
        if self.model.find(object_id):
            self._selected_id = object_id
            self._selected_ids = [object_id]
            self.object_selected.emit(object_id)
            self.selection_changed.emit(self.selected_object_ids())
            self.update()

    def clear_selection(self) -> None:
        self._set_selection([])

    def select_all(self) -> None:
        self._selected_ids = [
            obj.id for obj in self.model.objects if obj.visible and not obj.locked
        ]
        self._selected_id = self._selected_ids[-1] if self._selected_ids else None
        if self._selected_id:
            self.object_selected.emit(self._selected_id)
        self.selection_changed.emit(self.selected_object_ids())
        self.update()

    def enter_vertex_mode(self) -> None:
        if len(self._selected_ids) == 1:
            self._vertex_mode = True
            self._active_vertex = None
            self.feedback.emit("Modo de vértices — arraste pontos; Esc para sair")
            self.update()

    def exit_vertex_mode(self) -> None:
        self._vertex_mode = False
        self._active_vertex = None
        self.update()

    def delete_active_vertex(self) -> bool:
        obj = self.model.find(self._selected_id or "")
        if (
            not self._vertex_mode
            or self._active_vertex is None
            or not obj
            or obj.kind not in {ObjectKind.POLYGON, ObjectKind.LINE_STRIP, ObjectKind.LINE_LOOP}
        ):
            return False
        minimum = 3 if obj.is_closed_path else 2
        if len(obj.vertices) <= minimum:
            self.feedback.emit(f"O caminho precisa manter pelo menos {minimum} vértices")
            return True
        obj.vertices.pop(self._active_vertex)
        self._active_vertex = None
        self.model_changed.emit()
        self.update()
        return True

    def set_zoom_100(self) -> None:
        self._zoom = 1.0
        self.zoom_changed.emit(self.zoom_percent())
        self.update()

    def set_zoom(self, zoom: float) -> None:
        self._zoom = max(0.2, min(20.0, zoom))
        self.zoom_changed.emit(self.zoom_percent())
        self.update()

    def zoom_percent(self) -> int:
        return round(self._zoom * 100)

    def fit_to_scene(self) -> None:
        self._zoom = 1.0
        self._pan_x = self._pan_y = 0.0
        self.zoom_changed.emit(self.zoom_percent())
        self.update()

    def mousePressEvent(self, event) -> None:  # noqa: N802
        disable_snap = bool(event.modifiers() & Qt.KeyboardModifier.ControlModifier)
        raw_point = self._screen_to_world(event.position(), snap=False)
        snapped_point = self._screen_to_world(event.position(), snap=not disable_snap)
        if event.button() == Qt.MouseButton.MiddleButton or (
            event.button() == Qt.MouseButton.LeftButton
            and (self._space_down or self._tool == "pan")
        ):
            self._pan_start = event.position()
            self._pan_origin = (self._pan_x, self._pan_y)
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            return
        eyedropper_click = self._tool == "eyedropper" and event.button() in {
            Qt.MouseButton.LeftButton,
            Qt.MouseButton.RightButton,
        }
        if event.button() != Qt.MouseButton.LeftButton and not eyedropper_click:
            return
        if self._tool == "zoom":
            factor = 1 / 1.25 if event.modifiers() & Qt.KeyboardModifier.ShiftModifier else 1.25
            self.set_zoom(self._zoom * factor)
            self.feedback.emit(f"Zoom: {self.zoom_percent()}%")
            return
        handle = (
            self._handle_at(raw_point)
            if self._selected_ids and event.button() == Qt.MouseButton.LeftButton
            else None
        )
        if handle == "rotation":
            box = self._selection_bounds()
            if box:
                pivot = Point((box[0] + box[1]) / 2, (box[2] + box[3]) / 2)
                angle = degrees(atan2(raw_point.y - pivot.y, raw_point.x - pivot.x))
                originals = {
                    obj.id: (list(obj.vertices), obj.rotation) for obj in self.selected_objects()
                }
                self._rotate_data = (angle, pivot, originals)
            return
        if handle:
            box = self._selection_bounds()
            if box:
                self._resize_data = (
                    handle,
                    box,
                    {obj.id: list(obj.vertices) for obj in self.selected_objects()},
                )
            return
        selected = self.model.find(self._selected_id or "")
        if self._vertex_mode and selected and not selected.locked:
            for index, vertex in enumerate(self._transformed_vertices(selected)):
                if (
                    hypot(raw_point.x - vertex.x, raw_point.y - vertex.y)
                    <= self._pick_tolerance() * 1.4
                ):
                    self._active_vertex = index
                    self._vertex_data = (selected.id, index, list(selected.vertices))
                    return
        hit = self._interaction_hit_test(raw_point)
        if hit:
            if self._tool == "eyedropper":
                if event.button() == Qt.MouseButton.RightButton:
                    self.current_stroke_color = hit.stroke_color
                    message = f"Stroke capturado: {hit.stroke_color.to_hex()}"
                else:
                    self.current_fill_color = hit.fill_color
                    message = f"Fill capturado: {hit.fill_color.to_hex()}"
                self._set_selection([hit.id])
                self.color_sampled.emit(
                    "stroke" if event.button() == Qt.MouseButton.RightButton else "fill",
                    hit.stroke_color
                    if event.button() == Qt.MouseButton.RightButton
                    else hit.fill_color,
                )
                self.feedback.emit(message)
                return
            if self._tool == "bucket":
                if not hit.is_closed_path:
                    self.feedback.emit(
                        "Não é possível preencher um caminho aberto — feche-o primeiro"
                    )
                    return
                hit.fill_color = self.current_fill_color
                hit.fill_enabled = True
                self._set_selection([hit.id])
                self.feedback.emit(f"Preenchimento aplicado: {self.current_fill_color.to_hex()}")
                self.model_changed.emit()
                return
            if event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
                ids = self.selected_object_ids()
                ids.remove(hit.id) if hit.id in ids else ids.append(hit.id)
                self._set_selection(ids)
            elif hit.id not in self._selected_ids:
                self._set_selection([hit.id])
            if not hit.locked:
                self._drag_data = (
                    snapped_point,
                    {obj.id: list(obj.vertices) for obj in self.selected_objects()},
                )
            return
        if self._tool == "text":
            self.text_requested.emit(snapped_point.x, snapped_point.y)
            return
        if self._tool == "pencil":
            self._pending_points = [snapped_point]
            return
        if self._tool in {"polygon", "line_strip", "line_loop"}:
            if (
                len(self._pending_points) >= 3
                and hypot(
                    raw_point.x - self._pending_points[0].x,
                    raw_point.y - self._pending_points[0].y,
                )
                <= self._pick_tolerance() * 1.5
            ):
                self._finish_pending(force_closed=True)
                return
            if not self._pending_points or snapped_point != self._pending_points[-1]:
                self._pending_points.append(snapped_point)
            self.update()
            return
        if self._tool != "select":
            self._start = snapped_point
            return
        self._set_selection([])
        self._marquee_start = raw_point
        self._hover = raw_point
        self.update()

    def _set_selection(self, object_ids: list[str]) -> None:
        self._selected_ids = [object_id for object_id in object_ids if self.model.find(object_id)]
        self._selected_id = self._selected_ids[-1] if self._selected_ids else None
        if self._selected_id:
            self.object_selected.emit(self._selected_id)
        self.selection_changed.emit(self.selected_object_ids())
        self.update()

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        raw = self._screen_to_world(event.position())
        point = self._screen_to_world(
            event.position(),
            snap=not bool(event.modifiers() & Qt.KeyboardModifier.ControlModifier),
        )
        self.cursor_position.emit(raw.x, raw.y)
        if not any(
            (
                self._pan_start,
                self._rotate_data,
                self._vertex_data,
                self._resize_data,
                self._drag_data,
                self._marquee_start,
                self._start,
            )
        ):
            self.mouseMoveEventCursor(raw)
        if self._tool == "pencil" and self._pending_points:
            distance = hypot(
                point.x - self._pending_points[-1].x,
                point.y - self._pending_points[-1].y,
            )
            if distance > self._pick_tolerance() / 2:
                self._pending_points.append(point)
                self.update()
            return
        if self._pan_start is not None:
            left, right, bottom, top = self._view_bounds()
            delta = event.position() - self._pan_start
            self._pan_x = self._pan_origin[0] - delta.x() / max(1, self.width()) * (right - left)
            self._pan_y = self._pan_origin[1] + delta.y() / max(1, self.height()) * (top - bottom)
            self.update()
            return
        if self._tool in {"polygon", "line_strip", "line_loop"} and self._pending_points:
            self._hover = raw
            was_close = self._close_pending
            self._close_pending = (
                len(self._pending_points) >= 3
                and hypot(raw.x - self._pending_points[0].x, raw.y - self._pending_points[0].y)
                <= self._pick_tolerance() * 1.5
            )
            if self._close_pending and not was_close:
                self.feedback.emit("Fechar caminho")
            self.update()
            return
        if self._rotate_data:
            start_angle, pivot, originals = self._rotate_data
            delta = degrees(atan2(raw.y - pivot.y, raw.x - pivot.x)) - start_angle
            if event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
                delta = round(delta / 15) * 15
            from glsketch.domain.transforms import rotate_vertices

            for object_id, (original, original_rotation) in originals.items():
                obj = self.model.find(object_id)
                if not obj:
                    continue
                original_center = center(original)
                rotated_center = rotate_vertices([original_center], delta, pivot)[0]
                dx, dy = rotated_center.x - original_center.x, rotated_center.y - original_center.y
                obj.vertices = [Point(vertex.x + dx, vertex.y + dy) for vertex in original]
                obj.rotation = original_rotation + delta
            self.feedback.emit(f"Rotação: {delta:.1f}°")
            self.update()
            return
        if self._vertex_data:
            object_id, index, original = self._vertex_data
            obj = self.model.find(object_id)
            if obj:
                obj.vertices = list(original)
                obj.vertices[index] = point
                self.update()
            return
        if self._resize_data:
            handle, original_box, originals = self._resize_data
            left, right, bottom, top = original_box
            if "left" in handle:
                left = point.x
            if "right" in handle:
                right = point.x
            if "bottom" in handle:
                bottom = point.y
            if "top" in handle:
                top = point.y
            if event.modifiers() & Qt.KeyboardModifier.AltModifier:
                old_left, old_right, old_bottom, old_top = original_box
                if "left" in handle:
                    right = 2 * ((old_left + old_right) / 2) - left
                if "right" in handle:
                    left = 2 * ((old_left + old_right) / 2) - right
                if "bottom" in handle:
                    top = 2 * ((old_bottom + old_top) / 2) - bottom
                if "top" in handle:
                    bottom = 2 * ((old_bottom + old_top) / 2) - top
            old_width, old_height = (
                original_box[1] - original_box[0],
                original_box[3] - original_box[2],
            )
            selected = self.selected_objects()
            natural_ratio = (
                len(selected) == 1
                and selected[0].kind in {ObjectKind.RECTANGLE, ObjectKind.ELLIPSE}
                and abs(abs(old_width) - abs(old_height)) < 1e-6
            )
            if (
                (event.modifiers() & Qt.KeyboardModifier.ShiftModifier or natural_ratio)
                and old_width
                and old_height
            ):
                ratio = old_width / old_height
                if "center" not in handle and ("left" in handle or "right" in handle):
                    new_height = abs(right - left) / ratio
                    center_y = (bottom + top) / 2
                    bottom, top = center_y - new_height / 2, center_y + new_height / 2
                else:
                    new_width = abs(top - bottom) * ratio
                    center_x = (left + right) / 2
                    left, right = center_x - new_width / 2, center_x + new_width / 2
            scale_x = (right - left) / old_width if old_width else 1.0
            scale_y = (top - bottom) / old_height if old_height else 1.0
            for object_id, original in originals.items():
                obj = self.model.find(object_id)
                if obj:
                    obj.vertices = [
                        Point(
                            left + (vertex.x - original_box[0]) * scale_x,
                            bottom + (vertex.y - original_box[2]) * scale_y,
                        )
                        for vertex in original
                    ]
            self.update()
            return
        if self._drag_data:
            start, originals = self._drag_data
            dx, dy = point.x - start.x, point.y - start.y
            for object_id, original in originals.items():
                obj = self.model.find(object_id)
                if obj:
                    obj.vertices = [Point(vertex.x + dx, vertex.y + dy) for vertex in original]
            self.update()
            return
        if self._marquee_start:
            self._hover = raw
            self.update()
            return
        if self._start is not None:
            self._hover = point
            self.update()

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.MiddleButton or self._pan_start is not None:
            self._pan_start = None
            if self._tool == "pan":
                self.setCursor(Qt.CursorShape.OpenHandCursor)
            else:
                self.unsetCursor()
            return
        if event.button() != Qt.MouseButton.LeftButton:
            return
        if self._tool == "pencil" and self._pending_points:
            if len(self._pending_points) >= 2:
                self.object_created.emit(
                    SceneObject.create(ObjectKind.LINE_STRIP, self._pending_points, name="Lápis")
                )
            self._pending_points = []
            self.update()
            return
        if self._tool != "select" and self._start is not None:
            start = self._start
            end = self._screen_to_world(event.position(), snap=True)
            if self._tool == "square" or (
                self._tool == "rectangle" and event.modifiers() & Qt.KeyboardModifier.ShiftModifier
            ):
                end = self._proportional_end(start, end)
            if self._tool == "ellipse" and event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
                end = self._proportional_end(start, end)
            if start != end:
                factory = {
                    "rectangle": lambda: SceneObject.rectangle(start, end),
                    "square": lambda: SceneObject.rectangle(start, end, name="Quadrado"),
                    "triangle": lambda: SceneObject.triangle(start, end),
                    "line": lambda: SceneObject.create(ObjectKind.LINE, [start, end]),
                    "ellipse": lambda: SceneObject.ellipse(start, end),
                    "star": lambda: SceneObject.star(start, end),
                }.get(self._tool)
                if factory:
                    self.object_created.emit(factory())
            self._start = None
            self._hover = None
            return
        if self._marquee_start and self._hover:
            left, right, bottom, top = bounds([self._marquee_start, self._hover])
            selected = []
            for obj in self.model.objects:
                obj_left, obj_right, obj_bottom, obj_top = bounds(self._transformed_vertices(obj))
                if (
                    obj_left >= left
                    and obj_right <= right
                    and obj_bottom >= bottom
                    and obj_top <= top
                ):
                    selected.append(obj.id)
            self._set_selection(selected)
            self._marquee_start = None
            self._hover = None
            return
        changed = any((self._drag_data, self._resize_data, self._rotate_data, self._vertex_data))
        self._drag_data = self._resize_data = self._rotate_data = self._vertex_data = None
        if changed:
            self.model_changed.emit()

    def mouseDoubleClickEvent(self, event) -> None:  # noqa: N802
        if self._tool in {"polygon", "line_strip", "line_loop"}:
            self._finish_pending()
        else:
            hit = self._hit_test(self._screen_to_world(event.position()))
            if hit:
                self._set_selection([hit.id])
                self.enter_vertex_mode()

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if event.key() in {Qt.Key.Key_Return, Qt.Key.Key_Enter}:
            self._finish_pending()
        elif event.key() == Qt.Key.Key_Escape:
            if self._rotate_data:
                for object_id, (vertices, rotation) in self._rotate_data[2].items():
                    if obj := self.model.find(object_id):
                        obj.vertices, obj.rotation = vertices, rotation
            if self._drag_data:
                for object_id, vertices in self._drag_data[1].items():
                    if obj := self.model.find(object_id):
                        obj.vertices = vertices
            if self._resize_data:
                for object_id, vertices in self._resize_data[2].items():
                    if obj := self.model.find(object_id):
                        obj.vertices = vertices
            if self._vertex_data:
                object_id, _index, vertices = self._vertex_data
                if obj := self.model.find(object_id):
                    obj.vertices = vertices
            self._drag_data = self._resize_data = self._rotate_data = self._vertex_data = None
            self._marquee_start = None
            self._start = self._hover = None
            self._pending_points.clear()
            self._close_pending = False
            self.exit_vertex_mode()
            self.update()
        elif event.key() == Qt.Key.Key_Space:
            self._space_down = True
            self.setCursor(Qt.CursorShape.OpenHandCursor)
        elif event.key() == Qt.Key.Key_V and not event.isAutoRepeat():
            self._temporary_tool = self._tool
            self._tool = "select"
        elif event.key() in {Qt.Key.Key_Left, Qt.Key.Key_Right, Qt.Key.Key_Up, Qt.Key.Key_Down}:
            amount = 10.0 if event.modifiers() & Qt.KeyboardModifier.ShiftModifier else 1.0
            dx = (
                -amount
                if event.key() == Qt.Key.Key_Left
                else amount
                if event.key() == Qt.Key.Key_Right
                else 0.0
            )
            dy = (
                -amount
                if event.key() == Qt.Key.Key_Down
                else amount
                if event.key() == Qt.Key.Key_Up
                else 0.0
            )
            for obj in self.selected_objects():
                obj.vertices = [Point(point.x + dx, point.y + dy) for point in obj.vertices]
            if self._selected_ids:
                self.model_changed.emit()
        else:
            super().keyPressEvent(event)

    def keyReleaseEvent(self, event) -> None:  # noqa: N802
        if event.key() == Qt.Key.Key_Space:
            self._space_down = False
            self.unsetCursor()
        elif event.key() == Qt.Key.Key_V and self._temporary_tool and not event.isAutoRepeat():
            self._tool = self._temporary_tool
            self._temporary_tool = None
        else:
            super().keyReleaseEvent(event)

    def _finish_pending(self, *, force_closed: bool = False) -> None:
        minimum = 3 if self._tool == "polygon" else 2
        if len(self._pending_points) >= minimum:
            kind = {
                "polygon": ObjectKind.POLYGON,
                "line_strip": ObjectKind.LINE_STRIP,
                "line_loop": ObjectKind.LINE_LOOP,
            }[self._tool]
            if force_closed and kind == ObjectKind.LINE_STRIP:
                kind = ObjectKind.LINE_LOOP
            self.object_created.emit(SceneObject.create(kind, self._pending_points))
        self._pending_points = []
        self._close_pending = False
        self._hover = None
        self.update()

    def wheelEvent(self, event) -> None:  # noqa: N802
        old_point = self._screen_to_world(event.position())
        self._zoom = max(
            0.2, min(20.0, self._zoom * (1.15 if event.angleDelta().y() > 0 else 1 / 1.15))
        )
        new_point = self._screen_to_world(event.position())
        self._pan_x += old_point.x - new_point.x
        self._pan_y += old_point.y - new_point.y
        self.zoom_changed.emit(self.zoom_percent())
        self.update()

    def mouseMoveEventCursor(self, point: Point) -> None:
        """Update discoverability cursors; exposed separately for interaction tests."""
        corner = self._rotation_corner_at(point)
        if corner != self._hover_rotation_corner:
            self._hover_rotation_corner = corner
            self.update()
        handle = self._handle_at(point)
        cursors = {
            "middle_left": Qt.CursorShape.SizeHorCursor,
            "middle_right": Qt.CursorShape.SizeHorCursor,
            "top_center": Qt.CursorShape.SizeVerCursor,
            "bottom_center": Qt.CursorShape.SizeVerCursor,
            "top_left": Qt.CursorShape.SizeFDiagCursor,
            "bottom_right": Qt.CursorShape.SizeFDiagCursor,
            "top_right": Qt.CursorShape.SizeBDiagCursor,
            "bottom_left": Qt.CursorShape.SizeBDiagCursor,
        }
        if handle == "rotation":
            self.setCursor(rotation_cursor())
        elif handle:
            self.setCursor(cursors[handle])
        elif self._hit_test(point):
            self.setCursor(Qt.CursorShape.SizeAllCursor)
        else:
            cursor = (
                Qt.CursorShape.ArrowCursor
                if self._tool == "select"
                else Qt.CursorShape.OpenHandCursor
                if self._tool == "pan"
                else Qt.CursorShape.CrossCursor
            )
            self.setCursor(cursor)


CanvasView = OpenGLCanvas
