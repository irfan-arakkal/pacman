"""Tests for configuration loading and repair."""

from pathlib import Path

import pytest

from voltmaze.config import (MIN_LEVELS, ConfigError, load_config,
                             parse_config, strip_comments)


def write(tmp_path: Path, text: str, name: str = "c.json") -> Path:
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def test_comments_are_ignored(tmp_path: Path) -> None:
    path = write(tmp_path, '# hello\n{\n  // x\n  "lives": 5\n}\n')
    assert load_config(path).lives == 5


def test_strip_keeps_line_numbers() -> None:
    assert strip_comments("# a\n{}\n").count("\n") == 1


def test_hash_inside_string_is_kept(tmp_path: Path) -> None:
    path = write(tmp_path, '{"highscore_filename": "a#b.json"}')
    assert load_config(path).highscore_path.name == "a#b.json"


def test_missing_file(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="not found"):
        load_config(tmp_path / "nope.json")


def test_wrong_extension(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="not a .json"):
        load_config(write(tmp_path, "{}", "c.txt"))


def test_invalid_json(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="line 2"):
        load_config(write(tmp_path, '{\n "lives": ,\n}'))


def test_defaults_and_clamping() -> None:
    config = parse_config({"lives": -4, "seed": "x", "pacgum": 2.5,
                           "ghost_speed": 999, "unknown": 1}, Path("."))
    assert config.lives == 1
    assert config.seed == 42
    assert config.pacgum == 200
    assert config.ghost_speed == 20.0


def test_booleans_and_nan_rejected() -> None:
    config = parse_config({"lives": True, "player_speed": float("nan")},
                          Path("."))
    assert config.lives == 3
    assert config.player_speed == 6.0


def test_non_object_top_level() -> None:
    assert parse_config([1, 2], Path(".")).lives == 3


def test_levels_are_repaired() -> None:
    config = parse_config({"levels": [{"width": 100, "height": 2},
                                      "bad", {"width": 8}]}, Path("."))
    assert len(config.levels) == MIN_LEVELS
    assert config.levels[0].width == 30
    assert config.levels[0].height == 5
    assert config.levels[1].width == 8


def test_level_time_override() -> None:
    config = parse_config({"level_max_time": 60,
                           "levels": [{"width": 9, "height": 9,
                                       "level_max_time": 30}]}, Path("."))
    assert config.levels[0].max_time == 30
    assert config.levels[1].max_time == 60


def test_highscore_path_relative_to_config(tmp_path: Path) -> None:
    config = parse_config({"highscore_filename": "s.json"}, tmp_path)
    assert config.highscore_path == tmp_path / "s.json"
