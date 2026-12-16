"""Pure-Python text purification rules for PDF, academic papers, web text, and Markdown."""

from __future__ import annotations

import re

# Common PDF typographic ligatures
_LIGATURES: dict[str, str] = {
    "\ufb00": "ff",
    "\ufb01": "fi",
    "\ufb02": "fl",
    "\ufb03": "ffi",
    "\ufb04": "ffl",
    "\ufb05": "st",
    "\ufb06": "st",
}
_LIGATURE_TABLE = str.maketrans(_LIGATURES)

# Zero-width & soft-hyphen characters frequently injected by PDF/web renderers
_INVISIBLE_RE = re.compile(r"[\u00ad\u200b\u200c\u200d\u2060\ufeff]")

# Non-standard horizontal whitespace (NBSP, thin space, figure space, etc.)
_EXOTIC_SPACE_RE = re.compile(r"[\u00a0\u2000-\u200a\u202f\u205f]")

# Control characters except \n and \t
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")

# CJK unified ideographs + extensions + Hangul/Hiragana/Katakana
_CJK_CLASS = r"\u4e00-\u9fff\u3400-\u4dbf\u3040-\u30ff\uac00-\ud7af"
_CJK_CHAR_RE = re.compile(f"[{_CJK_CLASS}]")
_CJK_PUNCT_RE = re.compile(r"[\u3000-\u303f\uff01-\uff0f\uff1a-\uff20\uff3b-\uff40\uff5b-\uff65]")

# Structural line prefixes that should NOT be merged onto the previous line
_STRUCTURAL_START_RE = re.compile(
    r"^(?:"
    r"#{1,6}\s+"  # Markdown heading
    r"|[-*+•▪◦‣●○◆◇■□]\s+"  # Bullet list
    r"|[-*+]\s*$"  # Orphan empty Markdown bullet line (from nested list copy)
    r"|•\S"  # PDF bullet glued to text
    r"|\[\d+\]\s+"  # Academic numbered reference: [11] ...
    r"|(?:I|II|III|IV|V|VI|VII|VIII|IX|X|XI|XII)\.\s+[A-Z]{2,}"  # IEEE Roman section heading
    r"|(?:Fig\.|Figure|TABLE|Table)\s*[IVX\d]+(?:\.|\b)"  # Figure / Table caption start
    r"|Notes?:\s+"  # Table / figure footnote
    r"|\d+[.)、]\s*"  # Numbered list: 1. / 1) / 1、
    r"|[（(]\d+[)）]\s*"  # (1) / （1）
    r"|[①-⑳]\s*"  # Circled numbers
    r"|[一二三四五六七八九十百]+[、.]\s*"  # Chinese numeral list
    r"|第[一二三四五六七八九十百\d]+[章节条款部分篇]\b"  # Chinese chapter/section heading
    r"|>\s*"  # Blockquote
    r"|\|.*\|"  # Markdown table row
    r"|```"  # Code fence
    r")"
)

_ROMAN_HEADING_RE = re.compile(r"^(?:I|II|III|IV|V|VI|VII|VIII|IX|X|XI|XII)\.\s+[A-Z]{2,}")
_LETTER_SUBSECTION_RE = re.compile(r"^[A-Z]\.\s+([A-Z][A-Za-z0-9-]+(?:\s+\S+)*)$")
_STANDALONE_CAPTION_LABEL_RE = re.compile(
    r"^(?:(?:Fig\.|Figure)\s*\d+\.?|(?:TABLE|Table)\s*[IVX\d]+\.?)\s*$"
)
_CAPTION_LINE_RE = re.compile(r"^(?:Fig\.|Figure|TABLE|Table)\s*[IVX\d]+(?:\.|\b)")
_ORPHAN_BULLET_RE = re.compile(r"^[-*+]\s*$")
_HEADING_OR_TABLE_RE = re.compile(r"^(?:#{1,6}\s+|\|.*\|)")
_DROP_CAP_PREV_RE = re.compile(r"^[A-Z]$")
_DROP_CAP_NEXT_RE = re.compile(r"^(?:[A-Z]{2,}|[A-Z]\s+[a-z])")

