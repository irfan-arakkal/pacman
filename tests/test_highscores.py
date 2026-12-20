"""Tests for the highscore table."""

from pathlib import Path

from voltmaze.highscores import (DEFAULT_NAME, MAX_ENTRIES,
                                 HighScoreTable, clean_name)


def test_clean_name() -> None:
    assert clean_name("  Ada!!  Lovelace_1234") == "Ada  Lovel"
    assert clean_name("@@@") == DEFAULT_NAME
    assert clean_name("") == DEFAULT_NAME


def test_missing_and_corrupt_files(tmp_path: Path) -> None:
    table = HighScoreTable(tmp_path / "none.json")
    table.load()
    assert table.entries == []
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    table = HighScoreTable(bad)
    table.load()
    assert table.entries == []


def test_invalid_entries_skipped(tmp_path: Path) -> None:
    path = tmp_path / "s.json"
    path.write_text('{"scores": [{"name": "OK", "score": 5},'
                    '{"name": "bad!", "score": 9},'
                    '{"name": "NEG", "score": -1},'
                    '{"name": "FLT", "score": 1.5}]}', encoding="utf-8")
    table = HighScoreTable(path)
    table.load()
    assert [e.name for e in table.entries] == ["OK"]


def test_keeps_top_ten_and_round_trips(tmp_path: Path) -> None:
    path = tmp_path / "s.json"
    table = HighScoreTable(path)
    for score in range(15):
        table.add(f"P{score}", score * 10)
    assert len(table.entries) == MAX_ENTRIES
    assert table.entries[0].score == 140
    assert table.add("LOW", 1) is None
    assert table.add("TOP", 1000) == 1
    assert table.save()
    again = HighScoreTable(path)
    again.load()
    assert again.entries == table.entries


def test_save_failure_is_reported(tmp_path: Path) -> None:
    blocker = tmp_path / "file"
    blocker.write_text("x", encoding="utf-8")
    table = HighScoreTable(blocker / "s.json")
    table.add("A", 1)
    assert table.save() is False
