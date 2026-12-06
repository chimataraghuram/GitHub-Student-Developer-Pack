# Offer Verification Policy

This document defines how offer statuses are assigned and updated in `data/offers.json`.

## Status Definitions

| Status | Meaning |
| :--- | :--- |
| `active` | Confirmed available in the current GitHub Student Developer Pack. |
| `needs-verification` | Newly discovered by automation or flagged for manual review; not yet independently confirmed. |
| `paused` | Temporarily unavailable or undergoing partner changes. |
| `expired` | Limited-time offer that is no longer valid. |
| `removed` | Confirmed removed from the GitHub Student Developer Pack. |

## `last_checked` vs. `last_verified`

- **`last_checked`**: Updated by automated checks when offer data changes.
- **`last_verified`**: Updated only when a maintainer or contributor manually confirms the offer details against the official GitHub Student Developer Pack and partner page (may be `null` for `needs-verification` offers).

## Review Rules

- Automated daily syncs never mark missing offers as `removed` on their own.
- Removed offers are never automatically reactivated.
- Changed partner URLs are logged for manual review before updating `official_offer_url`.
