from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtSvg import QSvgRenderer


def main() -> int:
    root = Path(__file__).parents[1]
    icons = root / "src" / "glsketch" / "resources" / "icons"
    source = icons / "glsketch.svg"
    renderer = QSvgRenderer(str(source))
    if not renderer.isValid():
        raise RuntimeError(f"SVG inválido: {source}")
    for suffix, size in (("png", 256), ("ico", 256)):
        image = QImage(size, size, QImage.Format.Format_ARGB32)
        image.fill(Qt.GlobalColor.transparent)
        painter = QPainter(image)
        renderer.render(painter, QRectF(0, 0, size, size))
        painter.end()
        target = icons / f"glsketch.{suffix}"
        if not image.save(str(target)):
            raise RuntimeError(f"Não foi possível gerar {target}")
        print(target)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
