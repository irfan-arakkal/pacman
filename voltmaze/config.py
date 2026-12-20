"""Load and validate the game configuration file.

The file is JSON extended with comments: any line whose first non-blank
characters are ``#`` or ``//`` is ignored. Missing or invalid values are
replaced by safe defaults (or clamped into range) with a logged warning,
so the game can always start. Only a file that cannot be read or parsed
at all is a fatal error, reported through :class:`ConfigError`.
"""

from __future__ import annotations

import json
import logging
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

MIN_LEVELS = 10
MAX_LEVELS = 100
MIN_CELLS = 5
MAX_CELLS = 30

DEFAULT_LEVEL_SIZES: tuple[tuple[int, int], ...] = (
    (14, 10), (15, 10), (16, 11), (17, 11), (18, 12),
    (19, 12), (20, 13), (21, 14), (22, 15), (23, 16),
)

# key: (default, minimum, maximum)
INT_KEYS: dict[str, tuple[int, int, int]] = {
    "lives": (3, 1, 99),
    "pacgum": (200, 1, 10_000),
    "points_per_pacgum": (10, 0, 1_000_000),
    "points_per_super_pacgum": (50, 0, 1_000_000),
    "points_per_ghost": (200, 0, 1_000_000),
    "seed": (42, 1, 2**31 - 1),
    "level_max_time": (90, 10, 3600),
}

FLOAT_KEYS: dict[str, tuple[float, float, float]] = {
    "frightened_time": (7.0, 1.0, 60.0),
    "ghost_respawn_time": (5.0, 1.0, 60.0),
    "player_speed": (6.0, 1.0, 20.0),
    "ghost_speed": (4.5, 1.0, 20.0),
}

DEFAULT_HIGHSCORE_FILENAME = "highscores.json"


class ConfigError(Exception):
    """Raised when the configuration file cannot be read or parsed."""


@dataclass(frozen=True)
class LevelConfig:
    """Settings for a single level.

    Attributes:
        width: Maze width in cells (as passed to the maze generator).
        height: Maze height in cells.
        max_time: Time limit for the level, in seconds.
    """

    width: int
    height: int
    max_time: int


def default_levels(max_time: int = 90) -> tuple[LevelConfig, ...]:
    """Build the default list of ten levels of growing size.

    Args:
        max_time: Time limit applied to every level.

    Returns:
        A tuple of ten level configurations.
    """
    return tuple(LevelConfig(w, h, max_time) for w, h in DEFAULT_LEVEL_SIZES)


@dataclass(frozen=True)
class GameConfig:
    """Validated game settings. Every field always holds a usable value."""

    highscore_path: Path = Path(DEFAULT_HIGHSCORE_FILENAME)
    lives: int = 3
    pacgum: int = 200
    points_per_pacgum: int = 10
    points_per_super_pacgum: int = 50
    points_per_ghost: int = 200
    seed: int = 42
    level_max_time: int = 90
    frightened_time: float = 7.0
    ghost_respawn_time: float = 5.0
    player_speed: float = 6.0
    ghost_speed: float = 4.5
    levels: tuple[LevelConfig, ...] = field(default_factory=default_levels)


def strip_comments(text: str) -> str:
    """Blank out comment lines so the text becomes plain JSON.

    Lines are replaced by empty lines rather than removed, so line
    numbers in JSON error messages still match the original file.

    Args:
        text: Raw content of the configuration file.

    Returns:
        The text with every ``#`` or ``//`` comment line emptied.
    """
    kept: list[str] = []
    for line in text.splitlines():
        stripped = line.lstrip()
        kept.append("" if stripped.startswith(("#", "//")) else line)
    return "\n".join(kept)


