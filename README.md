<h1 align="center">Clip Purifier</h1>

<p align="center"><strong>Clean copied text and inspect table cells before you paste.</strong></p>

<div align="center">

**English** · [简体中文](README.zh-CN.md) · [CI](https://github.com/llwwx/clip-purifier/actions/workflows/ci.yml) · [License](LICENSE)

</div>

<p align="center"><img src="assets/banner.svg" alt="The quoted note fast, stable stays in one column of a three-column table." width="960"></p>

**One-minute conversion** · Convert a spreadsheet to Markdown while keeping a quoted comma and a multiline note inside their cells. From a checkout with Python 3.10+, run the [sample CSV](examples/quoted.csv) through Bash.

```bash
python -m pip install .
python -m clip_purifier --cli --table-input csv < examples/quoted.csv
```

```text
| Method | Note | Score |
| --- | --- | --- |
| A\|B | fast, stable | 0.94 |
| Baseline | line one line two | 0.87 |
```

On PowerShell use `Get-Content -Raw examples/quoted.csv | python -m clip_purifier --cli --table-input csv`. Both examples use stdin and leave the clipboard alone. Whitespace inside a cell becomes a single space.

**Check the cells before copying.** In the desktop window, paste the CSV and choose **CSV 输入** above it. Pick a table format above the result. Select **表格预览** (grid) to inspect the cells, then **返回文本** (text) to edit. **复制结果** (copy) always copies the full output text, including any retained Markdown notes. Manual edits update the count and hide the grid until the next conversion. This preview adds four synthetic rows to the sample.

![Offscreen Qt window showing seven rows, quoted commas, a multiline note and an empty score](assets/preview-grid.png)

<p align="center"><img src="assets/badges.svg" width="820" alt="Clip Purifier 0.1.0 · Python · PySide6 Essentials + pynput¹ · Ruff"></p>

[Why Clip Purifier?](#why-clip-purifier) · [Quick start](#quick-start) · [Reading the result](#reading-the-result) · [Input, output and exit codes](#input-output-and-exit-codes) · [Release checks](#release-checks)

## Why Clip Purifier?

A line wrap splits one sentence in two. Markdown markers end up in a word processor. A global whitespace replacement destroys the tabs between table cells. Keep tabular input separate from prose, then inspect the result before replacing your clipboard.

<p align="center">
  <img src="assets/concept.svg" width="960" alt="The preview keeps A|B in one cell and the copied Markdown escapes the vertical bar.">
</p>

## Quick start

Choose the matching OS build in [GitHub Releases](https://github.com/llwwx/clip-purifier/releases), or install in a Python 3.10+ virtual environment:

```bash
git clone https://github.com/llwwx/clip-purifier.git
cd clip-purifier
python -m pip install .
```

```bash
python -m clip_purifier
```
Verify the core cleanup without a desktop session:

```bash
python -c "print('使用Python3.12开发')" | python -m clip_purifier --cli
```

```text
使用 Python3.12 开发
```
Actual output above. Use the module invocation for piping on Windows; the GUI script may not have a console. See platform notes for global hotkeys on macOS/Linux.

<p align="center">
  <img src="assets/demo.svg" width="960" alt="TSV becomes CSV and Markdown prose becomes clean Chinese and English text.">
</p>

¹ The non-Windows hotkey backend uses `pynput`. The two CLI examples take the TSV below and `**使用Python3.12开发**` on standard input. They leave your clipboard alone.

## Reading the result

The table detector sees three rows including the header. CSV serialization quotes cells when necessary. For prose, disable spacing or line joining when literal layout matters.

```python
from clip_purifier.core.cleaner import CleanOptions, purify

tsv = "Method\tOA\nBaseline\t88.4%\nOurs\t96.4%\n"
result = purify(tsv, options=CleanOptions(table_format="csv"))
assert result.is_table and (result.table_rows, result.table_cols) == (3, 2)
assert result.text.splitlines()[-1] == "Ours,96.4%"
```

After installing the package, this command can gate a CI job.

```bash
python -m pytest tests/test_cleaner.py tests/test_stdin.py
```

![CSV preview with quoted fields and escaped pipes](assets/preview-window.png)

The offscreen Qt preview uses synthetic records, including the three rows from [quoted.csv](examples/quoted.csv).

## Input, output and exit codes

| Item | Contract |
| --- | --- |
| `--cli` | Read UTF-8 stdin and write cleaned text to stdout without opening Qt. |
| `--table-input` | Use `auto` (default), `csv` or `tsv`. Explicit input reads quoted records from plain text. |
| `--table-format` | Choose `markdown`, `csv` or `none`. The default is `markdown`. |
| `--keep-line-breaks` / `--no-cjk-spacing` | Preserve line boundaries or suppress inserted spaces. |

`0` successful conversion, including empty stdin in auto mode · `2` invalid options or malformed explicit table input.

Selected `CleanResult` fields as JSON. The CLI itself writes text.

```json
{"changed": true, "is_table": true, "table_rows": 3, "table_cols": 2}
```

## Read quoted spreadsheet cells

In the preview, load or paste text, then choose **CSV 输入** or **TSV 输入** above the left pane. The choice affects this preview only. Reading the clipboard again restores automatic detection. An invalid selection clears the output and disables copying until corrected. Silent hotkeys keep using automatic detection.

Explicit mode reads plain text even if an HTML table is also present. It requires at least two rows and two columns with consistent widths. A quoted line break or tab stays within its cell and is normalized to a space. Empty fields stay in place. Choose Markdown or CSV output. Use auto mode for prose, captions and footnotes.

CSV and TSV follow Python's `csv.reader(..., strict=True)` rules. A double quote opens a quoted field only as its first character. That field must close. Write `""` for a literal double quote inside it. A double quote later in an unquoted field is ordinary text. With the header `a,b`, the row `x",y` gives the cells `x"` and `y`. If the file ends with the row `"x,y`, the opening quote is unclosed and the CLI exits `2`.

```python
from clip_purifier.core import CleanOptions, purify, read_delimited_table

result = purify('Key,Note\nA,"fast, stable"', options=CleanOptions(table_input="csv"))
assert result.table_cols == 2
assert result.text.endswith("| A | fast, stable |")
assert read_delimited_table('a,b\nx",y', "csv").rows[1] == ['x"', "y"]
```

CSV output applies text cleanup and quoting. Review formulas and significant spacing before importing into a spreadsheet. The Markdown reader understands the escaped pipes generated by the exporter.

## Key Features

- **Academic & Double-Column PDF Cleanup**:
  - Smartly unwraps hard line breaks while preserving blank-line paragraphs, headings (Markdown, IEEE Roman `I. INTRODUCTION`, lettered subsections `A. ...` without breaking wrapped author initials like `by\nJ. Smith`), figure/table captions (joining `Fig. 3.` / `TABLE III` to the caption text), numbered references (`[11]`), lists, and code fences.
  - Expands PDF typographic ligatures (`ﬁ`/`ﬂ`/`ﬀ`), strips zero-width/invisible characters, fixes IEEE drop caps (`H\nYPERSPECTRAL`, `I\nN recent years`), and joins split words like `algo-\nrithms`. In a DOI or URL, a line-end hyphen between letters is removed (`10.1109/JS-\nTARS`), while numeric segments retain it (`10.1016/0034-\n4257`). The rules preserve forms such as `RGB-NIR`, `AVIRIS-Cuprite`, `L2-normalized`, `spatial–spectral` and multi-segment compounds.
  - Fixes CJK–Latin/numeric spacing (e.g., `使用Python3.12开发` → `使用 Python3.12 开发`) while protecting inline code, fenced code blocks, and URLs.
- **Web & Academic Tables → Markdown / CSV**:
  - Reads clipboard **HTML tables** first (browsers, Notion, Word, Excel, Feishu/Lark, supporting `colspan` & `rowspan` while ignoring tiny sidebar tables embedded in long articles).
  - Detects **TSV**, **multi-space aligned PDF tables**, **Markdown pipe tables**, and **single-space academic numeric tables** (treating `0.7444 ± 0.0102` as a single numeric cell and supporting `-` / `—` / `N/A` placeholders). Numbered references such as `[1]` are excluded from numeric table detection.
  - Automatically peels drag-selected table captions (`TABLE V`) and footnotes (`Note: ...`): Markdown mode keeps cleaned context around the table, while CSV mode returns just the table rows. The Python exporter uses `\n` as its row separator.
- **Optional Strip Markdown (`strip_markdown`)**:
  - Converts Markdown copied from AI chats or note apps into clean plain text (removes `###`, `**bold**`, `*italic*`, `` `code` ``, code fence wrappers, `> ` quotes, links/images, horizontal rules, orphan empty list lines, and unordered list bullets) while preserving fenced code interiors, `snake_case` filenames like `test_rules.py`, `--strict`, `reprokit-check`, `UTF-8`, and URLs.
  - Runs *after* line-break merging so heading and list line boundaries stay intact, and never strips freshly generated Markdown tables.
- **Lightweight Floating Preview & System Tray**:
  - Real-time side-by-side before/after preview with live rule checkboxes, one-click `Markdown / CSV` switching, always-on-top pin, customizable global hotkeys, and launch-at-login support.

## Default Shortcuts

| Shortcut | Action |
| --- | --- |
| `Ctrl+Alt+C` | **Silent Purify**: clean the current clipboard in place and show a tray notification |
| `Ctrl+Alt+P` | **Purify & Preview**: load clipboard into the floating window for live inspection / format switching |
| `Ctrl+Enter` *(in window)* | Copy purified result and hide the floating window |
| `Esc` *(in window)* | Hide floating window to the system tray |

> Global shortcuts can be customized anytime in the **Settings** tab.

## Platform Support

The text and table engine uses the standard library. The CI matrix exercises CLI conversions and the Qt preview offscreen. Global shortcuts, system tray integration and login settings depend on your desktop session. Desktop binaries follow a separate release workflow.

| Platform | Global hotkey backend | Notes |
| --- | --- | --- |
| **Windows 10/11** | Win32 `RegisterHotKey` via `ctypes` | Use `python -m clip_purifier --cli` for pipes. The desktop launcher may have no console. |
| **Linux (X11)** | `pynput` | If Wayland restricts global hotkeys, use the preview or CLI. |
| **macOS** | `pynput` | Global hotkeys may need Accessibility permission. |

### CLI Pipe Mode (`--cli`)

```bash
# Clean PDF/web text from stdin
echo "使用Python3.12开发" | python -m clip_purifier --cli

# Strip Markdown formatting from AI output
printf "### 1. Summary\n- **Run** \`reprokit --strict\` on \`test_rules.py\`\n" | python -m clip_purifier --cli --strip-markdown

# Convert a copied table to CSV
printf "Method\tOA\nBaseline\t88.4%%\nOurs\t96.4%%\n" | python -m clip_purifier --cli --table-format csv
```

## Development & Packaging

Install development extras with `python -m pip install ".[dev]"`; alternatively use the commands below after installing uv.

```bash
# Lint & unit tests (including headless PySide6 floating-window smoke test)
uv run ruff check src tests
QT_QPA_PLATFORM=offscreen uv run pytest -v

# Build a single-file Windows executable locally (dist/clip-purifier.exe)
uv run pyinstaller --noconfirm --clean --onefile --windowed \
  --name clip-purifier --paths src --hidden-import clip_purifier.ui.app \
  src/clip_purifier/__main__.py
```

Pushing a version tag (e.g. `v0.1.0`) triggers [release.yml](.github/workflows/release.yml) to build Windows, Linux, and macOS artifacts and publish a GitHub Release automatically.

## Scope & troubleshooting

Heuristic cleanup can misread unusual formatting; preview formulas, citations and tables before replacing important text. Change conflicting shortcuts in Settings; on Wayland use tray, preview or CLI. Never include private clipboard content in an issue.

## Contributing

Provide minimal synthetic input, expected output and actual output. Add regression cases covering both ordinary text and protected formatting when changing a cleaning rule.

[Report an issue](https://github.com/llwwx/clip-purifier/issues) · [MIT License](LICENSE)

## Release checks

Run from a fresh checkout in an isolated environment. See the [workflow](.github/workflows/ci.yml) for the full platform matrix.

Set `QT_QPA_PLATFORM=offscreen` in headless environments.

```bash
python -m pip install ".[dev]" build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m pytest -v
python -m build
python tools/check_release.py dist
```

## License

[MIT](LICENSE)
