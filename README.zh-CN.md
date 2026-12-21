# Clip Purifier · 剪贴板格式净化器

**把 PDF、网页和 AI 对话中的碎片文本变成可直接使用的干净内容。**

[![CI](https://github.com/llwwx/clip-purifier/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/llwwx/clip-purifier/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/License-MIT-238636)](LICENSE)
[![Runtime](https://img.shields.io/badge/Runtime-local-0A7E8C)](pyproject.toml)

[English](README.md) · **简体中文**

[![Release](https://img.shields.io/github/v/release/llwwx/clip-purifier)](https://github.com/llwwx/clip-purifier/releases)

本地桌面工具：按快捷键立即清洗当前剪贴板，先预览再复制；也能批量转换 Markdown 或 CSV。桌面端采用 PySide6，核心文本清洗无需外部服务。

- `Ctrl+Alt+C`：静默净化并写回剪贴板。
- `Ctrl+Alt+P`：打开左右分栏预览，选择规则与输出格式。
- 命令行：纯文本管道，适合脚本与科研数据整理。

<p align="center"><img src="assets/preview-window.png" alt="Clip Purifier before/after preview" width="820"></p>
## 下载或源码运行

从 [GitHub Releases](https://github.com/llwwx/clip-purifier/releases) 选择对应系统构建产物，或在 Python 3.10+ 虚拟环境安装：

~~~bash
git clone https://github.com/llwwx/clip-purifier.git
cd clip-purifier
python -m pip install .
~~~

~~~bash
python -m clip_purifier
~~~
无需图形界面也可以验证清洗效果：

~~~bash
python -c "print('使用Python3.12开发')" | python -m clip_purifier --cli
~~~

~~~text
使用 Python3.12 开发
~~~
实际运行结果如上。使用 Windows 时建议通过 `python -m clip_purifier --cli` 启动管道模式，macOS/Linux 全局快捷键权限见下文。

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

### CLI 管道模式（`--cli`）

<p align="center">
  <img src="assets/terminal-demo.svg" alt="Clip Purifier CLI 管道模式演示" width="820">
</p>

```bash
# 基础净化（修复断行与中英文空格）
echo "使用Python3.12开发" | python -m clip_purifier --cli

# 去除 AI 对话复制的 Markdown 符号
printf "### 1. 检查步骤\n- **执行**：运行 \`reprokit --strict\` 检查 \`test_rules.py\`\n" | python -m clip_purifier --cli --strip-markdown

# 表格转 RFC 4180 CSV
printf "Method\tOA\nBaseline\t88.4%%\nOurs\t96.4%%\n" | python -m clip_purifier --cli --table-format csv
```

## 开发测试与本地打包

使用 `python -m pip install ".[dev]"` 安装开发依赖，或安装 uv 后执行下列指令。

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


## 边界与排查

规则可能误判特殊排版；重要公式、参考文献和数据表请先预览。若全局快捷键占用，在设置中更换；Wayland 下请使用托盘、预览或 CLI。程序处理剪贴板数据，应避免在问题报告中粘贴敏感内容。

## 贡献

反馈净化问题时附最小合成输入与预期/实际输出。新增规则应覆盖普通文本与保护性边界回归测试。

[提交问题](https://github.com/llwwx/clip-purifier/issues) · [MIT 许可证](LICENSE)
