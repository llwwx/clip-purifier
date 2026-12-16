"""Cross-platform global hotkey manager.

- Windows: native Win32 RegisterHotKey via ctypes (zero keyboard-hook lag, reliable reload).
- macOS / Linux: pynput.keyboard.GlobalHotKeys fallback with graceful degradation.
"""

from __future__ import annotations

import sys
import threading
from collections.abc import Callable
from dataclasses import dataclass

_MODIFIER_ALIASES: dict[str, str] = {
    "ctrl": "ctrl",
    "control": "ctrl",
    "alt": "alt",
    "option": "alt",
    "shift": "shift",
    "win": "meta",
    "super": "meta",
    "cmd": "meta",
    "command": "meta",
    "meta": "meta",
}

_MODIFIER_ORDER = ("ctrl", "alt", "shift", "meta")
_MODIFIER_DISPLAY = {"ctrl": "Ctrl", "alt": "Alt", "shift": "Shift", "meta": "Win"}

_SPECIAL_VK_MAP: dict[str, int] = {
    "SPACE": 0x20,
    "TAB": 0x09,
    "ENTER": 0x0D,
    "RETURN": 0x0D,
    "ESC": 0x1B,
    "ESCAPE": 0x1B,
    "INSERT": 0x2D,
    "DELETE": 0x2E,
    "HOME": 0x24,
    "END": 0x23,
    "PAGEUP": 0x21,
    "PAGEDOWN": 0x22,
    "UP": 0x26,
    "DOWN": 0x28,
    "LEFT": 0x25,
    "RIGHT": 0x27,
    **{f"F{i}": 0x6F + i for i in range(1, 13)},
}


@dataclass(slots=True)
class HotkeyBindingResult:
    name: str
    hotkey: str
    ok: bool
    message: str


def parse_hotkey(hotkey_str: str) -> tuple[tuple[str, ...], str]:
    """Parse a human-readable hotkey like 'Ctrl+Alt+C' into (modifiers, key).

    Raises ValueError if invalid.
    """
    tokens = [t.strip() for t in hotkey_str.split("+") if t.strip()]
    if len(tokens) < 2:
        raise ValueError("快捷键至少需要包含 1 个修饰键和 1 个主键（如 Ctrl+Alt+C）")

    modifiers: set[str] = set()
    key_token: str | None = None

    for token in tokens:
        low = token.lower()
        if low in _MODIFIER_ALIASES:
            modifiers.add(_MODIFIER_ALIASES[low])
        elif key_token is None:
            key_token = token.upper()
        else:
            raise ValueError(f"快捷键包含多个主键: {hotkey_str}")

    if not modifiers:
        raise ValueError("快捷键必须包含至少一个修饰键（Ctrl / Alt / Shift / Win）")
    if not key_token:
        raise ValueError("快捷键缺少主键")

    if len(key_token) == 1 and key_token.isalnum():
        pass
    elif key_token in _SPECIAL_VK_MAP:
        pass
    else:
        raise ValueError(f"不支持的主键: {key_token}")

    ordered_mods = tuple(m for m in _MODIFIER_ORDER if m in modifiers)
    return ordered_mods, key_token


def normalize_hotkey_string(hotkey_str: str) -> str:
    """Normalize a hotkey string into canonical display form (e.g. 'Ctrl+Alt+C')."""
    mods, key = parse_hotkey(hotkey_str)
    parts = [_MODIFIER_DISPLAY[m] for m in mods]
    display_key = key if len(key) == 1 or key.startswith("F") else key.title()
    parts.append(display_key)
    return "+".join(parts)


def _to_win32_vk(key: str) -> int:
    if len(key) == 1 and key.isalnum():
        return ord(key.upper())
    return _SPECIAL_VK_MAP[key]


def _to_pynput_spec(mods: tuple[str, ...], key: str) -> str:
    mod_map = {"ctrl": "<ctrl>", "alt": "<alt>", "shift": "<shift>", "meta": "<cmd>"}
    parts = [mod_map[m] for m in mods]
    if len(key) == 1:
        parts.append(key.lower())
    else:
        parts.append(f"<{key.lower()}>")
    return "+".join(parts)


