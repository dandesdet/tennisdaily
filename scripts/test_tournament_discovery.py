import contextlib
import io
import unittest
from unittest.mock import patch

import tournament_import as importer


FIRST = "cmy756zt6001l01nwf9ze7c7m"
SECOND = "cmy6ymhta010a01qfbur1a12q"


def listing(count, *ids):
    return '<span>Предстоящие</span><span class="count">{}</span>'.format(count) + "".join(
        f'<a href="/tournaments/{tid}">Турнир</a>' for tid in ids
    )


class DiscoveryTests(unittest.TestCase):
    def test_deduplicates_list_and_canonicalizes_registered_sources(self):
        html = listing(2, FIRST, SECOND, SECOND)
        db = {"tournaments": [{"src": {"url": f"https://playon.uz/tournaments/{FIRST}?from=tg#partners"}}]}
        detail = {"_title": "Вечерний баттл", "start": "2026-12-30T20:00", "place": "Меридиан",
                  "status": "open", "count": 6, "limit": 6, "unit": "players", "_waitlist": 2}
        out = io.StringIO()
        with patch.object(importer, "get", return_value=html), patch.object(importer, "playon", return_value=detail) as fetch, contextlib.redirect_stdout(out):
            importer.discover_playon(db, str)
        fetch.assert_called_once_with(f"https://playon.uz/tournaments/{SECOND}", str)
        self.assertIn("6/6 players · резерв: 2", out.getvalue())

    def test_partial_or_unavailable_list_is_an_error(self):
        with self.assertRaises(ValueError):
            importer.playon_listing(listing(2, FIRST))
        with self.assertRaises(ValueError):
            importer.playon_listing("<html>Ошибка</html>")

    def test_explicit_empty_listing_is_valid(self):
        self.assertEqual(importer.playon_listing(listing(0)), set())


if __name__ == "__main__":
    unittest.main()
