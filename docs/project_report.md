# Project report

## Problem
GreenLeaf Grocers tracked stock and sales by hand, leading to late restocking, expiry losses,
billing errors and no view of which products earn the most.

## Design
A server-rendered Flask app over SQLite. Business rules (`models.py`) are separate from HTTP routes,
so they can be tested directly. Analysis uses pandas; charts are drawn with matplotlib on the server.

| Decision | Reason |
|---|---|
| Money stored as integer paise | Avoids floating-point rounding errors |
| Bill saved in one `BEGIN IMMEDIATE` transaction | Two cashiers cannot sell the same last item; a failed bill changes nothing |
| Products are soft-deleted | Old bills keep their product names |
| Expired products cannot be billed | Protects customers |
| Bill discount shared across lines in proportion | Product and category revenue match the amount collected |

## Definitions
- **Slow-moving:** fewer than 5 units sold in the last 30 days.
- **Low stock:** stock at or below the reorder level.
- **Stock turnover:** units sold in the period divided by current stock. This is an approximation,
  because stock history is not recorded.

## Challenges
- Keeping stock correct when the same product appears on two lines of one bill (quantities are merged before checking).
- Keeping category revenue consistent with discounted bill totals.
- Stopping CSV exports from being run as spreadsheet formulas.

## Limitations
- No bill cancellation or returns, no user-management screen, no login rate limiting.
- Run with `run.py` for local use; a real deployment needs a production server and HTTPS.
- Sample data is random, so its trends say nothing about a real shop.

## Learnings
Draft points to rewrite from your own experience: enforce rules in the database as well as in code;
use transactions for anything that changes several tables; test failure cases, not only success.

## Possible extensions
7-day sales forecast, barcode input, low-stock email alerts, Docker deployment.
