"""
NotificationClient - A simplified API integration module.

This client sends notifications (email, SMS) via an external API
and tracks delivery status.
"""

import requests


class NotificationError(Exception):
    pass


class NotificationClient:
    BASE_URL = "https://api.notifyservice.com/v2"

    def __init__(self, api_key):
        self.api_key = api_key
        self.session = requests.Session()

    def send_email(self, recipient, subject, body):
        """
        Send an email notification.
        Returns a dict with 'message_id', 'status', 'recipient'.
        Raises NotificationError if recipient is invalid or API fails.
        """
        if not recipient or "@" not in recipient:
            raise NotificationError(f"Invalid recipient: {recipient}")

        url = f"{self.BASE_URL}/email"
        payload = {
            "api_key": self.api_key,
            "to": recipient,
            "subject": subject,
            "body": body,
        }

        response = self.session.post(url, json=payload)

        if response.status_code == 422:
            raise NotificationError("Invalid request data")

        if response.status_code != 200:
            raise NotificationError(f"API error: {response.status_code}")

        data = response.json()

        return {
            "message_id": data["message"]["id"],
            "status": data["message"]["status"],
            "recipient": data["message"]["recipient"],
        }

    def get_delivery_status(self, message_id):
        """
        Check the delivery status of a sent message.
        Returns 'delivered', 'pending', or 'failed'.
        Raises NotificationError if message_id is not found.
        """
        url = f"{self.BASE_URL}/status/{message_id}"
        response = self.session.get(url)

        if response.status_code == 404:
            raise NotificationError(f"Message not found: {message_id}")

        if response.status_code != 200:
            raise NotificationError(f"API error: {response.status_code}")

        data = response.json()

        return data["result"]["status"]

    def send_bulk(self, recipients, subject, body):
        """
        Send the same email to multiple recipients.
        Returns a list of message_ids for successful sends.
        Skips invalid recipients instead of raising.
        recipients must be a non-empty list.
        """
        if len(recipients) == 0:
            raise NotificationError("recipients list cannot be empty")

        results = []
        for recipient in recipients:
            try:
                result = self.send_email(recipient, subject, body)
                results.append(result["message_id"])
            except NotificationError:
                continue

        return results
