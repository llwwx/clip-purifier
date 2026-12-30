"""Main clipboard purification pipeline combining text rules, Markdown strip, and tables."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from clip_purifier.core.rules import (
    fix_cjk_latin_spacing,
    merge_line_breaks,
    normalize_fullwidth_alnum,
    strip_invisible_and_ligatures,
    strip_markdown,
)
from clip_purifier.core.tables import (
    DetectedTable,
    detect_table,
    read_delimited_table,
    table_to_csv,
    table_to_markdown,
)

TableFormat = Literal["markdown", "csv", "none"]
TableInput = Literal["auto", "csv", "tsv"]


@dataclass(slots=True)
class CleanOptions:
    """User-configurable purification options."""

    remove_line_breaks: bool = True
    fix_cjk_spacing: bool = True
    normalize_fullwidth: bool = True
    strip_markdown: bool = False
    table_format: TableFormat = "markdown"
    table_input: TableInput = "auto"


@dataclass(slots=True)
class CleanResult:
    """Output of a purification run along with human-readable diagnostics."""

    text: str
    changed: bool
    is_table: bool = False
    table_source: str | None = None
    table_rows: int = 0
    table_cols: int = 0
    ignored_context_lines: int = 0
    merged_line_breaks: int = 0
    spacing_fixes: int = 0
    stripped_markdown: int = 0
    actions: list[str] = field(default_factory=list)

    @property
    def summary(self) -> str:
        if not self.actions:
            return "文本已很整洁，无需修改" if not self.changed else "已完成基础字符清理"
        return " · ".join(self.actions)


def _clean_cell_text(cell: str, options: CleanOptions) -> str:
    text = strip_invisible_and_ligatures(cell)
    if options.normalize_fullwidth:
        text = normalize_fullwidth_alnum(text)
    if options.fix_cjk_spacing:
        text, _ = fix_cjk_latin_spacing(text)
    return text.replace("\n", " ").strip()


def _clean_context_block(lines: list[str], options: CleanOptions) -> str:
    """Apply standard text cleanup to stripped table caption/footnote context lines."""
    raw = "\n".join(lines)
    cleaned = strip_invisible_and_ligatures(raw)
    if options.normalize_fullwidth:
        cleaned = normalize_fullwidth_alnum(cleaned)
    if options.remove_line_breaks:
        cleaned, _ = merge_line_breaks(cleaned)
    if options.fix_cjk_spacing:
        cleaned, _ = fix_cjk_latin_spacing(cleaned)
    return cleaned.strip()


def purify(
    plain_text: str,
    html: str | None = None,
    options: CleanOptions | None = None,
) -> CleanResult:
    """Purify copied clipboard text (and optional HTML payload) according to options."""
    opts = options or CleanOptions()
    original = plain_text or ""

    if opts.table_input != "auto" and opts.table_format == "none":
        raise ValueError("Explicit table input needs markdown or csv output")
    if opts.table_input == "auto" and not original.strip() and not (html and html.strip()):
        return CleanResult(text="", changed=False, actions=["剪贴板为空"])

    # 1. Table detection & conversion (runs before line-break merging so row boundaries stay intact)
    if opts.table_format != "none":
        detected: DetectedTable | None = (
            detect_table(original, html=html)
            if opts.table_input == "auto"
            else read_delimited_table(original, opts.table_input)
        )
        if detected is not None:
            cell_fn = lambda c: _clean_cell_text(c, opts)  # noqa: E731
            source_label = {
                "html": "HTML",
                "tsv": "TSV",
                "csv": "CSV",
                "space": "空格对齐",
                "markdown": "Markdown",
                "numeric": "学术数值",
            }.get(detected.source, detected.source)
            dim = f"{detected.row_count}×{detected.col_count}"

            if opts.table_format == "csv":
                # CSV mode outputs pure RFC 4180 table body only (ready to paste into Excel)
                converted = table_to_csv(detected, cell_transform=cell_fn)
                actions = [f"识别 {source_label} 表格（{dim}）→ CSV"]
                ignored = detected.context_line_count
                if ignored > 0:
                    actions.append(f"已忽略 {ignored} 行表题/脚注")
                return CleanResult(
                    text=converted,
                    changed=(converted != original),
                    is_table=True,
                    table_source=detected.source,
                    table_rows=detected.row_count,
                    table_cols=detected.col_count,
                    ignored_context_lines=ignored,
                    actions=actions,
                )

            # Markdown mode: do NOT strip Markdown from newly generated table;
            # keep cleaned caption/footnote lines above & below when present.
            table_md = table_to_markdown(detected, cell_transform=cell_fn)
            parts: list[str] = []
            if detected.prefix_lines:
                prefix_clean = _clean_context_block(detected.prefix_lines, opts)
                if prefix_clean:
                    parts.append(prefix_clean)
            parts.append(table_md)
            if detected.suffix_lines:
                suffix_clean = _clean_context_block(detected.suffix_lines, opts)
                if suffix_clean:
                    parts.append(suffix_clean)
            converted = "\n\n".join(parts)

            actions = [f"识别 {source_label} 表格（{dim}）→ Markdown"]
            if detected.context_line_count > 0:
                actions.append(f"保留 {detected.context_line_count} 行表题/脚注")
            return CleanResult(
                text=converted,
                changed=(converted != original),
                is_table=True,
                table_source=detected.source,
                table_rows=detected.row_count,
                table_cols=detected.col_count,
                actions=actions,
            )

    # 2. General PDF / web / Markdown text purification pipeline
    actions: list[str] = []
    cleaned = strip_invisible_and_ligatures(original)
    if cleaned != original.replace("\r\n", "\n").replace("\r", "\n").strip("\n"):
        actions.append("清理不可见字符/连字")

    if opts.normalize_fullwidth:
        fw_cleaned = normalize_fullwidth_alnum(cleaned)
        if fw_cleaned != cleaned:
            actions.append("全角字母数字转半角")
            cleaned = fw_cleaned

    merged_breaks = 0
    if opts.remove_line_breaks:
        cleaned, merged_breaks = merge_line_breaks(cleaned)
        if merged_breaks > 0:
            actions.append(f"合并 {merged_breaks} 处断行")

    # Strip Markdown AFTER merge_line_breaks so headings/lists keep their line boundaries first
    stripped_md = 0
    if opts.strip_markdown:
        cleaned, stripped_md = strip_markdown(cleaned)
        if stripped_md > 0:
            actions.append(f"去除 {stripped_md} 处 Markdown 符号")

    spacing_fixes = 0
    if opts.fix_cjk_spacing:
        cleaned, spacing_fixes = fix_cjk_latin_spacing(cleaned)
        if spacing_fixes > 0:
            actions.append(f"修复 {spacing_fixes} 处空格")

    return CleanResult(
        text=cleaned,
        changed=(cleaned != original),
        merged_line_breaks=merged_breaks,
        spacing_fixes=spacing_fixes,
        stripped_markdown=stripped_md,
        actions=actions,
    )
