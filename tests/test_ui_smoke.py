"""Headless PySide6 smoke test for FloatingWindow (runs in CI on Windows/Linux/macOS)."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def test_floating_window_live_preview() -> None:
    from PySide6.QtWidgets import QApplication

    from clip_purifier.config import AppConfig
    from clip_purifier.ui.floating_window import FloatingWindow

    app = QApplication.instance() or QApplication([])
    assert app is not None

    cfg = AppConfig()
    win = FloatingWindow(cfg)
    try:
        res = win.set_clipboard_content("使用Python开发\n非常高效。")
        assert res.text == "使用 Python 开发非常高效。"
        assert win.output_edit.toPlainText() == "使用 Python 开发非常高效。"

        # Switch to table HTML and toggle Markdown -> CSV live
        html = "<table><tr><th>列1</th><th>列2</th></tr><tr><td>A</td><td>B</td></tr></table>"
        win.set_clipboard_content("列1\t列2\nA\tB", html=html)
        assert "| 列 1 | 列 2 |" in win.output_edit.toPlainText()

        win.set_table_format("csv")
        assert win.output_edit.toPlainText() == "列 1,列 2\nA,B"

        # Toggle strip_markdown checkbox live on AI Markdown output
        win.set_clipboard_content("### 标题\n- **加粗**与`code_name`")
        assert "### 标题" in win.output_edit.toPlainText()
        win.chk_strip_markdown.setChecked(True)
        assert win.output_edit.toPlainText() == "标题\n加粗与 code_name"
    finally:
        win.prepare_for_quit()
        win.close()
        win.deleteLater()
