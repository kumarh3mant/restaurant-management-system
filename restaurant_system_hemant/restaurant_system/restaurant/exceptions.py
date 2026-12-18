"""Custom exceptions for the restaurant CLI."""


class RestaurantError(Exception):
    """Base exception for domain and storage errors."""


class MenuItemNotFoundError(RestaurantError):
    pass


class DuplicateMenuItemError(RestaurantError):
    pass


class InvalidOrderError(RestaurantError):
    pass


class BillingError(RestaurantError):
    pass


class StorageError(RestaurantError):
    pass
