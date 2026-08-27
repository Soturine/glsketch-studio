from __future__ import annotations

from math import cos, radians, sin

from glsketch.domain.objects import Point, SceneObject


def bounds(vertices: list[Point]) -> tuple[float, float, float, float]:
    if not vertices:
        return 0.0, 0.0, 0.0, 0.0
    return (
        min(point.x for point in vertices),
        max(point.x for point in vertices),
        min(point.y for point in vertices),
        max(point.y for point in vertices),
    )


def center(vertices: list[Point]) -> Point:
    left, right, bottom, top = bounds(vertices)
    return Point((left + right) / 2, (bottom + top) / 2)


def transform_point(
    point: Point,
    pivot: Point,
    *,
    rotation: float = 0.0,
    scale_x: float = 1.0,
    scale_y: float = 1.0,
) -> Point:
    angle = radians(rotation)
    x = (point.x - pivot.x) * scale_x
    y = (point.y - pivot.y) * scale_y
    return Point(
        pivot.x + x * cos(angle) - y * sin(angle),
        pivot.y + x * sin(angle) + y * cos(angle),
    )


def transformed_vertices(obj: SceneObject) -> list[Point]:
    pivot = center(obj.vertices)
    return [
        transform_point(
            point,
            pivot,
            rotation=obj.rotation,
            scale_x=obj.scale_x,
            scale_y=obj.scale_y,
        )
        for point in obj.vertices
    ]


def rotate_vertices(vertices: list[Point], angle: float, pivot: Point | None = None) -> list[Point]:
    pivot = pivot or center(vertices)
    return [transform_point(point, pivot, rotation=angle) for point in vertices]


def flip_vertices(
    vertices: list[Point], *, horizontal: bool, pivot: Point | None = None
) -> list[Point]:
    pivot = pivot or center(vertices)
    return [
        Point(2 * pivot.x - point.x if horizontal else point.x, point.y)
        if horizontal
        else Point(point.x, 2 * pivot.y - point.y)
        for point in vertices
    ]
