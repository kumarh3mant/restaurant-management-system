from pathlib import Path

from restaurant import Bill, DataManager, Menu, MenuItem, Order, RestaurantError


class RestaurantCLI:
    """Terminal interface for the menu, orders and billing."""

    def __init__(self, data_dir=None):
        base = Path(__file__).resolve().parent
        self.storage = DataManager(Path(data_dir) if data_dir else base / "data")
        self.restaurant_name = "Downtown Bistro"
        self.menu = self._load_menu()
        self.orders = {}
        # pick up numbering where the sales log left off
        self.next_order = self.storage.next_order_number()
        self.next_bill = self.storage.next_bill_number()

    def _load_menu(self):
        try:
            return self.storage.load_menu(self.restaurant_name)
        except RestaurantError as err:
            print(f"Warning: {err} Starting with an empty menu.")
            return Menu(self.restaurant_name)

    # ---- input helpers ----

    def _ask_number(self, prompt, cast, error_msg):
        while True:
            try:
                return cast(input(prompt).strip())
            except ValueError:
                print(error_msg)

    def _ask_int(self, prompt):
        return self._ask_number(prompt, int, "Enter a whole number.")

    def _ask_float(self, prompt):
        return self._ask_number(prompt, float, "Enter a valid number.")

    def _run_submenu(self, title, options, handlers):
        """Show a numbered menu in a loop until the user picks 0."""
        while True:
            print(f"\n-- {title} --")
            for number, label in options:
                print(f"{number}. {label}")
            print("0. Back")

            choice = input("Choice: ").strip()
            if choice == "0":
                return
            handler = handlers.get(choice)
            if handler is None:
                print(f"Pick a valid option (0-{len(options)}).")
                continue
            try:
                handler()
            except (RestaurantError, ValueError) as err:
                print(f"Error: {err}")

    # ---- menu management ----

    def _show_menu(self, only_available=False):
        items = self.menu.list_items(only_available=only_available)
        print(f"\n--- {self.restaurant_name} Menu ({len(items)}) ---")
        if not items:
            print("(empty)")
        for item in items:
            print(item.format_display())

    def _search_menu(self):
        matches = self.menu.search_by_name(input("Search: "))
        if not matches:
            print("No items matched.")
        for item in matches:
            print(item.format_display())

    def _add_menu_item(self):
        item_id = input("Item ID (e.g. M09): ")
        name = input("Name: ")
        category = input("Category (Starters/Mains/Desserts/Beverages): ")
        price = self._ask_float("Price ($): ")
        self.menu.add_item(MenuItem(item_id, name, category, price))
        print("Item added.")

    def _change_price(self):
        item = self.menu.get_item(input("Item ID: "))
        item.update_price(self._ask_float("New price ($): "))
        print(f"Updated {item.name} -> ${item.price:.2f}")

    def _toggle_availability(self):
        item = self.menu.get_item(input("Item ID: "))
        item.set_availability(not item.available)
        state = "available" if item.available else "sold out"
        print(f"{item.name} is now {state}.")

    def _delete_menu_item(self):
        removed = self.menu.remove_item(input("Item ID: "))
        print(f"Deleted '{removed.name}'.")

    def _save_menu(self):
        self.storage.save_menu(self.menu)
        print(f"Saved menu to {self.storage.menu_file}")

    def manage_menu(self):
        options = [
            ("1", "View menu"),
            ("2", "Search item"),
            ("3", "Add item"),
            ("4", "Change price"),
            ("5", "Toggle availability"),
            ("6", "Delete item"),
            ("7", "Save menu to CSV"),
        ]
        handlers = {
            "1": self._show_menu,
            "2": self._search_menu,
            "3": self._add_menu_item,
            "4": self._change_price,
            "5": self._toggle_availability,
            "6": self._delete_menu_item,
            "7": self._save_menu,
        }
        self._run_submenu("Menu Management", options, handlers)

    # ---- orders ----

    def _pick_order(self):
        if not self.orders:
            print("No orders yet.")
            return None
        print("Orders:", ", ".join(sorted(self.orders)))
        order_id = input("Order ID: ").strip().upper()
        order = self.orders.get(order_id)
        if order is None:
            print(f"Order '{order_id}' not found.")
        return order

    def _add_items(self, order):
        self._show_menu(only_available=True)
        while True:
            item_id = input("Item ID to add (or 'done'): ").strip()
            if item_id.lower() == "done":
                return
            try:
                menu_item = self.menu.get_item(item_id)
                qty = self._ask_int(f"Qty for {menu_item.name}: ")
                order.add_item(menu_item, qty)
                print(f"Added {qty} x {menu_item.name}")
            except RestaurantError as err:
                print(f"Error: {err}")

    def _new_order(self):
        table = self._ask_int("Table number (0 for takeaway): ")
        customer = input("Customer name: ")
        order_id = f"ORD-{self.next_order:04d}"
        order = Order(order_id, table, customer)
        self.orders[order_id] = order
        self.next_order += 1
        print(f"Created {order_id}.")
        self._add_items(order)

    def _add_to_order(self):
        order = self._pick_order()
        if order:
            self._add_items(order)

    def _remove_from_order(self):
        order = self._pick_order()
        if not order:
            return
        print(order.get_summary())
        item_id = input("Item ID to remove: ")
        qty = self._ask_int("Quantity to remove: ")
        order.remove_item(item_id, qty)
        print("Order updated.")

    def _change_status(self):
        order = self._pick_order()
        if not order:
            return
        status = input(f"New status ({', '.join(Order.VALID_STATUSES)}): ")
        order.update_status(status)
        print(f"{order.order_id} -> {order.status}")

    def _list_orders(self):
        if not self.orders:
            print("No orders yet.")
        for order in self.orders.values():
            print("\n" + order.get_summary())

    def manage_orders(self):
        options = [
            ("1", "New order"),
            ("2", "Add items to order"),
            ("3", "Remove item from order"),
            ("4", "Change order status"),
            ("5", "View all orders"),
        ]
        handlers = {
            "1": self._new_order,
            "2": self._add_to_order,
            "3": self._remove_from_order,
            "4": self._change_status,
            "5": self._list_orders,
        }
        self._run_submenu("Orders", options, handlers)

    # ---- billing and reports ----

    def process_billing(self):
        order = self._pick_order()
        if not order:
            return
        try:
            bill = Bill(f"BILL-{self.next_bill:04d}", order)
            discount = self._ask_float("Discount % (0 for none): ")
            if discount > 0:
                bill.apply_discount(discount)

            print("\n" + bill.generate_receipt_text(self.restaurant_name))
            methods = "/".join(Bill.VALID_PAYMENT_METHODS)
            bill.mark_paid(input(f"Payment method ({methods}): "))

            path = self.storage.save_receipt(bill, self.restaurant_name)
            self.storage.append_sale_record(bill)
            self.next_bill += 1
            print(f"\nPaid. Receipt saved to {path}")
        except RestaurantError as err:
            print(f"Billing failed: {err}")

    def view_sales_report(self):
        try:
            summary = self.storage.load_sales_summary()
        except RestaurantError as err:
            print(f"Could not load sales report: {err}")
            return
        # billed and cancelled orders are finished, so don't count them as open
        open_orders = [o for o in self.orders.values() if o.is_editable()]
        print("\n-- Sales Summary --")
        print(f"Paid bills   : {summary['total_bills']}")
        print(f"Total sales  : ${summary['total_revenue']:.2f}")
        print(f"Open orders  : {len(open_orders)}")

    def run(self):
        print(f"=== {self.restaurant_name} ===")
        actions = {
            "1": self.manage_menu,
            "2": self.manage_orders,
            "3": self.process_billing,
            "4": self.view_sales_report,
        }
        while True:
            print("\n1. Manage menu")
            print("2. Manage orders")
            print("3. Billing & checkout")
            print("4. Sales report")
            print("0. Exit")

            choice = input("Choice: ").strip()
            if choice == "0":
                return
            action = actions.get(choice)
            if action:
                action()
            else:
                print("Invalid option.")


def main():
    try:
        RestaurantCLI().run()
    except (KeyboardInterrupt, EOFError):
        print("\nBye.")


if __name__ == "__main__":
    main()
