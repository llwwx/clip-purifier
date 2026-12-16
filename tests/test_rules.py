"""Unit tests for pure-Python PDF, academic paper, web text, and Markdown purification rules."""

from clip_purifier.core.rules import (
    fix_cjk_latin_spacing,
    merge_line_breaks,
    normalize_fullwidth_alnum,
    strip_invisible_and_ligatures,
    strip_markdown,
)


def test_strip_invisible_and_ligatures() -> None:
    raw = "ef\ufb01cient\u200b work\ufb02ow\u00a0test\r\nline2   \r\n"
    assert strip_invisible_and_ligatures(raw) == "efficient workflow test\nline2"


def test_normalize_fullwidth_alnum_keeps_chinese_punctuation() -> None:
    raw = "版本Ｐｙｔｈｏｎ３．１２，支持２０２６年！"
    assert normalize_fullwidth_alnum(raw) == "版本Python3．12，支持2026年！"


def test_merge_pdf_chinese_and_english_line_breaks() -> None:
    raw = (
        "这是一段从PDF复制的\n"
        "中文学术论文段落，\n"
        "包含被强行截断的\n"
        "句子。\n\n"
        "第二段依然\n"
        "保持独立。"
    )
    merged, count = merge_line_breaks(raw)
    assert merged == (
        "这是一段从PDF复制的中文学术论文段落，包含被强行截断的句子。\n\n"
        "第二段依然保持独立。"
    )
    assert count == 4


def test_merge_hyphenated_english_word_wraps() -> None:
    raw = "Deep learning algo-\nrithms achieve state-of-the-art\nresults."
    merged, count = merge_line_breaks(raw)
    assert merged == "Deep learning algorithms achieve state-of-the-art results."
    assert count == 2


def test_merge_preserves_headings_lists_and_code_blocks() -> None:
    raw = (
        "# 标题\n"
        "第一行正文\n"
        "续行正文\n"
        "- 列表项一\n"
        "  列表续行\n"
        "- 列表项二\n"
        "1. 有序列表\n"
        "```python\n"
        "x = 1\n"
        "y = 2\n"
        "```"
    )
    merged, count = merge_line_breaks(raw)
    assert merged == (
        "# 标题\n"
        "第一行正文续行正文\n"
        "- 列表项一列表续行\n"
        "- 列表项二\n"
        "1. 有序列表\n"
        "```python\n"
        "x = 1\n"
        "y = 2\n"
        "```"
    )
    assert count == 2


def test_fix_cjk_latin_spacing_protects_code_and_urls() -> None:
    raw = (
        "使用Python3.12开发，效率提升50%以上。"
        "访问https://example.com/中文测试与`变量name1`不应被修改。"
    )
    fixed, count = fix_cjk_latin_spacing(raw)
    assert fixed == (
        "使用 Python3.12 开发，效率提升 50% 以上。"
        "访问https://example.com/中文测试与`变量name1`不应被修改。"
    )
    assert count >= 4


def test_academic_headings_captions_and_author_initial_guardrail() -> None:
    raw = (
        "Fig. 3.\n"
        "Construction workflow of the seven-class dataset.\n"
        "TABLE III\n"
        "COMPOSITION OF THE SEVEN-CLASS DATASET\n"
        "This method was first proposed by\n"
        "J. Smith and K. Lee in 2024.\n"
        "A. Support-Set-Driven Retrieval-Verification Modeling\n"
        "In hyperspectral mineral identification, local absorption\n"
        "structures matter."
    )
    merged, _ = merge_line_breaks(raw)
    lines = merged.split("\n")
    assert lines == [
        "Fig. 3. Construction workflow of the seven-class dataset.",
        "TABLE III COMPOSITION OF THE SEVEN-CLASS DATASET",
        "This method was first proposed by J. Smith and K. Lee in 2024.",
        "A. Support-Set-Driven Retrieval-Verification Modeling",
        "In hyperspectral mineral identification, local absorption structures matter.",
    ]


