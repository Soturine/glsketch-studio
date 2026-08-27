from __future__ import annotations

from dataclasses import dataclass

from glsketch.domain.geometry import is_convex, triangulate
from glsketch.domain.objects import ObjectKind, Point, SceneObject
from glsketch.domain.scene import Scene
from glsketch.domain.transforms import center
from glsketch.text import DEFAULT_GLUT_BITMAP_FONT, GLUT_BITMAP_FONTS


@dataclass(frozen=True, slots=True)
class ExportOptions:
    full_program: bool = True
    draw_function_only: bool = False
    markers: bool = True
    comments: bool = True
    selected_ids: frozenset[str] | None = None
    prefer_integers: bool | None = None


_PRIMITIVES = {
    ObjectKind.POINTS: "GL_POINTS",
    ObjectKind.LINE: "GL_LINES",
    ObjectKind.LINE_STRIP: "GL_LINE_STRIP",
    ObjectKind.LINE_LOOP: "GL_LINE_LOOP",
    ObjectKind.RECTANGLE: "GL_QUADS",
    ObjectKind.TRIANGLE: "GL_TRIANGLES",
    ObjectKind.TRIANGLE_STRIP: "GL_TRIANGLE_STRIP",
    ObjectKind.QUAD_STRIP: "GL_QUAD_STRIP",
    ObjectKind.POLYGON: "GL_POLYGON",
    ObjectKind.ELLIPSE: "GL_TRIANGLE_FAN",
    ObjectKind.STAR: "GL_POLYGON",
}


def _number(value: float) -> str:
    text = f"{value:.6f}".rstrip("0").rstrip(".")
    return text if "." in text else f"{text}.0"


def _vertex(point: Point, prefer_integers: bool) -> str:
    if prefer_integers and point.x.is_integer() and point.y.is_integer():
        return f"glVertex2i({int(point.x)}, {int(point.y)})"
    return f"glVertex2f({_number(point.x)}, {_number(point.y)})"


def _object_lines(obj: SceneObject, prefer_integers: bool, markers: bool) -> list[str]:
    lines: list[str] = []
    if markers:
        lines.append(f'# <glsketch-object id="{obj.id}" name="{obj.name}" type="{obj.kind.value}">')
    transformed = obj.rotation or obj.scale_x != 1.0 or obj.scale_y != 1.0
    if transformed:
        pivot = center(obj.vertices)
        lines.append("glPushMatrix()")
        lines.append(f"glTranslatef({_number(pivot.x)}, {_number(pivot.y)}, 0.0)")
        if obj.rotation:
            lines.append(f"glRotatef({_number(obj.rotation)}, 0.0, 0.0, 1.0)")
        if obj.scale_x != 1.0 or obj.scale_y != 1.0:
            lines.append(f"glScalef({_number(obj.scale_x)}, {_number(obj.scale_y)}, 1.0)")
        lines.append(f"glTranslatef({_number(-pivot.x)}, {_number(-pivot.y)}, 0.0)")
    if obj.kind == ObjectKind.TEXT:
        color = obj.fill_color
        lines.append(f"glColor3f({_number(color.r)}, {_number(color.g)}, {_number(color.b)})")
        anchor = obj.vertices[0]
        lines.append(f"glRasterPos2f({_number(anchor.x)}, {_number(anchor.y)})")
        font = str(obj.metadata.get("glut_font", DEFAULT_GLUT_BITMAP_FONT))
        if font not in GLUT_BITMAP_FONTS:
            font = DEFAULT_GLUT_BITMAP_FONT
        lines.append(f"for char in {obj.text!r}:")
        lines.append(f"    glutBitmapCharacter({font}, ord(char))")
    else:
        primitive = _PRIMITIVES[obj.kind]
        vertices = obj.vertices
        if obj.kind == ObjectKind.LINE_LOOP:
            primitive = "GL_POLYGON"
        if obj.kind in {
            ObjectKind.POLYGON,
            ObjectKind.STAR,
            ObjectKind.LINE_LOOP,
        } and not is_convex(vertices):
            primitive = "GL_TRIANGLES"
            vertices = [point for triangle in triangulate(vertices) for point in triangle]
            lines.append("# Polígono côncavo triangulado pelo GLSketch")
        line_kind = obj.kind in {ObjectKind.POINTS, ObjectKind.LINE, ObjectKind.LINE_STRIP}
        if obj.fill_enabled and not line_kind:
            color = obj.fill_color
            lines.append(f"glColor3f({_number(color.r)}, {_number(color.g)}, {_number(color.b)})")
            lines.append(f"glBegin({primitive})")
            if obj.kind == ObjectKind.ELLIPSE and obj.vertices:
                cx = sum(point.x for point in obj.vertices) / len(obj.vertices)
                cy = sum(point.y for point in obj.vertices) / len(obj.vertices)
                lines.append(_vertex(Point(cx, cy), prefer_integers))
            lines.extend(_vertex(point, prefer_integers) for point in vertices)
            if obj.kind == ObjectKind.ELLIPSE and obj.vertices:
                lines.append(_vertex(obj.vertices[0], prefer_integers))
            lines.append("glEnd()")
        if obj.stroke_enabled:
            color = obj.stroke_color
            lines.append(f"glColor3f({_number(color.r)}, {_number(color.g)}, {_number(color.b)})")
            if obj.stroke_width != 1.0:
                lines.append(f"glLineWidth({_number(obj.stroke_width)})")
            outline = primitive if line_kind else "GL_LINE_LOOP"
            lines.append(f"glBegin({outline})")
            lines.extend(_vertex(point, prefer_integers) for point in obj.vertices)
            lines.append("glEnd()")
    if transformed:
        lines.append("glPopMatrix()")
    if markers:
        lines.append("# </glsketch-object>")
    return lines


