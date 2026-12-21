# Clip Purifier

**Clean copied PDF text, tables and AI Markdown without manual reformatting.**

[![CI](https://github.com/llwwx/clip-purifier/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/llwwx/clip-purifier/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/License-MIT-238636)](LICENSE)
[![Runtime](https://img.shields.io/badge/Runtime-local-0A7E8C)](pyproject.toml)

**English** · [简体中文](README.zh-CN.md)

[![Release](https://img.shields.io/github/v/release/llwwx/clip-purifier)](https://github.com/llwwx/clip-purifier/releases)

A local desktop tool for clipboard cleanup. Use global shortcuts for instant normalization or inspect a live preview before copying; convert tables to Markdown or CSV and optionally strip Markdown formatting. PySide6 desktop UI and local text processing.

- `Ctrl+Alt+C`: clean clipboard in place.
- `Ctrl+Alt+P`: inspect before/after preview and choose output format.
- CLI: clean piped text for scripts and research workflows.

<p align="center"><img src="assets/preview-window.png" alt="Clip Purifier before/after preview" width="820"></p>
## Download or install from source

Choose the matching OS build in [GitHub Releases](https://github.com/llwwx/clip-purifier/releases), or install in a Python 3.10+ virtual environment:

~~~bash
git clone https://github.com/llwwx/clip-purifier.git
cd clip-purifier
python -m pip install .
~~~

~~~bash
python -m clip_purifier
~~~
Verify the core cleanup without a desktop session:

~~~bash
python -c "print('使用Python3.12开发')" | python -m clip_purifier --cli
~~~

~~~text
使用 Python3.12 开发
~~~
Actual output above. Use the module invocation for piping on Windows; the GUI script may not have a console. See platform notes for global hotkeys on macOS/Linux.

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

<p align="center">
  <img src="assets/terminal-demo.svg" alt="Clip Purifier CLI Demo" width="820">
</p>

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