def test_drop_cap_ieee_patterns_and_mid_paragraph_guardrail() -> None:
    raw_intro = (
        "I. INTRODUCTION\n"
        "H\n"
        "YPERSPECTRAL mineral identification is essential.\n\n"
        "I\n"
        "N recent years, deep models grew rapidly.\n\n"
        "A\n"
        "S shown in Fig. 1, accuracy improves."
    )
    merged, _ = merge_line_breaks(raw_intro)
    assert merged == (
        "I. INTRODUCTION\n"
        "HYPERSPECTRAL mineral identification is essential.\n\n"
        "IN recent years, deep models grew rapidly.\n\n"
        "AS shown in Fig. 1, accuracy improves."
    )

    # Single uppercase letter mid-paragraph must NOT be merged as a drop cap
    mid_para = "We compare branch\nA\nAND branch B."
    merged_mid, _ = merge_line_breaks(mid_para)
    assert merged_mid == "We compare branch A AND branch B."


def test_hyphen_doi_acronyms_digits_endash_and_compounds() -> None:
    raw = (
        "We test RGB-\nNIR and CNN-\nRNN on AVIRIS-\nCuprite with Macro-\nF1.\n\n"
        "An L2-\nnormalized 1-\ndimensional 4-\nsample spatial–\nspectral model "
        "preserves support-sample-\nlevel and deep-\nlearning-assisted features "
        "for identi-\nfication.\n\n"
        "See doi: 10.1109/JS-\nTARS.2018.2814617 and "
        "doi: 10.1016/0034-\n4257(02)00127-X."
    )
    merged, _ = merge_line_breaks(raw)
    assert merged == (
        "We test RGB-NIR and CNN-RNN on AVIRIS-Cuprite with Macro-F1.\n\n"
        "An L2-normalized 1-dimensional 4-sample spatial–spectral model "
        "preserves support-sample-level and deep-learning-assisted features "
        "for identification.\n\n"
        "See doi: 10.1109/JSTARS.2018.2814617 and "
        "doi: 10.1016/0034-4257(02)00127-X."
    )


def test_ieee_references_preserve_item_boundaries() -> None:
    raw = (
        "[11] K.\nLiu,\n“A\nweighted\nspec-\ntral\nmethod,” 2013.\n"
        "[15] N. Li et al., “Mapping,” IEEE J. Sel. Topics, 2018, doi: 10.1109/JS-\n"
        "TARS.2018.2814617.\n"
        "[21] Z. Wang, “A spatial–\nspectral network,” 2026."
    )
    merged, _ = merge_line_breaks(raw)
    assert merged == (
        "[11] K. Liu, “A weighted spectral method,” 2013.\n"
        "[15] N. Li et al., “Mapping,” IEEE J. Sel. Topics, 2018, "
        "doi: 10.1109/JSTARS.2018.2814617.\n"
        "[21] Z. Wang, “A spatial–spectral network,” 2026."
    )


def test_strip_markdown_comprehensive_syntax_and_guardrails() -> None:
    raw = (
        "### 1. 项目概览\n"
        "> 参考 [官方文档](https://example.com/api_v2) 与 ![架构图](arch.png)\n"
        "---\n"
        "-\n"
        "- **核心命令**：运行 `reprokit --strict` 检查 `test_rules.py`\n"
        "  * \n"
        "- 支持 __UTF-8__、*斜体*、_斜体二_、~~废弃项~~ 与转义 \\*星号\\* 和 \\[标签\\]\n"
        "- 保留 snake_case 变量、reprokit-check 工具与 https://example.com/foo_bar_baz\n\n\n\n"
        "```python\n"
        "# keep comment & *stars* & _underscores_\n"
        "def run_check(flag='--strict'):\n"
        "    return flag\n"
        "```"
    )
    cleaned, count = strip_markdown(raw)
    assert count > 0
    assert cleaned == (
        "1. 项目概览\n"
        "参考 官方文档 与 架构图\n"
        "核心命令：运行 reprokit --strict 检查 test_rules.py\n"
        "支持 UTF-8、斜体、斜体二、废弃项 与转义 *星号* 和 [标签]\n"
        "保留 snake_case 变量、reprokit-check 工具与 https://example.com/foo_bar_baz\n\n"
        "# keep comment & *stars* & _underscores_\n"
        "def run_check(flag='--strict'):\n"
        "    return flag"
    )
