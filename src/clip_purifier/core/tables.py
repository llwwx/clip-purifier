"""Table detection and conversion (HTML / TSV / space / numeric / Markdown) -> Markdown or CSV."""

from __future__ import annotations

import csv
import io
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from html.parser import HTMLParser


@dataclass(slots=True)
class DetectedTable:
    """Normalized rectangular 2D table extracted from HTML or plain text."""

    rows: list[list[str]]
    source: str  # "html" | "tsv" | "csv" | "space" | "markdown" | "numeric"
    prefix_lines: list[str] = field(default_factory=list)
    suffix_lines: list[str] = field(default_factory=list)

    @property
    def row_count(self) -> int:
        return len(self.rows)

    @property
    def col_count(self) -> int:
        return max((len(r) for r in self.rows), default=0)

    @property
    def context_line_count(self) -> int:
        return len(self.prefix_lines) + len(self.suffix_lines)


class _HTMLTableParser(HTMLParser):
    """Lightweight stdlib HTML parser that extracts <table> grids with colspan/rowspan."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tables: list[list[list[str]]] = []
        self._table_depth = 0
        self._in_row = False
        self._in_cell = False
        self._current_table: list[list[str]] = []
        self._row_group: list[list[tuple[str, int, int]]] = []
        self._current_row: list[tuple[str, int, int]] = []
        self._cell_chunks: list[str] = []
        self._cell_colspan = 1
        self._cell_rowspan = 1

    def _finish_row_group(self) -> None:
        # A rowspan cannot occupy slots in the next thead, tbody or tfoot.
        if self._row_group:
            self._current_table.extend(_expand_spans(self._row_group))
            self._row_group = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        if tag == "table":
            self._table_depth += 1
            if self._table_depth == 1:
                self._current_table = []
        elif self._table_depth == 1:
            if tag in ("thead", "tbody", "tfoot"):
                self._finish_row_group()
            elif tag == "tr":
                self._in_row = True
                self._current_row = []
            elif tag in ("td", "th") and self._in_row:
                self._in_cell = True
                self._cell_chunks = []
                attr_map = dict(attrs)
                self._cell_colspan = _parse_span(attr_map.get("colspan"))
                self._cell_rowspan = _parse_span(attr_map.get("rowspan"), allow_zero=True)
            elif tag == "br" and self._in_cell:
                self._cell_chunks.append(" ")
            elif tag in ("p", "div", "li") and self._in_cell and self._cell_chunks:
                self._cell_chunks.append(" ")

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag == "table":
            if self._table_depth == 1:
                self._finish_row_group()
                grid = [row for row in _normalize_rect(self._current_table) if any(row)]
                if grid:
                    self.tables.append(grid)
                self._current_table = []
            self._table_depth = max(0, self._table_depth - 1)
        elif self._table_depth == 1:
            if tag in ("thead", "tbody", "tfoot"):
                self._finish_row_group()
            elif tag in ("td", "th") and self._in_cell:
                raw = "".join(self._cell_chunks)
                cell_text = _clean_cell(raw)
                self._current_row.append((cell_text, self._cell_colspan, self._cell_rowspan))
                self._in_cell = False
                self._cell_chunks = []
            elif tag == "tr" and self._in_row:
                # Even a row fully covered by earlier cells consumes a span slot.
                self._row_group.append(self._current_row)
                self._in_row = False
                self._current_row = []

    def handle_data(self, data: str) -> None:
        if self._table_depth == 1 and self._in_cell:
            self._cell_chunks.append(data)


def _parse_span(value: str | None, *, allow_zero: bool = False) -> int:
    if not value:
        return 1
    try:
        parsed = int(value.strip())
        if allow_zero and parsed == 0:
            return 0
        return max(1, min(parsed, 50))
    except ValueError:
        return 1


def _clean_cell(text: str) -> str:
    text = text.replace("\u00a0", " ").replace("\r", " ").replace("\n", " ")
    return re.sub(r"\s+", " ", text).strip()


def _expand_spans(raw_rows: list[list[tuple[str, int, int]]]) -> list[list[str]]:
    """Expand one row group before aligning widths across the whole table."""
    grid: list[list[str | None]] = [[] for _ in raw_rows]
    for r_idx, row in enumerate(raw_rows):
        c_idx = 0
        remaining = len(raw_rows) - r_idx
        for text, colspan, rowspan in row:
            while c_idx < len(grid[r_idx]) and grid[r_idx][c_idx] is not None:
                c_idx += 1
            # Zero means all remaining rows in this group.
            height = min(rowspan, remaining) if rowspan else remaining
            for dr in range(height):
                target_r = r_idx + dr
                for dc in range(colspan):
                    target_c = c_idx + dc
                    while len(grid[target_r]) <= target_c:
                        grid[target_r].append(None)
                    grid[target_r][target_c] = text if (dr == 0 and dc == 0) else ""
            c_idx += colspan

    return [[cell or "" for cell in row] for row in grid]


def _normalize_rect(rows: list[list[str]]) -> list[list[str]]:
    max_cols = max((len(r) for r in rows), default=0)
    return [r + [""] * (max_cols - len(r)) for r in rows]


def _non_ws_len(text: str) -> int:
    return len(re.sub(r"\s+", "", text))


def extract_html_table(html: str, plain_text: str = "") -> DetectedTable | None:
    """Extract a table from clipboard HTML if it genuinely represents the copied content."""
    if not html or "<table" not in html.lower():
        return None

    parser = _HTMLTableParser()
    parser.feed(html)
    parser.close()

    candidates = [t for t in parser.tables if len(t) >= 2 and len(t[0]) >= 2]
    if not candidates:
        return None

    best = max(candidates, key=lambda t: len(t) * len(t[0]))

    if plain_text:
        plain_len = _non_ws_len(plain_text)
        table_len = sum(_non_ws_len(cell) for row in best for cell in row)
        if plain_len > 0 and (table_len / plain_len) < 0.55:
            return None

    return DetectedTable(rows=best, source="html")


_MD_SEPARATOR_RE = re.compile(r"^\s*\|?(?:\s*:?-{2,}:?\s*\|)+\s*:?-{2,}:?\s*\|?\s*$")
_MULTI_SPACE_SPLIT_RE = re.compile(r"\s{2,}")

# Table caption / footnote detection for stripping surrounding drag-selected lines
_TABLE_PREFIX_RE = re.compile(r"^(?:TABLE|Table|表)\s*[IVX\d]+")
_TABLE_SUFFIX_RE = re.compile(r"^(?:Notes?:|Source:|注[：:]|\*\s|†|‡)", re.IGNORECASE)

# Academic numeric table helpers
_REFERENCE_LINE_RE = re.compile(r"^\[\d+\]\s+")
_BIBLIO_HINT_RE = re.compile(r"(?:\bdoi:\s*10\.|\bvol\.\s*\d+|\bpp\.\s*\d+)", re.IGNORECASE)
_TRAILING_PM_RE = re.compile(r"\s+([+-]?\d+(?:\.\d+)?%?\s*(?:±|\+/-|\+-)\s*\d+(?:\.\d+)?%?)$")
_TRAILING_NUM_RE = re.compile(r"\s+([+-]?\d+(?:\.\d+)?(?:%|[kKmMbBgG]|ms|s)?)$")
_TRAILING_PLACEHOLDER_RE = re.compile(r"\s+(N/A|n/a|NA|-|—|–)$")
_HEADER_TOKEN_RE = re.compile(r"\S+(?:\s+\([^)]+\))?")


def _is_table_prefix_line(line: str) -> bool:
    """Return True if a leading line looks like a table label or caption title."""
    stripped = line.strip()
    if not stripped or "\t" in stripped or _MULTI_SPACE_SPLIT_RE.search(stripped):
        return False
    if _TABLE_PREFIX_RE.match(stripped):
        return True
    # ALL-CAPS table title line (e.g. "PERFORMANCE COMPARISON ON USGS ...")
    letters = [c for c in stripped if c.isalpha()]
    if len(letters) >= 4 and (sum(1 for c in letters if c.isupper()) / len(letters)) >= 0.8:
        return True
    return False


def _is_table_suffix_line(line: str) -> bool:
    """Return True if a trailing line looks like a table footnote or note."""
    stripped = line.strip()
    if not stripped or "\t" in stripped or _MULTI_SPACE_SPLIT_RE.search(stripped):
        return False
    return bool(_TABLE_SUFFIX_RE.match(stripped))


def read_delimited_table(text: str, source: str) -> DetectedTable:
    """Parse an explicit CSV or TSV selection before any line or cell cleanup.

    Honor quoted separators, doubled quotes and embedded newlines. Do not include
    cell contents in diagnostics, or silently treat malformed data as prose.
    """
    if source not in ("csv", "tsv"):
        raise ValueError("Expected csv or tsv input")
    stream = io.StringIO(text.removeprefix("\ufeff"), newline="")
    reader = csv.reader(stream, delimiter="," if source == "csv" else "\t", strict=True)
    rows: list[list[str]] = []
    try:
        for row in reader:
            if not row:
                continue
            if rows and len(row) != len(rows[0]):
                raise ValueError(
                    f"Record {len(rows) + 1} has width {len(row)}, expected {len(rows[0])}"
                )
            rows.append([_clean_cell(cell) for cell in row])
    except csv.Error as exc:
        raise ValueError(f"Invalid {source.upper()} near line {reader.line_num}: {exc}") from None
    if len(rows) < 2 or len(rows[0]) < 2:
        raise ValueError(f"{source.upper()} needs at least two rows and two columns")
    return DetectedTable(rows=rows, source=source)


def _markdown_cells(line: str) -> list[str]:
    """An odd run of backslashes before a pipe escapes it inside a cell."""
    pieces = line.strip().removeprefix("|").split("|")
    cells: list[str] = []
    pending: list[str] = []
    for piece in pieces[:-1]:
        prefix = piece.rstrip("\\")
        count = len(piece) - len(prefix)
        pending.extend((prefix, "\\" * (count // 2)))
        if count % 2:
            pending.append("|")
        else:
            cells.append(_clean_cell("".join(pending)))
            pending.clear()
    if pending or pieces[-1]:
        cells.append(_clean_cell("".join(pending) + pieces[-1]))
    return cells


def _escape_markdown_pipes(cell: str) -> str:
    """Make a literal pipe unambiguous even when preceded by a literal backslash."""
    pieces = cell.split("|")
    encoded: list[str] = []
    for piece in pieces[:-1]:
        count = len(piece) - len(piece.rstrip("\\"))
        encoded.append(piece + "\\" * (count + 1) + "|")
    return "".join(encoded) + pieces[-1]


def _extract_markdown_pipe_table(lines: list[str]) -> DetectedTable | None:
    if len(lines) < 2:
        return None
    if not all("|" in line for line in lines):
        return None

    parsed_rows: list[list[str]] = []
    for position, line in enumerate(lines):
        if position == 1 and _MD_SEPARATOR_RE.match(line):
            continue
        cells = _markdown_cells(line)
        if len(cells) < 2:
            return None
        parsed_rows.append(cells)

    if len(parsed_rows) < 2:
        return None
    col_counts = {len(r) for r in parsed_rows}
    if max(col_counts) < 2 or len(col_counts) > 2:
        return None
    return DetectedTable(rows=_normalize_rect(parsed_rows), source="markdown")


def _extract_tsv_table(lines: list[str]) -> DetectedTable | None:
    if len(lines) < 2:
        return None
    tab_lines = [line for line in lines if "\t" in line]
    if len(tab_lines) != len(lines):
        return None

    rows = [[_clean_cell(cell) for cell in line.split("\t")] for line in lines]
    col_counts = [len(r) for r in rows]
    if max(col_counts) < 2:
        return None
    if max(col_counts) - min(col_counts) > 1:
        return None
    return DetectedTable(rows=_normalize_rect(rows), source="tsv")


def _extract_space_aligned_table(lines: list[str]) -> DetectedTable | None:
    if len(lines) < 2:
        return None
    rows = [[_clean_cell(c) for c in _MULTI_SPACE_SPLIT_RE.split(line.strip())] for line in lines]
    col_counts = [len(r) for r in rows]
    if min(col_counts) < 2:
        return None
    if len(set(col_counts)) != 1:
        return None
    avg_cell_len = sum(len(c) for r in rows for c in r) / (len(rows) * col_counts[0])
    if len(rows) == 2 and col_counts[0] == 2 and avg_cell_len > 45:
        return None
    return DetectedTable(rows=rows, source="space")


def _peel_trailing_numeric_cells(line: str) -> tuple[str, list[str], int]:
    """Peel consecutive numeric/mean±std/placeholder cells from the right end of a line."""
    remaining = line.strip()
    cells_rev: list[str] = []
    real_num_count = 0

    while True:
        matched = False
        for pattern, is_real_num in (
            (_TRAILING_PM_RE, True),
            (_TRAILING_NUM_RE, True),
            (_TRAILING_PLACEHOLDER_RE, False),
        ):
            m = pattern.search(remaining)
            if m:
                token = _clean_cell(m.group(1))
                prefix = remaining[: m.start()].rstrip()
                if not prefix:
                    break
                cells_rev.append(token)
                if is_real_num:
                    real_num_count += 1
                remaining = prefix
                matched = True
                break
        if not matched:
            break

    cells_rev.reverse()
    return _clean_cell(remaining), cells_rev, real_num_count


def _extract_single_space_numeric_table(lines: list[str]) -> DetectedTable | None:
    """Detect single-space-separated academic numeric tables (common in Chrome/Edge PDF copies).

    Treats '0.7444 ± 0.0102' as one cell, accepts '-' / '—' / 'N/A' placeholders,
    explicitly excludes numbered reference lines, and only attaches a header row
    when columns can be aligned reliably.
    """
    if len(lines) < 2:
        return None

    # Explicitly exclude numbered reference blocks or bibliographic lines
    for line in lines:
        stripped = line.strip()
        if _REFERENCE_LINE_RE.match(stripped) or _BIBLIO_HINT_RE.search(stripped):
            return None

    parsed = [_peel_trailing_numeric_cells(line) for line in lines]

    # Check whether the first line is a non-numeric header row
    has_header = parsed[0][2] == 0 and len(parsed[0][1]) == 0
    header_line = lines[0].strip() if has_header else None
    data_parsed = parsed[1:] if has_header else parsed

    # Require at least 2 consecutive numeric data rows with consistent trailing numeric columns
    if len(data_parsed) < 2:
        return None

    num_col_counts = [len(nums) for _, nums, _ in data_parsed]
    if min(num_col_counts) < 2 or len(set(num_col_counts)) != 1:
        return None
    if any(real_cnt < 1 or not left for left, _, real_cnt in data_parsed):
        return None

    # Reject normal prose sentences that happen to end in numbers
    avg_left_len = sum(len(left) for left, _, _ in data_parsed) / len(data_parsed)
    if avg_left_len > 65 or any(". " in left for left, _, _ in data_parsed):
        return None

    num_cols = num_col_counts[0]

    if header_line is None:
        rows = [[left, *nums] for left, nums, _ in data_parsed]
        return DetectedTable(rows=rows, source="numeric")

    header_tokens = [_clean_cell(t) for t in _HEADER_TOKEN_RE.findall(header_line)]
    if len(header_tokens) < num_cols:
        # Cannot reliably align fewer header tokens than numeric columns
        return None

    if len(header_tokens) == 1 + num_cols:
        rows = [header_tokens, *([left, *nums] for left, nums, _ in data_parsed)]
        return DetectedTable(rows=rows, source="numeric")

    if len(header_tokens) == num_cols:
        # Common academic layout where top-left corner header is blank
        rows = [["", *header_tokens], *([left, *nums] for left, nums, _ in data_parsed)]
        return DetectedTable(rows=rows, source="numeric")

    # len(header_tokens) > 1 + num_cols: multiple left text column headers (e.g. Method + Category)
    left_header_count = len(header_tokens) - num_cols
    if all(len(left.split()) == left_header_count for left, _, _ in data_parsed):
        # Every row's left text splits unambiguously into exact 1-word columns
        rows = [header_tokens, *([*left.split(), *nums] for left, nums, _ in data_parsed)]
        return DetectedTable(rows=rows, source="numeric")

    if left_header_count <= 2:
        # Multi-word left text (e.g. "Linear SVM Conventional ML"): do NOT force-split
        # ambiguously; combine the left header labels into one safe left column instead.
        merged_left_header = " / ".join(header_tokens[:left_header_count])
        aligned_header = [merged_left_header, *header_tokens[left_header_count:]]
        rows = [aligned_header, *([left, *nums] for left, nums, _ in data_parsed)]
        return DetectedTable(rows=rows, source="numeric")

    # Header cannot be reliably aligned without guessing
    return None


def _run_plain_extractors(lines: list[str]) -> DetectedTable | None:
    for extractor in (
        _extract_tsv_table,
        _extract_markdown_pipe_table,
        _extract_space_aligned_table,
        _extract_single_space_numeric_table,
    ):
        detected = extractor(lines)
        if detected is not None:
            return detected
    return None


def extract_plain_text_table(text: str) -> DetectedTable | None:
    """Detect and parse TSV, Markdown pipe, multi-space, or academic numeric tables.

    Automatically tolerates leading table captions (e.g. 'TABLE V') and trailing
    footnotes (e.g. 'Note: ...') accidentally included during drag-selection.
    """
    if not text:
        return None
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [line for line in normalized.split("\n") if line.strip()]
    if len(lines) < 2:
        return None

    direct = _run_plain_extractors(lines)
    if direct is not None:
        return direct

    # Determine how many leading caption lines and trailing footnote lines can be peeled
    max_prefix = 0
    while max_prefix < min(4, len(lines) - 2) and _is_table_prefix_line(lines[max_prefix]):
        max_prefix += 1

    # Find suffix start: check from the end, allowing multi-line Note blocks
    suffix_candidates = [len(lines)]
    idx = len(lines) - 1
    while idx >= 2 and (len(lines) - idx) <= 4:
        if _is_table_suffix_line(lines[idx]):
            suffix_candidates.append(idx)
            break
        idx -= 1
    # Also allow stripping 1 trailing single-line footnote if it begins with Note/Source
    for end_idx in range(len(lines) - 1, max(1, len(lines) - 5), -1):
        if _is_table_suffix_line(lines[end_idx]) and end_idx not in suffix_candidates:
            suffix_candidates.append(end_idx)

    # Prefer the largest contiguous table slice when peeling prefix/suffix context
    best_match: DetectedTable | None = None
    best_span = -1
    for start in range(0, max_prefix + 1):
        for end in suffix_candidates:
            if end - start < 2:
                continue
            if start == 0 and end == len(lines):
                continue
            detected = _run_plain_extractors(lines[start:end])
            if detected is not None and (end - start) > best_span:
                detected.prefix_lines = [ln.strip() for ln in lines[:start]]
                detected.suffix_lines = [ln.strip() for ln in lines[end:]]
                best_match = detected
                best_span = end - start

    return best_match


def detect_table(plain_text: str, html: str | None = None) -> DetectedTable | None:
    """Detect a table from HTML clipboard payload first, then fall back to plain text."""
    if html:
        html_table = extract_html_table(html, plain_text=plain_text)
        if html_table is not None:
            return html_table
    return extract_plain_text_table(plain_text)


def _transform_rows(
    rows: list[list[str]],
    cell_transform: Callable[[str], str] | None = None,
) -> list[list[str]]:
    if cell_transform is None:
        return rows
    return [[cell_transform(cell) for cell in row] for row in rows]


def table_to_markdown(
    table: DetectedTable,
    cell_transform: Callable[[str], str] | None = None,
) -> str:
    """Render a DetectedTable as a clean GitHub-Flavored Markdown table."""
    rows = _transform_rows(table.rows, cell_transform)
    if not rows:
        return ""

    escaped = [[_escape_markdown_pipes(cell) for cell in row] for row in rows]
    header = escaped[0]
    body = escaped[1:]
    sep = ["---"] * len(header)

    lines = [
        "| " + " | ".join(header) + " |",
        "| " + " | ".join(sep) + " |",
    ]
    for row in body:
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)


def table_to_csv(
    table: DetectedTable,
    cell_transform: Callable[[str], str] | None = None,
) -> str:
    """Render a DetectedTable as standard RFC 4180 CSV."""
    rows = _transform_rows(table.rows, cell_transform)
    if not rows:
        return ""
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerows(rows)
    return buf.getvalue().rstrip("\n")
