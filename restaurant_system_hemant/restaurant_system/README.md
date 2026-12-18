# Restaurant Order & Billing CLI

Command-line application in Python (standard library only) for managing a restaurant menu, dine-in/takeaway orders, billing, and sales logs.

## Features

- **Menu management**: view, search, add, update prices, toggle availability, remove items, and persist changes to `data/menu.csv`.
- **Order tracking**: create dine-in (`table_number > 0`) or takeaway (`0`) orders, adjust item quantities, and track status (`OPEN`, `PREPARING`, `SERVED`, `BILLED`, `CANCELLED`).
- **Billing & receipts**: supports optional discounts up to 50%, 5% tax + 5% service charge on the discounted subtotal, and `CASH`, `CARD`, or `UPI` payments.
- **Persistence**: exports paid receipts to `data/receipts/BILL-XXXX.txt` and appends records to `data/sales_history.csv`.

## Usage

Run the CLI:

```bash
python main.py
```

Run the test suite:

```bash
python -m unittest discover -s tests -v
```
