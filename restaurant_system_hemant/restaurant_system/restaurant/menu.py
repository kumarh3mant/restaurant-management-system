from restaurant.exceptions import DuplicateMenuItemError, MenuItemNotFoundError


class MenuItem:
    """Represents a single dish or drink on the restaurant menu."""

    def __init__(self, item_id, name, category, price, available=True):
        item_id = item_id.strip().upper()
        name = name.strip()
        category = category.strip().title()

        if not item_id:
            raise ValueError("Item ID cannot be empty.")
        if not name:
            raise ValueError("Item name cannot be empty.")
        if not category:
            raise ValueError("Category cannot be empty.")
        if price <= 0:
            raise ValueError("Price must be greater than zero.")

        self.item_id = item_id
        self.name = name
        self.category = category
        self.price = round(float(price), 2)
        self.available = bool(available)

    def update_price(self, new_price):
        if new_price <= 0:
            raise ValueError("New price must be greater than zero.")
        self.price = round(float(new_price), 2)

    def set_availability(self, is_available):
        self.available = bool(is_available)

    def to_csv_row(self):
        return [
            self.item_id,
            self.name,
            self.category,
            f"{self.price:.2f}",
            "true" if self.available else "false",
        ]

    def format_display(self):
        status = "Available" if self.available else "Sold Out"
        return f"[{self.item_id}] {self.name:<22} | {self.category:<10} | ${self.price:>6.2f} ({status})"

    @classmethod
    def from_csv_row(cls, row):
        if len(row) != 5:
            raise ValueError(f"Expected 5 columns in menu CSV, got {len(row)}.")
        item_id, name, category, price_str, avail_str = row
        price = float(price_str)
        # Accept common boolean representations in case menu.csv is edited by hand
        available = avail_str.strip().lower() in ("true", "1", "yes")
        return cls(item_id, name, category, price, available)

    def __str__(self):
        return self.format_display()


class Menu:
    """In-memory catalog of menu items indexed by uppercase item_id."""

    def __init__(self, restaurant_name="Downtown Bistro"):
        self.restaurant_name = restaurant_name.strip() or "Downtown Bistro"
        self._items = {}

    def add_item(self, item):
        if item.item_id in self._items:
            raise DuplicateMenuItemError(f"Item '{item.item_id}' already exists on the menu.")
        self._items[item.item_id] = item

    def remove_item(self, item_id):
        key = item_id.strip().upper()
        if key not in self._items:
            raise MenuItemNotFoundError(f"Menu item '{key}' not found.")
        return self._items.pop(key)

    def get_item(self, item_id):
        key = item_id.strip().upper()
        if key not in self._items:
            raise MenuItemNotFoundError(f"Menu item '{key}' not found.")
        return self._items[key]

    def list_items(self, category=None, only_available=False):
        cat = category.strip().lower() if category else None
        items = [
            item
            for item in self._items.values()
            if (not cat or item.category.lower() == cat)
            and (not only_available or item.available)
        ]
        items.sort(key=lambda item: item.item_id)
        return items

    def search_by_name(self, keyword):
        query = keyword.strip().lower()
        if not query:
            return []
        return [item for item in self.list_items() if query in item.name.lower()]

    def get_categories(self):
        return sorted({item.category for item in self._items.values()})

    def __len__(self):
        return len(self._items)
