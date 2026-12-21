"""Cross-platform JSON configuration persistence for Clip Purifier."""

from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from clip_purifier.core.cleaner import CleanOptions, TableFormat
from clip_purifier.platform.hotkey import normalize_hotkey_string


def get_config_dir() -> Path:
    """Return the platform-appropriate configuration directory."""
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return base / "clip-purifier"


def get_config_path() -> Path:
    return get_config_dir() / "config.json"


@dataclass
class AppConfig:
    """Persisted user settings."""

    # Cleaning rules
    remove_line_breaks: bool = True
    fix_cjk_spacing: bool = True
    normalize_fullwidth: bool = True
    strip_markdown: bool = False
    table_format: TableFormat = "markdown"

    # Global hotkeys
    hotkey_purify: str = "Ctrl+Alt+C"
    hotkey_preview: str = "Ctrl+Alt+P"

    # UI & behavior
    show_notifications: bool = True
    always_on_top: bool = True
    minimize_to_tray_on_close: bool = True
    start_minimized: bool = False
    launch_at_login: bool = False

    def to_clean_options(self) -> CleanOptions:
        fmt: TableFormat = (
            self.table_format if self.table_format in ("markdown", "csv", "none") else "markdown"
        )
        return CleanOptions(
            remove_line_breaks=self.remove_line_breaks,
            fix_cjk_spacing=self.fix_cjk_spacing,
            normalize_fullwidth=self.normalize_fullwidth,
            strip_markdown=self.strip_markdown,
            table_format=fmt,
        )

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> AppConfig:
        defaults = cls()
        kwargs: dict[str, Any] = {}
        for field_name, default in asdict(defaults).items():
            value = data.get(field_name)
            if type(value) is not type(default):
                continue
            if field_name in ("hotkey_purify", "hotkey_preview"):
                try:
                    value = normalize_hotkey_string(value)
                except ValueError:
                    continue
            kwargs[field_name] = value
        cfg = cls(**kwargs)
        if cfg.table_format not in ("markdown", "csv", "none"):
            cfg.table_format = "markdown"
        return cfg

    def save(self, path: Path | None = None) -> Path:
        target = path or get_config_path()
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            json.dumps(asdict(self), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return target

    @classmethod
    def load(cls, path: Path | None = None) -> AppConfig:
        target = path or get_config_path()
        if not target.exists():
            return cls()
        try:
            raw = json.loads(target.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                return cls.from_dict(raw)
        except (OSError, json.JSONDecodeError, TypeError, ValueError):
            pass
        return cls()
