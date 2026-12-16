"""Main PySide6 tray + clipboard + global hotkey controller."""

from __future__ import annotations

import sys

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QAction, QActionGroup, QGuiApplication
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from clip_purifier import __app_name__
from clip_purifier.config import AppConfig
from clip_purifier.core.cleaner import TableFormat, purify
from clip_purifier.platform.autostart import is_autostart_enabled, set_autostart
from clip_purifier.platform.hotkey import GlobalHotkeyManager, normalize_hotkey_string
from clip_purifier.ui.floating_window import FloatingWindow
from clip_purifier.ui.resources import create_app_icon


class ClipPurifierController(QObject):
    """Coordinates QClipboard, system tray, floating window, and global hotkeys."""

    # Signals safely marshal background hotkey callbacks onto the Qt GUI thread
    _sig_purify_silent = Signal()
    _sig_purify_preview = Signal()

    def __init__(self, app: QApplication, start_minimized: bool = False) -> None:
        super().__init__()
        self.app = app
        self.config = AppConfig.load()
        self.config.launch_at_login = is_autostart_enabled()

        self.window = FloatingWindow(self.config)
        self.hotkeys = GlobalHotkeyManager()

        self._sig_purify_silent.connect(self.purify_clipboard_silent)
        self._sig_purify_preview.connect(self.purify_clipboard_and_preview)

        self.window.request_read_clipboard.connect(self._load_clipboard_into_window)
        self.window.request_copy_text.connect(self._write_clipboard_text)
        self.window.config_changed.connect(self._on_config_changed)
        self.window.hotkeys_apply_requested.connect(self._on_apply_hotkeys)
        self.window.autostart_toggled.connect(self._on_autostart_toggled)
        self.window.reset_defaults_requested.connect(self._on_reset_defaults)

        self._tray = self._setup_tray()
        self._register_hotkeys()

        self.app.aboutToQuit.connect(self.shutdown)

        if not (start_minimized or self.config.start_minimized):
            self._load_clipboard_into_window()
            self.window.show_preview_tab()
        elif self._tray and self.config.show_notifications:
            self._tray.showMessage(
                __app_name__,
                (
                    f"已在系统托盘运行 · 静默净化: {self.config.hotkey_purify} "
                    f"| 浮窗预览: {self.config.hotkey_preview}"
                ),
                create_app_icon(32),
                3000,
            )

    def _setup_tray(self) -> QSystemTrayIcon | None:
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return None

        tray = QSystemTrayIcon(create_app_icon(64), self)
        tray.setToolTip(
            f"{__app_name__}\n"
            f"静默净化: {self.config.hotkey_purify}\n"
            f"浮窗预览: {self.config.hotkey_preview}"
        )

        menu = QMenu()
        self._act_purify = QAction(f"立即净化剪贴板 ({self.config.hotkey_purify})", menu)
        self._act_purify.triggered.connect(self.purify_clipboard_silent)
        menu.addAction(self._act_purify)

        self._act_preview = QAction(f"打开净化预览浮窗 ({self.config.hotkey_preview})", menu)
        self._act_preview.triggered.connect(self.purify_clipboard_and_preview)
        menu.addAction(self._act_preview)

        menu.addSeparator()

        fmt_menu = QMenu("表格输出格式", menu)
        fmt_group = QActionGroup(fmt_menu)
        fmt_group.setExclusive(True)
        self._fmt_actions: dict[TableFormat, QAction] = {}
        for label, value in (("Markdown", "markdown"), ("CSV", "csv"), ("关闭表格转换", "none")):
            act = QAction(label, fmt_menu, checkable=True)
            act.setChecked(self.config.table_format == value)
            act.triggered.connect(lambda checked, v=value: self._set_table_format(v))
            fmt_group.addAction(act)
            fmt_menu.addAction(act)
            self._fmt_actions[value] = act
        menu.addMenu(fmt_menu)

        act_settings = QAction("设置与快捷键...", menu)
        act_settings.triggered.connect(self.window.show_settings_tab)
        menu.addAction(act_settings)

        menu.addSeparator()
        act_quit = QAction("退出", menu)
        act_quit.triggered.connect(self.quit_app)
        menu.addAction(act_quit)

        tray.setContextMenu(menu)
        tray.activated.connect(self._on_tray_activated)
        tray.show()
        return tray

    def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            if self.window.isVisible():
                self.window.hide()
            else:
                self.purify_clipboard_and_preview()

    def _read_clipboard(self) -> tuple[str, str | None]:
        clipboard = QGuiApplication.clipboard()
        mime = clipboard.mimeData()
        if mime is None:
            return "", None
        plain = mime.text() if mime.hasText() else ""
        html = mime.html() if mime.hasHtml() else None
        return plain, html

    def _write_clipboard_text(self, text: str) -> None:
        clipboard = QGuiApplication.clipboard()
        clipboard.setText(text)

    def _load_clipboard_into_window(self) -> None:
        plain, html = self._read_clipboard()
        self.window.set_clipboard_content(plain, html)

    def purify_clipboard_silent(self) -> None:
        plain, html = self._read_clipboard()
        result = purify(plain, html=html, options=self.config.to_clean_options())
        if result.text:
            self._write_clipboard_text(result.text)
        # Keep preview window synced in case user opens it afterwards
        self.window.set_clipboard_content(plain, html)

        if self._tray and self.config.show_notifications:
            self._tray.showMessage(
                f"{__app_name__} 已净化",
                result.summary,
                create_app_icon(32),
                2200,
            )

    def purify_clipboard_and_preview(self) -> None:
        self._load_clipboard_into_window()
        self.window.show_preview_tab()

    def _set_table_format(self, fmt: TableFormat) -> None:
        self.config.table_format = fmt
        self.window.set_table_format(fmt)
        self.config.save()

    def _on_config_changed(self, config: AppConfig) -> None:
        self.config = config
        self.config.save()
        if hasattr(self, "_fmt_actions"):
            act = self._fmt_actions.get(self.config.table_format)
            if act is not None:
                act.setChecked(True)

    def _on_apply_hotkeys(self, hk_purify: str, hk_preview: str) -> None:
        # Normalize valid strings before saving
        try:
            hk_purify_norm = normalize_hotkey_string(hk_purify)
        except ValueError:
            hk_purify_norm = hk_purify
        try:
            hk_preview_norm = normalize_hotkey_string(hk_preview)
        except ValueError:
            hk_preview_norm = hk_preview

        self.config.hotkey_purify = hk_purify_norm
        self.config.hotkey_preview = hk_preview_norm
        self.config.save()
        self.window.load_from_config(self.config)
        self._register_hotkeys()
        self._refresh_tray_labels()

    def _register_hotkeys(self) -> None:
        results = self.hotkeys.register(
            {
                "purify": (self.config.hotkey_purify, self._sig_purify_silent.emit),
                "preview": (self.config.hotkey_preview, self._sig_purify_preview.emit),
            }
        )
        self.window.set_hotkey_status(results)

    def _refresh_tray_labels(self) -> None:
        if self._tray is None:
            return
        self._tray.setToolTip(
            f"{__app_name__}\n"
            f"静默净化: {self.config.hotkey_purify}\n"
            f"浮窗预览: {self.config.hotkey_preview}"
        )
        self._act_purify.setText(f"立即净化剪贴板 ({self.config.hotkey_purify})")
        self._act_preview.setText(f"打开净化预览浮窗 ({self.config.hotkey_preview})")

    def _on_autostart_toggled(self, enabled: bool) -> None:
        ok, _msg = set_autostart(enabled)
        if ok:
            self.config.launch_at_login = enabled
            self.config.save()
        else:
            self.config.launch_at_login = is_autostart_enabled()
            self.window.load_from_config(self.config)

    def _on_reset_defaults(self) -> None:
        self.config = AppConfig()
        self.config.launch_at_login = is_autostart_enabled()
        self.config.save()
        self.window.load_from_config(self.config)
        self._register_hotkeys()
        self._refresh_tray_labels()

    def quit_app(self) -> None:
        self.window.prepare_for_quit()
        self.shutdown()
        self.app.quit()

    def shutdown(self) -> None:
        self.hotkeys.stop()
        if self._tray is not None:
            self._tray.hide()


def run_gui(start_minimized: bool = False) -> int:
    app = QApplication.instance() or QApplication(sys.argv)
    assert isinstance(app, QApplication)
    app.setApplicationName(__app_name__)
    app.setQuitOnLastWindowClosed(False)
    app.setWindowIcon(create_app_icon(64))

    _controller = ClipPurifierController(app, start_minimized=start_minimized)
    return app.exec()
