"""Persistent top-10 highscore table stored in a JSON file."""

from __future__ import annotations

import json
import logging
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

MAX_NAME_LENGTH = 10
MAX_ENTRIES = 10
DEFAULT_NAME = "PLAYER"
NAME_PATTERN = re.compile(r"[A-Za-z0-9 ]{1,10}")


@dataclass(frozen=True)
class HighScore:
    """One line of the table."""

    name: str
    score: int


def is_valid_name_char(char: str) -> bool:
    """Tell whether a character may appear in a player name."""
    return len(char) == 1 and bool(NAME_PATTERN.fullmatch(char))


def clean_name(raw: str) -> str:
    """Turn any text into a valid player name.

    Disallowed characters are dropped, spaces at both ends removed and
    the result cut to ``MAX_NAME_LENGTH`` characters.

    Args:
        raw: Text typed by the player or read from the file.

    Returns:
        A valid name, or ``DEFAULT_NAME`` if nothing usable is left.
    """
    kept = "".join(c for c in raw if is_valid_name_char(c))
    name = kept.strip()[:MAX_NAME_LENGTH].strip()
    return name or DEFAULT_NAME


def _parse_entry(item: Any) -> HighScore | None:
    """Validate one entry read from the file."""
    if not isinstance(item, dict):
        return None
    name, score = item.get("name"), item.get("score")
    if not isinstance(name, str) or not NAME_PATTERN.fullmatch(name):
        return None
    if isinstance(score, bool) or not isinstance(score, int) or score < 0:
        return None
    return HighScore(name, score)


class HighScoreTable:
    """The best ``MAX_ENTRIES`` scores, loaded from and saved to a file.

    The file looks like ``{"scores": [{"name": "ADA", "score": 1200}]}``.
    Any problem with it (missing, unreadable, corrupt, invalid entries)
    is logged and the table carries on with what it could read, so the
    game never stops because of it.

    Args:
        path: Location of the JSON file.
    """

    def __init__(self, path: Path) -> None:
        self.path = path
        self.entries: list[HighScore] = []

    def load(self) -> None:
        """Read the table from disk, keeping only valid entries."""
        self.entries = []
        try:
            text = self.path.read_text(encoding="utf-8")
        except FileNotFoundError:
            logger.info("No highscore file yet at '%s'", self.path)
            return
        except (OSError, UnicodeDecodeError) as exc:
            logger.warning("Cannot read highscores '%s': %s", self.path, exc)
            return
        try:
            data = json.loads(text)
        except (json.JSONDecodeError, RecursionError):
            logger.warning("Highscore file '%s' is corrupt, starting with "
                           "an empty table", self.path)
            return
        items = data.get("scores") if isinstance(data, dict) else data
        if not isinstance(items, list):
            logger.warning("Highscore file '%s' has an unexpected format",
                           self.path)
            return
        entries = [e for e in map(_parse_entry, items) if e is not None]
        if len(entries) != len(items):
            logger.warning("Ignored %d invalid highscore entr(y/ies)",
                           len(items) - len(entries))
        self.entries = self._ranked(entries)

    def save(self) -> bool:
        """Write the table to disk.

        The data goes to a temporary file first, then replaces the old
        file, so a crash while writing cannot corrupt the table.

        Returns:
            True on success, False if the file could not be written.
        """
        data = {"scores": [{"name": e.name, "score": e.score}
                           for e in self.entries]}
        temp = self.path.with_name(self.path.name + ".tmp")
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with temp.open("w", encoding="utf-8") as handle:
                json.dump(data, handle, indent=2)
            os.replace(temp, self.path)
        except OSError as exc:
            logger.warning("Cannot save highscores to '%s': %s",
                           self.path, exc)
            return False
        return True

    @staticmethod
    def _ranked(entries: list[HighScore]) -> list[HighScore]:
        """Sort best first (stable, so older ties stay ahead) and trim."""
        return sorted(entries, key=lambda e: -e.score)[:MAX_ENTRIES]

    def qualifies(self, score: int) -> bool:
        """Tell whether a score would enter the table."""
        return len(self.entries) < MAX_ENTRIES or any(
            score > e.score for e in self.entries)

    def add(self, name: str, score: int) -> int | None:
        """Insert a score.

        Args:
            name: Player name; cleaned with :func:`clean_name`.
            score: Final score; negative values count as 0.

        Returns:
            The 1-based rank reached, or None if it did not make the top.
        """
        entry = HighScore(clean_name(name), max(0, int(score)))
        self.entries = self._ranked(self.entries + [entry])
        for rank, existing in enumerate(self.entries, start=1):
            if existing is entry:
                return rank
        return None