# Trailing prepositions/conjunctions that indicate an author-name wrap like "... by\nJ. Smith"
_LOWERCASE_CONNECTORS = frozenset(
    {
        "by",
        "of",
        "and",
        "or",
        "in",
        "on",
        "at",
        "to",
        "for",
        "from",
        "with",
        "as",
        "than",
        "like",
        "via",
        "per",
        "see",
        "citing",
        "after",
        "before",
        "between",
        "against",
        "into",
        "through",
    }
)
_TITLE_MINOR_WORDS = frozenset(
    {"a", "an", "and", "as", "at", "by", "for", "from", "in", "of", "on", "or", "the", "to", "with"}
)

# Hyphen / en-dash wrap patterns
_DOI_URL_CONTEXT_RE = re.compile(r"(?:https?://\S*|doi:\s*\S*|10\.\d{4,}/\S*)-$", re.IGNORECASE)
_DIGIT_HYPHEN_PREV_RE = re.compile(r"\d-$")
_UPPER_OR_MIXED_PREV_RE = re.compile(r"[A-Za-z0-9]-$")
_LOWER_HYPHEN_PREV_RE = re.compile(r"[A-Za-z]-$")

# Protect fenced code, inline code, and URLs during CJK-Latin spacing
_PROTECTED_SPAN_RE = re.compile(
    r"(```[\s\S]*?```|`[^`\n]+`|https?://[^\s<>()\[\]\"']+)"
)
_CJK_BEFORE_LATIN_RE = re.compile(f"([{_CJK_CLASS}])([A-Za-z0-9]|[$€£¥][0-9])")
_LATIN_BEFORE_CJK_RE = re.compile(f"([A-Za-z0-9%])([{_CJK_CLASS}])")
_MULTI_INNER_SPACE_RE = re.compile(r"(?<=\S)[ \t]{2,}(?=\S)")

# Strip-Markdown patterns
_FENCE_LINE_RE = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")
_MD_HR_RE = re.compile(r"^\s*(?:[-*_]\s*){3,}$")
_MD_HEADING_PREFIX_RE = re.compile(r"^\s*#{1,6}\s+")
_MD_HEADING_TRAILING_RE = re.compile(r"\s+#+\s*$")
_MD_BLOCKQUOTE_RE = re.compile(r"^\s*(?:>\s?)+")
_MD_UNORDERED_LIST_RE = re.compile(r"^\s*[-*+]\s+")
_MD_INLINE_CODE_RE = re.compile(r"(`+)([^`\n]+?)\1")
_MD_IMAGE_RE = re.compile(r"!\[([^\]]*)\]\([^)\n]+\)")
_MD_LINK_RE = re.compile(r"\[([^\]]+)\]\([^)\n]+\)")
_MD_RAW_URL_RE = re.compile(r"https?://[^\s<>()\[\]\"']+")
_MD_BOLD_ITALIC_STAR_RE = re.compile(r"\*\*\*(?=\S)([^*\n]+?)(?<=\S)\*\*\*")
_MD_BOLD_STAR_RE = re.compile(r"\*\*(?=\S)([^*\n]+?)(?<=\S)\*\*")
_MD_BOLD_UNDER_RE = re.compile(r"(?<![A-Za-z0-9_])__(?=\S)([^_\n]+?)(?<=\S)__(?![A-Za-z0-9_])")
_MD_STRIKE_RE = re.compile(r"~~(?=\S)([^~\n]+?)(?<=\S)~~")
_MD_ITALIC_STAR_RE = re.compile(r"(?<!\*)\*(?=\S)([^*\n]+?)(?<=\S)\*(?!\*)")
_MD_ITALIC_UNDER_RE = re.compile(r"(?<![A-Za-z0-9_])_(?=\S)([^_\n]+?)(?<=\S)_(?![A-Za-z0-9_])")
_MD_ESCAPE_RE = re.compile(r"\\([*_#\[\]`~>-])")


