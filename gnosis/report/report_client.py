"""
ReportClient - A simplified API integration module.

This client fetches sales data and generates summary reports.

Business rules:
- A transaction is 'high_value' if amount > 1000
- A daily summary contains the total sales, transaction count, and average transaction value
- Average = total_sales / transaction_count (do not include transactions with amount == 0)
- Only 'completed' transactions should be included in summaries
- A report is considered 'empty' if it contains no completed transactions
"""

import requests


class ReportError(Exception):
    pass


class ReportClient:
    BASE_URL = "https://api.reportsvc.com/v1"

    def __init__(self, api_key):
        self.api_key = api_key
        self.session = requests.Session()

    def get_transactions(self, date):
        """
        Fetch all transactions for a given date (format: 'YYYY-MM-DD').
        Returns a list of transaction dicts, each with:
          'transaction_id', 'amount', 'status', 'is_high_value'
        is_high_value is calculated locally — not pulled from the API.
        Raises ReportError if date is invalid or API fails.
        """
        url = f"{self.BASE_URL}/transactions"
        response = self.session.get(url, params={"date": date, "api_key": self.api_key})

        if response.status_code == 400:
            raise ReportError(f"Invalid date: {date}")

        if response.status_code != 200:
            raise ReportError(f"API error: {response.status_code}")

        data = response.json()
        transactions = []

        for txn in data["transactions"]:
            transactions.append({
                "transaction_id": txn["id"],
                "amount": txn["amount"],
                "status": txn["status"],
                "is_high_value": txn["amount"] > 1000,
            })

        return transactions

    def summarise_transactions(self, transactions):
        """
        Given a list of transaction dicts, return a summary dict with:
          'total_sales', 'transaction_count', 'average_transaction_value', 'is_empty'
        Only include 'completed' transactions.
        is_empty is True if there are no completed transactions.
        average_transaction_value = total_sales / transaction_count.
        If there are no completed transactions, average_transaction_value should be 0.
        """
        completed = [t for t in transactions if t["status"] == "completed"]

        total_sales = 0
        for t in completed:
            total_sales += t["amount"]

        transaction_count = len(completed)
        is_empty = transaction_count == 0

        if is_empty:
            average = 0
        else:
            average = total_sales / transaction_count

        return {
            "total_sales": total_sales,
            "transaction_count": transaction_count,
            "average_transaction_value": average,
            "is_empty": is_empty,
        }

    def get_daily_report(self, date):
        """
        Fetch transactions for a date and return a full daily report.
        Returns a dict with 'date', 'summary', and 'high_value_transactions'.
        high_value_transactions is a list of transaction_ids where is_high_value is True.
        Raises ReportError if no transactions found for date.
        """
        url = f"{self.BASE_URL}/transactions"
        response = self.session.get(url, params={"date": date, "api_key": self.api_key})

        if response.status_code == 400:
            raise ReportError(f"Invalid date: {date}")

        if response.status_code != 200:
            raise ReportError(f"API error: {response.status_code}")

        data = response.json()
        transactions = data["transactions"]

        if not transactions:
            raise ReportError(f"No transactions found for date: {date}")

        processed = []
        for txn in transactions:
            processed.append({
                "transaction_id": txn["id"],
                "amount": txn["amount"],
                "status": txn["status"],
                "is_high_value": txn["amount"] > 1000,
            })

        summary = self.summarise_transactions(processed)

        high_value = [t["transaction_id"] for t in processed if t["is_high_value"]]

        return {
            "date": date,
            "summary": summary,
            "high_value_transactions": high_value,
        }
