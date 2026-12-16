"""Platform-specific adapters (global hotkeys, autostart)."""

from clip_purifier.platform.autostart import is_autostart_enabled, set_autostart
from clip_purifier.platform.hotkey import (
    GlobalHotkeyManager,
    HotkeyBindingResult,
    normalize_hotkey_string,
    parse_hotkey,
)

__all__ = [
    "GlobalHotkeyManager",
    "HotkeyBindingResult",
    "is_autostart_enabled",
    "normalize_hotkey_string",
    "parse_hotkey",
    "set_autostart",
]