def strip_invisible_and_ligatures(text: str) -> str:
    """Normalize line endings, expand PDF ligatures, and remove invisible junk chars."""
    if not text:
        return ""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = text.translate(_LIGATURE_TABLE)
    text = _INVISIBLE_RE.sub("", text)
    text = _EXOTIC_SPACE_RE.sub(" ", text)
    text = _CONTROL_RE.sub("", text)
    lines = [line.rstrip(" \t\u3000") for line in text.split("\n")]
    return "\n".join(lines).strip("\n")


def normalize_fullwidth_alnum(text: str) -> str:
    """Convert full-width ASCII letters and digits (e.g. ＡＢＣ１２３) to half-width."""
    if not text:
        return ""
    out: list[str] = []
    for ch in text:
        code = ord(ch)
        if (
            0xFF10 <= code <= 0xFF19  # ０-９
            or 0xFF21 <= code <= 0xFF3A  # Ａ-Ｚ
            or 0xFF41 <= code <= 0xFF5A  # ａ-ｚ
        ):
            out.append(chr(code - 0xFEE0))
        else:
            out.append(ch)
    return "".join(out)


def _is_title_case_phrase(phrase: str) -> bool:
    """Return True if a heading phrase looks like Title Case (not ordinary prose)."""
    words = phrase.split()
    if not words:
        return False
    # Single capitalized word (e.g. "Methods") or multi-word Title Case
    major_words = [w for w in words if w.lower() not in _TITLE_MINOR_WORDS]
    if not major_words:
        return False
    cap_count = sum(1 for w in major_words if w[0].isupper())
    return (cap_count / len(major_words)) >= 0.7


def _is_heading_line(line: str) -> bool:
    """Return True if line is a Markdown, Roman, or lettered academic section heading."""
    if _HEADING_OR_TABLE_RE.match(line) or _ROMAN_HEADING_RE.match(line):
        return True
    m = _LETTER_SUBSECTION_RE.match(line)
    if m and not line.endswith((".", ",", ";")) and _is_title_case_phrase(m.group(1)):
        return True
    return False


def _is_letter_subsection_heading(prev: str, curr: str) -> bool:
    """Detect IEEE-style lettered subsection headings like 'A. Support-Set-Driven Modeling'.

    Requires heading-like shape AND safe preceding context so wrapped author initials
    such as '... proposed by\\nJ. Smith' are never misclassified as headings.
    """
    m = _LETTER_SUBSECTION_RE.match(curr)
    if not m:
        return False
    rest = m.group(1)
    # Academic subsection headings do not end with sentence/clause punctuation
    if curr.endswith((".", ",", ";")):
        return False
    if not _is_title_case_phrase(rest):
        return False

    words = rest.split()
    # Guard against author initials like "J. Smith" or "I. C. Acosta"
    if len(words) == 1 and len(words[0]) <= 2:
        return False

    prev_stripped = prev.rstrip()
    if not prev_stripped or _is_heading_line(prev_stripped):
        return True

    # Previous line ends with sentence-ending punctuation
    if prev_stripped.endswith((".", "!", "?", "。", "！", "？", ":", "：")):
        return True

    # If previous line ended with comma or connector ("by", "and", "of", ...), it's prose wrap
    if prev_stripped.endswith((",", ";", "-", "–")):
        return False
    last_word = prev_stripped.split()[-1].lower().strip("([{\"“'")
    if last_word in _LOWERCASE_CONNECTORS:
        return False

    # Without terminal punctuation on prev (e.g. user started selection mid-sentence),
    # require a clear multi-word Title-Case heading (>= 2 words after "A.")
    return len(words) >= 2


def _is_completed_caption(line: str) -> bool:
    """Return True if line is a finished figure/table caption isolating following body."""
    if not _CAPTION_LINE_RE.match(line) or _STANDALONE_CAPTION_LABEL_RE.match(line):
        return False
    # "Fig. 3. ... spectra." ends with period
    if line.endswith((".", "。", "!", "?")):
        return True
    # "TABLE III COMPOSITION OF THE SEVEN-CLASS ..." is predominantly ALL-CAPS
    letters = [c for c in line if c.isalpha()]
    if letters and (sum(1 for c in letters if c.isupper()) / len(letters)) >= 0.75:
        return True
    return False


