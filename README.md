<div align="center">

<img src="assets/banner.svg" width="960" alt="Clip Purifier · Keep the rows when you paste">

**Clean copied PDF text and turn pasted tables into Markdown or CSV.**

<img src="assets/badges.svg" height="22" alt="Clip Purifier 0.1.0 · Python · PySide6 Essentials + pynput¹ · Ruff">

**English** · [简体中文](README.zh-CN.md) · [CI](https://github.com/llwwx/clip-purifier/actions/workflows/ci.yml) · [License](LICENSE)

[Why Clip Purifier?](#why-clip-purifier) · [Quick start](#quick-start) · [Reading the result](#reading-the-result) · [Input, output and exit codes](#input-output-and-exit-codes) · [Release checks](#release-checks)

</div>

## Why Clip Purifier?

A line wrap splits one sentence in two. Markdown markers end up in a word processor. A global whitespace replacement destroys the tabs between table cells. Keep tabular input separate from prose, then inspect the result before replacing your clipboard.

<p align="center">
  <img src="assets/concept.svg" width="960" alt="One clipboard, two different cleanup rules">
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
  <img src="assets/demo.svg" width="960" alt="UTF-8 standard input · two examples">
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

![Desktop preview](assets/preview-window.png)

## Input, output and exit codes

| Item | Contract |
| --- | --- |
| `--cli` | Read UTF-8 stdin and write cleaned text to stdout without opening Qt. |
| `--table-format` | Choose `markdown`, `csv` or `none`. The default is `markdown`. |
| `--keep-line-breaks` / `--no-cjk-spacing` | Preserve line boundaries or suppress inserted spaces. |

`0` successful conversion, including empty stdin · `2` invalid command-line option.

Selected `CleanResult` fields as JSON. The CLI itself writes text.

```json
{"changed": true, "is_table": true, "table_rows": 3, "table_cols": 2}
```

## Key Features

- **Academic & Double-Column PDF Cleanup**:
  - Smartly unwraps hard line breaks while preserving blank-line paragraphs, headings (Markdown, IEEE Roman `I. INTRODUCTION`, lettered subsections `A. ...` without breaking wrapped author initials like `by\nJ. Smith`), figure/table captions (`Fig. 3.` / `TABLE III`), numbered references (`[11]`), lists, and code fences.
  - Expands PDF typographic ligatures (`ﬁ`/`ﬂ`/`ﬀ`), strips zero-width/invisible characters, fixes IEEE drop caps (`H\nYPERSPECTRAL`, `I\nN recent years`), and handles cross-line hyphens/en-dashes accurately (joins split words & DOI letter breaks like `10.1109/JS-\nTARS`, while preserving compound acronyms `RGB-NIR`, `AVIRIS-Cuprite`, `L2-normalized`, `spatial–spectral`, and multi-segment compounds).
  - Fixes CJK–Latin/numeric spacing (e.g., `使用Python3.12开发` → `使用 Python3.12 开发`) while protecting inline code, fenced code blocks, and URLs.
- **Web & Academic Tables → Markdown / RFC 4180 CSV**:
  - Reads clipboard **HTML tables** first (browsers, Notion, Word, Excel, Feishu/Lark, supporting `colspan` & `rowspan` while ignoring tiny sidebar tables embedded in long articles).
  - Detects **TSV**, **multi-space aligned PDF tables**, **Markdown pipe tables**, and **single-space academic numeric tables** (treating `0.7444 ± 0.0102` as a single numeric cell and supporting `-` / `—` / `N/A` placeholders).
  - Automatically peels drag-selected table captions (`TABLE V`) and footnotes (`Note: ...`): Markdown mode keeps cleaned context around the table, while CSV mode outputs pure RFC 4180 rows ready to paste straight into Excel.
- **Optional Strip Markdown (`strip_markdown`)**:
  - Converts Markdown copied from AI chats or note apps into clean plain text (removes `###`, `**bold**`, `*italic*`, `` `code` ``, code fence wrappers, `> ` quotes, links/images, horizontal rules, orphan empty list lines, and unordered list bullets) while preserving fenced code interiors, `snake_case`, `--strict`, `reprokit-check`, `UTF-8`, and URLs.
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

The text & table purification core is 100% pure Python with zero third-party dependencies. OS-specific features (global hotkeys, autostart) are decoupled behind thin adapters, and GitHub Actions tests and builds all three platforms automatically:

| Platform | Support Tier | Global Hotkey Backend | Notes |
| --- | --- | --- | --- |
| **Windows 10/11** | First-class (locally verified + single-file `.exe`) | Native Win32 `RegisterHotKey` (`ctypes`, zero hook lag) | Recommended platform; full manual & packaged `.exe` verification |
| **Linux (X11)** | Beta (CI-tested & auto-built) | `pynput` | Wayland restricts global hotkeys by design; tray/window and `--cli` work normally |
| **macOS** | Beta (CI-tested & auto-built) | `pynput` | Grant Accessibility permission on first global hotkey use |

### CLI Pipe Mode (`--cli`)

```bash
# Clean PDF/web text from stdin
echo "使用Python3.12开发" | python -m clip_purifier --cli

# Strip Markdown formatting from AI output
printf "### 1. Summary\n- **Run** \`reprokit --strict\` on \`test_rules.py\`\n" | python -m clip_purifier --cli --strip-markdown

# Convert a copied table to RFC 4180 CSV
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