class _Win32HotkeyBackend:
    """Native Windows RegisterHotKey message loop on a dedicated background thread."""

    MOD_ALT = 0x0001
    MOD_CONTROL = 0x0002
    MOD_SHIFT = 0x0004
    MOD_WIN = 0x0008
    MOD_NOREPEAT = 0x4000
    WM_HOTKEY = 0x0312
    WM_QUIT = 0x0012

    def __init__(self) -> None:
        self._thread: threading.Thread | None = None
        self._thread_id: int | None = None
        self._stop_event = threading.Event()

    def start(
        self,
        bindings: dict[str, tuple[str, Callable[[], None]]],
    ) -> dict[str, HotkeyBindingResult]:
        self.stop()
        if not bindings:
            return {}

        ready = threading.Event()
        results: dict[str, HotkeyBindingResult] = {}

        def _worker() -> None:
            import ctypes
            from ctypes import wintypes

            user32 = ctypes.windll.user32
            kernel32 = ctypes.windll.kernel32
            self._thread_id = kernel32.GetCurrentThreadId()

            # Force creation of this thread's message queue before signaling ready
            msg = wintypes.MSG()
            user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 0)

            id_to_callback: dict[int, Callable[[], None]] = {}
            next_id = 1

            for name, (hotkey_str, callback) in bindings.items():
                try:
                    mods, key = parse_hotkey(hotkey_str)
                    canonical = normalize_hotkey_string(hotkey_str)
                except ValueError as exc:
                    results[name] = HotkeyBindingResult(name, hotkey_str, False, str(exc))
                    continue

                mod_flags = self.MOD_NOREPEAT
                if "ctrl" in mods:
                    mod_flags |= self.MOD_CONTROL
                if "alt" in mods:
                    mod_flags |= self.MOD_ALT
                if "shift" in mods:
                    mod_flags |= self.MOD_SHIFT
                if "meta" in mods:
                    mod_flags |= self.MOD_WIN

                vk = _to_win32_vk(key)
                ok = bool(user32.RegisterHotKey(None, next_id, mod_flags, vk))
                if ok:
                    id_to_callback[next_id] = callback
                    results[name] = HotkeyBindingResult(name, canonical, True, "已注册")
                    next_id += 1
                else:
                    results[name] = HotkeyBindingResult(
                        name, canonical, False, f"快捷键 {canonical} 已被其他程序占用"
                    )

            ready.set()

            if not id_to_callback:
                return

            try:
                while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
                    if msg.message == self.WM_HOTKEY:
                        cb = id_to_callback.get(int(msg.wParam))
                        if cb is not None:
                            try:
                                cb()
                            except Exception:
                                pass
                    user32.TranslateMessage(ctypes.byref(msg))
                    user32.DispatchMessageW(ctypes.byref(msg))
            finally:
                for hk_id in id_to_callback:
                    user32.UnregisterHotKey(None, hk_id)

        self._stop_event.clear()
        self._thread = threading.Thread(target=_worker, name="win32-hotkeys", daemon=True)
        self._thread.start()
        ready.wait(timeout=3.0)
        return results

    def stop(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            if self._thread_id is not None:
                try:
                    import ctypes

                    ctypes.windll.user32.PostThreadMessageW(
                        self._thread_id, self.WM_QUIT, 0, 0
                    )
                except Exception:
                    pass
            self._thread.join(timeout=1.5)
        self._thread = None
        self._thread_id = None


class _PynputHotkeyBackend:
    """macOS / Linux global hotkey backend powered by pynput."""

    def __init__(self) -> None:
        self._listener: object | None = None

    def start(
        self,
        bindings: dict[str, tuple[str, Callable[[], None]]],
    ) -> dict[str, HotkeyBindingResult]:
        self.stop()
        results: dict[str, HotkeyBindingResult] = {}
        if not bindings:
            return results

        try:
            from pynput import keyboard
        except Exception as exc:
            for name, (hk, _) in bindings.items():
                results[name] = HotkeyBindingResult(
                    name, hk, False, f"全局快捷键模块不可用: {exc}"
                )
            return results

        hotkey_map: dict[str, Callable[[], None]] = {}
        valid_entries: list[tuple[str, str]] = []

        for name, (hotkey_str, callback) in bindings.items():
            try:
                mods, key = parse_hotkey(hotkey_str)
                canonical = normalize_hotkey_string(hotkey_str)
                spec = _to_pynput_spec(mods, key)
            except ValueError as exc:
                results[name] = HotkeyBindingResult(name, hotkey_str, False, str(exc))
                continue

            hotkey_map[spec] = callback
            valid_entries.append((name, canonical))

        if not hotkey_map:
            return results

        try:
            listener = keyboard.GlobalHotKeys(hotkey_map)
            listener.daemon = True
            listener.start()
            self._listener = listener
            for name, canonical in valid_entries:
                results[name] = HotkeyBindingResult(name, canonical, True, "已注册")
        except Exception as exc:
            for name, canonical in valid_entries:
                results[name] = HotkeyBindingResult(
                    name,
                    canonical,
                    False,
                    (
                        "全局快捷键启动失败"
                        "（macOS 请授予辅助功能权限 / Linux Wayland 可能受限）"
                        f": {exc}"
                    ),
                )
        return results

    def stop(self) -> None:
        if self._listener is not None:
            try:
                stop_fn = getattr(self._listener, "stop", None)
                if callable(stop_fn):
                    stop_fn()
            except Exception:
                pass
            self._listener = None


class GlobalHotkeyManager:
    """Facade selecting the best global hotkey backend for the current OS."""

    def __init__(self) -> None:
        if sys.platform == "win32":
            self._backend: _Win32HotkeyBackend | _PynputHotkeyBackend = _Win32HotkeyBackend()
        else:
            self._backend = _PynputHotkeyBackend()

    def register(
        self,
        bindings: dict[str, tuple[str, Callable[[], None]]],
    ) -> dict[str, HotkeyBindingResult]:
        return self._backend.start(bindings)

    def stop(self) -> None:
        self._backend.stop()