def _should_keep_break_after_prev(prev: str, curr: str) -> bool:
    """Return True if a line break must be preserved after prev."""
    if _ORPHAN_BULLET_RE.match(prev):
        return True
    if _HEADING_OR_TABLE_RE.match(prev) or _ROMAN_HEADING_RE.match(prev):
        return True
    if _is_heading_line(prev):
        # Allow a short Title-Case continuation line (e.g. wrapped 2-line subsection title
        # like "D. Attention Interpretability and Diagnostic Absorption-Band\nAnalysis"),
        # but break before normal body prose (which has lowercase words after the first word).
        curr_words = curr.split()
        is_short_title_cont = (
            len(curr_words) <= 4
            and not curr.endswith((".", ",", ";"))
            and _is_title_case_phrase(curr)
        )
        if not is_short_title_cont:
            return True
    if _is_completed_caption(prev):
        return True
    return False


def _is_drop_cap_merge(result_lines: list[str], curr: str) -> bool:
    """Detect IEEE drop caps like 'H\\nYPERSPECTRAL' or 'I\\nN recent years' at paragraph start."""
    prev = result_lines[-1]
    if not _DROP_CAP_PREV_RE.match(prev):
        return False
    if not _DROP_CAP_NEXT_RE.match(curr):
        return False
    # Trigger only at document start, after a blank line, or immediately after a heading
    if len(result_lines) == 1:
        return True
    before_prev = result_lines[-2]
    return before_prev == "" or _is_heading_line(before_prev)


def _join_hyphen_or_dash(prev: str, curr: str) -> str | None:
    """Handle line-end hyphen (-) or en-dash (–) joining with academic-PDF awareness.

    Returns the joined line if handled, or None to fall through to normal joining.
    """
    # 1. En-dash at line end (e.g. "spatial–\nspectral") -> seamless join keeping en-dash
    if prev.endswith("\u2013"):
        return prev + curr

    if not prev.endswith("-") or prev.endswith("--"):
        return None

    # 2. Explicit DOI / URL context (e.g. "doi: 10.1109/JS-\nTARS.2018..." or "10.1016/0034-\n4257")
    if _DOI_URL_CONTEXT_RE.search(prev):
        # Strip line-wrap hyphen only between letters; preserve numeric-segment hyphens in DOIs
        if len(prev) >= 2 and prev[-2].isalpha() and curr and curr[0].isalpha():
            return prev[:-1] + curr
        return prev + curr

    # 3. Digit-hyphen compound (e.g. "L2-\nnormalized", "1-\ndimensional", "4-\nsample")
    if _DIGIT_HYPHEN_PREV_RE.search(prev) and curr and curr[0].isalnum():
        return prev + curr

    # 4. Uppercase / mixed-case right-hand side (e.g. "AVIRIS-\nCuprite", "Macro-\nF1", "RGB-\nNIR")
    # Preserve compound hyphen seamlessly instead of stripping or inserting a space.
    if _UPPER_OR_MIXED_PREV_RE.search(prev) and curr and curr[0].isupper():
        return prev + curr

    # 5. Lowercase continuation (e.g. "algo-\nrithm" vs multi-segment "support-sample-\nlevel")
    if _LOWER_HYPHEN_PREV_RE.search(prev) and curr and curr[0].islower():
        prev_token = prev.split()[-1] if prev.split() else prev
        curr_token = curr.split()[0] if curr.split() else curr
        # Multi-segment compound word: left token already has an earlier hyphen
        # (e.g. "support-sample-") or right token contains a hyphen (e.g. "learning-assisted")
        if "-" in prev_token[:-1] or "-" in curr_token:
            return prev + curr
        return prev[:-1] + curr

    return None


def _should_join_without_space(prev: str, curr: str) -> bool:
    """Return True if prev and curr should be concatenated without inserting a space."""
    if not prev or not curr:
        return True
    last_ch = prev[-1]
    first_ch = curr[0]
    if _CJK_PUNCT_RE.match(last_ch) or _CJK_PUNCT_RE.match(first_ch):
        return True
    if _CJK_CHAR_RE.match(last_ch) and _CJK_CHAR_RE.match(first_ch):
        return True
    if last_ch in "([{" or first_ch in ".,;:!?)]}":
        return True
    return False


