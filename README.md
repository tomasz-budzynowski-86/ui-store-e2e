# UniFi EU Store: cart total E2E test

Adds 6 in-stock devices to the cart on <https://eu.store.ui.com/eu/en> and checks that the cart holds exactly those devices and that its total equals the sum of their prices.

Requires Python 3.11+ and Chrome, Edge or Firefox. Selenium Manager handles the drivers.

## Setup and run

Windows (PowerShell):

```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest --headless
```

macOS / Linux:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest --headless
```

Report: `reports/report.html`. Cart screenshot: `reports/screenshots/cart_total.png`.

## CLI flags

| Flag | Values | Default |
|---|---|---|
| `--browser` | `chrome`, `edge`, `firefox` | `chrome` |
| `--headless` | on / off | off |

## Design notes

- **Cart items:** the product links in the cart must match the selected products (compared by the `/products/<slug>` part of the URL). Variants are not compared.
- **What is compared:** the sum of the "VAT & Surcharge incl." prices shown on the product pages against both totals on the cart page: `Total:` under the item table and `Total` in Order Details. The larger price on a page excludes the per-item "Memory Surcharge" and VAT, so it does not add up to the cart total.
- **Product selection:** the first products, in page order, with an enabled "Add to Cart" or "Select" button on their card. Each one is opened and added from its own page with the preselected variant. Products that turn out to be sold out there are skipped.
- **Category check:** only products whose URL belongs to the opened category are picked, so cards left over from the previous page are ignored.
- **Prices:** European format (`1.827,78 €`). Any other grouping raises an error rather than being read partially (`tests/test_utils.py`).
- **Camera Security:** the store calls this category "Physical Security". Only products named "Camera ..." are picked.
- **Waits:** explicit waits only. After each add, both cart badges (header and bottom bar) must go up by one.
- **Locators:** class constants (static methods where they take a parameter). They matched the live site in December 2026, but the store can change at any time.
- **VAT:** the rate depends on the visitor's country. Both sides of the assertion come from the same session, so they use the same rate.
