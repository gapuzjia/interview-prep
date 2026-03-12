"""
Test suite for WeatherClient.

To run: pytest test_weather_client.py -v

Some tests pass, some are failing. Your job is to fix weather_client.py
to make the failing tests pass without breaking the passing ones.
"""

import pytest
from unittest.mock import MagicMock, patch
from weather_client import WeatherClient, WeatherAPIError


# ── Fixtures ────────────────────────────────────────────────────────────────

@pytest.fixture
def client():
    return WeatherClient(api_key="test-key-123")


def make_mock_response(status_code, json_data):
    """Helper to build a mock requests response."""
    mock = MagicMock()
    mock.status_code = status_code
    mock.json.return_value = json_data
    return mock


# ── Passing tests ────────────────────────────────────────────────────────────

class TestWeatherClientInit:
    def test_api_key_stored(self, client):
        assert client.api_key == "test-key-123"

    def test_session_created(self, client):
        assert client.session is not None


class TestWeatherAPIError:
    def test_city_not_found_raises_error(self, client):
        mock_resp = make_mock_response(404, {})
        with patch.object(client.session, "get", return_value=mock_resp):
            with pytest.raises(WeatherAPIError, match="City not found"):
                client.get_current_weather("FakeCity")

    def test_api_server_error_raises_error(self, client):
        mock_resp = make_mock_response(500, {})
        with patch.object(client.session, "get", return_value=mock_resp):
            with pytest.raises(WeatherAPIError, match="API error: 500"):
                client.get_current_weather("London")


# ── Failing tests (fix weather_client.py to make these pass) ─────────────────

class TestGetCurrentWeather:
    """FAILING — bug in how the response is parsed."""

    def test_returns_correct_city_name(self, client):
        mock_resp = make_mock_response(200, {
            "location": {"name": "London"},
            "current": {
                "temp_c": 15.0,
                "condition": {"text": "Partly cloudy"},
                "humidity": 72,
            }
        })
        with patch.object(client.session, "get", return_value=mock_resp):
            result = client.get_current_weather("London")
        assert result["city"] == "London"

    def test_returns_weather_fields(self, client):
        mock_resp = make_mock_response(200, {
            "location": {"name": "Paris"},
            "current": {
                "temp_c": 22.5,
                "condition": {"text": "Sunny"},
                "humidity": 55,
            }
        })
        with patch.object(client.session, "get", return_value=mock_resp):
            result = client.get_current_weather("Paris")
        assert result["temperature_c"] == 22.5
        assert result["condition"] == "Sunny"
        assert result["humidity"] == 55


class TestGetForecast:
    """FAILING — validation logic is inverted."""

    def test_valid_days_does_not_raise(self, client):
        mock_resp = make_mock_response(200, {
            "forecast": {
                "forecastday": [
                    {"date": "2025-03-25", "day": {"maxtemp_c": 18.0, "mintemp_c": 10.0, "condition": {"text": "Sunny"}}},
                    {"date": "2025-03-26", "day": {"maxtemp_c": 16.0, "mintemp_c": 9.0, "condition": {"text": "Cloudy"}}},
                    {"date": "2025-03-27", "day": {"maxtemp_c": 14.0, "mintemp_c": 8.0, "condition": {"text": "Rain"}}},
                ]
            }
        })
        with patch.object(client.session, "get", return_value=mock_resp):
            result = client.get_forecast("London", days=3)
        assert len(result) == 3

    def test_invalid_days_raises_value_error(self, client):
        with pytest.raises(ValueError, match="days must be between 1 and 7"):
            client.get_forecast("London", days=10)

    def test_forecast_fields_returned(self, client):
        mock_resp = make_mock_response(200, {
            "forecast": {
                "forecastday": [
                    {"date": "2025-03-25", "day": {"maxtemp_c": 18.0, "mintemp_c": 10.0, "condition": {"text": "Sunny"}}},
                ]
            }
        })
        with patch.object(client.session, "get", return_value=mock_resp):
            result = client.get_forecast("London", days=1)
        assert result[0]["date"] == "2025-03-25"
        assert result[0]["max_temp_c"] == 18.0
        assert result[0]["condition"] == "Sunny"


class TestCelsiusToFahrenheit:
    """FAILING — wrong conversion formula."""

    def test_freezing_point(self, client):
        assert client.celsius_to_fahrenheit(0) == 32.0

    def test_boiling_point(self, client):
        assert client.celsius_to_fahrenheit(100) == 212.0

    def test_body_temperature(self, client):
        assert client.celsius_to_fahrenheit(37) == pytest.approx(98.6, rel=1e-3)
