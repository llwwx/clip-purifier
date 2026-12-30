"""Lightweight floating Preview & Settings window for Clip Purifier."""

from __future__ import annotations

from PySide6.QtCore import QSignalBlocker, Qt, QTimer, Signal
from PySide6.QtGui import QCloseEvent, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QCheckBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSplitter,
    QStackedWidget,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from clip_purifier import __app_name__, __version__
from clip_purifier.config import AppConfig, get_config_path
from clip_purifier.core.cleaner import CleanResult, TableFormat, purify
from clip_purifier.platform.hotkey import HotkeyBindingResult
from clip_purifier.ui.resources import APP_STYLESHEET, FormatSelector, create_app_icon
from clip_purifier.ui.table_preview import TablePreview


class FloatingWindow(QWidget):
    """Compact floating window with live before/after preview and settings."""

    request_read_clipboard = Signal()
    request_copy_text = Signal(str)
    config_changed = Signal(AppConfig)
    hotkeys_apply_requested = Signal(str, str)
    autostart_toggled = Signal(bool)
    reset_defaults_requested = Signal()

    def __init__(self, config: AppConfig, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._config = config
        self._force_quit = False
        self._current_html: str | None = None
        self._syncing_ui = False
        self._table_shape: tuple[int, int] | None = None
        self._table_summary = ""

        self.setObjectName("FloatingRoot")
        self.setWindowTitle(f"{__app_name__} — 剪贴板格式净化器")
        self.setWindowIcon(create_app_icon(64))
        self.resize(900, 560)
        self.setMinimumSize(620, 420)
        self.setStyleSheet(APP_STYLESHEET)

        self._build_ui()
        self._apply_window_flags(initial=True)
        self.load_from_config(self._config)

        # Keyboard shortcuts inside the floating window
        QShortcut(QKeySequence(Qt.Key.Key_Escape), self, self.hide)
        QShortcut(QKeySequence("Ctrl+Return"), self, self._copy_and_hide)
        QShortcut(QKeySequence("Ctrl+Enter"), self, self._copy_and_hide)

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Header bar
        header = QFrame()
        header.setObjectName("HeaderBar")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(18, 12, 18, 12)
        header_layout.setSpacing(10)

        icon_label = QLabel()
        icon_label.setPixmap(create_app_icon(34).pixmap(34, 34))
        title_label = QLabel(__app_name__)
        title_label.setObjectName("TitleLabel")
        version_badge = QLabel(f"v{__version__}")
        version_badge.setObjectName("VersionBadge")

        self.btn_read_clip = QPushButton("读取剪贴板")
        self.btn_read_clip.clicked.connect(self.request_read_clipboard.emit)
        self.btn_read_clip.setToolTip("载入当前剪贴板的内容，并将输入格式恢复为自动识别")

        self.pin_btn = QPushButton("置顶")
        self.pin_btn.setObjectName("PinButton")
        self.pin_btn.setCheckable(True)
        self.pin_btn.setToolTip("保持浮窗在其他窗口最上方")
        self.pin_btn.toggled.connect(self._on_pin_toggled)

        header_layout.addWidget(icon_label)
        header_layout.addWidget(title_label)
        header_layout.addWidget(version_badge)
        header_layout.addStretch(1)
        header_layout.addWidget(self.btn_read_clip)
        header_layout.addWidget(self.pin_btn)
        root.addWidget(header)

        # Tabs
        body = QWidget()
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(18, 0, 18, 16)
        body_layout.setSpacing(8)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_preview_tab(), "净化预览")
        settings = QScrollArea()
        settings.setWidgetResizable(True)
        settings.setFrameShape(QFrame.Shape.NoFrame)
        settings.setWidget(self._build_settings_tab())
        self.tabs.addTab(settings, "设置与快捷键")
        body_layout.addWidget(self.tabs)

        root.addWidget(body, 1)

    def _build_preview_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(0, 12, 0, 0)
        layout.setSpacing(10)

        # Quick rule toggles bar
        rule_card = QFrame()
        rule_card.setObjectName("RuleBar")
        rule_layout = QHBoxLayout(rule_card)
        rule_layout.setContentsMargins(12, 10, 12, 10)
        rule_layout.setSpacing(15)

        rule_title = QLabel("文字规则")
        rule_title.setObjectName("RuleTitle")
        rule_layout.addWidget(rule_title)
        self.chk_line_breaks = QCheckBox("合并断行")
        self.chk_cjk_spacing = QCheckBox("中英文空格")
        self.chk_fullwidth = QCheckBox("全角转半角")
        self.chk_fullwidth.setToolTip("将全角字母和数字转换为半角")
        self.chk_strip_markdown = QCheckBox("去除 Markdown")
        self.chk_strip_markdown.setToolTip("去除原文中的 Markdown 标记，保留新生成的表格")
        self.combo_table_fmt = FormatSelector()
        self.combo_table_fmt.setAccessibleName("表格输出格式")
        self.combo_table_fmt.addItem("表格 → Markdown", "markdown")
        self.combo_table_fmt.addItem("表格 → CSV", "csv")
        self.combo_table_fmt.addItem("关闭表格转换", "none")

        for cb in (
            self.chk_line_breaks,
            self.chk_cjk_spacing,
            self.chk_fullwidth,
            self.chk_strip_markdown,
        ):
            cb.toggled.connect(self._on_rule_ui_changed)
        self.combo_table_fmt.currentIndexChanged.connect(self._on_rule_ui_changed)

        rule_layout.addWidget(self.chk_line_breaks)
        rule_layout.addWidget(self.chk_cjk_spacing)
        rule_layout.addWidget(self.chk_fullwidth)
        rule_layout.addWidget(self.chk_strip_markdown)
        rule_layout.addStretch(1)
        layout.addWidget(rule_card)

        # Split Before / After editors
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)
        splitter.setHandleWidth(12)

        left_pane = QFrame()
        left_pane.setObjectName("EditorPane")
        left_layout = QVBoxLayout(left_pane)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(0)
        left_header = QHBoxLayout()
        left_header.setContentsMargins(12, 8, 10, 8)
        left_title = QLabel("原始内容")
        left_title.setToolTip("可直接粘贴测试")
        self.combo_table_input = FormatSelector()
        self.combo_table_input.setAccessibleName("表格输入格式")
        self.combo_table_input.addItem("自动识别", "auto")
        self.combo_table_input.addItem("CSV 输入", "csv")
        self.combo_table_input.addItem("TSV 输入", "tsv")
        self.combo_table_input.setToolTip("仅应用于本次预览，重新读取剪贴板后恢复自动识别")
        self.combo_table_input.currentIndexChanged.connect(self._on_table_input_changed)
        left_title.setObjectName("PaneTitle")
        self.html_badge = QLabel("HTML")
        self.html_badge.setToolTip("本次读取还包含 HTML 表格")
        self.html_badge.setObjectName("HtmlBadge")
        self.html_badge.setVisible(False)
        left_header.addWidget(left_title)
        left_header.addWidget(self.html_badge)
        left_header.addStretch(1)
        left_header.addWidget(self.combo_table_input)

        self.input_edit = QPlainTextEdit()
        self.input_edit.setAccessibleName("原始内容")
        self.input_edit.setPlaceholderText("在这里粘贴文字或表格，也可以点击上方的「读取剪贴板」。")
        left_title.setBuddy(self.input_edit)
        self.input_edit.textChanged.connect(self._on_input_manually_edited)
        left_layout.addLayout(left_header)
        left_layout.addWidget(self.input_edit, 1)

        right_pane = QFrame()
        right_pane.setObjectName("EditorPane")
        right_layout = QVBoxLayout(right_pane)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)
        right_header = QHBoxLayout()
        right_header.setContentsMargins(12, 8, 10, 8)
        right_title = QLabel("净化结果")
        right_title.setObjectName("PaneTitle")
        right_header.addWidget(right_title)
        right_header.addStretch(1)
        right_header.addWidget(self.combo_table_fmt)

        self.output_edit = QPlainTextEdit()
        self.output_edit.setAccessibleName("净化结果，可编辑后复制")
        self._output_hint = "结果会实时显示在这里。复制前可直接修改文字。"
        self.output_edit.setPlaceholderText(self._output_hint)
        self.output_edit.textChanged.connect(self._on_output_edited)
        right_title.setBuddy(self.output_edit)
        self.table_preview = TablePreview()
        self.output_stack = QStackedWidget()
        self.output_stack.addWidget(self.output_edit)
        self.output_stack.addWidget(self.table_preview)
        right_layout.addLayout(right_header)
        right_layout.addWidget(self.output_stack, 1)

        splitter.addWidget(left_pane)
        splitter.addWidget(right_pane)
        splitter.setSizes([420, 440])
        layout.addWidget(splitter, 1)

        info = QHBoxLayout()
        self.status_kind = QLabel("待输入")
        self.status_kind.setObjectName("StatusKind")
        info.addWidget(self.status_kind)
        self.status_banner = QLabel("粘贴内容后先核对预览，再选择复制。")
        self.status_banner.setWordWrap(True)
        self.status_banner.setObjectName("StatusBanner")
        info.addWidget(self.status_banner, 1)
        self.char_count_label = QLabel("0 → 0 字符")
        self.char_count_label.setObjectName("CountLabel")
        info.addWidget(self.char_count_label)
        layout.addLayout(info)

        # Footer action bar
        footer = QHBoxLayout()
        footer.setSpacing(8)
        self.btn_table = QPushButton("表格预览")
        self.btn_table.setToolTip("只读查看输出表格的单元格，复制时仍使用完整的输出文本")
        self.btn_table.setCheckable(True)
        self.btn_table.toggled.connect(self._show_table)
        self.btn_table.hide()

        self.btn_copy = QPushButton("复制结果")
        self.btn_copy.clicked.connect(self._copy_only)
        self.btn_copy.setEnabled(False)
        self._copy_feedback = QTimer(self)
        self._copy_feedback.setSingleShot(True)
        self._copy_feedback.timeout.connect(lambda: self.btn_copy.setText("复制结果"))

        self.btn_copy_hide = QPushButton("复制并隐藏 (Ctrl+Enter)")
        self.btn_copy_hide.setObjectName("PrimaryButton")
        self.btn_copy_hide.clicked.connect(self._copy_and_hide)
        self.btn_copy_hide.setEnabled(False)

        footer.addWidget(self.btn_table)
        footer.addStretch(1)
        footer.addWidget(self.btn_copy)
        footer.addWidget(self.btn_copy_hide)
        layout.addLayout(footer)

        return tab

    def _build_settings_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(0, 8, 0, 0)
        layout.setSpacing(12)

        # Global hotkeys card
        hk_card = QFrame()
        hk_card.setObjectName("Card")
        hk_outer = QVBoxLayout(hk_card)
        hk_outer.setContentsMargins(14, 12, 14, 12)
        hk_outer.setSpacing(10)

        hk_title = QLabel("全局快捷键")
        hk_title.setObjectName("PaneTitle")
        hk_outer.addWidget(hk_title)

        form = QFormLayout()
        form.setSpacing(8)
        self.edit_hk_purify = QLineEdit()
        self.edit_hk_purify.setPlaceholderText("例如 Ctrl+Alt+C")
        self.edit_hk_preview = QLineEdit()
        self.edit_hk_preview.setPlaceholderText("例如 Ctrl+Alt+P")
        form.addRow("静默净化剪贴板:", self.edit_hk_purify)
        form.addRow("净化并打开浮窗:", self.edit_hk_preview)
        hk_outer.addLayout(form)

        hk_action_row = QHBoxLayout()
        self.btn_apply_hk = QPushButton("应用快捷键")
        self.btn_apply_hk.setObjectName("PrimaryButton")
        self.btn_apply_hk.clicked.connect(self._on_apply_hotkeys_clicked)
        self.hk_status_label = QLabel("支持 Ctrl / Alt / Shift / Win + 字母、数字或 F1-F12")
        self.hk_status_label.setWordWrap(True)
        hk_action_row.addWidget(self.btn_apply_hk)
        hk_action_row.addWidget(self.hk_status_label, 1)
        hk_outer.addLayout(hk_action_row)
        layout.addWidget(hk_card)

        # Behavior card
        beh_card = QFrame()
        beh_card.setObjectName("Card")
        beh_layout = QVBoxLayout(beh_card)
        beh_layout.setContentsMargins(14, 12, 14, 12)
        beh_layout.setSpacing(8)

        beh_title = QLabel("常规行为")
        beh_title.setObjectName("PaneTitle")
        beh_layout.addWidget(beh_title)

        self.chk_notifications = QCheckBox("静默净化完成后显示系统托盘通知")
        self.chk_always_on_top = QCheckBox("浮窗默认置顶显示")
        self.chk_min_to_tray = QCheckBox("点击关闭按钮时最小化到系统托盘（不退出程序）")
        self.chk_start_minimized = QCheckBox("启动时静默最小化到系统托盘")
        self.chk_autostart = QCheckBox("开机自动启动")

        for cb in (
            self.chk_notifications,
            self.chk_always_on_top,
            self.chk_min_to_tray,
            self.chk_start_minimized,
        ):
            cb.toggled.connect(self._on_behavior_ui_changed)
        self.chk_autostart.toggled.connect(self._on_autostart_ui_toggled)

        beh_layout.addWidget(self.chk_notifications)
        beh_layout.addWidget(self.chk_always_on_top)
        beh_layout.addWidget(self.chk_min_to_tray)
        beh_layout.addWidget(self.chk_start_minimized)
        beh_layout.addWidget(self.chk_autostart)
        layout.addWidget(beh_card)

        layout.addStretch(1)

        # Bottom config info & reset
        bottom_row = QHBoxLayout()
        cfg_label = QLabel(f"配置文件: {get_config_path()}")
        cfg_label.setObjectName("CountLabel")
        cfg_label.setWordWrap(True)
        cfg_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.btn_reset = QPushButton("恢复默认设置")
        self.btn_reset.clicked.connect(self.reset_defaults_requested.emit)
        bottom_row.addWidget(cfg_label, 1)
        bottom_row.addWidget(self.btn_reset)
        layout.addLayout(bottom_row)

        return tab

    def load_from_config(self, config: AppConfig) -> None:
        self._config = config
        self._syncing_ui = True
        try:
            self.chk_line_breaks.setChecked(config.remove_line_breaks)
            self.chk_cjk_spacing.setChecked(config.fix_cjk_spacing)
            self.chk_fullwidth.setChecked(config.normalize_fullwidth)
            self.chk_strip_markdown.setChecked(config.strip_markdown)
            idx = self.combo_table_fmt.findData(config.table_format)
            self.combo_table_fmt.setCurrentIndex(max(0, idx))
            self.combo_table_input.setEnabled(config.table_format != "none")

            self.edit_hk_purify.setText(config.hotkey_purify)
            self.edit_hk_preview.setText(config.hotkey_preview)
            self.chk_notifications.setChecked(config.show_notifications)
            self.chk_always_on_top.setChecked(config.always_on_top)
            self.pin_btn.setChecked(config.always_on_top)
            self.chk_min_to_tray.setChecked(config.minimize_to_tray_on_close)
            self.chk_start_minimized.setChecked(config.start_minimized)
            self.chk_autostart.setChecked(config.launch_at_login)
        finally:
            self._syncing_ui = False

        self._apply_window_flags(initial=False)
        if self.input_edit.toPlainText() or self._current_html:
            self.recompute_preview()

    def set_clipboard_content(self, plain_text: str, html: str | None = None) -> CleanResult:
        """Load fresh clipboard content into the preview panes and compute purified output."""
        self.btn_table.setChecked(False)
        self._syncing_ui = True
        try:
            self.combo_table_input.setCurrentIndex(0)
            self._current_html = html if (html and "<table" in html.lower()) else None
            self.html_badge.setVisible(self._current_html is not None)
            self.input_edit.setPlainText(plain_text)
        finally:
            self._syncing_ui = False
        return self.recompute_preview()

    def _on_table_input_changed(self) -> None:
        if not self._syncing_ui:
            self.recompute_preview()

    def recompute_preview(self) -> CleanResult:
        plain = self.input_edit.toPlainText()
        options = self._config.to_clean_options()
        self.combo_table_input.setEnabled(options.table_format != "none")
        if options.table_format != "none":
            options.table_input = self.combo_table_input.currentData()
        try:
            result = purify(plain, html=self._current_html, options=options)
        except ValueError:
            if options.table_input == "auto":
                raise
            kind = options.table_input.upper()
            hint = f"{kind} 解析失败，请检查引号、列数及表格大小（至少两行两列）"
            result = CleanResult(text="", changed=False, actions=[hint])
            valid = False
        else:
            valid = True
        kind = "表格" if result.is_table else "文本" if result.text else "待输入"
        self._set_status(kind if valid else "待修正", result.summary, error=not valid)
        self.output_edit.setReadOnly(not valid)
        self.output_edit.setPlaceholderText(
            self._output_hint if valid else "请先修正原始内容或切换输入格式。"
        )
        with QSignalBlocker(self.output_edit):
            self.output_edit.setPlainText(result.text)
        self._update_copy_state(result.text)
        self._table_shape = (result.table_rows, result.table_cols) if result.is_table else None
        self._table_summary = result.summary if result.is_table else ""
        self.btn_table.setVisible(result.is_table)
        if not result.is_table:
            self.btn_table.setChecked(False)
        elif self.btn_table.isChecked():
            self._show_table(True)
        return result

    def _set_status(self, kind: str, message: str, *, error: bool = False) -> None:
        self.status_kind.setText(kind)
        self.status_banner.setText(message)
        self.status_kind.setStyleSheet("color: #8d222d; background: #ffe1e4;" if error else "")

    def _update_copy_state(self, text: str) -> None:
        self._copy_feedback.stop()
        self.btn_copy.setText("复制结果")
        self.btn_copy.setEnabled(bool(text))
        self.btn_copy_hide.setEnabled(bool(text))
        size = len(self.input_edit.toPlainText())
        self.char_count_label.setText(f"{size} → {len(text)} 字符")

    def _on_output_edited(self) -> None:
        # A manual edit may change the shape. Do not keep showing a stale grid or counts.
        self._table_shape = None
        self.btn_table.setChecked(False)
        self.btn_table.hide()
        self._update_copy_state(self.output_edit.toPlainText())
        self._set_status("已编辑", "复制当前结果。更改原文或规则会重新生成结果。")

    def _show_table(self, checked: bool) -> None:
        if checked:
            self.output_stack.setCurrentWidget(self.table_preview)
            if self._table_shape is None or not self.table_preview.display(
                self.output_edit.toPlainText(), self._config.table_format, self._table_shape
            ):
                self.btn_table.setChecked(False)
                self.btn_table.hide()
                self._set_status("文本", "无法完整还原单元格，请直接核对输出文本。")
                return
            self.btn_table.setText("返回文本")
            fmt = "Markdown" if self._config.table_format == "markdown" else "CSV"
            rows, cols = self._table_shape
            self._set_status("只读预览", f"{rows} 行 × {cols} 列。复制完整 {fmt} 文本。")
        else:
            self.table_preview.cells.replace([])
            self.output_stack.setCurrentWidget(self.output_edit)
            self.btn_table.setText("表格预览")
            if self._table_shape:
                self._set_status("表格", self._table_summary)

    def set_hotkey_status(self, results: dict[str, HotkeyBindingResult]) -> None:
        parts: list[str] = []
        all_ok = True
        for res in results.values():
            mark = "✓" if res.ok else "✗"
            if not res.ok:
                all_ok = False
            parts.append(f"{mark} {res.hotkey}: {res.message}")
        self.hk_status_label.setText(" | ".join(parts) if parts else "未配置快捷键")
        color = "#15803D" if all_ok else "#B91C1C"
        self.hk_status_label.setStyleSheet(f"color: {color}; font-size: 12px;")

    def show_preview_tab(self) -> None:
        self.tabs.setCurrentIndex(0)
        self.show_and_raise()

    def show_settings_tab(self) -> None:
        self.tabs.setCurrentIndex(1)
        self.show_and_raise()

    def show_and_raise(self) -> None:
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def prepare_for_quit(self) -> None:
        self._force_quit = True

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802
        if not self._force_quit and self._config.minimize_to_tray_on_close:
            event.ignore()
            self.hide()
            return
        super().closeEvent(event)

    def _on_input_manually_edited(self) -> None:
        if self._syncing_ui:
            return
        # User edited the plain text manually; drop stale clipboard HTML payload
        if self._current_html is not None:
            self._current_html = None
            self.html_badge.setVisible(False)
        self.recompute_preview()

    def _on_rule_ui_changed(self) -> None:
        if self._syncing_ui:
            return
        self._config.remove_line_breaks = self.chk_line_breaks.isChecked()
        self._config.fix_cjk_spacing = self.chk_cjk_spacing.isChecked()
        self._config.normalize_fullwidth = self.chk_fullwidth.isChecked()
        self._config.strip_markdown = self.chk_strip_markdown.isChecked()
        fmt = self.combo_table_fmt.currentData()
        self._config.table_format = fmt if fmt in ("markdown", "csv", "none") else "markdown"
        self.config_changed.emit(self._config)
        self.recompute_preview()

    def _on_pin_toggled(self, checked: bool) -> None:
        self.pin_btn.setText("已置顶" if checked else "置顶")
        if self._syncing_ui:
            return
        self._config.always_on_top = checked
        self._syncing_ui = True
        self.chk_always_on_top.setChecked(checked)
        self._syncing_ui = False
        self._apply_window_flags(initial=False)
        self.config_changed.emit(self._config)

    def _on_behavior_ui_changed(self) -> None:
        if self._syncing_ui:
            return
        self._config.show_notifications = self.chk_notifications.isChecked()
        self._config.always_on_top = self.chk_always_on_top.isChecked()
        self._config.minimize_to_tray_on_close = self.chk_min_to_tray.isChecked()
        self._config.start_minimized = self.chk_start_minimized.isChecked()

        self._syncing_ui = True
        self.pin_btn.setChecked(self._config.always_on_top)
        self._syncing_ui = False
        self._apply_window_flags(initial=False)
        self.config_changed.emit(self._config)

    def _on_autostart_ui_toggled(self, checked: bool) -> None:
        if self._syncing_ui:
            return
        self.autostart_toggled.emit(checked)

    def _on_apply_hotkeys_clicked(self) -> None:
        self.hotkeys_apply_requested.emit(
            self.edit_hk_purify.text().strip(),
            self.edit_hk_preview.text().strip(),
        )

    def _copy_only(self) -> None:
        text = self.output_edit.toPlainText()
        if not text:
            return
        self.request_copy_text.emit(text)
        self.btn_copy.setText("已复制")
        self._copy_feedback.start(1200)

    def _copy_and_hide(self) -> None:
        if not self.btn_copy_hide.isEnabled():
            return
        text = self.output_edit.toPlainText()
        if text:
            self.request_copy_text.emit(text)
        self.hide()

    def _apply_window_flags(self, initial: bool) -> None:
        was_visible = self.isVisible()
        flags = Qt.WindowType.Window | Qt.WindowType.WindowCloseButtonHint
        if self._config.always_on_top:
            flags |= Qt.WindowType.WindowStaysOnTopHint
        if self.windowFlags() != flags:
            self.setWindowFlags(flags)
            if not initial and was_visible:
                self.show()

    def set_table_format(self, fmt: TableFormat) -> None:
        idx = self.combo_table_fmt.findData(fmt)
        if idx >= 0:
            self.combo_table_fmt.setCurrentIndex(idx)
