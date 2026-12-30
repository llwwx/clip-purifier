<h1 align="center">Clip Purifier</h1>

<p align="center"><strong>清理复制的文本，粘贴前逐格核对表格。</strong></p>

<div align="center">

[English](README.md) · **简体中文** · [CI](https://github.com/llwwx/clip-purifier/actions/workflows/ci.yml) · [许可](LICENSE)

</div>

<p align="center"><img src="assets/banner.zh-CN.svg" alt="带引号的 fast, stable 完整保留在三列表格的备注列。" width="960"></p>

**一分钟转换电子表格** · 把导出的 CSV 转成 Markdown，让引号内的逗号和跨行备注保留在原单元格中。以下在仓库根目录用 Python 3.10+ 和 Bash 运行[示例 CSV](examples/quoted.csv)。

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

PowerShell 可用 `Get-Content -Raw examples/quoted.csv | python -m clip_purifier --cli --table-input csv`。两种写法均使用标准输入，不读写剪贴板。单元格内连续空白会合并为一个空格。

**复制前先核对单元格。** 在桌面浮窗中粘贴 CSV，在原文上方选择 **CSV 输入**，在结果上方选择表格输出格式。点 **表格预览** 逐格检查，点 **返回文本** 微调。**复制结果** 始终复制完整输出文本，包括 Markdown 中保留的表注。手动修改结果会更新字符数，并收起表格，直到下次转换。截图在样例基础上补了四行合成数据。

![Qt 离屏实测，七行三列中保留逗号、跨行备注和末行空分数](assets/preview-grid.png)

<p align="center"><img src="assets/badges.zh-CN.svg" width="716" alt="Clip Purifier 0.1.0 · Python · PySide6 基础包 + pynput¹ · Ruff"></p>

[为什么需要 Clip Purifier？](#为什么需要-clip-purifier) · [快速上手](#快速上手) · [解读结果](#解读结果) · [输入、输出与退出码](#输入输出与退出码) · [发布前验证](#发布前验证)

## 为什么需要 Clip Purifier？

PDF 换行可能把一句话切成两段，Markdown 标记也常被原样带进文档。若统一替换空白字符，表格中的制表符又会丢失。先区分表格和正文，再检查清理结果。

<p align="center">
  <img src="assets/concept.zh-CN.svg" width="960" alt="表格预览把 A 与 B 之间的竖线留在同一个单元格，复制的 Markdown 文本对竖线转义。">
</p>

## 快速上手

从 [GitHub Releases](https://github.com/llwwx/clip-purifier/releases) 选择对应系统构建产物，或在 Python 3.10+ 虚拟环境安装：

```bash
git clone https://github.com/llwwx/clip-purifier.git
cd clip-purifier
python -m pip install .
```

```bash
python -m clip_purifier
```
无需图形界面也可以验证清洗效果：

```bash
python -c "print('使用Python3.12开发')" | python -m clip_purifier --cli
```

```text
使用 Python3.12 开发
```
实际运行结果如上。使用 Windows 时建议通过 `python -m clip_purifier --cli` 启动管道模式，macOS/Linux 全局快捷键权限见下文。

<p align="center">
  <img src="assets/demo.zh-CN.svg" width="960" alt="TSV 转成 CSV，带 Markdown 标记的正文转成中英文间距规范的纯文本。">
</p>

¹ 非 Windows 平台的快捷键后端使用 `pynput`。两个命令分别读取下方 TSV 和 `**使用Python3.12开发**`，不会改动当前剪贴板。

## 解读结果

表格识别器在此读到含表头的三行，CSV 序列化会为必要的字段加引号。处理需保留原始版式的正文时，可关闭间距修正或断行合并。

```python
from clip_purifier.core.cleaner import CleanOptions, purify

tsv = "Method\tOA\nBaseline\t88.4%\nOurs\t96.4%\n"
result = purify(tsv, options=CleanOptions(table_format="csv"))
assert result.is_table and (result.table_rows, result.table_cols) == (3, 2)
assert result.text.splitlines()[-1] == "Ours,96.4%"
```

安装后可将这条命令加入 CI，检查示例是否通过。

```bash
python -m pytest tests/test_cleaner.py tests/test_stdin.py
```

![带引号与转义竖线的 CSV 表格预览](assets/preview-window.png)

这张 Qt 离屏截图使用合成记录，包含[示例 CSV](examples/quoted.csv) 的前三行。

## 输入、输出与退出码

| 项目 | 约束 |
| --- | --- |
| `--cli` | 从标准输入读取 UTF-8，向标准输出写清理结果，无需启动 Qt。 |
| `--table-input` | 选择 `auto`（默认）、`csv` 或 `tsv`。显式输入模式按带引号的记录读取纯文本。 |
| `--table-format` | 指定 `markdown`、`csv` 或 `none`，默认 `markdown`。 |
| `--keep-line-breaks` / `--no-cjk-spacing` | 保留原有换行或关闭中英间距修正。 |

`0` 转换成功，自动模式下空输入也视为成功 · `2` 命令行参数无效或显式指定的表格格式有误。

以 JSON 展示的部分 `CleanResult` 字段。命令行直接输出文本。

```json
{"changed": true, "is_table": true, "table_rows": 3, "table_cols": 2}
```

## 处理带引号的表格

在浮窗中读取或粘贴文本，再从左侧编辑框上方选择 **CSV 输入** 或 **TSV 输入**。该选择仅对本次预览生效。再次读取剪贴板会恢复自动识别。输入不完整时结果区会清空并暂停复制，修正后自动恢复。静默快捷键始终采用自动识别。

显式模式直接读取纯文本，即使同时存在 HTML 表格也一样。表格至少两行两列，每行列数相同。引号内的换行或制表符保留在单元格中并整理为空格。空字段保留原位置。输出可选 Markdown 或 CSV。正文、表题及脚注请使用自动识别。

CSV 和 TSV 遵循 Python 的 `csv.reader(..., strict=True)` 规则。只有字段的第一个字符是双引号时，才开始读取带引号的字段。这个字段需要闭合，内部的双引号写作 `""`。未加引号的字段中，后续出现的双引号是普通字符。以 `a,b` 为表头，数据行 `x",y` 会读成 `x"` 和 `y` 两个单元格。若文件以 `"x,y` 这一行结束，开头的引号未闭合，命令行会退出 `2`。

```python
from clip_purifier.core import CleanOptions, purify, read_delimited_table

result = purify('Key,Note\nA,"fast, stable"', options=CleanOptions(table_input="csv"))
assert result.table_cols == 2
assert result.text.endswith("| A | fast, stable |")
assert read_delimited_table('a,b\nx",y', "csv").rows[1] == ['x"', "y"]
```

输出 CSV 时会清理文本并按需加引号。导入电子表格前请复核公式及有特殊意义的空白。回读生成的 Markdown 时，会识别已转义的竖线。

## 核心功能

- **学术 PDF / 双栏论文一键净化**：
  - 智能合并硬回车断行，同时保护空行段落、Markdown 标题、IEEE 罗马数字节标题（`I. INTRODUCTION`）、字母小节标题（`A. ...`，并防误伤正文中折行的英文人名缩写如 `by\nJ. Smith`）、图表标题（`Fig. 3.` / `TABLE III` 自动与图注正文合并）、参考文献编号（`[11]`）、列表与代码块。
  - 自动展开 PDF 连字（`ﬁ`/`ﬂ`/`ﬀ`）、清理零宽/不可见字符、修复首字下沉（`H\nYPERSPECTRAL`、`I\nN recent years`），并拼接 `algo-\nrithms` 这类跨行单词。在 DOI 或 URL 中，字母间的行末连字符会去掉（`10.1109/JS-\nTARS`），数字段间的连字符则会保留（`10.1016/0034-\n4257`）。规则还会保留 `RGB-NIR`、`AVIRIS-Cuprite`、`L2-normalized`、`spatial–spectral` 与多段复合词的连接符。
  - 自动修复中英文与数字间距（如 `使用Python3.12开发` → `使用 Python3.12 开发`），并保护行内代码、代码块与 URL 不受影响。
- **网页与学术表格 → 标准 Markdown / CSV**：
  - 优先读取剪贴板中的 **HTML 表格**（浏览器、Notion、飞书、Excel、Word，完整支持 `colspan` / `rowspan`，并过滤长文夹带的边栏小表）。
  - 自动兼容 **TSV（制表符分隔）**、**PDF 多空格对齐表格**、**Markdown 管道表**，以及 **单空格学术数值表**（将 `0.7444 ± 0.0102` 视作单一数值单元，兼容 `-` / `—` / `N/A` 占位符，显式排除 `[1]` 参考文献）。
  - 智能剥离拖选表格时带入的表题（`TABLE V`）与脚注（`Note: ...`）：Markdown 模式自动在表上下保留清洗后的表题/脚注；CSV 模式仅输出表格行。Python 导出函数使用 `\n` 分隔各行。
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

文本与表格引擎仅用 Python 标准库。CI 矩阵测试 CLI 转换和 Qt 离屏预览。全局快捷键、系统托盘及登录启动功能取决于实际桌面会话。桌面程序有独立的发布构建流程。

| 平台 | 全局快捷键实现 | 说明 |
| --- | --- | --- |
| **Windows 10/11** | `ctypes` 调用 Win32 `RegisterHotKey` | 管道请用 `python -m clip_purifier --cli`，桌面程序可能没有控制台。 |
| **Linux (X11)** | `pynput` | Wayland 限制全局快捷键时，可使用浮窗或 CLI。 |
| **macOS** | `pynput` | 全局快捷键可能需要辅助功能授权。 |

### CLI 管道模式（`--cli`）

```bash
# 基础净化（修复断行与中英文空格）
echo "使用Python3.12开发" | python -m clip_purifier --cli

# 去除 AI 对话复制的 Markdown 符号
printf "### 1. 检查步骤\n- **执行**：运行 \`reprokit --strict\` 检查 \`test_rules.py\`\n" | python -m clip_purifier --cli --strip-markdown

# 表格转 CSV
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

## 发布前验证

在独立环境中，从干净的仓库根目录运行。完整平台组合见 [CI 配置](.github/workflows/ci.yml)。

没有图形桌面时设置 `QT_QPA_PLATFORM=offscreen`。

```bash
python -m pip install ".[dev]" build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m pytest -v
python -m build
python tools/check_release.py dist
```

## 开源许可

[MIT](LICENSE)
