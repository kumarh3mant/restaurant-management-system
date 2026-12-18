from datetime import datetime

from restaurant.exceptions import BillingError


class Bill:
    """Computes discounts, tax, service charge, and formatted receipts for an order."""

    DEFAULT_TAX_RATE = 0.05
    DEFAULT_SERVICE_RATE = 0.05
    MAX_DISCOUNT_PERCENT = 50.0
    VALID_PAYMENT_METHODS = ("CASH", "CARD", "UPI")
    RECEIPT_WIDTH = 45

    def __init__(self, bill_id, order, tax_rate=DEFAULT_TAX_RATE, service_charge_rate=DEFAULT_SERVICE_RATE):
        bill_id = bill_id.strip().upper()
        if not bill_id:
            raise BillingError("Bill ID cannot be empty.")
        if order.status == "CANCELLED":
            raise BillingError("Cannot bill a cancelled order.")
        if order.status == "BILLED":
            raise BillingError("This order is already billed.")
        if order.get_total_item_count() == 0:
            raise BillingError("Cannot generate a bill for an empty order.")
        if tax_rate < 0 or service_charge_rate < 0:
            raise BillingError("Tax and service charge rates cannot be negative.")

        self.bill_id = bill_id
        self.order = order
        self.tax_rate = float(tax_rate)
        self.service_charge_rate = float(service_charge_rate)
        self.discount_percent = 0.0
        self.is_paid = False
        self.payment_method = None
        self.created_at = datetime.now()

    def apply_discount(self, percent):
        if self.is_paid:
            raise BillingError("Bill is already paid.")
        if percent < 0 or percent > self.MAX_DISCOUNT_PERCENT:
            raise BillingError(f"Discount must be between 0% and {self.MAX_DISCOUNT_PERCENT:.0f}%.")
        self.discount_percent = round(float(percent), 2)

    def calculate_discount_amount(self):
        subtotal = self.order.calculate_subtotal()
        return round(subtotal * (self.discount_percent / 100.0), 2)

    def _after_discount(self):
        # Tax and service charge apply to the post-discount subtotal
        return self.order.calculate_subtotal() - self.calculate_discount_amount()

    def calculate_tax(self):
        return round(self._after_discount() * self.tax_rate, 2)

    def calculate_service_charge(self):
        return round(self._after_discount() * self.service_charge_rate, 2)

    def calculate_total(self):
        total = self._after_discount() + self.calculate_tax() + self.calculate_service_charge()
        return round(total, 2)

    def mark_paid(self, payment_method):
        if self.is_paid:
            raise BillingError(f"Bill '{self.bill_id}' is already marked paid.")

        method = payment_method.strip().upper()
        if method not in self.VALID_PAYMENT_METHODS:
            opts = ", ".join(self.VALID_PAYMENT_METHODS)
            raise BillingError(f"Invalid payment method '{method}'. Use: {opts}")

        self.payment_method = method
        self.is_paid = True
        self.order.update_status("BILLED")

    @staticmethod
    def _format_summary_row(label, amount_str, width=RECEIPT_WIDTH):
        return f"{label:<{width - len(amount_str)}}{amount_str}"

    def generate_receipt_text(self, restaurant_name="Downtown Bistro"):
        subtotal = self.order.calculate_subtotal()
        discount = self.calculate_discount_amount()
        tax = self.calculate_tax()
        service = self.calculate_service_charge()
        total = self.calculate_total()

        table_info = f"Table {self.order.table_number}" if self.order.table_number > 0 else "Takeaway"
        status_line = f"PAID ({self.payment_method})" if self.is_paid else "UNPAID"
        sep = "-" * self.RECEIPT_WIDTH
        banner = "=" * self.RECEIPT_WIDTH

        lines = [
            banner,
            restaurant_name.center(self.RECEIPT_WIDTH),
            "RECEIPT".center(self.RECEIPT_WIDTH),
            banner,
            f"Bill No  : {self.bill_id}",
            f"Order    : {self.order.order_id} ({table_info})",
            f"Customer : {self.order.customer_name}",
            f"Date     : {self.created_at.strftime('%Y-%m-%d %H:%M:%S')}",
            sep,
            f"{'Item':<20} {'Qty':>4} {'Rate':>8} {'Amt':>10}",
            sep,
        ]

        for item, qty in self.order.get_lines():
            amt = item.price * qty
            lines.append(f"{item.name[:20]:<20} {qty:>4} ${item.price:>7.2f} ${amt:>9.2f}")

        lines.extend([
            sep,
            self._format_summary_row("Subtotal:", f"${subtotal:>8.2f}"),
            self._format_summary_row(f"Discount ({self.discount_percent:.1f}%):", f"-${discount:>8.2f}"),
            self._format_summary_row(f"Tax ({self.tax_rate * 100:.1f}%):", f"${tax:>8.2f}"),
            self._format_summary_row(f"Service ({self.service_charge_rate * 100:.1f}%):", f"${service:>8.2f}"),
            banner,
            self._format_summary_row("TOTAL:", f"${total:>8.2f}"),
            f"Status: {status_line}",
            banner,
            "Thanks for visiting!".center(self.RECEIPT_WIDTH),
            banner,
        ])
        return "\n".join(lines)

    def to_csv_row(self):
        return [
            self.bill_id,
            self.order.order_id,
            self.order.customer_name,
            f"{self.order.calculate_subtotal():.2f}",
            f"{self.calculate_discount_amount():.2f}",
            f"{self.calculate_tax():.2f}",
            f"{self.calculate_service_charge():.2f}",
            f"{self.calculate_total():.2f}",
            self.payment_method or "UNPAID",
            self.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        ]

    def __str__(self):
        return self.generate_receipt_text()
