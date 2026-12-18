import csv
from pathlib import Path

from restaurant.exceptions import DuplicateMenuItemError, StorageError
from restaurant.menu import Menu, MenuItem


class DataManager:
    """Handles CSV persistence for menu items, sales history, and text receipts."""

    MENU_HEADERS = ["item_id", "name", "category", "price", "available"]
    SALES_HEADERS = [
        "bill_id",
        "order_id",
        "customer_name",
        "subtotal",
        "discount",
        "tax",
        "service_charge",
        "total",
        "payment_method",
        "timestamp",
    ]

    def __init__(self, data_dir="data"):
        self.data_dir = Path(data_dir)
        self.menu_file = self.data_dir / "menu.csv"
        self.sales_file = self.data_dir / "sales_history.csv"
        self.receipts_dir = self.data_dir / "receipts"

    def ensure_directories(self):
        try:
            self.data_dir.mkdir(parents=True, exist_ok=True)
            self.receipts_dir.mkdir(parents=True, exist_ok=True)
        except OSError as e:
            raise StorageError(f"Could not create data folders: {e}")

    def load_menu(self, restaurant_name="Downtown Bistro"):
        menu = Menu(restaurant_name=restaurant_name)
        if not self.menu_file.exists():
            return menu

        try:
            with open(self.menu_file, "r", encoding="utf-8", newline="") as f:
                reader = csv.reader(f)
                header = next(reader, None)
                if header is None:
                    return menu

                for line_no, row in enumerate(reader, start=2):
                    if not row:
                        continue
                    try:
                        menu.add_item(MenuItem.from_csv_row(row))
                    except (ValueError, DuplicateMenuItemError) as e:
                        raise StorageError(f"Bad menu row on line {line_no}: {e}")
        except (OSError, csv.Error) as e:
            raise StorageError(f"Failed to read {self.menu_file}: {e}")

        return menu

    def save_menu(self, menu):
        self.ensure_directories()
        try:
            with open(self.menu_file, "w", encoding="utf-8", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(self.MENU_HEADERS)
                for item in menu.list_items():
                    writer.writerow(item.to_csv_row())
        except (OSError, csv.Error) as e:
            raise StorageError(f"Failed to save {self.menu_file}: {e}")

    def save_receipt(self, bill, restaurant_name="Downtown Bistro"):
        self.ensure_directories()
        out_path = self.receipts_dir / f"{bill.bill_id}.txt"
        try:
            with open(out_path, "w", encoding="utf-8") as f:
                f.write(bill.generate_receipt_text(restaurant_name))
        except OSError as e:
            raise StorageError(f"Could not save receipt '{out_path}': {e}")
        return out_path

    def append_sale_record(self, bill):
        self.ensure_directories()
        write_header = not self.sales_file.exists() or self.sales_file.stat().st_size == 0
        try:
            with open(self.sales_file, "a", encoding="utf-8", newline="") as f:
                writer = csv.writer(f)
                if write_header:
                    writer.writerow(self.SALES_HEADERS)
                writer.writerow(bill.to_csv_row())
        except (OSError, csv.Error) as e:
            raise StorageError(f"Could not update sales log: {e}")

    def _next_sequence_for(self, column, prefix):
        """Return max numeric suffix + 1 for IDs like BILL-0001 or ORD-0001."""
        if not self.sales_file.exists():
            return 1

        max_num = 0
        try:
            with open(self.sales_file, "r", encoding="utf-8", newline="") as f:
                for row in csv.DictReader(f):
                    val = (row.get(column) or "").strip().upper()
                    if val.startswith(prefix):
                        suffix = val.split("-", 1)[1]
                        if suffix.isdigit():
                            max_num = max(max_num, int(suffix))
        except (OSError, csv.Error):
            return 1

        return max_num + 1

    def next_bill_number(self):
        return self._next_sequence_for("bill_id", "BILL-")

    def next_order_number(self):
        return self._next_sequence_for("order_id", "ORD-")

    def load_sales_summary(self):
        if not self.sales_file.exists():
            return {"total_bills": 0, "total_revenue": 0.0}

        count = 0
        revenue = 0.0
        try:
            with open(self.sales_file, "r", encoding="utf-8", newline="") as f:
                for row in csv.DictReader(f):
                    if not any(row.values()):
                        continue
                    count += 1
                    revenue += float(row.get("total") or 0.0)
        except (OSError, csv.Error, ValueError) as e:
            raise StorageError(f"Could not read sales history: {e}")

        return {"total_bills": count, "total_revenue": round(revenue, 2)}