def merge_line_breaks(text: str) -> tuple[str, int]:
    """Remove redundant hard-wrapped line breaks while preserving paragraphs and structure.

    Returns:
        (cleaned_text, merged_count)
    """
    if not text:
        return "", 0

    lines = text.split("\n")
    result_lines: list[str] = []
    merged_count = 0
    in_code_fence = False
    pending_blank = False

    for raw_line in lines:
        stripped = raw_line.strip()

        if _FENCE_LINE_RE.match(raw_line):
            if pending_blank and result_lines:
                result_lines.append("")
                pending_blank = False
            in_code_fence = not in_code_fence
            result_lines.append(raw_line)
            continue

        if in_code_fence:
            result_lines.append(raw_line)
            continue

        if not stripped:
            if result_lines:
                pending_blank = True
            continue

        clean_curr = stripped.lstrip("\u3000")

        if not result_lines:
            result_lines.append(clean_curr)
            pending_blank = False
            continue

        if pending_blank:
            result_lines.append("")
            result_lines.append(clean_curr)
            pending_blank = False
            continue

        prev = result_lines[-1]

        # Standalone caption label ("Fig. 3." / "TABLE III") merges with its caption text
        # unless the next line itself starts a new structural block
        if _STANDALONE_CAPTION_LABEL_RE.match(prev) and not (
            _STRUCTURAL_START_RE.match(clean_curr)
            or _is_letter_subsection_heading(prev, clean_curr)
        ):
            result_lines[-1] = f"{prev} {clean_curr}"
            merged_count += 1
            continue

        # IEEE drop cap ("H\nYPERSPECTRAL", "I\nN recent years")
        if _is_drop_cap_merge(result_lines, clean_curr):
            result_lines[-1] = prev + clean_curr
            merged_count += 1
            continue

        # Keep line break before structural elements or after headings / completed captions
        if (
            _STRUCTURAL_START_RE.match(clean_curr)
            or _is_letter_subsection_heading(prev, clean_curr)
            or _should_keep_break_after_prev(prev, clean_curr)
        ):
            result_lines.append(clean_curr)
            continue

        # Hyphen / en-dash aware joining
        joined = _join_hyphen_or_dash(prev, clean_curr)
        if joined is not None:
            result_lines[-1] = joined
            merged_count += 1
            continue

        if _should_join_without_space(prev, clean_curr):
            result_lines[-1] = prev + clean_curr
        else:
            result_lines[-1] = f"{prev} {clean_curr}"
        merged_count += 1

    return "\n".join(result_lines), merged_count


def strip_markdown(text: str) -> tuple[str, int]:
    """Remove Markdown formatting symbols while preserving readable plain text and structure.

    Protects fenced code block interiors, inline code contents, URLs, snake_case identifiers,
    and CLI flags like ``--strict``.

    Returns:
        (cleaned_text, stripped_count)
    """
    if not text:
        return "", 0

    lines = text.split("\n")
    out_lines: list[str] = []
    stripped_count = 0
    in_fence = False
    fence_char = ""
    fence_len = 0

    for line in lines:
        fence_match = _FENCE_LINE_RE.match(line)
        if not in_fence and fence_match:
            marker = fence_match.group(1)
            in_fence = True
            fence_char = marker[0]
            fence_len = len(marker)
            stripped_count += 1
            continue

        if in_fence:
            if (
                fence_match
                and fence_match.group(1)[0] == fence_char
                and len(fence_match.group(1)) >= fence_len
                and not fence_match.group(2).strip()
            ):
                in_fence = False
                stripped_count += 1
                continue
            # Preserve code block contents and indentation verbatim
            out_lines.append(line)
            continue

        # Drop orphan empty bullet lines (e.g., "-" or "  * " from nested list copy)
        if _ORPHAN_BULLET_RE.match(line.strip()):
            stripped_count += 1
            continue

        # Drop pure horizontal rules ("---", "***", "___")
        if _MD_HR_RE.match(line):
            stripped_count += 1
            continue

        cleaned_line, line_changes = _strip_markdown_line(line)
        stripped_count += line_changes
        out_lines.append(cleaned_line)

    result = "\n".join(out_lines)
    # Collapse 3+ consecutive newlines down to 2 newlines
    result = re.sub(r"\n{3,}", "\n\n", result).strip("\n")
    return result, stripped_count


