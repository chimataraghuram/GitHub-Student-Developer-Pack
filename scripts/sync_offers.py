import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen

PACK_URL = "https://education.github.com/pack"
ROOT = Path(__file__).resolve().parent.parent
OFFERS_PATH = ROOT / "data" / "offers.json"
README_PATH = ROOT / "README.md"


def fetch_official_offers() -> list[dict]:
    from bs4 import BeautifulSoup

    req = Request(PACK_URL, headers={"User-Agent": "Mozilla/5.0"})
    with urlopen(req, timeout=30) as resp:
        html = resp.read().decode("utf-8", errors="replace")

    soup = BeautifulSoup(html, "html.parser")
    offers = []
    seen = set()

    for card in soup.select("[data-testid='offer-card'], .pack-offer-card, article"):
        title_el = card.select_one("h3, h4, .h4, .f4")
        if not title_el:
            continue
        partner = title_el.get_text(" ", strip=True)
        if not partner or partner in seen:
            continue

        # Extract offer description
        desc_parts = []
        for p in card.select("p"):
            txt = p.get_text(" ", strip=True)
            if txt and not txt.lower().startswith("get help at"):
                desc_parts.append(txt)
        benefit = " ".join(desc_parts).strip()
        if not benefit:
            continue

        link_el = card.select_one("a[href^='http']")
        url = link_el["href"] if link_el else PACK_URL

        seen.add(partner)
        offers.append({
            "partner": partner,
            "benefit": benefit,
            "url": url,
        })

    return offers


