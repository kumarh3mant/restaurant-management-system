from datetime import datetime

from restaurant.exceptions import InvalidOrderError


class Order:
    """Tracks line items and lifecycle status for a dine-in or takeaway order."""

    VALID_STATUSES = ("OPEN", "PREPARING", "SERVED", "BILLED", "CANCELLED")

    def __init__(self, order_id, table_number, customer_name="Guest"):
        order_id = order_id.strip().upper()
        if not order_id:
            raise InvalidOrderError("Order ID cannot be empty.")
        if table_number < 0:
            raise InvalidOrderError("Table number cannot be negative.")

        self.order_id = order_id
        # Table 0 represents takeaway orders
        self.table_number = int(table_number)
        self.customer_name = customer_name.strip() or "Guest"
        self.status = "OPEN"
        self.created_at = datetime.now()
        self._lines = {}

    def _ensure_editable(self):
        if not self.is_editable():
            raise InvalidOrderError(f"Order '{self.order_id}' is already {self.status.lower()}.")

    def is_editable(self):
        return self.status not in ("BILLED", "CANCELLED")

    def add_item(self, menu_item, quantity=1):
        self._ensure_editable()
        if not menu_item.available:
            raise InvalidOrderError(f"'{menu_item.name}' is sold out.")
        if quantity <= 0:
            raise InvalidOrderError("Quantity must be at least 1.")

        if menu_item.item_id in self._lines:
            item, old_qty = self._lines[menu_item.item_id]
            self._lines[menu_item.item_id] = (item, old_qty + quantity)
        else:
            self._lines[menu_item.item_id] = (menu_item, quantity)

    def remove_item(self, item_id, quantity=None):
        self._ensure_editable()

        key = item_id.strip().upper()
        if key not in self._lines:
            raise InvalidOrderError(f"Item '{key}' is not in order '{self.order_id}'.")

        menu_item, current_qty = self._lines[key]
        if quantity is not None and quantity <= 0:
            raise InvalidOrderError("Quantity to remove must be positive.")

        if quantity is None or quantity >= current_qty:
            del self._lines[key]
        else:
            self._lines[key] = (menu_item, current_qty - quantity)

    def calculate_subtotal(self):
        return round(sum(item.price * qty for item, qty in self._lines.values()), 2)

    def update_status(self, new_status):
        target = new_status.strip().upper()
        if target not in self.VALID_STATUSES:
            allowed = ", ".join(self.VALID_STATUSES)
            raise InvalidOrderError(f"Invalid status '{target}'. Expected one of: {allowed}")
        # Prevent reopening/modifying finalized orders
        if not self.is_editable() and target != self.status:
            raise InvalidOrderError(f"Cannot change status once order is {self.status}.")
        self.status = target

    def get_total_item_count(self):
        return sum(qty for _, qty in self._lines.values())

    def get_lines(self):
        return [self._lines[k] for k in sorted(self._lines)]

    def get_summary(self):
        table_text = f"Table {self.table_number}" if self.table_number > 0 else "Takeaway"
        out = [f"{self.order_id} ({table_text}) - {self.customer_name} [{self.status}]"]

        if not self._lines:
            out.append("  No items yet.")
            return "\n".join(out)

        for item, qty in self.get_lines():
            line_total = item.price * qty
            out.append(f"  * {item.name} x{qty} @ ${item.price:.2f} = ${line_total:.2f}")
        out.append(f"  Subtotal: ${self.calculate_subtotal():.2f}")
        return "\n".join(out)

    def __str__(self):
        return self.get_summary()
