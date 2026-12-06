# Changelog

All notable changes to the GitHub Student Developer Pack directory are documented in this file.

## Legend

- 🟢 **Added** — New partner offer added
- 🟡 **Updated** — Existing offer terms, duration, or eligibility changed
- 🔴 **Removed** — Offer expired or no longer available
- ⏸️ **Paused** — Offer temporarily unavailable

## [Unreleased]

### 🟢 Added
- Synced all **84** official GitHub Student Developer Pack offers (`83` active, `1` removed) in `data/offers.json` and `README.md`.
- Added centered partner logos (`28×28`) in `README.md` Section 2 and category icons in Section 3.
- Added daily automated sync (`scripts/sync_offers.py` + `.github/workflows/sync-offers.yml`) that opens Pull Requests with auto-merge enabled.
- Added unit tests (`tests/test_sync_offers.py`) and integrated them into `.github/workflows/validate-data.yml`.
- Initial repository structure, `README.md`, `CONTRIBUTING.md`, `docs/`, `benefits/`, `roadmaps/`, and `data/offers.json`.

### 🟡 Updated
- Hardened `sync_offers.py` to avoid automatic removals, avoid timestamp-only PRs, and log changed partner URLs for review.
- Expanded `README.md` Sections 4, 5, 6, 7, and added Section 8 (Developer).