def sync_offers_json(official: list[dict], offers_path: Path = OFFERS_PATH) -> tuple[list[dict], bool]:
    with open(offers_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    existing = data if isinstance(data, list) else data.get("offers", [])
    by_name = {o["partner"].lower(): o for o in existing}
    official_names = {o["partner"].lower() for o in official}
    today = date.today().isoformat()
    changed = False

    for item in official:
        key = item["partner"].lower()
        if key in by_name:
            entry = by_name[key]
            if entry.get("last_checked") != today:
                entry["last_checked"] = today
                changed = True
            # Never auto-reactivate removed offers; only update benefit on active/needs-verification
            if entry.get("status") != "removed" and item["benefit"] and entry.get("benefit") != item["benefit"]:
                entry["benefit"] = item["benefit"]
                changed = True
            if item.get("url") and item["url"] != PACK_URL and entry.get("official_offer_url") != item["url"]:
                print(f"Note: URL changed for {entry['partner']} ({entry.get('official_offer_url')} -> {item['url']}); review manually.")
        else:
            existing.append({
                "partner": item["partner"],
                "benefit": item["benefit"],
                "category": "developer-tools",
                "status": "needs-verification",
                "duration": "While student",
                "official_offer_url": item["url"],
                "source_url": PACK_URL,
                "last_checked": today,
                "last_verified": None,
                "notes": "",
            })
            changed = True

    missing_active = [
        o["partner"] for o in existing
        if o.get("status") == "active" and o["partner"].lower() not in official_names
    ]
    if missing_active:
        print(f"Note: {len(missing_active)} active offer(s) not seen in scrape (kept active for manual review): {', '.join(missing_active[:5])}")

    if changed:
        out = existing if isinstance(data, list) else {**data, "offers": existing}
        with open(offers_path, "w", encoding="utf-8") as f:
            json.dump(out, f, indent=2, ensure_ascii=False)
            f.write("\n")

    return existing, changed


def render_table(offers: list[dict]) -> str:
    category_labels = {
        "ai-machine-learning": "AI & Machine Learning",
        "cloud-hosting": "Cloud & Hosting",
        "developer-tools": "Developer Tools",
        "education-learning": "Education & Learning",
        "domains-websites": "Domains & Websites",
        "databases-apis": "Databases & APIs",
        "design-productivity": "Design & Productivity",
        "security-monitoring": "Security & Monitoring",
    }

    active = sorted([o for o in offers if o.get("status") == "active"], key=lambda x: x["partner"].lower())
    other = sorted([o for o in offers if o.get("status") != "active"], key=lambda x: x["partner"].lower())
    status_counts = []
    for st in ("active", "needs-verification", "paused", "expired", "removed"):
        cnt = sum(1 for o in offers if o.get("status") == st)
        if cnt or st in ("active", "removed"):
            status_counts.append(f"**{cnt}** {st}")
    counts_str = ", ".join(status_counts)

    lines = [
        "> **Most Popular:** [GitHub Copilot Student](https://github.com/features/copilot) · [JetBrains IDEs](https://www.jetbrains.com/community/education/) · [Microsoft Azure (\$100 Credit)](https://azure.microsoft.com/en-us/free/students/) · [Namecheap (.me Domain)](https://nc.me/) · [Notion Education](https://www.notion.so/students)",
        "",
        f"**{len(offers)}** offers ({counts_str}) — automatically checked daily against the official GitHub Student Developer Pack. Offer details and availability may change; always confirm them with the official partner:",
        "",
        "| Partner | Benefit | Duration | Category | Status |",
        "| :---: | :--- | :--- | :--- | :--- |",
    ]

    for o in active + other:
        name = o["partner"]
        url = o.get("official_offer_url", PACK_URL)
        domain = urlparse(url).netloc or "github.com"
        icon = f'<img src="https://www.google.com/s2/favicons?domain={domain}&sz=64" width="28" height="28" alt="{name}" />'
        benefit = o.get("benefit", "").replace("|", "\\|")
        duration = o.get("duration", "While student")
        cat = category_labels.get(o.get("category", ""), o.get("category", "Developer Tools"))
        status = o.get("status", "active")
        lines.append(f"| {icon}<br />[{name}]({url}) | {benefit} | {duration} | {cat} | `{status}` |")

    return "\n".join(lines)


def update_readme(offers: list[dict]) -> bool:
    content = README_PATH.read_text(encoding="utf-8")
    pattern = re.compile(
        r"(## 2\. GitHub Student Developer Pack Active Benefits\s*\n\n).*?(\n\n---)",
        re.DOTALL,
    )
    table_md = render_table(offers)
    new_content, count = pattern.subn(rf"\1{table_md}\2", content, count=1)
    if count and new_content != content:
        README_PATH.write_text(new_content, encoding="utf-8")
        return True
    return False


def update_category_pages(offers: list[dict]) -> bool:
    benefits_dir = ROOT / "benefits"
    if not benefits_dir.exists():
        return False

    by_cat: dict[str, list[dict]] = {}
    for o in offers:
        cat = o.get("category", "developer-tools")
        by_cat.setdefault(cat, []).append(o)

    changed = False
    for cat, cat_offers in by_cat.items():
        path = benefits_dir / f"{cat}.md"
        if not path.exists():
            continue
        existing_lines = path.read_text(encoding="utf-8").splitlines()
        header = []
        for line in existing_lines:
            if line.startswith("| Partner"):
                break
            header.append(line)

        sorted_offers = sorted(cat_offers, key=lambda x: (x.get("status") != "active", x["partner"].lower()))
        table = [
            "| Partner | Benefit | Duration | Status | Last Verified |",
            "| :--- | :--- | :--- | :--- | :--- |",
        ]
        for o in sorted_offers:
            name = o["partner"]
            url = o.get("official_offer_url", PACK_URL)
            benefit = o.get("benefit", "").replace("|", "\\|")
            duration = o.get("duration", "While student")
            status = o.get("status", "active")
            verified = o.get("last_verified") or "Not verified"
            table.append(f"| [{name}]({url}) | {benefit} | {duration} | `{status}` | {verified} |")

        new_text = "\n".join(header + table) + "\n"
        if new_text != path.read_text(encoding="utf-8"):
            path.write_text(new_text, encoding="utf-8")
            changed = True
    return changed


def main() -> None:
    official = fetch_official_offers()
    print(f"Fetched {len(official)} offers from {PACK_URL}")
    if not official:
        print("No offers parsed; skipping update to avoid overwriting.")
        return
    offers, json_changed = sync_offers_json(official)
    readme_changed = update_readme(offers)
    cats_changed = update_category_pages(offers)
    print(f"JSON changed: {json_changed}, README changed: {readme_changed}, Categories changed: {cats_changed}")


if __name__ == "__main__":
    main()
