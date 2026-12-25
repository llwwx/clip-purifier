"""The documented pipelines must work without a clipboard or a desktop."""

import subprocess
import sys

import pytest

from clip_purifier import __version__
from clip_purifier.core.cleaner import CleanOptions, purify


def run_cli(text: str, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "clip_purifier", "--cli", *args],
        input=text,
        capture_output=True,
        encoding="utf-8",
        timeout=15,
        check=False,
    )


@pytest.mark.parametrize(
    ("source", "flags", "expected"),
    [
        (
            "Method\tOA\nBaseline\t88.4%\nOurs\t96.4%\n",
            ("--table-format", "csv"),
            "Method,OA\nBaseline,88.4%\nOurs,96.4%\n",
        ),
        ("**使用Python3.12开发**\n", ("--strip-markdown",), "使用 Python3.12 开发\n"),
        (
            "**使用Python3.12开发**\n",
            ("--strip-markdown", "--no-cjk-spacing"),
            "使用Python3.12开发\n",
        ),
        ("", (), ""),
    ],
)
def test_stdin_conversion(source: str, flags: tuple[str, ...], expected: str) -> None:
    result = run_cli(source, *flags)
    assert (result.returncode, result.stdout, result.stderr) == (0, expected, "")


def test_csv_roundtrip_with_quoted_cells() -> None:
    import csv
    import io

    text = 'Method\tOA\nBase,small\t88.4%\nOur "A"\t96.4%'
    result = purify(text, options=CleanOptions(table_format="csv"))
    assert result.changed and result.is_table
    assert (result.table_rows, result.table_cols) == (3, 2)
    assert list(csv.reader(io.StringIO(result.text))) == [
        row.split("\t") for row in text.splitlines()
    ]


def test_invalid_format_never_echoes_input() -> None:
    result = run_cli("do not echo", "--table-format", "invalid")
    assert result.returncode == 2
    assert not result.stdout and "do not echo" not in result.stderr


def test_module_version() -> None:
    result = run_cli("", "--version")
    assert result.returncode == 0
    assert result.stdout.strip() == f"clip-purifier {__version__}"
