from __future__ import annotations

from PySide6.QtCore import QEvent, QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPen
from PySide6.QtWidgets import QApplication, QStyle, QStyledItemDelegate, QStyleOptionViewItem

OBJECT_ID_ROLE = int(Qt.ItemDataRole.UserRole)
VISIBLE_ROLE = OBJECT_ID_ROLE + 1
COLOR_ROLE = OBJECT_ID_ROLE + 2
LOCKED_ROLE = OBJECT_ID_ROLE + 3


class LayerItemDelegate(QStyledItemDelegate):
    """Paint and operate explicit eye/swatch/name/lock zones for a layer row."""

    visibility_clicked = Signal(str)
    lock_clicked = Signal(str)

    def sizeHint(self, option, index) -> QSize:  # noqa: N802
        return QSize(super().sizeHint(option, index).width(), 38)

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index) -> None:
        base = QStyleOptionViewItem(option)
        self.initStyleOption(base, index)
        base.text = ""
        base.icon = type(base.icon)()
        style = option.widget.style() if option.widget else QApplication.style()
        style.drawControl(QStyle.ControlElement.CE_ItemViewItem, base, painter, option.widget)

        rect = option.rect
        visible = bool(index.data(VISIBLE_ROLE))
        locked = bool(index.data(LOCKED_ROLE))
        ink = QColor("#172033")
        muted = QColor("#94a3b8")
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        eye_center = QPointF(rect.left() + 19, rect.center().y())
        painter.setPen(QPen(ink if visible else muted, 1.6))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawEllipse(QRectF(eye_center.x() - 8, eye_center.y() - 5, 16, 10))
        if visible:
            painter.setBrush(QColor("#2563eb"))
            painter.drawEllipse(eye_center, 2.4, 2.4)
        else:
            painter.drawLine(
                QPointF(eye_center.x() - 7, eye_center.y() + 7),
                QPointF(eye_center.x() + 7, eye_center.y() - 7),
            )

        swatch = QRectF(rect.left() + 40, rect.center().y() - 8, 16, 16)
        painter.setPen(QPen(QColor("#cbd5e1"), 1))
        painter.setBrush(QColor(str(index.data(COLOR_ROLE))))
        painter.drawRoundedRect(swatch, 2, 2)

        text_rect = QRectF(rect.left() + 65, rect.top(), rect.width() - 105, rect.height())
        painter.setPen(ink if visible else muted)
        painter.drawText(text_rect, Qt.AlignmentFlag.AlignVCenter, str(index.data()))

        lock_x = rect.right() - 19
        painter.setPen(QPen(ink if locked else muted, 1.5))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(QRectF(lock_x - 6, rect.center().y() - 1, 12, 10), 2, 2)
        if locked:
            painter.drawArc(QRectF(lock_x - 4, rect.center().y() - 8, 8, 10), 0, 180 * 16)
        else:
            painter.drawArc(QRectF(lock_x - 4, rect.center().y() - 8, 8, 10), 30 * 16, 120 * 16)
        painter.restore()

    def editorEvent(self, event, model, option, index) -> bool:  # noqa: N802
        if (
            event.type() == QEvent.Type.MouseButtonRelease
            and isinstance(event, QMouseEvent)
            and event.button() == Qt.MouseButton.LeftButton
        ):
            x = event.position().x()
            if x <= option.rect.left() + 36:
                self.visibility_clicked.emit(str(index.data(OBJECT_ID_ROLE)))
                return True
            if x >= option.rect.right() - 36:
                self.lock_clicked.emit(str(index.data(OBJECT_ID_ROLE)))
                return True
        return super().editorEvent(event, model, option, index)