def generate_draw_body(scene: Scene, options: ExportOptions | None = None) -> str:
    options = options or ExportOptions(full_program=False)
    prefer_integers = (
        scene.canvas.prefer_integers if options.prefer_integers is None else options.prefer_integers
    )
    blocks = []
    for obj in scene.objects:
        if not obj.visible or (
            options.selected_ids is not None and obj.id not in options.selected_ids
        ):
            continue
        blocks.append("\n".join(_object_lines(obj, prefer_integers, options.markers)))
    return "\n\n".join(blocks)


def generate_code(scene: Scene, options: ExportOptions | None = None) -> str:
    options = options or ExportOptions()
    body = generate_draw_body(scene, options)
    if not options.full_program and not options.draw_function_only:
        return body + ("\n" if body else "")
    c = scene.canvas
    indented = "\n".join(f"    {line}" if line else "" for line in body.splitlines())
    if not indented:
        indented = "    pass"
    if options.draw_function_only:
        return f"""def Desenha():
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    glClear(GL_COLOR_BUFFER_BIT)

{indented}

    glFlush()
"""
    heading = (
        "# Gerado pelo GLSketch Studio — Modo Aula / Legacy OpenGL\n" if options.comments else ""
    )
    return f"""{heading}from OpenGL.GL import *
from OpenGL.GLU import *
from OpenGL.GLUT import *
import sys


def Desenha():
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    glClear(GL_COLOR_BUFFER_BIT)

{indented}

    glFlush()


def Inicializa():
    glClearColor(0.0, 0.0, 0.0, 1.0)


def AlteraTamanhoJanela(w, h):
    if h == 0:
        h = 1
    glViewport(0, 0, w, h)
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluOrtho2D({_number(c.left)}, {_number(c.right)}, {_number(c.bottom)}, {_number(c.top)})


def main():
    glutInit(sys.argv)
    glutInitDisplayMode(GLUT_SINGLE | GLUT_RGB)
    glutInitWindowSize(900, 700)
    glutInitWindowPosition(10, 10)
    glutCreateWindow(b"GLSketch Studio Preview")
    glutDisplayFunc(Desenha)
    glutReshapeFunc(AlteraTamanhoJanela)
    Inicializa()
    glutMainLoop()


if __name__ == "__main__":
    main()
"""