def _strip_markdown_line(line: str) -> tuple[str, int]:
    """Strip block prefixes and inline Markdown syntax from a single non-code line."""
    changes = 0
    placeholders: list[str] = []

    def _stash(value: str) -> str:
        idx = len(placeholders)
        placeholders.append(value)
        return f"\x00MDPH{idx}\x00"

    # 1. Strip block-level prefixes (blockquote -> heading / unordered list)
    line, n = _MD_BLOCKQUOTE_RE.subn("", line)
    changes += n

    line, n = _MD_HEADING_PREFIX_RE.subn("", line)
    if n:
        changes += n
        line = _MD_HEADING_TRAILING_RE.sub("", line)
    else:
        line, n = _MD_UNORDERED_LIST_RE.subn("", line)
        changes += n

    # 2. Extract inline code spans (strip outer backticks, protect inner text from formatting)
    def _replace_inline_code(match: re.Match[str]) -> str:
        nonlocal changes
        changes += 1
        return _stash(match.group(2))

    line = _MD_INLINE_CODE_RE.sub(_replace_inline_code, line)

    # 3. Stash Markdown backslash escapes BEFORE links/italic/bold so \*text\* stays literal *text*
    def _replace_escape(match: re.Match[str]) -> str:
        nonlocal changes
        changes += 1
        return _stash(match.group(1))

    line = _MD_ESCAPE_RE.sub(_replace_escape, line)

    # 4. Unwrap images and links before protecting remaining raw URLs
    line, n = _MD_IMAGE_RE.subn(r"\1", line)
    changes += n
    line, n = _MD_LINK_RE.subn(r"\1", line)
    changes += n

    # 5. Protect raw URLs so underscores inside URLs are never stripped
    line = _MD_RAW_URL_RE.sub(lambda m: _stash(m.group(0)), line)

    # 6. Strip bold-italic, bold, strikethrough, and italic (order: longest delimiter first)
    for pattern in (
        _MD_BOLD_ITALIC_STAR_RE,
        _MD_BOLD_STAR_RE,
        _MD_BOLD_UNDER_RE,
        _MD_STRIKE_RE,
        _MD_ITALIC_STAR_RE,
        _MD_ITALIC_UNDER_RE,
    ):
        line, n = pattern.subn(r"\1", line)
        changes += n

    # 7. Restore stashed inline code contents, unescaped literals, & URLs
    for idx, val in enumerate(placeholders):
        line = line.replace(f"\x00MDPH{idx}\x00", val)

    return line, changes


def _apply_spacing_to_segment(segment: str) -> tuple[str, int]:
    changes = 0
    segment, n1 = _CJK_BEFORE_LATIN_RE.subn(r"\1 \2", segment)
    segment, n2 = _LATIN_BEFORE_CJK_RE.subn(r"\1 \2", segment)
    changes += n1 + n2

    lines: list[str] = []
    for line in segment.split("\n"):
        collapsed, n3 = _MULTI_INNER_SPACE_RE.subn(" ", line)
        changes += n3
        lines.append(collapsed)
    return "\n".join(lines), changes


def fix_cjk_latin_spacing(text: str) -> tuple[str, int]:
    """Insert a clean single space between CJK characters and Latin/numeric tokens.

    Protects code blocks, inline code spans, and URLs from modification.

    Returns:
        (cleaned_text, fix_count)
    """
    if not text:
        return "", 0

    parts = _PROTECTED_SPAN_RE.split(text)
    total_changes = 0
    rebuilt: list[str] = []

    for idx, part in enumerate(parts):
        if not part:
            continue
        if idx % 2 == 1:
            rebuilt.append(part)
        else:
            fixed, count = _apply_spacing_to_segment(part)
            total_changes += count
            rebuilt.append(fixed)

    return "".join(rebuilt), total_changes
