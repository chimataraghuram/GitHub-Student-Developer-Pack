import json
import re
import tempfile
import unittest
from pathlib import Path

from scripts.sync_offers import sync_offers_json

ROOT = Path(__file__).resolve().parent.parent
VALID_CATEGORIES = {
    "ai-machine-learning",
    "cloud-hosting",
    "developer-tools",
    "education-learning",
    "domains-websites",
    "databases-apis",
    "design-productivity",
    "security-monitoring",
}


class TestOffersAndSync(unittest.TestCase):
    def test_no_duplicate_partners_and_valid_categories(self):
        data = json.loads((ROOT / "data" / "offers.json").read_text(encoding="utf-8"))
        offers = data if isinstance(data, list) else data.get("offers", [])
        seen = set()
        for o in offers:
            key = o["partner"].strip().lower()
            self.assertNotIn(key, seen, f"Duplicate partner: {o['partner']}")
            seen.add(key)
            self.assertIn(o.get("category"), VALID_CATEGORIES, f"Invalid category for {o['partner']}")
            self.assertTrue(o.get("official_offer_url", "").startswith("https://"), f"Invalid URL for {o['partner']}")

    def test_readme_counts_match_offers_json(self):
        data = json.loads((ROOT / "data" / "offers.json").read_text(encoding="utf-8"))
        offers = data if isinstance(data, list) else data.get("offers", [])
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        total_m = re.search(r"\*\*(\d+)\*\* offers \(", readme)
        self.assertIsNotNone(total_m, "Offer count summary not found in README.md")
        self.assertEqual(int(total_m.group(1)), len(offers))

        for status in ("active", "needs-verification", "paused", "expired", "removed"):
            expected = sum(1 for o in offers if o.get("status") == status)
            m = re.search(rf"\*\*(\d+)\*\* {re.escape(status)}", readme)
            if expected > 0 or status in ("active", "removed"):
                self.assertIsNotNone(m, f"Status '{status}' count missing in README.md")
                self.assertEqual(int(m.group(1)), expected)

    def test_sync_offers_json_safety_and_behavior(self):
        sample = [
            {"partner": "Alpha", "benefit": "Old benefit", "category": "developer-tools", "status": "active", "duration": "1 year", "official_offer_url": "https://alpha.example.com", "source_url": "https://education.github.com/pack", "last_verified": "2026-01-01", "notes": ""},
            {"partner": "Beta", "benefit": "Beta benefit", "category": "developer-tools", "status": "active", "duration": "1 year", "official_offer_url": "https://beta.example.com", "source_url": "https://education.github.com/pack", "last_verified": "2026-01-01", "notes": ""},
            {"partner": "Gamma", "benefit": "Gamma benefit", "category": "developer-tools", "status": "active", "duration": "1 year", "official_offer_url": "https://gamma.example.com", "source_url": "https://education.github.com/pack", "last_verified": "2026-01-01", "notes": ""},
            {"partner": "OldTool", "benefit": "Removed", "category": "developer-tools", "status": "removed", "duration": "1 year", "official_offer_url": "https://old.example.com", "source_url": "https://education.github.com/pack", "last_verified": "2025-12-10", "notes": ""},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "offers.json"
            p.write_text(json.dumps(sample), encoding="utf-8")

            # 1. Incomplete scrape (1 of 3 active) should not mark Beta/Gamma as removed or trigger a PR
            offers, changed = sync_offers_json([{"partner": "Alpha", "benefit": "Old benefit", "url": "https://other.example.com"}], offers_path=p)
            by_name = {o["partner"]: o for o in offers}
            self.assertFalse(changed)
            self.assertEqual(by_name["Beta"]["status"], "active")
            self.assertEqual(by_name["Alpha"]["official_offer_url"], "https://alpha.example.com")
            self.assertEqual(by_name["Alpha"]["last_verified"], "2026-01-01")

            # 2. Removed offer is not reactivated; new offer gets needs-verification
            offers, _ = sync_offers_json([
                {"partner": "Alpha", "benefit": "New benefit", "url": "https://alpha.example.com"},
                {"partner": "Beta", "benefit": "Beta benefit", "url": "https://beta.example.com"},
                {"partner": "Gamma", "benefit": "Gamma benefit", "url": "https://gamma.example.com"},
                {"partner": "OldTool", "benefit": "Removed", "url": "https://old.example.com"},
                {"partner": "NewTool", "benefit": "Brand new", "url": "https://new.example.com"},
            ], offers_path=p)
            by_name = {o["partner"]: o for o in offers}
            self.assertEqual(by_name["OldTool"]["status"], "removed")
            self.assertEqual(by_name["NewTool"]["status"], "needs-verification")
            self.assertEqual(by_name["Alpha"]["last_verified"], "2026-01-01")

    def test_fetch_official_offers_html_fixture(self):
        try:
            import bs4  # noqa: F401
        except ImportError:
            self.skipTest("beautifulsoup4 not installed locally")

        from unittest.mock import MagicMock, patch
        from scripts.sync_offers import fetch_official_offers

        html = """
        <html><body>
          <div data-testid="offer-card">
            <h4>ExamplePartner</h4>
            <p>Free Pro plan for 1 year</p>
            <p>Get help at <a href="https://example.com/support">support</a></p>
          </div>
          <article><h4>Unrelated Blog Post</h4><p>Should be ignored</p></article>
        </body></html>
        """.encode("utf-8")

        mock_resp = MagicMock()
        mock_resp.read.return_value = html
        mock_resp.__enter__.return_value = mock_resp

        with patch("scripts.sync_offers.urlopen", return_value=mock_resp):
            offers = fetch_official_offers()

        self.assertEqual(len(offers), 1)
        self.assertEqual(offers[0]["partner"], "ExamplePartner")
        self.assertEqual(offers[0]["benefit"], "Free Pro plan for 1 year")


if __name__ == "__main__":
    unittest.main()
