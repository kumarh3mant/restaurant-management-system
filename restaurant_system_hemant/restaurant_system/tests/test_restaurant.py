import tempfile
import unittest
from pathlib import Path

from restaurant import (
    Bill,
    BillingError,
    DataManager,
    DuplicateMenuItemError,
    InvalidOrderError,
    Menu,
    MenuItem,
    MenuItemNotFoundError,
    Order,
    StorageError,
)


class TestMenu(unittest.TestCase):
    def test_menu_item_normalization_and_updates(self):
        item = MenuItem("m01", "Garlic Bread", "starters", 5.5)
        self.assertEqual(item.item_id, "M01")
        self.assertEqual(item.category, "Starters")
        self.assertTrue(item.available)

        item.update_price(6.0)
        self.assertEqual(item.price, 6.0)
        item.set_availability(False)
        self.assertFalse(item.available)

    def test_menu_item_rejects_non_positive_price(self):
        with self.assertRaises(ValueError):
            MenuItem("M02", "Bad Item", "Mains", -2.0)
        with self.assertRaises(ValueError):
            MenuItem("M02", "Zero Item", "Mains", 0)

    def test_add_search_and_remove_items(self):
        menu = Menu("Downtown Bistro")
        pizza = MenuItem("M03", "Margherita Pizza", "Mains", 12.0)
        cake = MenuItem("M06", "Chocolate Lava Cake", "Desserts", 7.5, False)
        menu.add_item(pizza)
        menu.add_item(cake)

        with self.assertRaises(DuplicateMenuItemError):
            menu.add_item(pizza)

        self.assertEqual(len(menu), 2)
        self.assertEqual(menu.get_categories(), ["Desserts", "Mains"])
        self.assertEqual(menu.list_items(only_available=True), [pizza])
        self.assertEqual(menu.search_by_name("pizza"), [pizza])

        removed = menu.remove_item("M06")
        self.assertEqual(removed, cake)
        with self.assertRaises(MenuItemNotFoundError):
            menu.get_item("M06")


class TestOrderAndBill(unittest.TestCase):
    def setUp(self):
        self.pizza = MenuItem("M03", "Margherita Pizza", "Mains", 12.0)
        self.soda = MenuItem("M07", "Fresh Lime Soda", "Beverages", 3.5)
        self.sold_out = MenuItem("M08", "Iced Coffee", "Beverages", 4.0, False)
        self.order = Order("ORD-0001", 4, "Rohan")

    def test_order_add_remove_and_subtotal(self):
        self.order.add_item(self.pizza, 2)
        self.order.add_item(self.soda, 1)
        self.order.add_item(self.soda, 2)

        self.assertEqual(self.order.get_total_item_count(), 5)
        self.assertAlmostEqual(self.order.calculate_subtotal(), 34.5)

        self.order.remove_item("M07", 1)
        self.assertAlmostEqual(self.order.calculate_subtotal(), 31.0)

        # Removing >= current qty drops the line completely
        self.order.remove_item("M07", 5)
        self.assertEqual(self.order.get_total_item_count(), 2)

    def test_sold_out_item_cannot_be_added(self):
        with self.assertRaises(InvalidOrderError):
            self.order.add_item(self.sold_out, 1)

    def test_billing_calculation_and_payment_lock(self):
        self.order.add_item(self.pizza, 2)
        bill = Bill("BILL-0001", self.order, tax_rate=0.05, service_charge_rate=0.05)
        bill.apply_discount(10.0)

        self.assertAlmostEqual(bill.calculate_discount_amount(), 2.4)
        self.assertAlmostEqual(bill.calculate_tax(), 1.08)
        self.assertAlmostEqual(bill.calculate_service_charge(), 1.08)
        self.assertAlmostEqual(bill.calculate_total(), 23.76)

        with self.assertRaises(BillingError):
            bill.mark_paid("VOUCHER")

        bill.mark_paid("CARD")
        self.assertTrue(bill.is_paid)
        self.assertEqual(self.order.status, "BILLED")

        with self.assertRaises(BillingError):
            Bill("BILL-0002", self.order)

        with self.assertRaises(InvalidOrderError):
            self.order.add_item(self.soda, 1)

    def test_discount_bounds_and_receipt_alignment(self):
        self.order.add_item(self.pizza, 2)
        bill = Bill("BILL-0001", self.order)

        with self.assertRaises(BillingError):
            bill.apply_discount(60.0)

        bill.apply_discount(10.0)
        receipt_lines = bill.generate_receipt_text().splitlines()
        summary_lines = [line for line in receipt_lines if line.startswith(("Subtotal:", "Discount", "Tax", "Service", "TOTAL:"))]
        self.assertEqual(len({len(line) for line in summary_lines}), 1)

    def test_cancelled_order_cannot_be_billed(self):
        self.order.add_item(self.pizza, 1)
        self.order.update_status("CANCELLED")
        with self.assertRaises(BillingError):
            Bill("BILL-0003", self.order)


class TestStorage(unittest.TestCase):
    def test_menu_save_and_load_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            storage = DataManager(Path(tmp))
            menu = Menu()
            pasta = MenuItem("M05", "Pasta Alfredo", "Mains", 14.0)
            menu.add_item(pasta)

            storage.save_menu(menu)
            loaded = storage.load_menu()
            self.assertEqual(len(loaded), 1)
            self.assertEqual(loaded.get_item("M05").name, "Pasta Alfredo")

    def test_receipt_sales_and_sequence_numbers(self):
        with tempfile.TemporaryDirectory() as tmp:
            storage = DataManager(Path(tmp))
            self.assertEqual(storage.next_bill_number(), 1)
            self.assertEqual(storage.next_order_number(), 1)

            pasta = MenuItem("M05", "Pasta Alfredo", "Mains", 14.0)
            order = Order("ORD-0010", 0, "Ananya")
            order.add_item(pasta, 2)
            bill = Bill("BILL-0010", order)
            bill.mark_paid("UPI")

            receipt_file = storage.save_receipt(bill)
            self.assertTrue(receipt_file.exists())
            text = receipt_file.read_text(encoding="utf-8")
            self.assertIn("BILL-0010", text)
            self.assertIn("Takeaway", text)

            storage.append_sale_record(bill)
            self.assertEqual(storage.next_bill_number(), 11)
            self.assertEqual(storage.next_order_number(), 11)

            summary = storage.load_sales_summary()
            self.assertEqual(summary["total_bills"], 1)
            self.assertAlmostEqual(summary["total_revenue"], bill.calculate_total())

    def test_bad_menu_csv_raises_storage_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            storage = DataManager(Path(tmp))
            storage.ensure_directories()
            storage.menu_file.write_text(
                "item_id,name,category,price,available\nM01,Bad,Mains,abc,true\n",
                encoding="utf-8",
            )
            with self.assertRaises(StorageError):
                storage.load_menu()


if __name__ == "__main__":
    unittest.main()
