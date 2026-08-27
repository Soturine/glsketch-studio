from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QCursor, QIcon, QPainter, QPainterPath, QPen, QPixmap, QPolygonF

INK = QColor("#172033")
BLUE = QColor("#3b82f6")
BLUE_SOFT = QColor("#bfdbfe")
PURPLE = QColor("#8b5cf6")
AMBER = QColor("#f59e0b")


def _star_points(cx: float, cy: float, outer: float, inner: float) -> QPolygonF:
    return QPolygonF(
        [
            QPointF(
                cx
                + math.cos(-math.pi / 2 + index * math.pi / 5)
                * (outer if index % 2 == 0 else inner),
                cy
                + math.sin(-math.pi / 2 + index * math.pi / 5)
                * (outer if index % 2 == 0 else inner),
            )
            for index in range(10)
        ]
    )


def tool_icon(name: str, size: int = 40) -> QIcon:
    """Return a crisp, dependency-free vector icon for the drawing palette."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(
        QPen(INK, 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    )
    painter.setBrush(BLUE_SOFT)

    if name == "select":
        path = QPainterPath(QPointF(9, 6))
        path.lineTo(29, 23)
        path.lineTo(20, 24)
        path.lineTo(25, 34)
        path.lineTo(20, 36)
        path.lineTo(15, 26)
        path.lineTo(9, 33)
        path.closeSubpath()
        painter.setBrush(QColor("#ffffff"))
        painter.drawPath(path)
    elif name == "pan":
        painter.setBrush(QColor("#ffffff"))
        painter.drawRoundedRect(QRectF(11, 13, 18, 19), 6, 6)
        for x in (13, 18, 23, 28):
            painter.drawLine(QPointF(x, 16), QPointF(x, 8 if x != 28 else 13))
    elif name == "zoom":
        painter.setBrush(QColor("#ffffff"))
        painter.drawEllipse(QRectF(7, 6, 21, 21))
        painter.drawLine(QPointF(25, 25), QPointF(34, 34))
        painter.drawLine(QPointF(12, 16.5), QPointF(23, 16.5))
        painter.drawLine(QPointF(17.5, 11), QPointF(17.5, 22))
    elif name == "line":
        painter.drawLine(QPointF(7, 32), QPointF(33, 8))
        painter.setBrush(BLUE)
        painter.drawEllipse(QPointF(7, 32), 2.8, 2.8)
        painter.drawEllipse(QPointF(33, 8), 2.8, 2.8)
    elif name in {"rectangle", "square"}:
        rect = QRectF(7, 9 if name == "rectangle" else 7, 26, 22 if name == "rectangle" else 26)
        painter.drawRoundedRect(rect, 2, 2)
    elif name == "triangle":
        painter.drawPolygon(QPolygonF([QPointF(20, 6), QPointF(34, 33), QPointF(6, 33)]))
    elif name == "ellipse":
        painter.drawEllipse(QRectF(5, 9, 30, 22))
    elif name == "star":
        painter.setBrush(QColor("#fde68a"))
        painter.drawPolygon(_star_points(20, 20, 16, 7.5))
    elif name == "pencil":
        painter.setBrush(QColor("#fde68a"))
        painter.save()
        painter.translate(20, 20)
        painter.rotate(-42)
        painter.drawRoundedRect(QRectF(-4, -15, 8, 26), 2, 2)
        painter.setBrush(QColor("#f5d0c5"))
        painter.drawPolygon(QPolygonF([QPointF(-4, 11), QPointF(4, 11), QPointF(0, 17)]))
        painter.restore()
    elif name in {"polygon", "line_loop"}:
        painter.setBrush(BLUE_SOFT if name == "polygon" else Qt.BrushStyle.NoBrush)
        painter.drawPolygon(
            QPolygonF(
                [QPointF(7, 23), QPointF(14, 7), QPointF(32, 11), QPointF(35, 27), QPointF(20, 34)]
            )
        )
    elif name == "line_strip":
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPolyline(
            QPolygonF([QPointF(5, 29), QPointF(13, 12), QPointF(23, 28), QPointF(35, 8)])
        )
        painter.setBrush(PURPLE)
        for point in (QPointF(5, 29), QPointF(13, 12), QPointF(23, 28), QPointF(35, 8)):
            painter.drawEllipse(point, 2.3, 2.3)
    elif name == "text":
        painter.setPen(QPen(INK, 3.0))
        painter.drawLine(QPointF(8, 8), QPointF(32, 8))
        painter.drawLine(QPointF(20, 8), QPointF(20, 33))
        painter.drawLine(QPointF(14, 33), QPointF(26, 33))
    elif name == "bucket":
        painter.save()
        painter.translate(19, 19)
        painter.rotate(-35)
        painter.setBrush(BLUE_SOFT)
        painter.drawRoundedRect(QRectF(-10, -10, 20, 20), 3, 3)
        painter.restore()
        painter.setPen(QPen(BLUE, 2.5))
        painter.drawLine(QPointF(25, 27), QPointF(32, 33))
        painter.setBrush(BLUE)
        painter.drawEllipse(QPointF(33, 34), 2.5, 2.5)
    elif name == "eyedropper":
        painter.setBrush(QColor("#ffffff"))
        painter.save()
        painter.translate(20, 20)
        painter.rotate(45)
        painter.drawRoundedRect(QRectF(-4, -14, 8, 24), 3, 3)
        painter.drawLine(QPointF(-4, 6), QPointF(-8, 14))
        painter.drawLine(QPointF(4, 6), QPointF(8, 14))
        painter.restore()
    elif name == "preview":
        painter.setBrush(QColor("#ffffff"))
        painter.drawPolygon(
            QPolygonF([QPointF(20, 5), QPointF(33, 12), QPointF(20, 19), QPointF(7, 12)])
        )
        painter.drawPolygon(
            QPolygonF([QPointF(7, 12), QPointF(20, 19), QPointF(20, 35), QPointF(7, 28)])
        )
        painter.drawPolygon(
            QPolygonF([QPointF(20, 19), QPointF(33, 12), QPointF(33, 28), QPointF(20, 35)])
        )
    elif name == "grid":
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(QRectF(6, 6, 28, 28), 2, 2)
        for value in (15.5, 24.5):
            painter.drawLine(QPointF(value, 7), QPointF(value, 33))
            painter.drawLine(QPointF(7, value), QPointF(33, value))
    elif name == "snap":
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawArc(QRectF(7, 7, 26, 28), 180 * 16, 180 * 16)
        painter.drawLine(QPointF(7, 20), QPointF(7, 10))
        painter.drawLine(QPointF(33, 20), QPointF(33, 10))
        painter.setPen(QPen(BLUE, 3))
        painter.drawLine(QPointF(7, 10), QPointF(12, 10))
        painter.drawLine(QPointF(28, 10), QPointF(33, 10))
    elif name == "rotate":
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawArc(QRectF(7, 7, 26, 26), 30 * 16, 290 * 16)
        painter.setBrush(INK)
        painter.drawPolygon(QPolygonF([QPointF(30, 5), QPointF(35, 13), QPointF(26, 13)]))
    elif name == "mirror":
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawLine(QPointF(20, 5), QPointF(20, 35))
        painter.drawPolygon(QPolygonF([QPointF(5, 20), QPointF(16, 9), QPointF(16, 31)]))
        painter.drawPolygon(QPolygonF([QPointF(35, 20), QPointF(24, 9), QPointF(24, 31)]))
    else:
        painter.setBrush(AMBER)
        painter.drawEllipse(QRectF(8, 8, 24, 24))

    painter.end()
    return QIcon(pixmap)


def color_swatch_icon(color: str, *, visible: bool = True, size: int = 28) -> QIcon:
    """Return the compact color sample used by the layers list."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QPen(QColor("#cbd5e1"), 1.2))
    painter.setBrush(QColor(color) if visible else QColor("#ffffff"))
    painter.drawRoundedRect(QRectF(3, 3, size - 6, size - 6), 3, 3)
    if not visible:
        painter.setPen(QPen(QColor("#94a3b8"), 1.6))
        painter.drawLine(QPointF(6, size - 6), QPointF(size - 6, 6))
    painter.end()
    return QIcon(pixmap)


def rotation_cursor(size: int = 28) -> QCursor:
    """Return a high-contrast circular-arrow cursor for rotation affordances."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    halo = QPen(QColor("#ffffff"), 4.5)
    halo.setCapStyle(Qt.PenCapStyle.RoundCap)
    painter.setPen(halo)
    painter.drawArc(QRectF(5, 5, size - 10, size - 10), 35 * 16, 285 * 16)
    stroke = QPen(QColor("#1d4ed8"), 2.2)
    stroke.setCapStyle(Qt.PenCapStyle.RoundCap)
    painter.setPen(stroke)
    painter.drawArc(QRectF(5, 5, size - 10, size - 10), 35 * 16, 285 * 16)
    painter.setBrush(QColor("#1d4ed8"))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawPolygon(
        QPolygonF(
            [
                QPointF(size - 4, 8),
                QPointF(size - 13, 7),
                QPointF(size - 8, 15),
            ]
        )
    )
    painter.end()
    return QCursor(pixmap, size // 2, size // 2)
