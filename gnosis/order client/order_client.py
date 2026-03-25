"""
OrderClient - A simplified API integration module.

This client manages orders for an e-commerce platform.
Business rules:
- Orders can be in states: 'pending', 'confirmed', 'shipped', 'delivered', 'cancelled'
- Only 'pending' orders can be cancelled
- Only 'confirmed' orders can be shipped
- Total price = sum of (item quantity * item unit_price) for all items in the order
"""

import requests


class OrderError(Exception):
    pass


class OrderClient:
    BASE_URL = "https://api.ordersvc.com/v1"

    def __init__(self, api_key):
        self.api_key = api_key
        self.session = requests.Session()

    def get_order(self, order_id):
        """
        Fetch an order by ID.
        Returns a dict with 'order_id', 'status', 'items', 'total_price'.
        total_price is calculated from the items, not pulled from the API response.
        Raises OrderError if order not found.
        """
        url = f"{self.BASE_URL}/orders/{order_id}"
        response = self.session.get(url)

        if response.status_code == 404:
            raise OrderError(f"Order not found: {order_id}")

        if response.status_code != 200:
            raise OrderError(f"API error: {response.status_code}")

        data = response.json()
        items = data["order"]["items"]

        total_price = sum(item["unit_price"] * item["quantity"] for item in items)

        return {
            "order_id": data["order"]["id"],
            "status": data["order"]["status"],
            "items": items,
            "total_price": total_price,
        }

    def cancel_order(self, order_id):
        """
        Cancel an order.
        First fetches the order to check its status.
        Only cancels if status is 'pending' — raises OrderError otherwise.
        Returns a dict with 'order_id' and 'status' (should be 'cancelled').
        """
        url = f"{self.BASE_URL}/orders/{order_id}"
        response = self.session.get(url)

        if response.status_code == 404:
            raise OrderError(f"Order not found: {order_id}")

        if response.status_code != 200:
            raise OrderError(f"API error: {response.status_code}")

        data = response.json()
        current_status = data["order"]["status"]


        if current_status == "confirmed" or current_status == "shipped":
            raise OrderError(f"Order cannot be cancelled, status is: {current_status}")

        cancel_url = f"{self.BASE_URL}/orders/{order_id}/cancel"
        cancel_response = self.session.post(cancel_url, json={"api_key": self.api_key})

        if cancel_response.status_code != 200:
            raise OrderError(f"API error: {cancel_response.status_code}")

        cancel_data = cancel_response.json()

        return {
            "order_id": cancel_data["order"]["id"],
            "status": cancel_data["order"]["status"],
        }

    def get_cancellable_orders(self, orders):
        """
        Given a list of order dicts (each with 'order_id' and 'status'),
        return only the order_ids that are eligible for cancellation (status == 'pending').
        """
       
        return [o["order_id"] for o in orders if o["status"] == "pending"]
