"""Unit tests for config persistence and hotkey string parsing."""

from pathlib import Path

import pytest

from clip_purifier.config import AppConfig
from clip_purifier.platform.hotkey import normalize_hotkey_string, parse_hotkey


def test_config_roundtrip(tmp_path: Path) -> None:
    cfg_file = tmp_path / "config.json"
    assert AppConfig().strip_markdown is False
    cfg = AppConfig(
        remove_line_breaks=False,
        fix_cjk_spacing=True,
        strip_markdown=True,
        table_format="csv",
        hotkey_purify="Ctrl+Shift+X",
        always_on_top=False,
    )
    cfg.save(cfg_file)

    loaded = AppConfig.load(cfg_file)
    assert loaded.remove_line_breaks is False
    assert loaded.fix_cjk_spacing is True
    assert loaded.strip_markdown is True
    assert loaded.table_format == "csv"
    assert loaded.hotkey_purify == "Ctrl+Shift+X"
    assert loaded.always_on_top is False


def test_config_handles_corrupt_json(tmp_path: Path) -> None:
    cfg_file = tmp_path / "broken.json"
    cfg_file.write_text("{not valid json", encoding="utf-8")
    loaded = AppConfig.load(cfg_file)
    assert loaded == AppConfig()


def test_hotkey_parsing_and_normalization() -> None:
    mods, key = parse_hotkey("alt + ctrl + c")
    assert mods == ("ctrl", "alt")
    assert key == "C"
    assert normalize_hotkey_string("alt + ctrl + c") == "Ctrl+Alt+C"
    assert normalize_hotkey_string("shift+f12") == "Shift+F12"


def test_hotkey_invalid_inputs() -> None:
    with pytest.raises(ValueError):
        parse_hotkey("C")
    with pytest.raises(ValueError):
        parse_hotkey("Ctrl+Alt")
    with pytest.raises(ValueError):
        parse_hotkey("Ctrl+UnknownKey")


def test_config_ignores_invalid_field_types_and_hotkeys(tmp_path: Path) -> None:
    import json

    cfg_file = tmp_path / "config.json"
    cfg_file.write_text(
        json.dumps(
            {
                "remove_line_breaks": "false",
                "always_on_top": 0,
                "launch_at_login": "false",
                "hotkey_purify": None,
                "hotkey_preview": "Invalid",
                "table_format": [],
                "strip_markdown": True,
                "fix_cjk_spacing": False,
            }
        ),
        encoding="utf-8",
    )
    cfg = AppConfig.load(cfg_file)
    assert cfg == AppConfig(strip_markdown=True, fix_cjk_spacing=False)
