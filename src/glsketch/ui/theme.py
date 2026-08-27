APP_STYLESHEET = """
QMainWindow, QDialog { background: #eef2f7; color: #172033; }
QMenuBar, QMenu, QToolBar { background: #ffffff; color: #172033; }
QToolBar { border: 0; border-bottom: 1px solid #d8dee9; spacing: 6px; padding: 6px; }
QSplitter::handle { background: #d8dee9; width: 2px; height: 2px; }
QListWidget, QPlainTextEdit, QLineEdit, QDoubleSpinBox {
    background: #ffffff; border: 1px solid #cbd5e1; border-radius: 6px; padding: 4px;
}
QListWidget::item { padding: 7px; border-radius: 7px; }
QListWidget::item:selected { background: #dbeafe; color: #1e3a8a; }
QListWidget::item:hover { background: #eef2ff; }
QListWidget#ToolPalette {
    background: #ffffff; padding: 4px; border: 1px solid #d8dee9; outline: 0;
}
QListWidget#ToolPalette::item { border: 1px solid transparent; padding: 5px; }
QListWidget#ToolPalette::item:selected {
    background: #e0e7ff; border: 1px solid #818cf8; color: #312e81;
}
QListWidget#ToolPalette::item:hover { background: #ffffff; border: 1px solid #c7d2fe; }
QPushButton {
    background: #ffffff; border: 1px solid #b8c2d1; border-radius: 6px; padding: 6px 10px;
}
QPushButton:hover { border-color: #2563eb; background: #eff6ff; }
QPushButton:pressed { background: #dbeafe; }
QPushButton:disabled { color: #94a3b8; background: #f8fafc; border-color: #e2e8f0; }
QPushButton:focus, QLineEdit:focus, QDoubleSpinBox:focus {
    border: 2px solid #2563eb;
}
QLabel#WelcomeCard {
    background: #eaf2ff; color: #1e3a8a; border: 1px solid #bfdbfe;
    border-radius: 7px; padding: 8px;
}
QLabel#SectionHeading { color: #475569; font-weight: 700; padding: 6px 2px 2px 2px; }
QLabel#AboutTitle { color: #172033; font-size: 22px; font-weight: 700; }
QLabel#BrandBadge { color: #172033; font-weight: 700; padding-right: 6px; }
QLabel#PanelTitle { color: #172033; font-size: 13px; font-weight: 700; padding: 3px; }
QLabel#ReadyStatus { color: #16a34a; font-weight: 600; padding: 0 12px; }
QLabel#CodeStatus { color: #16a34a; padding: 4px 8px; }
QLabel#CodeStatus[valid="false"] { color: #b45309; }
QWidget#CodePanel { background: #ffffff; border-left: 1px solid #d8dee9; }
QWidget#CanvasNav {
    background: rgba(255, 255, 255, 235); border: 1px solid #cbd5e1; border-radius: 8px;
}
QGroupBox {
    background: #ffffff; border: 1px solid #dbe2ea; border-radius: 8px;
    margin-top: 12px; padding: 10px 8px 8px 8px; font-weight: 600; color: #475569;
}
QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 4px; }
QTabWidget::pane { background: #ffffff; border: 0; border-top: 1px solid #e2e8f0; }
QTabBar::tab { background: #ffffff; padding: 9px 18px; border: 0; color: #475569; }
QTabBar::tab:selected { color: #1d4ed8; font-weight: 600; border-bottom: 2px solid #2563eb; }
QWidget#ContextBar { background: #ffffff; border-bottom: 1px solid #d8dee9; }
QStatusBar { background: #ffffff; color: #475569; border-top: 1px solid #d8dee9; }
"""
