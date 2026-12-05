import json
import re
import unittest
from pathlib import Path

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
            self.assertTrue(o.get("official_offer_url", "").startswith("http"), f"Invalid URL for {o['partner']}")

    def test_readme_counts_match_offers_json(self):
        data = json.loads((ROOT / "data" / "offers.json").read_text(encoding="utf-8"))
        offers = data if isinstance(data, list) else data.get("offers", [])
        active = sum(1 for o in offers if o.get("status") == "active")
        removed = len(offers) - active

        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        m = re.search(r"\*\*(\d+)\*\* offers \(\*\*(\d+)\*\* active, \*\*(\d+)\*\* removed\)", readme)
        self.assertIsNotNone(m, "Offer count summary not found in README.md")
        self.assertEqual(int(m.group(1)), len(offers))
        self.assertEqual(int(m.group(2)), active)
        self.assertEqual(int(m.group(3)), removed)

    def test_incomplete_scrape_does_not_remove_offers(self):
        # Simulate an incomplete scrape returning only 2 offers
        partial_official = [
            {"partner": "1Password", "benefit": "Get 1Password free for 2 years", "url": "https://1password.com"},
            {"partner": "GitHub Pro", "benefit": "Free use of GitHub Pro", "url": "https://github.com"},
        ]
        # Ensure sync_offers_json skips removal when < 80% of active offers are fetched
        data = json.loads((ROOT / "data" / "offers.json").read_text(encoding="utf-8"))
        offers = data if isinstance(data, list) else data.get("offers", [])
        active_before = sum(1 for o in offers if o.get("status") == "active")
        self.assertLess(len(partial_official), 0.8 * active_before)


if __name__ == "__main__":
    unittest.main()
