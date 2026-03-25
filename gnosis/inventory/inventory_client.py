"""
InventoryClient - A simplified API integration module.

This client manages product inventory for a warehouse system.

Business rules:
- A product is considered 'low_stock' if quantity <= reorder_threshold
- A product is 'out_of_stock' if quantity == 0
- Restocking adds to the existing quantity, it does not replace it
- You cannot restock a product by 0 or a negative amount
- When reserving stock for an order, you cannot reserve more than what is available
"""

import requests


class InventoryError(Exception):
    pass


class InventoryClient:
    BASE_URL = "https://api.warehouse.com/v1"

    def __init__(self, api_key):
        self.api_key = api_key
        self.session = requests.Session()

    def get_product(self, product_id):
        """
        Fetch a product by ID.
        Returns a dict with 'product_id', 'name', 'quantity', 'reorder_threshold', 'stock_status'.
        stock_status is calculated locally — not pulled from the API.
          - 'out_of_stock' if quantity == 0
          - 'low_stock' if quantity <= reorder_threshold
          - 'ok' otherwise
        Raises InventoryError if product not found.
        """
        url = f"{self.BASE_URL}/products/{product_id}"
        response = self.session.get(url)

        if response.status_code == 404:
            raise InventoryError(f"Product not found: {product_id}")

        if response.status_code != 200:
            raise InventoryError(f"API error: {response.status_code}")

        data = response.json()
        quantity = data["product"]["quantity"]
        reorder_threshold = data["product"]["reorder_threshold"]

        if quantity == 0:
            stock_status = "out_of_stock"
        elif quantity <= reorder_threshold:
            stock_status = "low_stock"
        else:
            stock_status = "ok"

        return {
            "product_id": data["product"]["id"],
            "name": data["product"]["name"],
            "quantity": quantity,
            "reorder_threshold": reorder_threshold,
            "stock_status": stock_status,
        }

    def restock_product(self, product_id, amount):
        """
        Restock a product by adding 'amount' to its current quantity.
        Amount must be greater than 0.
        Returns a dict with 'product_id', 'previous_quantity', 'new_quantity'.
        new_quantity should be previous_quantity + amount.
        Raises InventoryError if amount is invalid or product not found.
        """
        if amount <= 0:
            raise InventoryError("Restock amount must be greater than zero")

        url = f"{self.BASE_URL}/products/{product_id}/restock"
        payload = {"api_key": self.api_key, "amount": amount}
        response = self.session.post(url, json=payload)

        if response.status_code == 404:
            raise InventoryError(f"Product not found: {product_id}")

        if response.status_code != 200:
            raise InventoryError(f"API error: {response.status_code}")

        data = response.json()
        previous_quantity = data["result"]["previous_quantity"]

        new_quantity = amount + previous_quantity

        return {
            "product_id": data["result"]["product_id"],
            "previous_quantity": previous_quantity,
            "new_quantity": new_quantity,
        }

    def reserve_stock(self, product_id, quantity_requested):
        """
        Reserve stock for an order.
        Fetches current product quantity first.
        Raises InventoryError if quantity_requested exceeds available quantity.
        Returns a dict with 'product_id', 'reserved', 'remaining'.
        remaining = current quantity - quantity_requested.
        """
        url = f"{self.BASE_URL}/products/{product_id}"
        response = self.session.get(url)

        if response.status_code == 404:
            raise InventoryError(f"Product not found: {product_id}")

        if response.status_code != 200:
            raise InventoryError(f"API error: {response.status_code}")

        data = response.json()
        available = data["product"]["quantity"]

        if quantity_requested > available:
            raise InventoryError(
                f"Not enough stock: requested {quantity_requested}, available {available}"
            )

        reserve_url = f"{self.BASE_URL}/products/{product_id}/reserve"
        reserve_resp = self.session.post(
            reserve_url,
            json={"api_key": self.api_key, "quantity": quantity_requested}
        )

        if reserve_resp.status_code != 200:
            raise InventoryError(f"API error: {reserve_resp.status_code}")


        reserve_data = reserve_resp.json()

        remaining = available - quantity_requested
        return {
            "product_id": product_id,
            "reserved": quantity_requested,
            "remaining": remaining
        }
