from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QRect, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPixmap, QSurfaceFormat
from PySide6.QtWidgets import QApplication

from glsketch.templates import create_template
from glsketch.ui.main_window import MainWindow


def main() -> int:
    surface = QSurfaceFormat()
    surface.setVersion(2, 1)
    surface.setProfile(QSurfaceFormat.OpenGLContextProfile.CompatibilityProfile)
    surface.setSamples(4)
    QSurfaceFormat.setDefaultFormat(surface)
    app = QApplication(sys.argv)
    window = MainWindow()
    window.scene_model = create_template("Formas geométricas")
    window.canvas.set_model(window.scene_model)
    window.history.checkpoint(window.scene_model.to_dict())
    window._refresh_all(window.scene_model.objects[0].id)
    window.dirty = False
    window.resize(1440, 900)
    window.show()

    def capture() -> None:
        target = Path(__file__).parents[1] / "docs" / "assets" / "glsketch-studio.png"
        target.parent.mkdir(parents=True, exist_ok=True)
        client = window.grab()
        title_height = 38
        image = QPixmap(client.width(), client.height() + title_height)
        image.fill(QColor("#f8fafc"))
        painter = QPainter(image)
        painter.setPen(QColor("#d8dee9"))
        painter.drawLine(0, title_height - 1, image.width(), title_height - 1)
        painter.drawPixmap(10, 7, window.windowIcon().pixmap(24, 24))
        painter.setPen(QColor("#172033"))
        painter.drawText(
            QRect(44, 0, image.width() - 180, title_height),
            Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
            window.windowTitle(),
        )
        painter.drawText(
            QRect(image.width() - 130, 0, 115, title_height),
            Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight,
            "—     □     ×",
        )
        painter.drawPixmap(0, title_height, client)
        painter.end()
        if not image.save(str(target), "PNG"):
            raise RuntimeError("Falha ao capturar screenshot")
        print(target)
        window.close()
        app.quit()

    QTimer.singleShot(1200, capture)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
