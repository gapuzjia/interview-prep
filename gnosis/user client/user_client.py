"""
UserClient - A simplified API integration module.

This client fetches and updates user profile data from an external API.
"""

import requests


class UserError(Exception):
    pass


class UserClient:
    BASE_URL = "https://api.userservice.com/v1"

    def __init__(self, api_key):
        self.api_key = api_key
        self.session = requests.Session()

    def get_user(self, user_id):
        """
        Fetch a user profile by ID.
        Returns a dict with 'user_id', 'name', 'email'.
        Raises UserError if user is not found or API fails.
        """
        url = f"{self.BASE_URL}/users/{user_id}"
        response = self.session.get(url)

        if response.status_code == 404:
            raise UserError(f"User not found: {user_id}")

        if response.status_code != 200:
            raise UserError(f"API error: {response.status_code}")

        data = response.json()

        return {
            "user_id": data["user"]["id"],
            "name": data["user"]["name"],
            "email": data["user"]["email"],
        }

    def update_email(self, user_id, new_email):
        """
        Update a user's email address.
        Returns a dict with 'user_id' and 'updated_email'.
        Raises UserError if the email is invalid or user not found.
        """
        if "@" not in new_email:
            raise UserError(f"Invalid email: {new_email}")

        url = f"{self.BASE_URL}/users/{user_id}/email"
        payload = {"api_key": self.api_key, "email": new_email}
        response = self.session.post(url, json=payload)

        if response.status_code == 404:
            raise UserError(f"User not found: {user_id}")

        if response.status_code != 200:
            raise UserError(f"API error: {response.status_code}")

        data = response.json()

        return {
            "user_id": data["updated"]["user_id"],
            "updated_email": data["updated"]["email"],
        }
