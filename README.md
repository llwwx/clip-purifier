# Clip Purifier

[![CI](https://github.com/llwwx/clip-purifier/actions/workflows/ci.yml/badge.svg)](https://github.com/llwwx/clip-purifier/actions/workflows/ci.yml)
[![Latest Release](https://img.shields.io/github/v/release/llwwx/clip-purifier)](https://github.com/llwwx/clip-purifier/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg)](https://www.python.org/)

**English** | [简体中文](README.zh-CN.md)

A lightweight, hotkey-triggered desktop clipboard purifier built with Python & PySide6. Automatically cleans messy text copied from academic PDFs, web pages, spreadsheets, or AI chats—complete with a sleek floating preview/settings window, system tray integration, and a scriptable `--cli` pipe mode.

<p align="center">
  <img src="assets/preview-window.png" alt="Clip Purifier Floating Preview Window" width="820">
</p>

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

## Installation & Quick Start

### Option 1: Prebuilt Binary
Download the latest archive for your OS from [GitHub Releases](https://github.com/llwwx/clip-purifier/releases).

### Option 2: Run from Source (Recommended: [`uv`](https://docs.astral.sh/uv/), Python 3.10+)

```bash
git clone https://github.com/llwwx/clip-purifier.git
cd clip-purifier

# Install dependencies (including dev/test/packaging tools)
uv sync --extra dev

# Launch the desktop tray app & floating preview window
uv run clip-purifier

# Or start minimized directly to the system tray
uv run clip-purifier --minimized
```

Or with standard `pip`:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
clip-purifier
```

### CLI Pipe Mode (`--cli`)

<p align="center">
  <img src="assets/terminal-demo.svg" alt="Clip Purifier CLI Demo" width="820">
</p>

```bash
# Clean PDF/web text from stdin
echo "使用Python3.12开发" | uv run clip-purifier --cli

# Strip Markdown formatting from AI output
printf "### 1. Summary\n- **Run** \`reprokit --strict\` on \`test_rules.py\`\n" | uv run clip-purifier --cli --strip-markdown

# Convert a copied table to RFC 4180 CSV
printf "Method\tOA\nBaseline\t88.4%%\nOurs\t96.4%%\n" | uv run clip-purifier --cli --table-format csv
```

## Development & Packaging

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

## License

Released under the [MIT License](LICENSE).
