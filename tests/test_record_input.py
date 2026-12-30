"""Explicit record parsing must preserve cell boundaries and avoid leaking bad input."""

from __future__ import annotations

import csv
import io
import os
import subprocess
import sys
from pathlib import Path

import pytest

from clip_purifier.core import (
    CleanOptions,
    detect_table,
    purify,
    read_delimited_table,
    table_to_csv,
    table_to_markdown,
)

ROOT = Path(__file__).resolve().parents[1]


def test_csv_bom_escaped_quotes_newlines_trailing_empty_and_unicode() -> None:
    raw = '\ufeffName,Note,Value\r\n"A, B","Say ""hello""\r\nagain",\r\nC,使用Python,３'
    result = purify(raw, options=CleanOptions(table_input="csv", table_format="csv"))
    assert result.table_source == "csv"
    assert (result.table_rows, result.table_cols) == (3, 3)
    assert list(csv.reader(io.StringIO(result.text))) == [
        ["Name", "Note", "Value"],
        ["A, B", 'Say "hello" again', ""],
        ["C", "使用 Python", "3"],
    ]


@pytest.mark.parametrize(("source", "sep"), [("csv", ","), ("tsv", "\t")])
def test_only_a_leading_quote_opens_a_quoted_field(source: str, sep: str) -> None:
    header = f"a{sep}b\n"
    table = read_delimited_table(header + f'x"{sep}y', source)
    assert table.rows == [["a", "b"], ['x"', "y"]]
    assert list(csv.reader(io.StringIO(table_to_csv(table)), strict=True)) == table.rows

    for row in (f'"x{sep}y', f'x{sep}"y'):
        with pytest.raises(ValueError, match=f"Invalid {source.upper()} near line 2"):
            read_delimited_table(header + row, source)


def test_explicit_tsv_precedes_stale_html_and_keeps_quoted_tab_in_one_cell() -> None:
    html = "<table><tr><th>X</th><th>Y</th></tr><tr><td>3</td><td>4</td></tr></table>"
    raw = 'A\tB\n"one\ttwo"\t"a\nb"\nC\tD'
    result = purify(raw, html=html, options=CleanOptions(table_input="tsv"))
    assert result.table_source == "tsv"
    assert result.text.splitlines()[2] == "| one two | a b |"


def test_bundled_example_and_pipe_roundtrip() -> None:
    raw = (ROOT / "examples/quoted.csv").read_text(encoding="utf-8")
    table = read_delimited_table(raw, "csv")
    assert table.rows[2] == ["Baseline", "line one line two", "0.87"]
    rendered = table_to_markdown(table)
    assert r"| A\|B | fast, stable | 0.94 |" in rendered
    reparsed = detect_table(rendered)
    assert reparsed is not None and reparsed.rows == table.rows
    assert table_to_csv(reparsed).splitlines()[1] == 'A|B,"fast, stable",0.94'


@pytest.mark.parametrize(
    "value", ["|", "a|b", r"a\|b", r"a\\|b", r"\\path\to\file", "end|", "A||B"]
)
def test_markdown_literal_pipes_and_backslashes(value: str) -> None:
    table = read_delimited_table("Name,Value\nA," + value, "csv")
    result = detect_table(table_to_markdown(table))
    assert result is not None and result.rows == table.rows


def test_separator_like_data_after_the_header_survives_roundtrip() -> None:
    original = read_delimited_table("A,B\n---,---\n1,2", "csv")
    table = detect_table(table_to_markdown(original))
    assert table is not None and table.rows == original.rows


def test_escaped_last_pipe_without_markdown_outer_bars() -> None:
    table = detect_table("A | B\n--- | ---\nx | y\\|")
    assert table is not None and table.rows[-1] == ["x", "y|"]


def test_default_does_not_guess_csv_from_prose() -> None:
    assert not purify("Hello, friend.\nSee you, tomorrow.").is_table
    with pytest.raises(ValueError, match="output"):
        purify("A,B\n1,2", options=CleanOptions(table_input="csv", table_format="none"))


@pytest.mark.parametrize(
    "bad", [b"", b"A,B", b"A,B\nprivate", b'A,B\n"private,3', b"A,B\nprivate,\xff"]
)
def test_cli_bad_input_fails_without_content(bad: bytes) -> None:
    proc = subprocess.run(
        [sys.executable, "-m", "clip_purifier", "--cli", "--table-input", "csv"],
        input=bad,
        capture_output=True,
        check=False,
        timeout=15,
    )
    assert proc.returncode == 2 and not proc.stdout
    assert b"private" not in proc.stderr and b"Traceback" not in proc.stderr


def test_offscreen_preview_recovers_and_resets_source() -> None:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication

    from clip_purifier.config import AppConfig
    from clip_purifier.ui.floating_window import FloatingWindow

    app = QApplication.instance() or QApplication([])
    assert app is not None
    win = FloatingWindow(AppConfig())
    copied = []
    win.request_copy_text.connect(copied.append)
    try:
        win.set_clipboard_content('Key,Value\nA,"x,y"')
        win.combo_table_input.setCurrentIndex(win.combo_table_input.findData("csv"))
        assert win.output_edit.toPlainText().endswith("| A | x,y |")
        win.input_edit.setPlainText('Key,Value\n"unfinished')
        assert not win.output_edit.toPlainText()
        assert "解析失败" in win.status_banner.text()
        assert not win.btn_copy.isEnabled()
        win._copy_and_hide()
        assert not copied
        win.input_edit.setPlainText("Key,Value\nA,3")
        assert win.btn_copy.isEnabled() and not win.output_edit.isReadOnly()
        win.set_table_format("csv")
        assert win.output_edit.toPlainText() == "Key,Value\nA,3"
        win.set_clipboard_content("a\tb\n1\t2")
        assert win.combo_table_input.currentData() == "auto"
        assert win.output_edit.toPlainText() == "a,b\n1,2"
    finally:
        win.prepare_for_quit()
        win.close()
        win.deleteLater()
