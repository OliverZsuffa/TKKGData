from __future__ import annotations

import unittest
from unittest.mock import patch

from scraper.merge import merge_incremental_records
from scraper.sources import official


class IncrementalMergeTests(unittest.TestCase):
    def test_existing_records_are_preserved_exactly_and_new_records_are_added(self) -> None:
        existing = [{
            "number": 10,
            "title": "Already scraped",
            "custom_metadata": {"keep": True},
            "audio_release": {"verification": {"status": "verified"}},
        }]
        incoming = [
            {"number": 10, "title": "Changed title", "sources": [{"url": "https://example.com/10"}]},
            {"number": 11, "title": "New episode", "sources": [{"url": "https://example.com/11"}]},
        ]

        combined, conflicts = merge_incremental_records(existing, incoming)

        self.assertEqual(combined[0], existing[0])
        self.assertEqual(combined[1]["number"], 11)
        self.assertEqual(combined[1]["title"], "New episode")
        self.assertEqual(conflicts, [])
        self.assertEqual(existing[0]["title"], "Already scraped")


class IncrementalOfficialDiscoveryTests(unittest.TestCase):
    def test_known_episode_is_not_returned_or_fetched_as_supplemental_detail(self) -> None:
        page_records = [
            {"number": 10, "title": "Already scraped"},
            {"number": 11, "title": "New episode"},
        ]
        observed: set[int] = set()

        with (
            patch.object(official, "parse_official_page", side_effect=[page_records, [], []]),
            patch.object(official, "SUPPLEMENTAL_DETAIL_URLS", {10: "https://example.com/10"}),
            patch.object(official, "parse_official_detail_page") as detail_page,
        ):
            records = official.discover_official_episodes(
                object(),
                exclude_numbers={10},
                observed_numbers=observed,
            )

        self.assertEqual([item["number"] for item in records], [11])
        self.assertEqual(observed, {10, 11})
        detail_page.assert_not_called()


if __name__ == "__main__":
    unittest.main()
