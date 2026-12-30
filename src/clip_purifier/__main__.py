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
        "--table-input",
        choices=("auto", "csv", "tsv"),
        default="auto",
        help="Read quoted CSV or TSV records explicitly in --cli mode (default: auto).",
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
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.table_input != "auto" and not args.cli:
        parser.error("--table-input requires --cli")

    if args.cli:
        if hasattr(sys.stdin, "reconfigure"):
            errors = "replace" if args.table_input == "auto" else "strict"
            sys.stdin.reconfigure(encoding="utf-8", errors=errors)
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        fmt: TableFormat = args.table_format
        options = CleanOptions(
            remove_line_breaks=not args.keep_line_breaks,
            fix_cjk_spacing=not args.no_cjk_spacing,
            strip_markdown=args.strip_markdown,
            table_format=fmt,
            table_input=args.table_input,
        )
        try:
            result = purify(sys.stdin.read(), options=options)
        except UnicodeDecodeError:
            parser.error("Expected UTF-8 table input")
        except ValueError as exc:
            parser.error(str(exc))
        sys.stdout.write(result.text)
        if result.text and not result.text.endswith("\n"):
            sys.stdout.write("\n")
        return 0

    from clip_purifier.ui.app import run_gui

    return run_gui(start_minimized=args.minimized)


if __name__ == "__main__":
    raise SystemExit(main())