def _is_number(value: Any) -> bool:
    """Tell whether a JSON value is a finite number (booleans excluded)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    return math.isfinite(value)


def read_int(data: dict[str, Any], key: str, default: int,
             low: int, high: int, where: str = "") -> int:
    """Read an integer setting, falling back to a default when unusable.

    Args:
        data: The JSON object holding the key.
        key: Name of the key to read.
        default: Value used when the key is missing or invalid.
        low: Smallest accepted value; smaller values are clamped.
        high: Largest accepted value; larger values are clamped.
        where: Prefix describing the location, used in log messages.

    Returns:
        A valid integer within ``[low, high]``.
    """
    name = f"{where}{key}"
    if key not in data:
        logger.warning("Config: '%s' is missing, using default %d",
                       name, default)
        return default
    value = data[key]
    if not _is_number(value) or (isinstance(value, float)
                                 and not value.is_integer()):
        logger.warning("Config: '%s' must be an integer (got %r), "
                       "using default %d", name, value, default)
        return default
    number = int(value)
    if number < low or number > high:
        clamped = min(max(number, low), high)
        logger.warning("Config: '%s' = %d is out of range [%d, %d], "
                       "clamped to %d", name, number, low, high, clamped)
        return clamped
    return number


def read_float(data: dict[str, Any], key: str, default: float,
               low: float, high: float) -> float:
    """Read a decimal setting, falling back to a default when unusable.

    Args:
        data: The JSON object holding the key.
        key: Name of the key to read.
        default: Value used when the key is missing or invalid.
        low: Smallest accepted value; smaller values are clamped.
        high: Largest accepted value; larger values are clamped.

    Returns:
        A valid float within ``[low, high]``.
    """
    if key not in data:
        logger.warning("Config: '%s' is missing, using default %s",
                       key, default)
        return default
    value = data[key]
    if not _is_number(value):
        logger.warning("Config: '%s' must be a number (got %r), "
                       "using default %s", key, value, default)
        return default
    number = float(value)
    if number < low or number > high:
        clamped = min(max(number, low), high)
        logger.warning("Config: '%s' = %s is out of range [%s, %s], "
                       "clamped to %s", key, number, low, high, clamped)
        return clamped
    return number


def read_levels(data: dict[str, Any],
                default_time: int) -> tuple[LevelConfig, ...]:
    """Read the level list, repairing it so it is always usable.

    The list may be given as ``levels`` or ``level``. Invalid entries are
    skipped, invalid sizes are clamped, and the list is padded with the
    default levels when it holds fewer than ``MIN_LEVELS`` entries.

    Args:
        data: The top-level JSON object.
        default_time: Time limit used by levels that do not set one.

    Returns:
        Between ``MIN_LEVELS`` and ``MAX_LEVELS`` level configurations.
    """
    defaults = default_levels(default_time)
    raw = data.get("levels", data.get("level"))
    if raw is None:
        logger.warning("Config: 'levels' is missing, using the %d "
                       "default levels", len(defaults))
        return defaults
    if not isinstance(raw, list):
        logger.warning("Config: 'levels' must be a list, using the "
                       "default levels")
        return defaults
    if len(raw) > MAX_LEVELS:
        logger.warning("Config: only the first %d levels are used",
                       MAX_LEVELS)
        raw = raw[:MAX_LEVELS]

    levels: list[LevelConfig] = []
    for index, item in enumerate(raw):
        where = f"levels[{index}]."
        if not isinstance(item, dict):
            logger.warning("Config: levels[%d] must be an object, "
                           "skipped", index)
            continue
        fallback = defaults[min(len(levels), len(defaults) - 1)]
        width = read_int(item, "width", fallback.width,
                         MIN_CELLS, MAX_CELLS, where)
        height = read_int(item, "height", fallback.height,
                          MIN_CELLS, MAX_CELLS, where)
        if "level_max_time" in item:
            low, high = INT_KEYS["level_max_time"][1:]
            max_time = read_int(item, "level_max_time", default_time,
                                low, high, where)
        else:
            max_time = default_time
        levels.append(LevelConfig(width, height, max_time))

    if len(levels) < MIN_LEVELS:
        logger.warning("Config: %d valid level(s) given, at least %d are "
                       "required; adding default levels", len(levels),
                       MIN_LEVELS)
        levels.extend(defaults[len(levels):MIN_LEVELS])
    return tuple(levels)


def parse_config(data: Any, base_dir: Path) -> GameConfig:
    """Turn decoded JSON into a validated :class:`GameConfig`.

    Unknown keys are ignored.

    Args:
        data: The decoded JSON document.
        base_dir: Directory used to resolve a relative highscore path.

    Returns:
        A configuration in which every value is valid.
    """
    if not isinstance(data, dict):
        logger.warning("Config: the top level must be a JSON object, "
                       "using default settings")
        data = {}

    ints = {key: read_int(data, key, *limits)
            for key, limits in INT_KEYS.items()}
    floats = {key: read_float(data, key, *limits)
              for key, limits in FLOAT_KEYS.items()}

    filename = data.get("highscore_filename", DEFAULT_HIGHSCORE_FILENAME)
    if not isinstance(filename, str) or not filename.strip():
        logger.warning("Config: 'highscore_filename' must be a non-empty "
                       "string, using '%s'", DEFAULT_HIGHSCORE_FILENAME)
        filename = DEFAULT_HIGHSCORE_FILENAME
    highscore_path = Path(filename.strip())
    if not highscore_path.is_absolute():
        highscore_path = base_dir / highscore_path

    return GameConfig(
        highscore_path=highscore_path,
        lives=ints["lives"],
        pacgum=ints["pacgum"],
        points_per_pacgum=ints["points_per_pacgum"],
        points_per_super_pacgum=ints["points_per_super_pacgum"],
        points_per_ghost=ints["points_per_ghost"],
        seed=ints["seed"],
        level_max_time=ints["level_max_time"],
        frightened_time=floats["frightened_time"],
        ghost_respawn_time=floats["ghost_respawn_time"],
        player_speed=floats["player_speed"],
        ghost_speed=floats["ghost_speed"],
        levels=read_levels(data, ints["level_max_time"]),
    )


def load_config(path: Path) -> GameConfig:
    """Read, decode and validate a configuration file.

    Args:
        path: Path to a ``.json`` configuration file.

    Returns:
        The validated configuration.

    Raises:
        ConfigError: If the file is not a ``.json`` file, cannot be read,
            or is not valid JSON once comments are removed.
    """
    if path.suffix.lower() != ".json":
        raise ConfigError(f"'{path}' is not a .json file")
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise ConfigError(f"configuration file '{path}' not found") from None
    except IsADirectoryError:
        raise ConfigError(f"'{path}' is a directory, not a file") from None
    except PermissionError:
        raise ConfigError(f"permission denied reading '{path}'") from None
    except (OSError, UnicodeDecodeError) as exc:
        raise ConfigError(f"cannot read '{path}': {exc}") from None
    try:
        data = json.loads(strip_comments(text))
    except json.JSONDecodeError as exc:
        raise ConfigError(f"invalid JSON in '{path}' at line {exc.lineno}, "
                          f"column {exc.colno}: {exc.msg}") from None
    except RecursionError:
        raise ConfigError(f"'{path}' is nested too deeply") from None
    return parse_config(data, path.resolve().parent)
