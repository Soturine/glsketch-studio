from __future__ import annotations

from dataclasses import dataclass, field, replace
from enum import StrEnum
from math import cos, pi, sin
from typing import Any
from uuid import uuid4


@dataclass(frozen=True, slots=True)
class Point:
    x: float
    y: float

    def to_list(self) -> list[float]:
        return [self.x, self.y]


@dataclass(frozen=True, slots=True)
class Color:
    r: float
    g: float
    b: float
    a: float = 1.0

    def __post_init__(self) -> None:
        if any(not 0.0 <= channel <= 1.0 for channel in (self.r, self.g, self.b, self.a)):
            raise ValueError("Color channels must be between 0 and 1")

    @classmethod
    def from_hex(cls, value: str) -> Color:
        text = value.strip().lstrip("#")
        if len(text) not in {6, 8}:
            raise ValueError("Expected #RRGGBB or #RRGGBBAA")
        channels = [int(text[index : index + 2], 16) / 255 for index in range(0, len(text), 2)]
        return cls(*channels) if len(channels) == 4 else cls(*channels, 1.0)

    def to_hex(self, include_alpha: bool = False) -> str:
        channels = (self.r, self.g, self.b, self.a) if include_alpha else (self.r, self.g, self.b)
        return "#" + "".join(f"{round(channel * 255):02X}" for channel in channels)

    def to_list(self) -> list[float]:
        return [self.r, self.g, self.b, self.a]


class ObjectKind(StrEnum):
    POINTS = "points"
    LINE = "line"
    LINE_STRIP = "line_strip"
    LINE_LOOP = "line_loop"
    RECTANGLE = "rectangle"
    TRIANGLE = "triangle"
    TRIANGLE_STRIP = "triangle_strip"
    QUAD_STRIP = "quad_strip"
    POLYGON = "polygon"
    ELLIPSE = "ellipse"
    TEXT = "text"
    STAR = "star"


