# Clip Purifier（剪贴板格式净化器）

[![CI](https://github.com/llwwx/clip-purifier/actions/workflows/ci.yml/badge.svg)](https://github.com/llwwx/clip-purifier/actions/workflows/ci.yml)
[![Latest Release](https://img.shields.io/github/v/release/llwwx/clip-purifier)](https://github.com/llwwx/clip-purifier/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg)](https://www.python.org/)

[English](README.md) | **简体中文**

一款轻量、开源、支持全局快捷键触发的桌面剪贴板格式净化工具（基于 Python + PySide6-Essentials）。自动清洗从学术 PDF、网页、电子表格或 AI 对话中复制过来的乱码与格式错乱文本，内置轻量**预览 / 设置浮窗**、系统托盘常驻与 `--cli` 管道模式。

<p align="center">
  <img src="assets/preview-window.png" alt="Clip Purifier 净化预览浮窗对比效果" width="820">
</p>

## 核心功能

- **学术 PDF / 双栏论文一键净化**：
  - 智能合并硬回车断行，同时保护空行段落、Markdown 标题、IEEE 罗马数字节标题（`I. INTRODUCTION`）、字母小节标题（`A. ...`，并防误伤正文中折行的英文人名缩写如 `by\nJ. Smith`）、图表标题（`Fig. 3.` / `TABLE III` 自动与图注正文合并）、参考文献编号（`[11]`）、列表与代码块。
  - 自动展开 PDF 连字（`ﬁ`/`ﬂ`/`ﬀ`）、清理零宽/不可见字符、修复首字下沉（`H\nYPERSPECTRAL`、`I\nN recent years`）、精准区分跨行连字符与 En-dash（仅在明确 DOI/URL 上下文去连字符拼接如 `10.1109/JS-\nTARS`；无损保留 `RGB-NIR`、`AVIRIS-Cuprite`、`L2-normalized`、`spatial–spectral` 与多段复合词）。
  - 自动修复中英文与数字间距（如 `使用Python3.12开发` → `使用 Python3.12 开发`），并保护行内代码、代码块与 URL 不受影响。
- **网页与学术表格 → 标准 Markdown / RFC 4180 CSV**：
  - 优先读取剪贴板中的 **HTML 表格**（浏览器、Notion、飞书、Excel、Word，完整支持 `colspan` / `rowspan`，并过滤长文夹带的边栏小表）。
  - 自动兼容 **TSV（制表符分隔）**、**PDF 多空格对齐表格**、**Markdown 管道表**，以及 **单空格学术数值表**（将 `0.7444 ± 0.0102` 视作单一数值单元，兼容 `-` / `—` / `N/A` 占位符，显式排除 `[1]` 参考文献）。
  - 智能剥离拖选表格时带入的表题（`TABLE V`）与脚注（`Note: ...`）：Markdown 模式自动在表上下保留清洗后的表题/脚注；CSV 模式仅输出纯净 RFC 4180 表体，可直接粘贴进 Excel。
- **可选「去除 Markdown 符号」（`strip_markdown`）**：
  - 一键将从 AI 对话或笔记软件复制的 Markdown（`###`、`**粗体**`、`*斜体*`、`` `行内代码` ``、围栏代码块外壳、`> ` 引用、链接/图片、分隔线、孤立空列表行与无序列表前缀）转为整洁纯文本。
  - 完整保护代码块内部缩进与内容、`snake_case` 变量/文件名（如 `test_rules.py`）、`--strict`、`reprokit-check`、`UTF-8` 与 URL；且在断行合并之后执行，不影响标题与列表换行，也不会误伤表格生成的 Markdown。
- **轻量预览与设置浮窗 + 系统托盘**：
  - 左右分栏实时对比清洗前后文本，随时勾选规则与切换 `Markdown / CSV` 输出，支持窗口置顶、自定义全局快捷键与开机自启动。

## 默认快捷键

| 快捷键 | 功能 |
| --- | --- |
| `Ctrl+Alt+C` | **静默净化剪贴板**：直接清洗当前剪贴板并写回，完成后弹出托盘提示 |
| `Ctrl+Alt+P` | **净化并打开预览浮窗**：读取剪贴板并在浮窗中展示对比结果，可即时切换规则或 Markdown/CSV |
| `Ctrl+Enter`（浮窗内） | 复制净化结果并隐藏浮窗 |
| `Esc`（浮窗内） | 隐藏浮窗到系统托盘 |

> 所有全局快捷键均可在浮窗的「设置与快捷键」标签页中随时自定义。

## 平台支持边界

核心清洗引擎为 100% 纯 Python 零第三方依赖实现，系统能力（全局快捷键、开机自启）已分层解耦，并配置了 GitHub Actions 三端自动测试与发版构建：

| 平台 | 支持级别 | 全局快捷键实现 | 说明 |
| --- | --- | --- | --- |
| **Windows 10/11** | 一等公民（本地完整验证 + 单文件 `.exe`） | 原生 Win32 `RegisterHotKey`（`ctypes`，无钩子延迟） | 推荐平台，已完成本地功能、回归测试与 `.exe` 打包验证 |
| **Linux (X11)** | Beta（GitHub Actions CI 自动测试与构建） | `pynput` | Wayland 受桌面安全策略限制，推荐使用托盘/浮窗或 `--cli` |
| **macOS** | Beta（GitHub Actions CI 自动测试与构建） | `pynput` | 首次使用全局快捷键需在「系统设置 → 隐私与安全性 → 辅助功能」授权 |

## 安装与快速开始

### 方式一：下载预编译可执行程序
前往 [GitHub Releases](https://github.com/llwwx/clip-purifier/releases) 下载对应系统的构建产物（Windows 单文件 `.exe` 开箱即用）。

### 方式二：源码运行（推荐 [`uv`](https://docs.astral.sh/uv/)，Python 3.10+）

```bash
git clone https://github.com/llwwx/clip-purifier.git
cd clip-purifier

# 同步依赖（含测试与打包工具）
uv sync --extra dev

# 启动桌面应用（系统托盘 + 预览浮窗）
uv run clip-purifier

# 静默启动到系统托盘
uv run clip-purifier --minimized
```

也可以使用标准 `pip`：

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
clip-purifier
```

### CLI 管道模式（`--cli`）

<p align="center">
  <img src="assets/terminal-demo.svg" alt="Clip Purifier CLI 管道模式演示" width="820">
</p>

```bash
# 基础净化（修复断行与中英文空格）
echo "使用Python3.12开发" | uv run clip-purifier --cli

# 去除 AI 对话复制的 Markdown 符号
printf "### 1. 检查步骤\n- **执行**：运行 \`reprokit --strict\` 检查 \`test_rules.py\`\n" | uv run clip-purifier --cli --strip-markdown

# 表格转 RFC 4180 CSV
printf "Method\tOA\nBaseline\t88.4%%\nOurs\t96.4%%\n" | uv run clip-purifier --cli --table-format csv
```

## 开发测试与本地打包

```bash
# 代码规范检查与全量测试（含无头 PySide6 浮窗测试）
uv run ruff check src tests
QT_QPA_PLATFORM=offscreen uv run pytest -v

# Windows 本地打包单文件 .exe（产物位于 dist/clip-purifier.exe）
uv run pyinstaller --noconfirm --clean --onefile --windowed \
  --name clip-purifier --paths src --hidden-import clip_purifier.ui.app \
  src/clip_purifier/__main__.py
```

推送形如 `v0.1.0` 的 Git 标签后，[release.yml](.github/workflows/release.yml) 会自动构建 Windows / Linux / macOS 三端产物并发布至 GitHub Release。

## 开源协议

本项目基于 [MIT License](LICENSE) 开源。
