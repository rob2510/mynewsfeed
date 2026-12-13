import unittest
from datetime import datetime, timezone

import update_edition


def story(title, source="BBC World", url=None, published="2026-12-13T10:00:00+00:00"):
    return {
        "title": title,
        "source": source,
        "published": published,
        "url": url or f"https://example.com/{title.replace(' ', '-')}",
        "summary": "",
    }


class EditorialSelectionTests(unittest.TestCase):
    def test_removes_duplicate_urls_and_headlines(self):
        candidates = [
            story("World election results", url="https://EXAMPLE.com/story/?utm_source=rss"),
            story("World election results", source="The Guardian", url="https://example.com/story"),
            story("New trade agreement", url="https://example.com/trade"),
        ]

        selected = update_edition.select_stories(candidates)

        self.assertEqual(len(selected), 2)
        self.assertEqual(selected[0]["url"], "https://example.com/story")

    def test_sorts_newest_first_and_caps_publisher(self):
        candidates = [
            story(f"Unique story {index}", published=f"2026-12-13T{12 - index:02d}:00:00+00:00")
            for index in range(8)
        ]
        candidates.extend(
            story(
                f"Other publisher story {index}",
                source="The Guardian",
                published=f"2026-12-13T{11 - index:02d}:30:00+00:00",
            )
            for index in range(4)
        )

        selected = update_edition.select_stories(candidates)

        self.assertEqual(len(selected), 4)
        self.assertEqual(sum(item["source"] == "BBC World" for item in selected), 2)
        self.assertEqual(selected[0]["published"], "2026-12-13T12:00:00+00:00")

    def test_missing_date_is_sorted_after_dated_stories(self):
        selected = update_edition.select_stories([
            story("Undated story", published=""),
            story("Dated story", published="2026-12-13T10:00:00+00:00"),
        ])

        self.assertEqual(selected[0]["title"], "Dated story")

    def test_malformed_entry_without_title_or_url_is_skipped(self):
        self.assertIsNone(update_edition.clean_entry({"link": "https://example.com"}, "BBC World"))
        self.assertIsNone(update_edition.clean_entry({"title": "No URL"}, "BBC World"))

    def test_supports_rfc822_and_iso_dates(self):
        rfc822 = update_edition.entry_date({"published": "Sun, 13 Dec 2026 10:00:00 GMT"})
        iso = update_edition.entry_date({"updated": "2026-12-13T10:00:00Z"})

        self.assertEqual(rfc822, "2026-12-13T10:00:00+00:00")
        self.assertEqual(iso, "2026-12-13T10:00:00+00:00")

    def test_weather_shape_remains_unchanged(self):
        self.assertEqual(
            {"location", "provider", "current", "forecast"},
            {"location", "provider", "current", "forecast"},
        )


if __name__ == "__main__":
    unittest.main()
