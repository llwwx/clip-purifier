"""Exercise the view switch and copy signal without opening the system clipboard."""

from __future__ import annotations

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture
def window():
    from PySide6.QtWidgets import QApplication

    from clip_purifier.config import AppConfig
    from clip_purifier.ui.floating_window import FloatingWindow

    app = QApplication.instance() or QApplication([])
    assert app is not None
    win = FloatingWindow(AppConfig())
    try:
        yield win
    finally:
        win.prepare_for_quit()
        win.close()
        win.deleteLater()
        app.processEvents()


def load_table(win):
    win.set_clipboard_content('Item,Note,Score\n"A|B","line one\nline two",\nC,"wide, field",1')
    win.combo_table_input.setCurrentIndex(win.combo_table_input.findData("csv"))


def test_view_switch_preserves_markdown_copy_and_empty_cells(window):
    copied = []
    window.request_copy_text.connect(copied.append)
    load_table(window)
    original = window.output_edit.toPlainText()
    assert r"| A\|B | line one line two |  |" in original
    window.btn_table.click()
    assert window.output_stack.currentWidget() is window.table_preview
    model = window.table_preview.model()
    assert model.rowCount() == model.columnCount() == 3
    assert model.index(1, 0).data() == "A|B"
    assert model.index(1, 1).data() == "line one line two"
    assert model.index(1, 2).data() == ""
    assert model.index(2, 1).data() == "wide, field"
    window.btn_copy.click()
    assert copied == [original]
    window.btn_table.click()
    assert window.output_stack.currentWidget() is window.output_edit
    assert window.output_edit.toPlainText() == original


def test_changing_format_refreshes_the_grid_but_not_the_input(window):
    load_table(window)
    window.btn_table.click()
    original = window.input_edit.toPlainText()
    window.set_table_format("csv")
    assert window.input_edit.toPlainText() == original
    assert window.output_stack.currentWidget() is window.table_preview
    assert window.table_preview.model().index(2, 1).data() == "wide, field"
    assert window.output_edit.toPlainText().endswith('C,"wide, field",1')
    window.set_table_format("none")
    assert window.output_stack.currentWidget() is window.output_edit
    assert window.table_preview.model().rowCount() == 0
    assert window.btn_table.isHidden()


def test_invalid_record_cannot_leak_old_cells_or_be_copied(window):
    load_table(window)
    window.btn_table.click()
    window.input_edit.setPlainText('Key,Value\nX,"unfinished')
    assert not window.btn_copy.isEnabled()
    assert not window.btn_copy_hide.isEnabled()
    assert window.table_preview.model().rowCount() == 0
    assert window.output_stack.currentWidget() is window.output_edit
    assert window.btn_table.isHidden()
    assert "解析失败" in window.status_banner.text()
    window.input_edit.setPlainText("Key,Value\nX,2")
    assert window.btn_copy.isEnabled()
    window.btn_table.click()
    assert window.table_preview.model().index(1, 1).data() == "2"


def test_manual_edits_have_fresh_counts_and_no_stale_table(window):
    load_table(window)
    window.output_edit.setPlainText("ok")
    assert window.char_count_label.text().endswith("→ 2 字符")
    assert window.btn_table.isHidden()
    assert window.status_kind.text() == "已编辑"
    window.output_edit.clear()
    assert not window.btn_copy.isEnabled()
    window.output_edit.setPlainText("ok!")
    copied = []
    window.request_copy_text.connect(copied.append)
    window.btn_copy.click()
    assert copied == ["ok!"]


def test_new_read_resets_preview_and_counts(window):
    load_table(window)
    window.btn_table.click()
    window.set_clipboard_content("使用Python开发")
    assert window.combo_table_input.currentData() == "auto"
    assert window.output_stack.currentWidget() is window.output_edit
    assert window.output_edit.toPlainText() == "使用 Python 开发"
    assert window.btn_table.isHidden()
    assert window.table_preview.model().rowCount() == 0


def test_preview_refuses_a_different_shape(window):
    model = window.table_preview.model()
    assert not window.table_preview.display("a,b\nx,y", "csv", (3, 2))
    assert not window.table_preview.display('a,b\n"unfinished', "csv", (2, 2))
    assert not window.table_preview.display("a\tb\nx\ty", "markdown", (2, 2))
    assert model.rowCount() == 0


def test_preview_shows_only_cells_while_copy_keeps_caption_and_note(window):
    source = "TABLE V\nMethod\tScore\nA\t0.75\nB\t0.86\nNote: Example measurements."
    copied = []
    window.request_copy_text.connect(copied.append)
    result = window.set_clipboard_content(source)
    assert result.is_table
    window.btn_table.click()
    assert window.output_stack.currentWidget() is window.table_preview
    assert window.table_preview.model().rowCount() == 3
    assert window.table_preview.model().index(0, 0).data() == "Method"
    window.btn_copy.click()
    assert copied == [result.text]
    assert copied[0].startswith("TABLE V")
    assert copied[0].endswith("Note: Example measurements.")
