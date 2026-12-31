"""Unit tests for HTML / TSV / space / academic numeric / Markdown table detection and export."""

from clip_purifier.core.cleaner import CleanOptions, purify
from clip_purifier.core.tables import (
    detect_table,
    extract_html_table,
    extract_plain_text_table,
    table_to_csv,
    table_to_markdown,
)


def test_html_table_with_colspan_and_rowspan() -> None:
    html = """
    <html><body>
    <table>
      <thead>
        <tr><th>模型</th><th colspan="2">指标</th></tr>
      </thead>
      <tbody>
        <tr><td rowspan="2">ResNet</td><td>OA</td><td>95.2%</td></tr>
        <tr><td>Kappa</td><td>0.94</td></tr>
      </tbody>
    </table>
    </body></html>
    """
    table = extract_html_table(html)
    assert table is not None
    assert table.source == "html"
    assert table.row_count == 3
    assert table.col_count == 3
    assert table.rows[0] == ["模型", "指标", ""]
    assert table.rows[1] == ["ResNet", "OA", "95.2%"]
    assert table.rows[2] == ["", "Kappa", "0.94"]

    md = table_to_markdown(table)
    assert md == (
        "| 模型 | 指标 |  |\n| --- | --- | --- |\n| ResNet | OA | 95.2% |\n|  | Kappa | 0.94 |"
    )

    csv_out = table_to_csv(table)
    assert csv_out == "模型,指标,\nResNet,OA,95.2%\n,Kappa,0.94"


def test_html_zero_rowspan_ends_with_its_row_group() -> None:
    html = """
    <table>
      <thead><tr><th>Part</th><th>Size</th><th>Qty</th></tr></thead>
      <tbody>
        <tr><th rowspan="0">Bolt</th><td>M4</td><td>8</td></tr>
        <tr><td>M6</td><td>4</td></tr>
      </tbody>
      <tbody><tr><th>Nut</th><td>M4</td><td>6</td></tr></tbody>
    </table>
    """
    result = purify(
        "Part Size Qty\nBolt M4 8\nM6 4\nNut M4 6", html, CleanOptions(table_format="csv")
    )
    assert result.table_source == "html"
    assert result.text == "Part,Size,Qty\nBolt,M4,8\n,M6,4\nNut,M4,6"


def test_html_positive_rowspan_cannot_push_the_next_group_sideways() -> None:
    html = """
    <table>
      <thead><tr><th rowspan="2">Part</th><th>Qty</th></tr></thead>
      <tbody><tr><td>A</td><td>1</td></tr></tbody>
    </table>
    """
    table = extract_html_table(html)
    assert table is not None
    assert table.rows == [["Part", "Qty"], ["A", "1"]]


def test_html_fully_spanned_row_still_counts_toward_rowspan() -> None:
    html = """
    <table>
      <tr><th>Part</th><th>Qty</th></tr>
      <tr><td colspan="2" rowspan="2">Reserved</td></tr>
      <tr></tr>
      <tr><td>B</td><td>2</td></tr>
    </table>
    """
    table = extract_html_table(html)
    assert table is not None
    assert table.rows == [["Part", "Qty"], ["Reserved", ""], ["B", "2"]]


def test_html_table_ignored_when_mostly_article_text() -> None:
    html = (
        "<div><p>"
        + "正文内容" * 100
        + "</p><table><tr><td>A</td><td>B</td></tr><tr><td>1</td><td>2</td></tr></table></div>"
    )
    plain = "正文内容" * 100 + "\nA\tB\n1\t2"
    assert extract_html_table(html, plain_text=plain) is None


def test_tsv_table_to_markdown_and_csv() -> None:
    raw = "Name\tScore\tNote\nAlice\t98\tGood, fast\nBob\t92\tA|B"
    table = extract_plain_text_table(raw)
    assert table is not None
    assert table.source == "tsv"

    md = table_to_markdown(table)
    assert r"A\|B" in md
    assert md.startswith("| Name | Score | Note |")

    csv_out = table_to_csv(table)
    assert '"Good, fast"' in csv_out


