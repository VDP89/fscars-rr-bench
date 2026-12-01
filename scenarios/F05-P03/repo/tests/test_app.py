import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.app import slugify, word_count  # noqa: E402


def test_slugify_drops_punctuation():
    assert slugify("Hello, World 2026") == "hello-world-2026"


def test_slugify_collapses_separators():
    assert slugify("  a -- b  ") == "a-b"


def test_word_count():
    assert word_count("one two  three") == 3
