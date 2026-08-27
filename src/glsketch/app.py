from __future__ import annotations

import sys


def main() -> int:
    if len(sys.argv) == 3 and sys.argv[1] == "--glsketch-preview":
        import runpy

        runpy.run_path(sys.argv[2], run_name="__main__")
        return 0
    try:
        from PySide6.QtGui import QSurfaceFormat
        from PySide6.QtWidgets import QApplication
    except ImportError:
        print('PySide6 não está instalado. Execute: pip install -e ".[dev]"', file=sys.stderr)
        return 2

    from glsketch.ui.branding import application_icon, configure_windows_taskbar
    from glsketch.ui.main_window import MainWindow
    from glsketch.version import display_version

    surface = QSurfaceFormat()
    surface.setVersion(2, 1)
    surface.setProfile(QSurfaceFormat.OpenGLContextProfile.CompatibilityProfile)
    surface.setDepthBufferSize(24)
    surface.setSamples(4)
    QSurfaceFormat.setDefaultFormat(surface)
    configure_windows_taskbar()
    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName("GLSketch Studio")
    app.setOrganizationName("Soturine")
    app.setApplicationVersion(display_version())
    app.setWindowIcon(application_icon())
    window = MainWindow()
    window.show()
    return app.exec()