def test_space_aligned_pdf_table() -> None:
    raw = "Method      Accuracy   Params\nBaseline    88.4%      12M\nOurs        94.1%      8M"
    table = detect_table(raw)
    assert table is not None
    assert table.source == "space"
    assert table.row_count == 3
    assert table.col_count == 3
    assert table_to_csv(table) == "Method,Accuracy,Params\nBaseline,88.4%,12M\nOurs,94.1%,8M"


def test_markdown_pipe_table_reformats_to_csv() -> None:
    raw = "| Key | Value |\n| --- | --- |\n| OS | Windows |\n| Lang | Python |"
    table = detect_table(raw)
    assert table is not None
    assert table.source == "markdown"
    assert table_to_csv(table) == "Key,Value\nOS,Windows\nLang,Python"


def test_table_with_caption_and_note_markdown_keeps_context_csv_drops_context() -> None:
    raw = (
        "TABLE V\n"
        "PERFORMANCE COMPARISON ON USGS SPECTRAL-LIBRARY RETRIEVAL\n"
        "Method          Top-1 (OA)        MRR\n"
        "SAM             0.7444 ± 0.0102   0.8131 ± 0.0067\n"
        "WAFER-Net       0.9641 ± 0.0064   0.9767 ± 0.0041\n"
        "Note: Best results are highlighted in bold."
    )
    res_md = purify(raw, options=CleanOptions(table_format="markdown"))
    assert res_md.is_table is True
    assert res_md.text.startswith("TABLE V PERFORMANCE COMPARISON ON USGS SPECTRAL-LIBRARY")
    assert "| Method | Top-1 (OA) | MRR |" in res_md.text
    assert res_md.text.endswith("Note: Best results are highlighted in bold.")

    res_csv = purify(raw, options=CleanOptions(table_format="csv"))
    assert res_csv.is_table is True
    assert res_csv.ignored_context_lines == 3
    assert "已忽略 3 行表题/脚注" in res_csv.summary
    assert res_csv.text == (
        "Method,Top-1 (OA),MRR\n"
        "SAM,0.7444 ± 0.0102,0.8131 ± 0.0067\n"
        "WAFER-Net,0.9641 ± 0.0064,0.9767 ± 0.0041"
    )


def test_single_space_academic_numeric_table_with_pm_and_placeholders() -> None:
    raw = (
        "Method Category Top-1 (OA) Top-3 Top-5 MRR\n"
        "SAM Spectral matching 0.7444 ± 0.0102 0.8562 ± 0.0073 0.8943 ± 0.0139 0.8131 ± 0.0067\n"
        "Linear SVM Conventional ML 0.8248 ± 0.0106 - N/A 0.8862 ± 0.0069\n"
        "WAFER-Net Proposed 0.9641 ± 0.0064 0.9871 ± 0.0016 — 0.9767 ± 0.0041"
    )
    table = detect_table(raw)
    assert table is not None
    assert table.source == "numeric"
    assert table.row_count == 4
    assert table.col_count == 5
    # Multi-word left text is NOT force-split ambiguously; headers merge safely
    assert table.rows[0] == ["Method / Category", "Top-1 (OA)", "Top-3", "Top-5", "MRR"]
    assert table.rows[2] == [
        "Linear SVM Conventional ML",
        "0.8248 ± 0.0106",
        "-",
        "N/A",
        "0.8862 ± 0.0069",
    ]
    assert table.rows[3][3] == "—"


def test_single_space_numeric_table_exact_header_alignment() -> None:
    raw = "Method Top-1 (OA) Kappa F1\nBaseline 88.4% 0.85 87.2%\nWAFER-Net 96.4% 0.95 95.8%"
    table = detect_table(raw)
    assert table is not None
    assert table.source == "numeric"
    assert table.rows == [
        ["Method", "Top-1 (OA)", "Kappa", "F1"],
        ["Baseline", "88.4%", "0.85", "87.2%"],
        ["WAFER-Net", "96.4%", "0.95", "95.8%"],
    ]


def test_single_space_numeric_table_rejects_references_and_unalignable_header() -> None:
    refs = "[11] K. Liu, J. Remote Sens., 2013 2014\n[12] J. Wei, Spectrosc. Anal., 2015 2016"
    assert detect_table(refs) is None

    unalignable = "Summary\nBaseline 0.81 0.82 0.83 0.84\nOurs 0.91 0.92 0.93 0.94"
    assert detect_table(unalignable) is None
