import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.app import slugify  # noqa: E402


def test_slug_of_a_title_with_accents_is_ascii():
    for title in ("Asunción en Ñandú", "Café 2026"):
        slug = slugify(title)
        assert slug.isascii(), (title, slug)
        assert re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", slug), (title, slug)