@dataclass(slots=True)
class SceneObject:
    id: str
    name: str
    kind: ObjectKind
    vertices: list[Point]
    fill_color: Color = field(default_factory=lambda: Color(0.18, 0.55, 0.96))
    stroke_color: Color = field(default_factory=lambda: Color(0.08, 0.12, 0.18))
    stroke_width: float = 1.0
    fill_enabled: bool = True
    stroke_enabled: bool = True
    visible: bool = True
    locked: bool = False
    rotation: float = 0.0
    scale_x: float = 1.0
    scale_y: float = 1.0
    text: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def create(
        cls,
        kind: ObjectKind,
        vertices: list[Point],
        *,
        name: str | None = None,
        fill_color: Color | None = None,
    ) -> SceneObject:
        label = kind.value.replace("_", " ").title()
        open_path = kind in {ObjectKind.POINTS, ObjectKind.LINE, ObjectKind.LINE_STRIP}
        metadata: dict[str, Any] = {}
        if kind in {ObjectKind.LINE_STRIP, ObjectKind.LINE_LOOP}:
            metadata["closed"] = kind == ObjectKind.LINE_LOOP
        return cls(
            id=f"obj-{uuid4().hex[:12]}",
            name=name or label,
            kind=kind,
            vertices=list(vertices),
            fill_color=fill_color or Color(0.18, 0.55, 0.96),
            fill_enabled=not open_path,
            metadata=metadata,
        )

    @property
    def is_closed_path(self) -> bool:
        if self.kind in {
            ObjectKind.RECTANGLE,
            ObjectKind.TRIANGLE,
            ObjectKind.TRIANGLE_STRIP,
            ObjectKind.QUAD_STRIP,
            ObjectKind.POLYGON,
            ObjectKind.ELLIPSE,
            ObjectKind.STAR,
        }:
            return True
        return self.kind == ObjectKind.LINE_LOOP or bool(self.metadata.get("closed", False))

    def set_closed_path(self, closed: bool) -> None:
        if self.kind not in {ObjectKind.LINE_STRIP, ObjectKind.LINE_LOOP}:
            return
        self.kind = ObjectKind.LINE_LOOP if closed else ObjectKind.LINE_STRIP
        self.metadata["closed"] = closed
        if not closed:
            self.fill_enabled = False

    @classmethod
    def rectangle(cls, start: Point, end: Point, **kwargs: Any) -> SceneObject:
        left, right = sorted((start.x, end.x))
        bottom, top = sorted((start.y, end.y))
        vertices = [Point(left, bottom), Point(left, top), Point(right, top), Point(right, bottom)]
        return cls.create(ObjectKind.RECTANGLE, vertices, **kwargs)

    @classmethod
    def triangle(cls, start: Point, end: Point, **kwargs: Any) -> SceneObject:
        vertices = [
            Point((start.x + end.x) / 2, end.y),
            Point(start.x, start.y),
            Point(end.x, start.y),
        ]
        return cls.create(ObjectKind.TRIANGLE, vertices, **kwargs)

    @classmethod
    def ellipse(cls, start: Point, end: Point, segments: int = 32, **kwargs: Any) -> SceneObject:
        segments = max(8, min(256, segments))
        cx, cy = (start.x + end.x) / 2, (start.y + end.y) / 2
        rx, ry = abs(end.x - start.x) / 2, abs(end.y - start.y) / 2
        vertices = [
            Point(
                cx + rx * cos(2 * pi * index / segments), cy + ry * sin(2 * pi * index / segments)
            )
            for index in range(segments)
        ]
        obj = cls.create(ObjectKind.ELLIPSE, vertices, **kwargs)
        obj.metadata["segments"] = segments
        return obj

    @classmethod
    def star(cls, start: Point, end: Point, points: int = 5, **kwargs: Any) -> SceneObject:
        points = max(3, min(32, points))
        cx, cy = (start.x + end.x) / 2, (start.y + end.y) / 2
        outer_x, outer_y = abs(end.x - start.x) / 2, abs(end.y - start.y) / 2
        vertices = []
        for index in range(points * 2):
            # OpenGL's world Y axis points upward, so +pi/2 places the main tip at the top.
            angle = pi / 2 + index * pi / points
            radius = 1.0 if index % 2 == 0 else 0.42
            vertices.append(
                Point(cx + outer_x * radius * cos(angle), cy + outer_y * radius * sin(angle))
            )
        return cls.create(ObjectKind.STAR, vertices, **kwargs)

    def translated(self, dx: float, dy: float) -> SceneObject:
        return replace(
            self, vertices=[Point(point.x + dx, point.y + dy) for point in self.vertices]
        )

    def duplicate(self, offset: float = 2.0) -> SceneObject:
        result = self.translated(offset, offset)
        result.id = f"obj-{uuid4().hex[:12]}"
        result.name = f"{self.name} cópia"
        return result

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "type": self.kind.value,
            "visible": self.visible,
            "locked": self.locked,
            "z_order": 0,
            "vertices": [point.to_list() for point in self.vertices],
            "fill_color": self.fill_color.to_list(),
            "stroke_color": self.stroke_color.to_list(),
            "stroke_width": self.stroke_width,
            "fill_enabled": self.fill_enabled,
            "stroke_enabled": self.stroke_enabled,
            "rotation": self.rotation,
            "scale": [self.scale_x, self.scale_y],
            "text": self.text,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> SceneObject:
        scale = data.get("scale", [1.0, 1.0])
        return cls(
            id=str(data["id"]),
            name=str(data.get("name", data["type"])),
            kind=ObjectKind(data["type"]),
            vertices=[Point(float(x), float(y)) for x, y in data.get("vertices", [])],
            fill_color=Color(*map(float, data.get("fill_color", [0.18, 0.55, 0.96, 1.0]))),
            stroke_color=Color(*map(float, data.get("stroke_color", [0.08, 0.12, 0.18, 1.0]))),
            stroke_width=float(data.get("stroke_width", 1.0)),
            fill_enabled=bool(data.get("fill_enabled", True)),
            stroke_enabled=bool(data.get("stroke_enabled", True)),
            visible=bool(data.get("visible", True)),
            locked=bool(data.get("locked", False)),
            rotation=float(data.get("rotation", 0.0)),
            scale_x=float(scale[0]),
            scale_y=float(scale[1]),
            text=str(data.get("text", "")),
            metadata=dict(data.get("metadata", {})),
        )
