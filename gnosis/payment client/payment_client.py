"""
PaymentClient - A simplified API integration module.

This client processes payments and refunds via an external payment API.
"""

import requests


class PaymentError(Exception):
    pass


class PaymentClient:
    BASE_URL = "https://api.paymentsvc.com/v1"

    def __init__(self, api_key):
        self.api_key = api_key
        self.session = requests.Session()

    def charge(self, amount, currency, card_token):
        """
        Charge a payment card.
        Returns a dict with 'charge_id', 'amount', 'currency', 'status'.
        Raises PaymentError if amount is invalid or API fails.
        """
        if amount <= 0:
            raise PaymentError("Amount must be greater than zero")

        url = f"{self.BASE_URL}/charges"
        payload = {
            "api_key": self.api_key,
            "amount": amount,
            "currency": currency,
            "card_token": card_token,
        }

        response = self.session.post(url, json=payload)

        if response.status_code == 402:
            raise PaymentError("Payment declined")

        if response.status_code != 200:
            raise PaymentError(f"API error: {response.status_code}")

        data = response.json()

        return {
            "charge_id": data["charge"]["id"],
            "amount": data["charge"]["amount"],
            "currency": data["charge"]["currency"],
            "status": data["charge"]["status"],
        }

    def refund(self, charge_id, amount=None):
        """
        Refund a charge, optionally partially.
        Returns a dict with 'refund_id' and 'amount_refunded'.
        Raises PaymentError if charge_id is not found.
        """
        url = f"{self.BASE_URL}/refunds"
        payload = {"api_key": self.api_key, "charge_id": charge_id}

        if amount is not None:
            payload["amount"] = amount

        response = self.session.post(url, json=payload)

        if response.status_code == 404:
            raise PaymentError(f"Charge not found: {charge_id}")

        if response.status_code != 200:
            raise PaymentError(f"API error: {response.status_code}")

        data = response.json()

        return {
            "refund_id": data["refund"]["id"],
            "amount_refunded": data["refund"]["amount_refunded"],
        }

    def get_charge(self, charge_id):
        """
        Look up a charge by ID.
        Returns a dict with 'charge_id', 'amount', 'status'.
        Raises PaymentError if not found.
        """
        url = f"{self.BASE_URL}/charges/{charge_id}"

        response = self.session.get(url)

        if response.status_code == 404:
            raise PaymentError(f"Charge not found: {charge_id}")

        if response.status_code != 200:
            raise PaymentError(f"API error: {response.status_code}")

        data = response.json()

        return {
            "charge_id": data["charge"]["id"],
            "amount": data["charge"]["amount"],
            "status": data["charge"]["status"],
        }
