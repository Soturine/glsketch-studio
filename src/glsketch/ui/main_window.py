from __future__ import annotations

import json
from pathlib import Path

from PySide6.QtCore import QEvent, QSize, Qt, QTimer, QUrl
from PySide6.QtGui import QAction, QColor, QDesktopServices, QImage, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListView,
    QListWidget,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSplitter,
    QStyle,
    QTabWidget,
    QToolBar,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from glsketch.classroom import CLASSROOM_NAMES, classroom_code
from glsketch.codegen import ExportOptions, generate_code
from glsketch.commands import SceneHistory
from glsketch.domain.objects import Color, ObjectKind, Point, SceneObject
from glsketch.domain.scene import ReferenceImage, Scene
from glsketch.domain.transforms import bounds, center, flip_vertices, rotate_vertices
from glsketch.persistence import load_project, save_project
from glsketch.sync import ChangeOrigin, SynchronizationController
from glsketch.templates import TEMPLATE_NAMES, create_template
from glsketch.text import DEFAULT_GLUT_BITMAP_FONT, GLUT_BITMAP_FONTS
from glsketch.ui.branding import application_icon
from glsketch.ui.canvas import CanvasView
from glsketch.ui.code_editor import CodeEditor
from glsketch.ui.dialogs import AboutDialog, ExportDialog, PreviewDialog, ReferenceDialog
from glsketch.ui.layers import (
    COLOR_ROLE,
    LOCKED_ROLE,
    OBJECT_ID_ROLE,
    VISIBLE_ROLE,
    LayerItemDelegate,
)
from glsketch.ui.theme import APP_STYLESHEET
from glsketch.ui.tool_icons import color_swatch_icon, tool_icon
from glsketch.version import display_version


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.scene_model = Scene()
        self.project_path: Path | None = None
        self.dirty = False
        self.history = SceneHistory(self.scene_model.to_dict())
        self.sync = SynchronizationController(self.scene_model)
        self.block_ranges: dict[str, tuple[int, int]] = {}
        self._syncing_code = False
        self._tool_shortcuts: list[QShortcut] = []
        self._tool_rows: dict[str, int] = {}
        self._preview_dialogs: list[PreviewDialog] = []
        self._recent_colors: list[str] = ["#2F86F6", "#172333"]
        self.setWindowIcon(application_icon())
        self.setMinimumSize(1100, 700)
        self.resize(1440, 900)
        self.setStyleSheet(APP_STYLESHEET)
        self._actions: dict[str, QAction] = {}
        self.status_coordinates = QLabel("X: —    Y: —")
        self.status_zoom = QLabel("Zoom: 100%")
        self.status_ready = QLabel("●  Pronto")
        self.status_ready.setObjectName("ReadyStatus")
        self.statusBar().addWidget(self.status_coordinates, 1)
        self.statusBar().addPermanentWidget(self.status_zoom)
        self.statusBar().addPermanentWidget(self.status_ready)
        self._build_ui()
        self._build_actions()
        self._refresh_all()

    def _build_ui(self) -> None:
        self.canvas = CanvasView(self.scene_model)
        self.canvas.object_created.connect(self._add_object)
        self.canvas.model_changed.connect(self._model_changed)
        self.canvas.object_selected.connect(self._select_object)
        self.canvas.cursor_position.connect(
            lambda x, y: self.status_coordinates.setText(f"X: {x:.2f}    Y: {y:.2f}")
        )
        self.canvas.zoom_changed.connect(lambda value: self.status_zoom.setText(f"Zoom: {value}%"))
        self.canvas.text_requested.connect(self._add_text_at)
        self.canvas.color_sampled.connect(self._sampled_color)
        self.canvas.feedback.connect(lambda message: self.statusBar().showMessage(message, 5000))

        self.tools = QListWidget()
        self.tools.setObjectName("ToolPalette")
        self.tools.setAccessibleName("Ferramentas de desenho")
        self.tools.setToolTip("Escolha uma ferramenta e desenhe diretamente no canvas OpenGL")
        for label, value, shortcut in (
            ("Selecionar", "select", "V"),
            ("Mão", "pan", "H"),
            ("Zoom", "zoom", "Z"),
            ("Linha", "line", "L"),
            ("Retângulo", "rectangle", "R"),
            ("Quadrado", "square", "Q"),
            ("Triângulo", "triangle", "T"),
            ("Círculo / Elipse", "ellipse", "E"),
            ("Estrela", "star", "S"),
            ("Polígono", "polygon", "P"),
            ("Lápis livre", "pencil", "F"),
            ("Texto", "text", "X"),
            ("Balde", "bucket", "B"),
            ("Conta-gotas", "eyedropper", "C"),
        ):
            self.tools.addItem(label)
            item = self.tools.item(self.tools.count() - 1)
            item.setIcon(tool_icon(value))
            item.setData(Qt.ItemDataRole.UserRole, value)
            tooltip = f"{label} — atalho {shortcut}"
            if value == "eyedropper":
                tooltip += "; clique esquerdo captura fill, direito captura stroke"
            item.setToolTip(tooltip)
            item.setTextAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            item.setSizeHint(QSize(0, 30))
            self._tool_rows[shortcut] = self.tools.count() - 1
        self.tools.setViewMode(QListView.ViewMode.ListMode)
        self.tools.setResizeMode(QListView.ResizeMode.Adjust)
        self.tools.setMovement(QListView.Movement.Static)
        self.tools.setIconSize(QSize(22, 22))
        self.tools.setGridSize(QSize())
        self.tools.setMinimumHeight(460)
        self.tools.setMaximumHeight(470)
        self.tools.setSpacing(1)
        self.tools.setUniformItemSizes(True)
        self.tools.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.tools.setWordWrap(True)
        self.tools.setCurrentRow(0)
        self.tools.currentItemChanged.connect(
            lambda current, _previous: self.canvas.set_tool(current.data(Qt.ItemDataRole.UserRole))
        )

        self.layers = QListWidget()
        self.layers.setAccessibleName("Camadas do desenho")
        self.layer_delegate = LayerItemDelegate(self.layers)
        self.layer_delegate.visibility_clicked.connect(self._toggle_layer_visibility)
        self.layer_delegate.lock_clicked.connect(self._toggle_layer_lock)
        self.layers.setItemDelegate(self.layer_delegate)
        self.layers.setDragDropMode(QListWidget.DragDropMode.InternalMove)
        self.layers.currentItemChanged.connect(self._layer_selected)
        self.layers.itemDoubleClicked.connect(lambda _item: self.rename_selected())
        self.layers.model().rowsMoved.connect(self._layers_reordered)
        left = QWidget()
        left.setMinimumWidth(230)
        left.setMaximumWidth(290)
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(8, 8, 8, 8)
        tools_heading = QLabel("Ferramentas")
        tools_heading.setObjectName("SectionHeading")
        left_layout.addWidget(tools_heading)
        left_layout.addWidget(self.tools)
        layers_heading = QLabel("Camadas")
        layers_heading.setObjectName("SectionHeading")
        left_layout.addWidget(layers_heading)
        left_layout.addWidget(self.layers, 1)
        layer_buttons = QHBoxLayout()
        for standard_icon, tooltip, slot in (
            (QStyle.StandardPixmap.SP_FileDialogNewFolder, "Duplicar camada", self.duplicate),
            (QStyle.StandardPixmap.SP_ArrowUp, "Subir camada", lambda: self.move_layer(1)),
            (QStyle.StandardPixmap.SP_ArrowDown, "Descer camada", lambda: self.move_layer(-1)),
            (QStyle.StandardPixmap.SP_TrashIcon, "Excluir camada", self.delete_selected),
        ):
            button = QPushButton()
            button.setIcon(self.style().standardIcon(standard_icon))
            button.setToolTip(tooltip)
            button.setAccessibleName(tooltip)
            button.clicked.connect(slot)
            layer_buttons.addWidget(button)
        left_layout.addLayout(layer_buttons)

        self.reference_section = QWidget()
        reference_layout = QVBoxLayout(self.reference_section)
        reference_layout.setContentsMargins(0, 4, 0, 0)
        reference_layout.setSpacing(4)
        reference_heading = QLabel("Referências")
        reference_heading.setObjectName("SectionHeading")
        reference_layout.addWidget(reference_heading)
        self.references = QListWidget()
        self.references.setAccessibleName("Imagens de referência")
        self.references.setMaximumHeight(92)
        self.references.itemDoubleClicked.connect(lambda _item: self.edit_reference_image())
        reference_layout.addWidget(self.references)
        reference_buttons = QHBoxLayout()
        for text, tooltip, slot in (
            ("Visível", "Mostrar ou ocultar referência", self.toggle_reference_visibility),
            ("Editar", "Configurar referência", self.edit_reference_image),
            ("Remover", "Remover referência", self.remove_reference_image),
        ):
            button = QPushButton(text)
            button.setToolTip(tooltip)
            button.setAccessibleName(tooltip)
            button.clicked.connect(slot)
            reference_buttons.addWidget(button)
        reference_layout.addLayout(reference_buttons)
        self.reference_section.setVisible(False)
        left_layout.addWidget(self.reference_section)

        self.code = CodeEditor()
        self.code.setLineWrapMode(CodeEditor.LineWrapMode.NoWrap)
        font = self.code.font()
        font.setFamilies(["Cascadia Code", "Consolas", "monospace"])
        font.setPointSize(10)
        self.code.setFont(font)
        self.code_timer = QTimer(self)
        self.code_timer.setSingleShot(True)
        self.code_timer.setInterval(350)
        self.code_timer.timeout.connect(self._apply_code_edit)
        self.code.textChanged.connect(self._schedule_code_sync)
        self.code.cursorPositionChanged.connect(self._code_cursor_moved)
        self.diagnostics = QLabel("✓ Código válido")
        self.diagnostics.setObjectName("CodeStatus")
        self.diagnostics.setWordWrap(True)
        self.name_edit = QLineEdit()
        self.x_spin = self._spin()
        self.y_spin = self._spin()
        self.width_spin = self._spin(0, 10000)
        self.height_spin = self._spin(0, 10000)
        self.rotation_spin = self._spin(-360, 360)
        self.scale_x_spin = self._spin(0.01, 100, 1.0)
        self.scale_y_spin = self._spin(0.01, 100, 1.0)
        self.visible_check = QCheckBox()
        self.locked_check = QCheckBox()
        self.fill_enabled_check = QCheckBox("Preenchida")
        self.stroke_enabled_check = QCheckBox("Com borda")
        self.fill_button = QPushButton("Fill  ■  ▾")
        self.fill_button.setAccessibleName("Cor de preenchimento")
        self.fill_button.clicked.connect(lambda: self._show_color_palette("fill"))
        self.stroke_button = QPushButton("Stroke  ■  ▾")
        self.stroke_button.setAccessibleName("Cor do contorno")
        self.stroke_button.clicked.connect(lambda: self._show_color_palette("stroke"))
        self.stroke_width_spin = self._spin(0.1, 100, 1.0)
        self.vertices_button = QPushButton("Vértices")
        self.vertices_button.setToolTip("Editar vértices da forma selecionada")
        self.vertices_button.clicked.connect(self.edit_vertices)
        self.path_button = QPushButton("Abrir / fechar caminho")
        self.path_button.clicked.connect(self.toggle_path)
        self.keep_tool_check = QCheckBox("Manter ferramenta")
        self.keep_tool_check.setToolTip("Criar várias formas sem voltar automaticamente à seleção")
        self.keep_tool_check.toggled.connect(
            lambda checked: setattr(self.canvas, "_keep_tool_active", checked)
        )
        self.text_font_combo = QComboBox()
        self.text_font_combo.addItems(GLUT_BITMAP_FONTS)
        self.text_font_combo.setCurrentText(DEFAULT_GLUT_BITMAP_FONT)
        self.text_font_combo.setToolTip("Fonte bitmap GLUT usada no canvas e no código exportado")
        self.text_font_combo.currentTextChanged.connect(lambda _text: self._apply_properties())
        self.name_edit.editingFinished.connect(self._apply_properties)
        for control in (
            self.x_spin,
            self.y_spin,
            self.width_spin,
            self.height_spin,
            self.rotation_spin,
            self.scale_x_spin,
            self.scale_y_spin,
            self.stroke_width_spin,
        ):
            control.editingFinished.connect(self._apply_properties)
        self.visible_check.toggled.connect(self._apply_properties)
        self.locked_check.toggled.connect(self._apply_properties)
        self.fill_enabled_check.toggled.connect(self._apply_properties)
        self.stroke_enabled_check.toggled.connect(self._apply_properties)
        self.properties = QWidget()
        properties_layout = QVBoxLayout(self.properties)
        properties_layout.setContentsMargins(8, 8, 8, 8)
        properties_layout.setSpacing(8)

        transform_group = QGroupBox("TRANSFORMAR AVANÇADO")
        transform = QFormLayout(transform_group)
        transform.addRow("Escala X", self.scale_x_spin)
        transform.addRow("Escala Y", self.scale_y_spin)

        appearance_group = QGroupBox("APARÊNCIA")
        appearance = QFormLayout(appearance_group)
        appearance.addRow("Preenchimento", self.fill_enabled_check)
        appearance.addRow("Borda", self.stroke_enabled_check)

        geometry_group = QGroupBox("GEOMETRIA")
        geometry = QVBoxLayout(geometry_group)
        geometry.addWidget(self.path_button)

        object_group = QGroupBox("OBJETO")
        object_form = QFormLayout(object_group)
        object_form.addRow("Nome", self.name_edit)
        object_form.addRow("Visível", self.visible_check)
        object_form.addRow("Bloqueado", self.locked_check)
        object_form.addRow("Criação", self.keep_tool_check)
        object_form.addRow("Fonte GLUT", self.text_font_combo)

        for group in (transform_group, appearance_group, geometry_group, object_group):
            properties_layout.addWidget(group)
        properties_layout.addStretch(1)

        properties_scroll = QScrollArea()
        properties_scroll.setWidgetResizable(True)
        properties_scroll.setWidget(self.properties)
        right_panel = QWidget()
        right_panel.setMinimumWidth(320)
        right_panel.setMaximumWidth(430)
        right_panel.setObjectName("CodePanel")
        code_layout = QVBoxLayout(right_panel)
        code_layout.setContentsMargins(0, 8, 0, 0)
        code_heading = QLabel("Código OpenGL")
        code_heading.setObjectName("PanelTitle")
        code_layout.addWidget(code_heading)
        code_tab = QWidget()
        code_tab_layout = QVBoxLayout(code_tab)
        code_tab_layout.setContentsMargins(8, 8, 8, 8)
        code_tab_layout.addWidget(self.code, 1)
        code_tab_layout.addWidget(self.diagnostics)
        inspector = QTabWidget()
        inspector.setAccessibleName("Código e propriedades")
        inspector.addTab(code_tab, "Código")
        inspector.addTab(properties_scroll, "Propriedades")
        inspector.setCurrentIndex(0)
        code_layout.addWidget(inspector, 1)
        self.inspector_tabs = inspector
        self.code_panel = right_panel

        context_bar = QWidget()
        context_bar.setObjectName("ContextBar")
        context_bar.setFixedHeight(50)
        context_layout = QHBoxLayout(context_bar)
        context_layout.setContentsMargins(8, 4, 8, 4)
        for label, control in (
            ("X", self.x_spin),
            ("Y", self.y_spin),
            ("L", self.width_spin),
            ("A", self.height_spin),
            ("Rot", self.rotation_spin),
        ):
            quick = QWidget()
            quick.setObjectName("QuickProperty")
            quick_layout = QHBoxLayout(quick)
            quick_layout.setContentsMargins(0, 0, 0, 0)
            quick_layout.setSpacing(4)
            quick_label = QLabel(label)
            quick_label.setObjectName("QuickLabel")
            quick_layout.addWidget(quick_label)
            control.setFixedWidth(78)
            control.setFixedHeight(30)
            quick_layout.addWidget(control)
            context_layout.addWidget(quick)
        self.fill_button.setFixedWidth(76)
        self.stroke_button.setFixedWidth(88)
        self.stroke_width_spin.setFixedWidth(62)
        self.vertices_button.setFixedWidth(72)
        for button in (self.fill_button, self.stroke_button, self.vertices_button):
            button.setFixedHeight(30)
        context_layout.addWidget(self.fill_button)
        context_layout.addWidget(self.stroke_button)
        thickness_label = QLabel("Esp.")
        thickness_label.setObjectName("QuickLabel")
        context_layout.addWidget(thickness_label)
        context_layout.addWidget(self.stroke_width_spin)
        context_layout.addWidget(self.vertices_button)
        more_button = QToolButton()
        more_button.setText("⋮")
        more_button.setToolTip("Abrir propriedades avançadas")
        more_button.clicked.connect(lambda: self.inspector_tabs.setCurrentIndex(1))
        context_layout.addWidget(more_button)
        context_layout.addStretch(1)
        center = QWidget()
        center_layout = QVBoxLayout(center)
        center_layout.setContentsMargins(0, 0, 0, 0)
        center_layout.addWidget(context_bar)
        center_layout.addWidget(self.canvas, 1)
        self.canvas_nav = QWidget(self.canvas)
        self.canvas_nav.setObjectName("CanvasNav")
        canvas_nav_layout = QHBoxLayout(self.canvas_nav)
        canvas_nav_layout.setContentsMargins(6, 4, 6, 4)
        canvas_nav_layout.setSpacing(2)
        for text, tooltip, slot in (
            ("", "Ferramenta Mão", lambda: self.canvas.set_tool("pan")),
            ("−", "Diminuir zoom", lambda: self.canvas.set_zoom(self.canvas._zoom / 1.2)),
            ("100%", "Zoom 100%", self.canvas.set_zoom_100),
            ("+", "Aumentar zoom", lambda: self.canvas.set_zoom(self.canvas._zoom * 1.2)),
            ("⛶", "Ajustar canvas", self.fit_canvas),
        ):
            button = QPushButton(text)
            if tooltip == "Ferramenta Mão":
                button.setIcon(tool_icon("pan", 22))
            button.setToolTip(tooltip)
            button.clicked.connect(slot)
            canvas_nav_layout.addWidget(button)
        self.canvas_nav.adjustSize()
        self.canvas.installEventFilter(self)
        self._selection_controls = [
            self.x_spin,
            self.y_spin,
            self.width_spin,
            self.height_spin,
            self.rotation_spin,
            self.stroke_width_spin,
            self.vertices_button,
        ]
        self.canvas.selection_changed.connect(self._update_context_state)
        self._update_context_state([])
        self._position_canvas_nav()
        root = QSplitter(Qt.Orientation.Horizontal)
        root.addWidget(left)
        root.addWidget(center)
        root.addWidget(right_panel)
        root.setSizes([250, 850, 350])
        self.setCentralWidget(root)

    @staticmethod
    def _spin(minimum: float = -10000, maximum: float = 10000, value: float = 0) -> QDoubleSpinBox:
        spin = QDoubleSpinBox()
        spin.setRange(minimum, maximum)
        spin.setDecimals(3)
        spin.setValue(value)
        return spin

    def eventFilter(self, watched, event) -> bool:  # noqa: N802
        if watched is self.canvas and event.type() == QEvent.Type.Resize:
            QTimer.singleShot(0, self._position_canvas_nav)
        return super().eventFilter(watched, event)

    def _position_canvas_nav(self) -> None:
        if not hasattr(self, "canvas_nav"):
            return
        self.canvas_nav.adjustSize()
        margin = 18
        self.canvas_nav.move(
            max(margin, self.canvas.width() - self.canvas_nav.width() - margin),
            max(margin, self.canvas.height() - self.canvas_nav.height() - margin),
        )
        self.canvas_nav.raise_()

    def _action(self, text: str, slot, shortcut: str | None = None) -> QAction:
        action = QAction(text, self)
        action.triggered.connect(slot)
        if shortcut:
            action.setShortcut(QKeySequence(shortcut))
        self._actions[text] = action
        return action

    def _build_actions(self) -> None:
        file_menu = self.menuBar().addMenu("&Arquivo")
        for action in (
            self._action("Novo", self.new_project, "Ctrl+N"),
            self._action("Abrir…", self.open_project, "Ctrl+O"),
            self._action("Salvar", self.save, "Ctrl+S"),
            self._action("Salvar como…", self.save_as, "Ctrl+Shift+S"),
            self._action("Exportar Python…", self.export_python, "Ctrl+E"),
            self._action("Preview OpenGL", self.preview),
        ):
            file_menu.addAction(action)
        edit_menu = self.menuBar().addMenu("&Editar")
        edit_menu.addAction(self._action("Desfazer", self.undo, "Ctrl+Z"))
        redo_action = self._action("Refazer", self.redo)
        redo_action.setShortcuts([QKeySequence("Ctrl+Shift+Z"), QKeySequence("Ctrl+Y")])
        edit_menu.addAction(redo_action)
        edit_menu.addAction(self._action("Copiar", self.copy, "Ctrl+C"))
        edit_menu.addAction(self._action("Colar", self.paste, "Ctrl+V"))
        edit_menu.addAction(self._action("Duplicar", self.duplicate, "Ctrl+D"))
        edit_menu.addAction(self._action("Excluir", self.delete_selected, "Delete"))
        edit_menu.addAction(self._action("Editar vértices…", self.edit_vertices))
        edit_menu.addAction(self._action("Selecionar tudo", self.canvas.select_all, "Ctrl+A"))
        transform_menu = edit_menu.addMenu("Transformar")
        for text, slot in (
            ("Girar 90° à direita", lambda: self.rotate_selected(90)),
            ("Girar 90° à esquerda", lambda: self.rotate_selected(-90)),
            ("Girar 180°", lambda: self.rotate_selected(180)),
            ("Espelhar horizontal", lambda: self.flip_selected(True)),
            ("Espelhar vertical", lambda: self.flip_selected(False)),
            ("Fechar caminho", self.close_path),
            ("Abrir caminho", self.open_path),
        ):
            transform_menu.addAction(self._action(text, slot))
        align_menu = edit_menu.addMenu("Alinhar e distribuir")
        for text, mode in (
            ("Alinhar à esquerda", "left"),
            ("Centralizar horizontalmente", "hcenter"),
            ("Alinhar à direita", "right"),
            ("Alinhar ao topo", "top"),
            ("Centralizar verticalmente", "vcenter"),
            ("Alinhar abaixo", "bottom"),
            ("Distribuir horizontalmente", "distribute_h"),
            ("Distribuir verticalmente", "distribute_v"),
        ):
            align_menu.addAction(
                self._action(text, lambda _checked=False, mode=mode: self.align_selected(mode))
            )
        insert_menu = self.menuBar().addMenu("&Inserir")
        insert_menu.addAction(self._action("Texto…", self.add_text))
        insert_menu.addAction(self._action("Imagem de referência…", self.add_reference_image))
        insert_menu.addAction(
            self._action("Configurar imagem de referência…", self.edit_reference_image)
        )
        advanced_tools = insert_menu.addMenu("Ferramentas avançadas")
        advanced_tools.addAction(
            self._action("Polilinha", lambda: self.canvas.set_tool("line_strip"), "I")
        )
        primitive_menu = insert_menu.addMenu("Primitiva OpenGL")
        for label, kind in (
            ("Pontos — GL_POINTS", ObjectKind.POINTS),
            ("Faixa de triângulos — GL_TRIANGLE_STRIP", ObjectKind.TRIANGLE_STRIP),
            ("Faixa de quadriláteros — GL_QUAD_STRIP", ObjectKind.QUAD_STRIP),
        ):
            primitive_menu.addAction(
                self._action(
                    label,
                    lambda _checked=False, kind=kind: self.add_opengl_primitive(kind),
                )
            )
        classroom_menu = self.menuBar().addMenu("&Modo Aula")
        classroom_menu.setToolTipsVisible(True)
        for example_name in CLASSROOM_NAMES:
            action = self._action(
                example_name,
                lambda _checked=False, name=example_name: self.load_classroom_example(name),
            )
            action.setToolTip("Carregar exemplo Legacy OpenGL editável e abrir no painel de código")
            classroom_menu.addAction(action)
        advanced_tools.addAction(
            self._action(
                "Contorno fechado",
                lambda: self.canvas.set_tool("line_loop"),
                "O",
            )
        )
        layer_menu = self.menuBar().addMenu("&Camada")
        layer_menu.addAction(self._action("Trazer para frente", lambda: self.move_layer(1)))
        layer_menu.addAction(self._action("Enviar para trás", lambda: self.move_layer(-1)))
        layer_menu.addAction(self._action("Levar ao topo", lambda: self.move_layer(100000)))
        layer_menu.addAction(self._action("Enviar ao fundo", lambda: self.move_layer(-100000)))
        view_menu = self.menuBar().addMenu("&Exibir")
        view_menu.addAction(self._action("Ajustar canvas", self.fit_canvas, "Ctrl+0"))
        view_menu.addAction(self._action("Zoom 100%", self.canvas.set_zoom_100, "Ctrl+1"))
        view_menu.addAction(self._action("Alternar grade", self.toggle_grid))
        view_menu.addAction(self._action("Alternar snap", self.toggle_snap))
        view_menu.addSeparator()
        view_menu.addAction(
            self._action("Mostrar código", lambda: self.inspector_tabs.setCurrentIndex(0))
        )
        view_menu.addAction(
            self._action("Mostrar propriedades", lambda: self.inspector_tabs.setCurrentIndex(1))
        )
        grade_action = self._action("Grade", self.toggle_grid)
        snap_action = self._action("Snap", self.toggle_snap)
        grade_action.setCheckable(True)
        grade_action.setChecked(self.scene_model.canvas.show_grid)
        snap_action.setCheckable(True)
        snap_action.setChecked(self.scene_model.canvas.snap_to_grid)
        toolbar = QToolBar("Principal")
        toolbar.setMovable(False)
        toolbar.setIconSize(QSize(22, 22))
        toolbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.addToolBar(toolbar)
        self.main_toolbar = toolbar
        action_icons = {
            "Novo": QStyle.StandardPixmap.SP_FileIcon,
            "Abrir…": QStyle.StandardPixmap.SP_DialogOpenButton,
            "Salvar": QStyle.StandardPixmap.SP_DialogSaveButton,
            "Desfazer": QStyle.StandardPixmap.SP_ArrowBack,
            "Refazer": QStyle.StandardPixmap.SP_ArrowForward,
            "Exportar Python…": QStyle.StandardPixmap.SP_ArrowDown,
        }
        for name, standard_icon in action_icons.items():
            self._actions[name].setIcon(self.style().standardIcon(standard_icon))
        self._actions["Preview OpenGL"].setIcon(tool_icon("preview", 24))
        grade_action.setIcon(tool_icon("grid", 24))
        snap_action.setIcon(tool_icon("snap", 24))
        for name in ("Novo", "Abrir…", "Salvar"):
            toolbar.addAction(self._actions[name])
        toolbar.addSeparator()
        toolbar.addAction(self._actions["Desfazer"])
        toolbar.addAction(self._actions["Refazer"])
        toolbar.addSeparator()
        toolbar.addAction(self._actions["Preview OpenGL"])
        toolbar.addSeparator()
        toolbar.addAction(grade_action)
        toolbar.addAction(snap_action)
        toolbar.addSeparator()
        zoom_controls = QWidget()
        zoom_layout = QHBoxLayout(zoom_controls)
        zoom_layout.setContentsMargins(0, 0, 0, 0)
        for text, tooltip, slot in (
            (
                "−",
                "Diminuir zoom",
                lambda: self.canvas.set_zoom(self.canvas.zoom_percent() / 100 / 1.2),
            ),
            ("100%", "Zoom 100%", self.canvas.set_zoom_100),
            (
                "+",
                "Aumentar zoom",
                lambda: self.canvas.set_zoom(self.canvas.zoom_percent() / 100 * 1.2),
            ),
        ):
            button = QPushButton(text)
            button.setToolTip(tooltip)
            button.clicked.connect(slot)
            zoom_layout.addWidget(button)
        toolbar.addWidget(zoom_controls)
        rotate_button = QToolButton()
        rotate_button.setText("Girar ▾")
        rotate_button.setIcon(tool_icon("rotate", 22))
        rotate_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        rotate_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        rotate_menu = QMenu(rotate_button)
        for text, slot in (
            ("90° para a direita", lambda: self.rotate_selected(90)),
            ("90° para a esquerda", lambda: self.rotate_selected(-90)),
            ("180°", lambda: self.rotate_selected(180)),
        ):
            rotate_menu.addAction(text, slot)
        rotate_button.setMenu(rotate_menu)
        toolbar.addWidget(rotate_button)
        mirror_button = QToolButton()
        mirror_button.setText("Espelhar ▾")
        mirror_button.setIcon(tool_icon("mirror", 22))
        mirror_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        mirror_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        mirror_menu = QMenu(mirror_button)
        mirror_menu.addAction("Horizontalmente", lambda: self.flip_selected(True))
        mirror_menu.addAction("Verticalmente", lambda: self.flip_selected(False))
        mirror_button.setMenu(mirror_menu)
        toolbar.addWidget(mirror_button)
        help_menu = self.menuBar().addMenu("&Ajuda")
        help_menu.addAction(self._action("Sobre o GLSketch Studio", self.about))
        help_menu.addAction(self._action("Atalhos", self.open_shortcuts))
        help_menu.addAction(self._action("Documentação", self.open_documentation))
        help_menu.addAction(self._action("Repositório no GitHub", self.open_repository))
        identity = QWidget()
        identity_layout = QHBoxLayout(identity)
        identity_layout.setContentsMargins(8, 0, 10, 0)
        identity_icon = QLabel()
        identity_icon.setPixmap(application_icon().pixmap(QSize(18, 18)))
        identity_layout.addWidget(identity_icon)
        identity_name = QLabel("Soturine")
        identity_name.setObjectName("BrandBadge")
        identity_layout.addWidget(identity_name)
        self.menuBar().setCornerWidget(identity, Qt.Corner.TopRightCorner)
        for key, row in self._tool_rows.items():
            shortcut = QShortcut(QKeySequence(key), self)
            shortcut.activated.connect(lambda row=row: self.tools.setCurrentRow(row))
            self._tool_shortcuts.append(shortcut)

    def _add_object(self, obj: SceneObject) -> None:
        self.scene_model.add(obj)
        self._model_changed(select_id=obj.id)
        if not self.canvas._keep_tool_active:
            self.tools.setCurrentRow(0)

    def _model_changed(self, select_id: str | None = None, *, checkpoint: bool = True) -> None:
        self.dirty = True
        if checkpoint:
            self.history.checkpoint(self.scene_model.to_dict())
        self._refresh_all(select_id)

    def _refresh_all(self, select_id: str | None = None) -> None:
        self.canvas.refresh(select_id)
        with self.sync.changing(ChangeOrigin.CANVAS):
            outcome = self.sync.from_scene(self.scene_model, self.code.toPlainText())
        self._set_code(outcome.code)
        self.block_ranges = outcome.block_ranges
        self._show_diagnostics(outcome.diagnostics)
        self._refresh_layers(select_id)
        self._refresh_references()
        self._update_title()

    def _refresh_layers(self, select_id: str | None = None) -> None:
        current = select_id or self.canvas.selected_object_id()
        self.layers.blockSignals(True)
        self.layers.clear()
        for obj in reversed(self.scene_model.objects):
            self.layers.addItem(obj.name)
            item = self.layers.item(self.layers.count() - 1)
            item.setData(OBJECT_ID_ROLE, obj.id)
            item.setData(VISIBLE_ROLE, obj.visible)
            item.setData(COLOR_ROLE, obj.fill_color.to_hex())
            item.setData(LOCKED_ROLE, obj.locked)
            item.setData(
                Qt.ItemDataRole.AccessibleTextRole,
                f"{obj.name}, {'visível' if obj.visible else 'oculta'}, "
                f"{'bloqueada' if obj.locked else 'editável'}",
            )
            item.setToolTip(
                f"{obj.name} — {'visível' if obj.visible else 'oculta'}, "
                f"{'bloqueada' if obj.locked else 'editável'}; duplo clique para renomear"
            )
            if obj.id == current:
                self.layers.setCurrentRow(self.layers.count() - 1)
        self.layers.blockSignals(False)

    def _refresh_references(self) -> None:
        current = self.references.currentRow() if self.references.count() else 0
        self.references.clear()
        for index, reference in enumerate(self.scene_model.reference_images):
            state = "Visível" if reference.visible else "Oculta"
            lock = " · bloqueada" if reference.locked else ""
            item_name = Path(reference.path).name or f"Referência {index + 1}"
            self.references.addItem(f"{state} · {item_name}{lock}")
            item = self.references.item(self.references.count() - 1)
            item.setData(Qt.ItemDataRole.UserRole, index)
            item.setToolTip(
                f"{item_name} — molde não interativo, "
                f"opacidade {reference.opacity:.0%}; duplo clique para editar"
            )
        self.reference_section.setVisible(bool(self.scene_model.reference_images))
        if self.references.count():
            self.references.setCurrentRow(min(current, self.references.count() - 1))

    def _set_code(self, text: str) -> None:
        if self.code.toPlainText() == text:
            return
        cursor = self.code.textCursor()
        position = cursor.position()
        scroll = self.code.verticalScrollBar().value()
        self._syncing_code = True
        self.code.setPlainText(text)
        cursor.setPosition(min(position, len(text)))
        self.code.setTextCursor(cursor)
        self.code.verticalScrollBar().setValue(scroll)
        self._syncing_code = False

    def _schedule_code_sync(self) -> None:
        if not self._syncing_code:
            self.code_timer.start()

    def _apply_code_edit(self) -> None:
        with self.sync.changing(ChangeOrigin.CODE):
            outcome = self.sync.from_code(self.code.toPlainText())
        self.block_ranges = outcome.block_ranges
        self._show_diagnostics(outcome.diagnostics)
        if not outcome.applied:
            error = next((item for item in outcome.diagnostics if item.severity == "error"), None)
            if error:
                self.code.highlight_range(error.line, error.line, error=True)
            return
        outcome.scene.reference_images = [
            ReferenceImage(**reference.to_dict()) for reference in self.scene_model.reference_images
        ]
        self.scene_model = outcome.scene
        self.canvas.set_model(self.scene_model)
        self.history.checkpoint(self.scene_model.to_dict())
        self.dirty = True
        self._refresh_layers()
        self._update_title()

    def _show_diagnostics(self, diagnostics) -> None:
        if not diagnostics:
            self.diagnostics.setText("✓ Código válido")
            self.diagnostics.setProperty("valid", True)
            self.diagnostics.style().unpolish(self.diagnostics)
            self.diagnostics.style().polish(self.diagnostics)
            return
        self.diagnostics.setProperty(
            "valid", not any(item.severity.value == "error" for item in diagnostics)
        )
        details = "\n".join(
            f"{item.severity.value.upper()} — linha {item.line}: {item.message}"
            for item in diagnostics[:6]
        )
        prefix = "✓ Código válido com avisos\n" if self.diagnostics.property("valid") else ""
        self.diagnostics.setText(prefix + details)
        self.diagnostics.style().unpolish(self.diagnostics)
        self.diagnostics.style().polish(self.diagnostics)

    def _update_context_state(self, object_ids: list[str]) -> None:
        enabled = bool(object_ids)
        for control in self._selection_controls:
            control.setEnabled(enabled)
        if not enabled:
            self.vertices_button.setToolTip("Selecione um objeto para editar seus vértices")
        else:
            self.vertices_button.setToolTip("Editar vértices da forma selecionada")

    def _code_cursor_moved(self) -> None:
        line = self.code.textCursor().blockNumber() + 1
        for object_id, (first, last) in self.block_ranges.items():
            if first <= line <= last:
                self.canvas.select_object(object_id)
                return

    def _update_title(self) -> None:
        name = self.project_path.name if self.project_path else "Projeto sem título"
        self.setWindowTitle(
            f"GLSketch Studio v{display_version()} — {name}{' *' if self.dirty else ''}"
        )

    def _select_object(self, object_id: str) -> None:
        obj = self.scene_model.find(object_id)
        if obj:
            self._update_context_state([object_id])
            for control in (
                self.name_edit,
                self.x_spin,
                self.y_spin,
                self.width_spin,
                self.height_spin,
                self.rotation_spin,
                self.scale_x_spin,
                self.scale_y_spin,
                self.stroke_width_spin,
                self.visible_check,
                self.locked_check,
                self.fill_enabled_check,
                self.stroke_enabled_check,
                self.text_font_combo,
            ):
                control.blockSignals(True)
            self.name_edit.setText(obj.name)
            if obj.vertices:
                left = min(point.x for point in obj.vertices)
                right = max(point.x for point in obj.vertices)
                bottom = min(point.y for point in obj.vertices)
                top = max(point.y for point in obj.vertices)
                self.x_spin.setValue(left)
                self.y_spin.setValue(bottom)
                self.width_spin.setValue(right - left)
                self.height_spin.setValue(top - bottom)
            self.rotation_spin.setValue(obj.rotation)
            self.scale_x_spin.setValue(obj.scale_x)
            self.scale_y_spin.setValue(obj.scale_y)
            self.visible_check.setChecked(obj.visible)
            self.locked_check.setChecked(obj.locked)
            self.fill_enabled_check.setChecked(obj.fill_enabled)
            self.fill_enabled_check.setEnabled(obj.is_closed_path or obj.kind == ObjectKind.TEXT)
            self.stroke_enabled_check.setChecked(obj.stroke_enabled)
            self.stroke_width_spin.setValue(obj.stroke_width)
            self.text_font_combo.setCurrentText(
                str(obj.metadata.get("glut_font", DEFAULT_GLUT_BITMAP_FONT))
            )
            self.text_font_combo.setEnabled(obj.kind == ObjectKind.TEXT)
            self._set_color_button(self.fill_button, obj.fill_color)
            self._set_color_button(self.stroke_button, obj.stroke_color)
            path_kind = obj.kind in {ObjectKind.LINE_STRIP, ObjectKind.LINE_LOOP}
            self.path_button.setEnabled(path_kind)
            self.path_button.setText("Abrir caminho" if obj.is_closed_path else "Fechar caminho")
            block = self.block_ranges.get(obj.id)
            if block:
                self.code.highlight_range(*block)
            for control in (
                self.name_edit,
                self.x_spin,
                self.y_spin,
                self.width_spin,
                self.height_spin,
                self.rotation_spin,
                self.scale_x_spin,
                self.scale_y_spin,
                self.stroke_width_spin,
                self.visible_check,
                self.locked_check,
                self.fill_enabled_check,
                self.stroke_enabled_check,
                self.text_font_combo,
            ):
                control.blockSignals(False)

    def _layer_selected(self, current, _previous) -> None:
        if current:
            self.canvas.select_object(str(current.data(OBJECT_ID_ROLE)))

    def _toggle_layer_visibility(self, object_id: str) -> None:
        obj = self.scene_model.find(object_id)
        if not obj:
            return
        obj.visible = not obj.visible
        if not obj.visible and object_id in self.canvas.selected_object_ids():
            self.canvas.clear_selection()
        self._model_changed()

    def _toggle_layer_lock(self, object_id: str) -> None:
        obj = self.scene_model.find(object_id)
        if not obj:
            return
        obj.locked = not obj.locked
        self._model_changed(object_id)

    @staticmethod
    def _set_color_button(button: QPushButton, color: Color) -> None:
        value = color.to_hex()
        prefix = "Fill" if "preenchimento" in button.accessibleName().lower() else "Stroke"
        button.setText(f"{prefix}  ■  ▾")
        button.setToolTip(f"{prefix}: {value} — clique para alterar")
        button.setStyleSheet(f"color: {value}; font-weight: 700;")

    def _remember_color(self, color: Color) -> None:
        value = color.to_hex()
        self._recent_colors = [value] + [item for item in self._recent_colors if item != value]
        del self._recent_colors[8:]

    def _sampled_color(self, channel: str, color: Color) -> None:
        self._remember_color(color)
        button = self.fill_button if channel == "fill" else self.stroke_button
        self._set_color_button(button, color)

    def _show_color_palette(self, channel: str) -> None:
        button = self.fill_button if channel == "fill" else self.stroke_button
        menu = QMenu(button)
        basic = (
            "#172333",
            "#FFFFFF",
            "#EF4444",
            "#F59E0B",
            "#FACC15",
            "#22C55E",
            "#06B6D4",
            "#2F86F6",
            "#6366F1",
            "#A855F7",
        )
        for value in tuple(dict.fromkeys((*self._recent_colors, *basic))):
            action = menu.addAction(color_swatch_icon(value, size=22), value)
            action.triggered.connect(
                lambda _checked=False, value=value: self._apply_palette_color(channel, value)
            )
        menu.addSeparator()
        custom = menu.addAction("Editar cor…")
        custom.triggered.connect(
            self._choose_color if channel == "fill" else self._choose_stroke_color
        )
        menu.exec(button.mapToGlobal(button.rect().bottomLeft()))

    def _apply_palette_color(self, channel: str, value: str) -> None:
        selected = Color.from_hex(value)
        self._remember_color(selected)
        obj = self.scene_model.find(self.canvas.selected_object_id() or "")
        if channel == "fill":
            self.canvas.current_fill_color = selected
            self._set_color_button(self.fill_button, selected)
            if obj and self.canvas._tool != "bucket":
                obj.fill_color = selected
                self._model_changed(obj.id)
            else:
                self.statusBar().showMessage(f"Cor de Fill ativa: {value}", 4000)
        else:
            self.canvas.current_stroke_color = selected
            self._set_color_button(self.stroke_button, selected)
            if obj and self.canvas._tool != "eyedropper":
                obj.stroke_color = selected
                self._model_changed(obj.id)
            else:
                self.statusBar().showMessage(f"Cor de Stroke ativa: {value}", 4000)

    def toggle_selected_visibility(self) -> None:
        objects = self.canvas.selected_objects()
        if objects:
            for obj in objects:
                obj.visible = not obj.visible
            if any(not obj.visible for obj in objects):
                self.canvas.clear_selection()
            self._model_changed()

    def toggle_selected_lock(self) -> None:
        objects = self.canvas.selected_objects()
        if objects:
            for obj in objects:
                obj.locked = not obj.locked
            self._model_changed(self.canvas.selected_object_id())

    def rename_selected(self) -> None:
        obj = self.scene_model.find(self.canvas.selected_object_id() or "")
        if not obj:
            return
        name, accepted = QInputDialog.getText(self, "Renomear camada", "Nome", text=obj.name)
        if accepted and name.strip() and name.strip() != obj.name:
            obj.name = name.strip()
            self._model_changed(obj.id)

    def _layers_reordered(self, *_args) -> None:
        ids_top_to_bottom = [
            str(self.layers.item(row).data(Qt.ItemDataRole.UserRole))
            for row in range(self.layers.count())
        ]
        lookup = {obj.id: obj for obj in self.scene_model.objects}
        reordered = [
            lookup[object_id] for object_id in reversed(ids_top_to_bottom) if object_id in lookup
        ]
        if reordered != self.scene_model.objects:
            self.scene_model.objects = reordered
            self._model_changed(self.canvas.selected_object_id())

    def _apply_properties(self) -> None:
        obj = self.scene_model.find(self.canvas.selected_object_id() or "")
        if not obj:
            return
        changed = False
        name = self.name_edit.text().strip()
        if name and obj.name != name:
            obj.name = name
            changed = True
        if obj.vertices:
            old_x = min(point.x for point in obj.vertices)
            old_y = min(point.y for point in obj.vertices)
            dx, dy = self.x_spin.value() - old_x, self.y_spin.value() - old_y
            if dx or dy:
                obj.vertices = [Point(point.x + dx, point.y + dy) for point in obj.vertices]
                changed = True
            current_width = max(point.x for point in obj.vertices) - min(
                point.x for point in obj.vertices
            )
            current_height = max(point.y for point in obj.vertices) - min(
                point.y for point in obj.vertices
            )
            desired_width, desired_height = self.width_spin.value(), self.height_spin.value()
            if current_width and desired_width != current_width:
                left = min(point.x for point in obj.vertices)
                ratio = desired_width / current_width
                obj.vertices = [
                    Point(left + (point.x - left) * ratio, point.y) for point in obj.vertices
                ]
                changed = True
            if current_height and desired_height != current_height:
                bottom = min(point.y for point in obj.vertices)
                ratio = desired_height / current_height
                obj.vertices = [
                    Point(point.x, bottom + (point.y - bottom) * ratio) for point in obj.vertices
                ]
                changed = True
        values = (
            ("rotation", self.rotation_spin.value()),
            ("scale_x", self.scale_x_spin.value()),
            ("scale_y", self.scale_y_spin.value()),
            ("visible", self.visible_check.isChecked()),
            ("locked", self.locked_check.isChecked()),
            ("stroke_width", self.stroke_width_spin.value()),
            ("fill_enabled", self.fill_enabled_check.isChecked()),
            ("stroke_enabled", self.stroke_enabled_check.isChecked()),
        )
        for attribute, value in values:
            if getattr(obj, attribute) != value:
                setattr(obj, attribute, value)
                changed = True
        if obj.kind == ObjectKind.TEXT:
            font = self.text_font_combo.currentText()
            if obj.metadata.get("glut_font") != font:
                obj.metadata["glut_font"] = font
                changed = True
        if changed:
            self._model_changed(obj.id)

    def _choose_color(self) -> None:
        obj = self.scene_model.find(self.canvas.selected_object_id() or "")
        current = obj.fill_color if obj else self.canvas.current_fill_color
        color = QColorDialog.getColor(QColor(current.to_hex()), self, "Cor de preenchimento")
        if color.isValid():
            selected = Color.from_hex(color.name())
            self._remember_color(selected)
            self.canvas.current_fill_color = selected
            self._set_color_button(self.fill_button, selected)
            if obj and self.canvas._tool != "bucket":
                obj.fill_color = selected
                self._model_changed(obj.id)
            else:
                self.statusBar().showMessage(f"Cor do Balde definida: {selected.to_hex()}", 4000)

    def _choose_stroke_color(self) -> None:
        obj = self.scene_model.find(self.canvas.selected_object_id() or "")
        current = obj.stroke_color if obj else self.canvas.current_stroke_color
        color = QColorDialog.getColor(QColor(current.to_hex()), self, "Cor do contorno")
        if color.isValid():
            selected = Color.from_hex(color.name())
            self._remember_color(selected)
            self.canvas.current_stroke_color = selected
            self._set_color_button(self.stroke_button, selected)
            if obj and self.canvas._tool != "eyedropper":
                obj.stroke_color = selected
                self._model_changed(obj.id)
            else:
                self.statusBar().showMessage(f"Cor de stroke ativa: {selected.to_hex()}", 4000)

    def edit_vertices(self) -> None:
        obj = self.scene_model.find(self.canvas.selected_object_id() or "")
        if not obj or not obj.vertices or obj.locked:
            return
        self.canvas.enter_vertex_mode()
        self.statusBar().showMessage(
            "Modo de vértices ativo — arraste os pontos; Esc para sair", 5000
        )
        return

    def delete_selected(self) -> None:
        if self.canvas.delete_active_vertex():
            return
        object_ids = self.canvas.selected_object_ids()
        if object_ids:
            for object_id in object_ids:
                self.scene_model.remove(object_id)
            self.canvas._set_selection([])
            self._model_changed()

    def duplicate(self) -> None:
        copies = [obj.duplicate() for obj in self.canvas.selected_objects()]
        if copies:
            for copy in copies:
                self.scene_model.add(copy)
            self.canvas._set_selection([copy.id for copy in copies])
            self._model_changed(copies[-1].id)

    def copy(self) -> None:
        objects = self.canvas.selected_objects()
        if objects:
            QApplication.clipboard().setText(
                "GLSKETCH_OBJECTS\n" + json.dumps([obj.to_dict() for obj in objects])
            )

    def paste(self) -> None:
        text = QApplication.clipboard().text()
        if not text.startswith(("GLSKETCH_OBJECT\n", "GLSKETCH_OBJECTS\n")):
            return
        try:
            raw = json.loads(text.split("\n", 1)[1])
            items = raw if isinstance(raw, list) else [raw]
            objects = [SceneObject.from_dict(item).duplicate() for item in items]
        except (ValueError, KeyError, json.JSONDecodeError):
            return
        for obj in objects:
            self.scene_model.add(obj)
        self.canvas._set_selection([obj.id for obj in objects])
        self._model_changed()

    def undo(self) -> None:
        state = self.history.undo()
        if state is not None:
            self._restore_state(state)

    def redo(self) -> None:
        state = self.history.redo()
        if state is not None:
            self._restore_state(state)

    def _restore_state(self, state: dict) -> None:
        self.scene_model = Scene.from_dict(state)
        self.canvas.set_model(self.scene_model)
        self._model_changed(checkpoint=False)

    def add_text(self) -> None:
        self._add_text_at(10, 10)

    def add_opengl_primitive(self, kind: ObjectKind) -> None:
        vertices = {
            ObjectKind.POINTS: [Point(35, 35), Point(50, 60), Point(65, 35)],
            ObjectKind.TRIANGLE_STRIP: [
                Point(25, 30),
                Point(25, 65),
                Point(50, 30),
                Point(50, 65),
                Point(75, 30),
                Point(75, 65),
            ],
            ObjectKind.QUAD_STRIP: [
                Point(25, 30),
                Point(25, 60),
                Point(50, 25),
                Point(50, 65),
                Point(75, 30),
                Point(75, 60),
            ],
        }.get(kind)
        if vertices:
            self._add_object(SceneObject.create(kind, vertices))

    def _add_text_at(self, x: float, y: float) -> None:
        text, accepted = QInputDialog.getText(self, "Inserir texto", "Texto")
        if accepted and text:
            obj = SceneObject.create(ObjectKind.TEXT, [Point(x, y)], name="Texto")
            obj.text = text
            obj.stroke_enabled = False
            self.scene_model.add(obj)
            self._model_changed(obj.id)

    def add_reference_image(self) -> None:
        filename, _ = QFileDialog.getOpenFileName(
            self, "Imagem de referência", "", "Imagens (*.png *.jpg *.jpeg *.webp)"
        )
        if filename:
            image = QImage(filename)
            if image.isNull():
                QMessageBox.warning(self, "Imagem inválida", "O arquivo não pôde ser lido.")
                return
            opacity, accepted = QInputDialog.getDouble(
                self, "Opacidade", "Opacidade (0 a 1)", 0.5, 0.0, 1.0, 2
            )
            if not accepted:
                return
            canvas = self.scene_model.canvas
            available_width = canvas.right - canvas.left
            available_height = canvas.top - canvas.bottom
            ratio = image.width() / max(1, image.height())
            width = available_width
            height = width / ratio
            if height > available_height:
                height = available_height
                width = height * ratio
            self.scene_model.reference_images.append(
                ReferenceImage(
                    filename,
                    x=canvas.left + (available_width - width) / 2,
                    y=canvas.bottom + (available_height - height) / 2,
                    width=width,
                    height=height,
                    opacity=opacity,
                    locked=True,
                )
            )
            self._model_changed()

    def edit_reference_image(self) -> None:
        if not self.scene_model.reference_images:
            QMessageBox.information(self, "Sem referência", "Importe uma imagem de referência.")
            return
        row = self.references.currentRow() if self.references.count() else -1
        index = row if 0 <= row < len(self.scene_model.reference_images) else -1
        reference = self.scene_model.reference_images[index]
        dialog = ReferenceDialog(reference, self)
        if dialog.exec():
            dialog.apply()
            self._model_changed()

    def toggle_reference_visibility(self) -> None:
        if not self.scene_model.reference_images:
            return
        row = self.references.currentRow()
        index = row if 0 <= row < len(self.scene_model.reference_images) else -1
        reference = self.scene_model.reference_images[index]
        reference.visible = not reference.visible
        self._model_changed()

    def remove_reference_image(self) -> None:
        if not self.scene_model.reference_images:
            return
        row = self.references.currentRow()
        index = row if 0 <= row < len(self.scene_model.reference_images) else -1
        self.scene_model.reference_images.pop(index)
        self._model_changed()

    def move_layer(self, delta: int) -> None:
        object_id = self.canvas.selected_object_id()
        obj = self.scene_model.find(object_id or "")
        if not obj:
            return
        current = self.scene_model.objects.index(obj)
        target = (
            0
            if delta < -1000
            else len(self.scene_model.objects) - 1
            if delta > 1000
            else current + delta
        )
        self.scene_model.move_layer(obj.id, target)
        self._model_changed(obj.id)

    def rotate_selected(self, angle: float) -> None:
        objects = self.canvas.selected_objects()
        if not objects:
            return
        all_vertices = [point for obj in objects for point in obj.vertices]
        pivot = center(all_vertices)
        for obj in objects:
            old_center = center(obj.vertices)
            new_center = rotate_vertices([old_center], angle, pivot)[0]
            dx, dy = new_center.x - old_center.x, new_center.y - old_center.y
            obj.vertices = [Point(point.x + dx, point.y + dy) for point in obj.vertices]
            obj.rotation = (obj.rotation + angle) % 360
        self._model_changed()

    def flip_selected(self, horizontal: bool) -> None:
        objects = self.canvas.selected_objects()
        if not objects:
            return
        pivot = center([point for obj in objects for point in obj.vertices])
        for obj in objects:
            obj.vertices = flip_vertices(obj.vertices, horizontal=horizontal, pivot=pivot)
            if horizontal:
                obj.rotation = -obj.rotation
            else:
                obj.rotation = 180 - obj.rotation
        self._model_changed()

    def close_path(self) -> None:
        changed = [
            obj for obj in self.canvas.selected_objects() if obj.kind == ObjectKind.LINE_STRIP
        ]
        for obj in changed:
            obj.set_closed_path(True)
        if changed:
            self._model_changed(self.canvas.selected_object_id())

    def toggle_path(self) -> None:
        objects = self.canvas.selected_objects()
        if not objects:
            return
        if any(obj.kind == ObjectKind.LINE_STRIP for obj in objects):
            self.close_path()
        else:
            self.open_path()

    def open_path(self) -> None:
        changed = [
            obj for obj in self.canvas.selected_objects() if obj.kind == ObjectKind.LINE_LOOP
        ]
        for obj in changed:
            obj.set_closed_path(False)
        if changed:
            self._model_changed(self.canvas.selected_object_id())

    def align_selected(self, mode: str) -> None:
        objects = self.canvas.selected_objects()
        if len(objects) < 2:
            return
        object_bounds = {obj.id: bounds(obj.vertices) for obj in objects}
        combined = bounds([point for obj in objects for point in obj.vertices])
        if mode.startswith("distribute") and len(objects) >= 3:
            horizontal = mode.endswith("h")
            ordered = sorted(
                objects,
                key=lambda obj: center(obj.vertices).x if horizontal else center(obj.vertices).y,
            )
            first = center(ordered[0].vertices)
            last = center(ordered[-1].vertices)
            span = (last.x - first.x) if horizontal else (last.y - first.y)
            for index, obj in enumerate(ordered[1:-1], start=1):
                target = (first.x if horizontal else first.y) + span * index / (len(ordered) - 1)
                current = center(obj.vertices).x if horizontal else center(obj.vertices).y
                dx, dy = (target - current, 0.0) if horizontal else (0.0, target - current)
                obj.vertices = [Point(point.x + dx, point.y + dy) for point in obj.vertices]
        else:
            for obj in objects:
                left, right, bottom, top = object_bounds[obj.id]
                dx = (
                    combined[0] - left
                    if mode == "left"
                    else combined[1] - right
                    if mode == "right"
                    else (combined[0] + combined[1] - left - right) / 2
                    if mode == "hcenter"
                    else 0.0
                )
                dy = (
                    combined[3] - top
                    if mode == "top"
                    else combined[2] - bottom
                    if mode == "bottom"
                    else (combined[2] + combined[3] - bottom - top) / 2
                    if mode == "vcenter"
                    else 0.0
                )
                obj.vertices = [Point(point.x + dx, point.y + dy) for point in obj.vertices]
        self._model_changed()

    def about(self) -> None:
        AboutDialog(self).exec()

    @staticmethod
    def open_repository() -> None:
        QDesktopServices.openUrl(QUrl("https://github.com/Soturine/glsketch-studio"))

    @staticmethod
    def open_documentation() -> None:
        QDesktopServices.openUrl(QUrl("https://github.com/Soturine/glsketch-studio#readme"))

    @staticmethod
    def open_shortcuts() -> None:
        QDesktopServices.openUrl(
            QUrl("https://github.com/Soturine/glsketch-studio/blob/main/docs/shortcuts.md")
        )

    def toggle_grid(self) -> None:
        self.scene_model.canvas.show_grid = not self.scene_model.canvas.show_grid
        action = self._actions.get("Grade")
        if action is not None:
            action.setChecked(self.scene_model.canvas.show_grid)
        self._model_changed()

    def toggle_snap(self) -> None:
        self.scene_model.canvas.snap_to_grid = not self.scene_model.canvas.snap_to_grid
        action = self._actions.get("Snap")
        if action is not None:
            action.setChecked(self.scene_model.canvas.snap_to_grid)
        self._model_changed()

    def fit_canvas(self) -> None:
        self.canvas.fit_to_scene()

    def _confirm_discard(self) -> bool:
        if not self.dirty:
            return True
        result = QMessageBox.question(
            self,
            "Alterações não salvas",
            "Descartar as alterações não salvas?",
            QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
        )
        return result == QMessageBox.StandardButton.Discard

    def new_project(self) -> None:
        if not self._confirm_discard():
            return
        template, accepted = QInputDialog.getItem(
            self, "Novo projeto", "Template", TEMPLATE_NAMES, 0, False
        )
        if not accepted:
            return
        self.scene_model = create_template(template)
        self.canvas.set_model(self.scene_model)
        self.history = SceneHistory(self.scene_model.to_dict())
        self.sync = SynchronizationController(self.scene_model)
        self.project_path = None
        self.dirty = False
        self._refresh_all()

    def load_classroom_example(self, name: str) -> None:
        if not self._confirm_discard():
            return
        code = classroom_code(name)
        self.scene_model = Scene(title=name)
        self.sync = SynchronizationController(self.scene_model)
        with self.sync.changing(ChangeOrigin.CODE):
            outcome = self.sync.from_code(code)
        if outcome.applied:
            self.scene_model = outcome.scene
            self.scene_model.title = name
        self.canvas.set_model(self.scene_model)
        self.canvas.clear_selection()
        self.history = SceneHistory(self.scene_model.to_dict())
        self.block_ranges = outcome.block_ranges
        self._set_code(code)
        self._show_diagnostics(outcome.diagnostics)
        self._refresh_layers()
        self._refresh_references()
        self.inspector_tabs.setCurrentIndex(0)
        self.project_path = None
        self.dirty = True
        self._update_title()
        self.statusBar().showMessage(
            f"Modo Aula: {name} — código editável e Preview OpenGL disponíveis", 7000
        )

    def open_project(self) -> None:
        if not self._confirm_discard():
            return
        filename, _ = QFileDialog.getOpenFileName(
            self, "Abrir projeto", "", "GLSketch (*.glsketch)"
        )
        if not filename:
            return
        try:
            self.scene_model = load_project(filename)
        except (OSError, ValueError) as error:
            QMessageBox.critical(self, "Não foi possível abrir", str(error))
            return
        self.canvas.set_model(self.scene_model)
        self.history = SceneHistory(self.scene_model.to_dict())
        self.sync = SynchronizationController(self.scene_model)
        self.project_path = Path(filename)
        self.dirty = False
        self._refresh_all()

    def save(self) -> bool:
        return self._save_to(self.project_path) if self.project_path else self.save_as()

    def save_as(self) -> bool:
        filename, _ = QFileDialog.getSaveFileName(
            self, "Salvar projeto", "", "GLSketch (*.glsketch)"
        )
        return self._save_to(Path(filename)) if filename else False

    def _save_to(self, path: Path | None) -> bool:
        if path is None:
            return False
        try:
            self.project_path = save_project(self.scene_model, path)
        except OSError as error:
            QMessageBox.critical(self, "Não foi possível salvar", str(error))
            return False
        self.dirty = False
        self._update_title()
        self.statusBar().showMessage(f"Salvo em {self.project_path}", 5000)
        return True

    def export_python(self) -> None:
        selected_ids = self.canvas.selected_object_ids()
        dialog = ExportDialog(bool(selected_ids), self)
        if not dialog.exec():
            return
        filename, _ = QFileDialog.getSaveFileName(
            self, "Exportar Python", "desenho.py", "Python (*.py)"
        )
        if not filename:
            return
        try:
            Path(filename).write_text(
                generate_code(self.scene_model, dialog.export_options(selected_ids)),
                encoding="utf-8",
            )
        except OSError as error:
            QMessageBox.critical(self, "Não foi possível exportar", str(error))
            return
        self.statusBar().showMessage(f"Código exportado em {filename}", 5000)

    def preview(self) -> None:
        code = self.code.toPlainText().strip()
        dialog = PreviewDialog(
            code if code else generate_code(self.scene_model, ExportOptions(markers=False)), self
        )
        dialog.finished.connect(lambda: self._preview_dialogs.remove(dialog))
        self._preview_dialogs.append(dialog)
        dialog.show()

    def closeEvent(self, event) -> None:  # noqa: N802
        event.accept() if self._confirm_discard() else event.ignore()
