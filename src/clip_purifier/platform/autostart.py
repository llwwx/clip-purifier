"""Cross-platform login autostart helper (Windows Registry / macOS LaunchAgent / Linux XDG)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

_APP_ID = "ClipPurifier"
_MAC_LABEL = "io.github.clip-purifier"


def _launch_command() -> list[str]:
    if getattr(sys, "frozen", False):
        return [sys.executable, "--minimized"]
    return [sys.executable, "-m", "clip_purifier", "--minimized"]


def is_autostart_enabled() -> bool:
    if sys.platform == "win32":
        try:
            import winreg

            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Run",
                0,
                winreg.KEY_READ,
            ) as key:
                winreg.QueryValueEx(key, _APP_ID)
                return True
        except OSError:
            return False
    if sys.platform == "darwin":
        plist = Path.home() / "Library" / "LaunchAgents" / f"{_MAC_LABEL}.plist"
        return plist.exists()
    desktop = (
        Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
        / "autostart"
        / "clip-purifier.desktop"
    )
    return desktop.exists()


def set_autostart(enabled: bool) -> tuple[bool, str]:
    """Enable or disable launch-at-login for the current user."""
    try:
        if sys.platform == "win32":
            import winreg

            key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE
            ) as key:
                if enabled:
                    cmd = " ".join(f'"{part}"' for part in _launch_command())
                    winreg.SetValueEx(key, _APP_ID, 0, winreg.REG_SZ, cmd)
                else:
                    try:
                        winreg.DeleteValue(key, _APP_ID)
                    except FileNotFoundError:
                        pass
            return True, "已更新 Windows 开机自启"

        if sys.platform == "darwin":
            plist = Path.home() / "Library" / "LaunchAgents" / f"{_MAC_LABEL}.plist"
            if enabled:
                plist.parent.mkdir(parents=True, exist_ok=True)
                args_xml = "\n".join(f"        <string>{a}</string>" for a in _launch_command())
                content = (
                    '<?xml version="1.0" encoding="UTF-8"?>\n'
                    '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" '
                    '"http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
                    '<plist version="1.0">\n'
                    "<dict>\n"
                    f"    <key>Label</key><string>{_MAC_LABEL}</string>\n"
                    "    <key>ProgramArguments</key>\n"
                    "    <array>\n"
                    f"{args_xml}\n"
                    "    </array>\n"
                    "    <key>RunAtLoad</key><true/>\n"
                    "</dict>\n"
                    "</plist>\n"
                )
                plist.write_text(content, encoding="utf-8")
            elif plist.exists():
                plist.unlink()
            return True, "已更新 macOS 开机自启"

        desktop = (
            Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
            / "autostart"
            / "clip-purifier.desktop"
        )
        if enabled:
            desktop.parent.mkdir(parents=True, exist_ok=True)
            exec_line = " ".join(f'"{part}"' for part in _launch_command())
            desktop.write_text(
                "[Desktop Entry]\n"
                "Type=Application\n"
                "Name=Clip Purifier\n"
                f"Exec={exec_line}\n"
                "X-GNOME-Autostart-enabled=true\n",
                encoding="utf-8",
            )
        elif desktop.exists():
            desktop.unlink()
        return True, "已更新 Linux 开机自启"
    except Exception as exc:
        return False, f"更新开机自启失败: {exc}"
