"""Pure-Python text and table purification engine."""

from clip_purifier.core.cleaner import CleanOptions, CleanResult, TableFormat, TableInput, purify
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
    extract_html_table,
    extract_plain_text_table,
    read_delimited_table,
    table_to_csv,
    table_to_markdown,
)

__all__ = [
    "CleanOptions",
    "CleanResult",
    "DetectedTable",
    "TableFormat",
    "TableInput",
    "read_delimited_table",
    "detect_table",
    "extract_html_table",
    "extract_plain_text_table",
    "fix_cjk_latin_spacing",
    "merge_line_breaks",
    "normalize_fullwidth_alnum",
    "purify",
    "strip_invisible_and_ligatures",
    "strip_markdown",
    "table_to_csv",
    "table_to_markdown",
]
