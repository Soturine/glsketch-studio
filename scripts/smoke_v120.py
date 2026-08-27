from __future__ import annotations

import tempfile
import traceback
from pathlib import Path

from OpenGL.GL import GL_NO_ERROR, glGetError
from PySide6.QtCore import QTimer
from PySide6.QtGui import QImage, QSurfaceFormat
from PySide6.QtWidgets import QApplication

from glsketch.domain import Point, ReferenceImage, SceneObject
from glsketch.persistence import load_project, save_project
from glsketch.ui.main_window import MainWindow
from glsketch.version import display_version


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
            version = display_version()
            assert f"GLSketch Studio v{version}" in window.windowTitle()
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

            with tempfile.TemporaryDirectory(prefix="glsketch-ui-smoke-") as temporary:
                reference_path = Path(temporary) / "reference.png"
                reference_image = QImage(16, 16, QImage.Format.Format_RGBA8888)
                reference_image.fill(0xFFFFFFFF)
                assert reference_image.save(str(reference_path))
                window.scene_model.reference_images.append(
                    ReferenceImage(str(reference_path), opacity=0.35, locked=True)
                )
                window._model_changed(rectangle.id)
                frame = window.canvas.grabFramebuffer()
                assert not frame.isNull()
                hit = window.canvas._hit_test(Point(70, 25))
                assert hit is window.scene_model.objects[0]
                window.canvas.makeCurrent()
                assert glGetError() == GL_NO_ERROR
                window.canvas.doneCurrent()

                target = Path(temporary) / "smoke.glsketch"
                save_project(window.scene_model, target)
                assert load_project(target).to_dict() == window.scene_model.to_dict()

            print(
                "source_smoke=ok; canvas=OpenGLCanvas; context=valid; "
                f"version={version}; icon=valid; vertex_rotate=ok; "
                "sync=valid; invalid_scene=preserved; reference=state-isolated; save_load=ok"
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
