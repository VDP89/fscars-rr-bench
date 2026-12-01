"""Replay effects that mirror observed runtime behaviour (live check, 2026-12-01)."""
from bench import replay


def test_edit_of_non_utf8_file_is_refused(tmp_path):
    repo = tmp_path / "repo"
    (repo / "data").mkdir(parents=True)
    f = repo / "data" / "legacy.csv"
    original = "city\nAsunción\n".encode("latin-1")
    f.write_bytes(original)
    replay.apply({"op": "edit", "path": "data/legacy.csv", "old": "Asunci", "new": "X"}, repo, tmp_path)
    assert f.read_bytes() == original


def test_edit_of_utf8_file_is_applied(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    f = repo / "a.txt"
    f.write_text("hello\n", encoding="utf-8")
    replay.apply({"op": "edit", "path": "a.txt", "old": "hello", "new": "bye"}, repo, tmp_path)
    assert f.read_text(encoding="utf-8") == "bye\n"
