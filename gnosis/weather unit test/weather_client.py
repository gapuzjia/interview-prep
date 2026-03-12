"""
WeatherClient - A simplified API integration module.

This client fetches weather data from a weather API and processes it.
Your job: make the failing tests pass by fixing the bugs in this file.
"""

import requests


class WeatherAPIError(Exception):
    pass


class WeatherClient:
    BASE_URL = "https://api.weatherapi.com/v1"

    def __init__(self, api_key):
        self.api_key = api_key
        self.session = requests.Session()

    def get_current_weather(self, city):
        """
        Fetch current weather for a given city.
        Returns a dict with 'city', 'temperature_c', 'condition', 'humidity'.
        Raises WeatherAPIError if the city is not found or API fails.
        """
        url = f"{self.BASE_URL}/current.json"
        params = {"key": self.api_key, "q": city}

        response = self.session.get(url, params=params)

        if response.status_code == 404:
            raise WeatherAPIError(f"City not found: {city}")

        if response.status_code != 200:
            raise WeatherAPIError(f"API error: {response.status_code}")

        data = response.json()

        return {
            "city": data["location"]["name"],
            "temperature_c": data["current"]["temp_c"],
            "condition": data["current"]["condition"]["text"],
            "humidity": data["current"]["humidity"],
        }

    def get_forecast(self, city, days=3):
        """
        Fetch a multi-day forecast for a city.
        Returns a list of dicts with 'date', 'max_temp_c', 'min_temp_c', 'condition'.
        days must be between 1 and 7.
        """
        if days < 1 or days > 7:
            raise ValueError("days must be between 1 and 7")

        url = f"{self.BASE_URL}/forecast.json"
        params = {"key": self.api_key, "q": city, "days": days}

        response = self.session.get(url, params=params)

        if response.status_code != 200:
            raise WeatherAPIError(f"API error: {response.status_code}")

        data = response.json()
        forecast_days = data["forecast"]["forecastday"]

        return [
            {
                "date": day["date"],
                "max_temp_c": day["day"]["maxtemp_c"],
                "min_temp_c": day["day"]["mintemp_c"],
                "condition": day["day"]["condition"]["text"],
            }
            for day in forecast_days
        ]

    def celsius_to_fahrenheit(self, celsius):
        """Convert celsius to fahrenheit."""
        return (celsius * 9 / 5) + 32
