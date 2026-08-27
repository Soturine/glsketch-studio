from __future__ import annotations

import tempfile
import traceback
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtGui import QSurfaceFormat
from PySide6.QtWidgets import QApplication

from glsketch.domain import Point, SceneObject
from glsketch.persistence import load_project, save_project
from glsketch.ui.main_window import MainWindow


def main() -> int:
    surface = QSurfaceFormat()
    surface.setVersion(2, 1)
    surface.setProfile(QSurfaceFormat.OpenGLContextProfile.CompatibilityProfile)
    QSurfaceFormat.setDefaultFormat(surface)
    app = QApplication([])
    window = MainWindow()
    window.show()

    def validate() -> None:
        exit_code = 1
        try:
            assert "GLSketch Studio v1.2.0" in window.windowTitle()
            assert not window.windowIcon().isNull()
            assert window.canvas.isValid()
            context = window.canvas.context()
            assert context and context.isValid()

            rectangle = SceneObject.rectangle(Point(60, 20), Point(80, 30))
            window._add_object(rectangle)
            window.canvas.enter_vertex_mode()
            window.rotate_selected(15)
            assert window.canvas._vertex_mode
            assert "glRotatef(15.0" in window.code.toPlainText()

            edited = window.code.toPlainText().replace(
                "glColor3f(0.18, 0.55, 0.96)",
                "glColor3f(0.0, 1.0, 0.0)",
                1,
            )
            window.code.setPlainText(edited)
            window._apply_code_edit()
            assert window.scene_model.objects[0].fill_color.g == 1.0

            stable = window.scene_model.to_dict()
            window.code.setPlainText("glColor3f(1.0,")
            window._apply_code_edit()
            assert window.scene_model.to_dict() == stable

            with tempfile.TemporaryDirectory(prefix="glsketch-v120-") as temporary:
                target = Path(temporary) / "smoke.glsketch"
                save_project(window.scene_model, target)
                assert load_project(target).to_dict() == window.scene_model.to_dict()

            print(
                "source_smoke=ok; canvas=OpenGLCanvas; context=valid; "
                "version=1.2.0; icon=valid; vertex_rotate=ok; "
                "sync=valid; invalid_scene=preserved; save_load=ok"
            )
            exit_code = 0
        except Exception:
            traceback.print_exc()
        finally:
            window.dirty = False
            window.close()
            app.exit(exit_code)

    QTimer.singleShot(700, validate)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
