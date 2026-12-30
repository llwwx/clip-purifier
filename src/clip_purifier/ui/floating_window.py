"""Lightweight floating Preview & Settings window for Clip Purifier."""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QCloseEvent, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from clip_purifier import __app_name__, __version__
from clip_purifier.config import AppConfig, get_config_path
from clip_purifier.core.cleaner import CleanResult, TableFormat, purify
from clip_purifier.platform.hotkey import HotkeyBindingResult
from clip_purifier.ui.resources import APP_STYLESHEET, create_app_icon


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

        self.setObjectName("FloatingRoot")
        self.setWindowTitle(f"{__app_name__} — 剪贴板格式净化器")
        self.setWindowIcon(create_app_icon(64))
        self.resize(780, 520)
        self.setMinimumSize(620, 420)
        self.setStyleSheet(APP_STYLESHEET)

        self._build_ui()
        self.char_count_label.setMinimumHeight(self.combo_table_input.sizeHint().height())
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
        header_layout.setContentsMargins(16, 10, 16, 10)
        header_layout.setSpacing(10)

        icon_label = QLabel()
        icon_label.setPixmap(create_app_icon(24).pixmap(24, 24))
        title_label = QLabel(__app_name__)
        title_label.setObjectName("TitleLabel")
        version_badge = QLabel(f"v{__version__}")
        version_badge.setObjectName("VersionBadge")

        self.pin_btn = QPushButton("置顶")
        self.pin_btn.setObjectName("PinButton")
        self.pin_btn.setCheckable(True)
        self.pin_btn.setToolTip("保持浮窗在其他窗口最上方")
        self.pin_btn.toggled.connect(self._on_pin_toggled)

        header_layout.addWidget(icon_label)
        header_layout.addWidget(title_label)
        header_layout.addWidget(version_badge)
        header_layout.addStretch(1)
        header_layout.addWidget(self.pin_btn)
        root.addWidget(header)

        # Tabs
        body = QWidget()
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(14, 8, 14, 14)
        body_layout.setSpacing(8)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_preview_tab(), "净化预览")
        self.tabs.addTab(self._build_settings_tab(), "设置与快捷键")
        body_layout.addWidget(self.tabs)

        root.addWidget(body, 1)

    def _build_preview_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(0, 8, 0, 0)
        layout.setSpacing(10)

        # Quick rule toggles bar
        rule_card = QFrame()
        rule_card.setObjectName("Card")
        rule_layout = QHBoxLayout(rule_card)
        rule_layout.setContentsMargins(12, 8, 12, 8)
        rule_layout.setSpacing(14)

        self.chk_line_breaks = QCheckBox("去除多余断行")
        self.chk_cjk_spacing = QCheckBox("修复中英文空格")
        self.chk_fullwidth = QCheckBox("全角字母数字")
        self.chk_strip_markdown = QCheckBox("去除 Markdown 符号")
        self.combo_table_fmt = QComboBox()
        self.combo_table_fmt.addItem("表格 → Markdown", "markdown")
        self.combo_table_fmt.addItem("表格 → CSV", "csv")
        self.combo_table_fmt.addItem("表格转换: 关闭", "none")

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
        rule_layout.addWidget(self.combo_table_fmt)
        layout.addWidget(rule_card)

        # Diagnostics banner
        self.status_banner = QLabel("点击「读取剪贴板」或按下全局快捷键开始净化")
        self.status_banner.setObjectName("StatusBanner")
        layout.addWidget(self.status_banner)

        # Split Before / After editors
        splitter = QSplitter(Qt.Orientation.Horizontal)

        left_pane = QWidget()
        left_layout = QVBoxLayout(left_pane)
        left_layout.setContentsMargins(0, 0, 4, 0)
        left_layout.setSpacing(4)
        left_header = QHBoxLayout()
        left_title = QLabel("原始内容")
        left_title.setToolTip("可直接粘贴测试")
        self.combo_table_input = QComboBox()
        self.combo_table_input.setAccessibleName("表格输入格式")
        self.combo_table_input.addItem("自动识别", "auto")
        self.combo_table_input.addItem("CSV 输入", "csv")
        self.combo_table_input.addItem("TSV 输入", "tsv")
        self.combo_table_input.setToolTip("仅应用于本次预览，重新读取剪贴板后恢复自动识别")
        self.combo_table_input.currentIndexChanged.connect(self._on_table_input_changed)
        left_title.setObjectName("PaneTitle")
        self.html_badge = QLabel("含 HTML 表格")
        self.html_badge.setObjectName("HtmlBadge")
        self.html_badge.setVisible(False)
        left_header.addWidget(left_title)
        left_header.addWidget(self.html_badge)
        left_header.addStretch(1)
        left_header.addWidget(self.combo_table_input)

        self.input_edit = QPlainTextEdit()
        self.input_edit.setPlaceholderText(
            "从 PDF、网页或 Excel 复制内容后，按快捷键或点击「读取剪贴板」..."
        )
        self.input_edit.textChanged.connect(self._on_input_manually_edited)
        left_layout.addLayout(left_header)
        left_layout.addWidget(self.input_edit, 1)

        right_pane = QWidget()
        right_layout = QVBoxLayout(right_pane)
        right_layout.setContentsMargins(4, 0, 0, 0)
        right_layout.setSpacing(4)
        right_header = QHBoxLayout()
        right_title = QLabel("净化结果（支持微调后复制）")
        right_title.setObjectName("PaneTitle")
        self.char_count_label = QLabel("")
        self.char_count_label.setObjectName("PaneTitle")
        right_header.addWidget(right_title)
        right_header.addStretch(1)
        right_header.addWidget(self.char_count_label)

        self.output_edit = QPlainTextEdit()
        self.output_edit.setPlaceholderText(
            "净化后的整洁文本或 Markdown / CSV 表格会实时显示在这里"
        )
        right_layout.addLayout(right_header)
        right_layout.addWidget(self.output_edit, 1)

        splitter.addWidget(left_pane)
        splitter.addWidget(right_pane)
        splitter.setSizes([360, 380])
        layout.addWidget(splitter, 1)

        # Footer action bar
        footer = QHBoxLayout()
        footer.setSpacing(8)
        self.btn_read_clip = QPushButton("读取剪贴板")
        self.btn_read_clip.clicked.connect(self.request_read_clipboard.emit)

        self.btn_copy = QPushButton("复制结果")
        self.btn_copy.clicked.connect(self._copy_only)

        self.btn_copy_hide = QPushButton("复制并隐藏 (Ctrl+Enter)")
        self.btn_copy_hide.setObjectName("PrimaryButton")
        self.btn_copy_hide.clicked.connect(self._copy_and_hide)

        footer.addWidget(self.btn_read_clip)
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
        cfg_label.setStyleSheet("color: #64748B; font-size: 11.5px;")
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
            self.status_banner.setText(hint)
            valid = False
        else:
            self.status_banner.setText(result.summary)
            valid = True
        if valid != self.btn_copy.isEnabled():
            self.status_banner.setStyleSheet(
                "" if valid else "background: #fff7ed; color: #9a3412; border-color: #fdba74;"
            )
        self.output_edit.setReadOnly(not valid)
        self.output_edit.setPlainText(result.text)
        self.btn_copy.setEnabled(valid)
        self.btn_copy_hide.setEnabled(valid)
        self.char_count_label.setText(f"{len(plain)} → {len(result.text)} 字符")
        return result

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
        self.btn_copy.setText("已复制 ✓")
        QTimer.singleShot(1200, lambda: self.btn_copy.setText("复制结果"))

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
