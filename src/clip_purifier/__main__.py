"""Entry point for Clip Purifier (GUI tray app + optional stdin CLI mode)."""

from __future__ import annotations

import argparse
import sys

from clip_purifier import __version__
from clip_purifier.core.cleaner import CleanOptions, TableFormat, purify


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="clip-purifier",
        description="Hotkey-triggered clipboard format purifier for PDF/web text and tables.",
    )
    parser.add_argument(
        "-v",
        "--version",
        action="version",
        version=f"clip-purifier {__version__}",
    )
    parser.add_argument(
        "--minimized",
        action="store_true",
        help="Start silently minimized to the system tray.",
    )
    parser.add_argument(
        "--cli",
        action="store_true",
        help="Purify text from stdin and print to stdout without launching the GUI.",
    )
    parser.add_argument(
        "--table-format",
        choices=("markdown", "csv", "none"),
        default="markdown",
        help="Table output format in --cli mode (default: markdown).",
    )
    parser.add_argument(
        "--keep-line-breaks",
        action="store_true",
        help="Do not merge line breaks in --cli mode.",
    )
    parser.add_argument(
        "--no-cjk-spacing",
        action="store_true",
        help="Do not insert spaces between CJK and Latin/numeric text in --cli mode.",
    )
    parser.add_argument(
        "--strip-markdown",
        action="store_true",
        help="Strip Markdown formatting symbols (headings, bold, code, lists) in --cli mode.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.cli:
        if hasattr(sys.stdin, "reconfigure"):
            sys.stdin.reconfigure(encoding="utf-8", errors="replace")
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        raw = sys.stdin.read()
        fmt: TableFormat = args.table_format
        result = purify(
            raw,
            options=CleanOptions(
                remove_line_breaks=not args.keep_line_breaks,
                fix_cjk_spacing=not args.no_cjk_spacing,
                strip_markdown=args.strip_markdown,
                table_format=fmt,
            ),
        )
        sys.stdout.write(result.text)
        if result.text and not result.text.endswith("\n"):
            sys.stdout.write("\n")
        return 0

    from clip_purifier.ui.app import run_gui

    return run_gui(start_minimized=args.minimized)


if __name__ == "__main__":
    raise SystemExit(main())
