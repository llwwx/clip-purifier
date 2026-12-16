"""End-to-end tests for the purify() pipeline including Markdown stripping."""

from clip_purifier.core.cleaner import CleanOptions, purify


def test_purify_pdf_text_end_to_end() -> None:
    raw = (
        "在PDF文档中复制的文本通常\n"
        "包含多余断行和ef\ufb01cient连字，\n"
        "以及未加空格的Python3.12和１００分。"
    )
    res = purify(raw)
    assert res.changed is True
    assert res.is_table is False
    expected = (
        "在 PDF 文档中复制的文本通常包含多余断行和 efficient 连字，"
        "以及未加空格的 Python3.12 和 100 分。"
    )
    assert res.text == expected
    assert res.merged_line_breaks == 2
    assert res.spacing_fixes > 0


def test_purify_table_applies_cell_cleaning() -> None:
    html = (
        "<table><tr><th>框架名称</th><th>版本</th></tr>"
        "<tr><td>使用PySide6构建</td><td>６．７</td></tr></table>"
    )
    res_md = purify("框架名称\t版本\n使用PySide6构建\t６．７", html=html)
    assert res_md.is_table is True
    assert res_md.table_source == "html"
    assert "| 使用 PySide6 构建 | 6．7 |" in res_md.text

    res_csv = purify(
        "框架名称\t版本\n使用PySide6构建\t６．７",
        html=html,
        options=CleanOptions(table_format="csv"),
    )
    assert res_csv.is_table is True
    assert res_csv.text == "框架名称,版本\n使用 PySide6 构建,6．7"


def test_purify_table_disabled_falls_back_to_text() -> None:
    raw = "A\tB\n1\t2"
    res = purify(raw, options=CleanOptions(table_format="none", remove_line_breaks=False))
    assert res.is_table is False
    assert res.text == "A\tB\n1\t2"


def test_purify_empty_input() -> None:
    res = purify("   \n\t ")
    assert res.text == ""
    assert res.changed is False


def test_purify_ai_markdown_with_line_break_merge_and_strip() -> None:
    raw = (
        "### 1. 运行检查\n"
        "-\n"
        "- **执行命令**：使用`reprokit`的 `--strict` 参数\n"
        "  校验 `test_rules.py` 与 `reprokit-check`。\n"
        "-\n"
        "- **注意事项**：保持 `UTF-8` 编码与 `snake_case` 命名。\n\n"
        "```bash\n"
        "# keep raw bash block\n"
        "reprokit --strict test_rules.py\n"
        "```"
    )
    res = purify(
        raw,
        options=CleanOptions(
            remove_line_breaks=True,
            fix_cjk_spacing=True,
            strip_markdown=True,
        ),
    )
    assert res.stripped_markdown > 0
    assert "Markdown 符号" in res.summary
    assert res.text == (
        "1. 运行检查\n"
        "执行命令：使用 reprokit 的 --strict 参数校验 test_rules.py 与 reprokit-check。\n"
        "注意事项：保持 UTF-8 编码与 snake_case 命名。\n\n"
        "# keep raw bash block\n"
        "reprokit --strict test_rules.py"
    )


def test_purify_markdown_table_not_stripped_when_strip_markdown_enabled() -> None:
    raw = "Model\tOA\nBaseline\t88.4%\nOurs\t96.4%"
    res = purify(
        raw,
        options=CleanOptions(table_format="markdown", strip_markdown=True),
    )
    assert res.is_table is True
    assert res.text == "| Model | OA |\n| --- | --- |\n| Baseline | 88.4% |\n| Ours | 96.4% |"


def test_cli_strip_markdown_pipe(monkeypatch, capsys) -> None:  # type: ignore[no-untyped-def]
    import io
    import sys

    from clip_purifier.__main__ import main

    monkeypatch.setattr(sys, "stdin", io.StringIO("### 标题\n- **加粗** `--strict`\n"))
    exit_code = main(["--cli", "--strip-markdown"])
    assert exit_code == 0
    captured = capsys.readouterr()
    assert captured.out == "标题\n加粗 --strict\n"
