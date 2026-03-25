"""
Test suite for UserClient.

To run: python -m pytest test_user_client.py -v

Some tests pass, some are failing.
Fix user_client.py to make the failing tests pass.
Do NOT modify this file.
"""

import pytest
from unittest.mock import MagicMock, patch
from user_client import UserClient, UserError


# ── Fixtures ────────────────────────────────────────────────────────────────

@pytest.fixture
def client():
    return UserClient(api_key="test-key-123")


def make_mock_response(status_code, json_data):
    mock = MagicMock()
    mock.status_code = status_code
    mock.json.return_value = json_data
    return mock


# ── Passing tests ────────────────────────────────────────────────────────────

class TestUserClientInit:
    def test_api_key_stored(self, client):
        assert client.api_key == "test-key-123"

    def test_session_created(self, client):
        assert client.session is not None


class TestGetUserErrors:
    def test_404_raises_user_error(self, client):
        mock_resp = make_mock_response(404, {})
        with patch.object(client.session, "get", return_value=mock_resp):
            with pytest.raises(UserError, match="User not found"):
                client.get_user("u_999")

    def test_500_raises_api_error(self, client):
        mock_resp = make_mock_response(500, {})
        with patch.object(client.session, "get", return_value=mock_resp):
            with pytest.raises(UserError, match="API error: 500"):
                client.get_user("u_001")


class TestUpdateEmailValidation:
    def test_invalid_email_raises_error(self, client):
        with pytest.raises(UserError, match="Invalid email"):
            client.update_email("u_001", "notanemail")


# ── Failing tests ─────────────────────────────────────────────────────────────

class TestGetUser:
    """FAILING — bug in how the response is parsed."""

    def test_returns_user_id(self, client):
        mock_resp = make_mock_response(200, {
            "user": {
                "id": "u_001",
                "name": "Jianna",
                "email": "jianna@example.com",
            }
        })
        with patch.object(client.session, "get", return_value=mock_resp):
            result = client.get_user("u_001")
        assert result["user_id"] == "u_001"

    def test_returns_name_and_email(self, client):
        mock_resp = make_mock_response(200, {
            "user": {
                "id": "u_002",
                "name": "Rob",
                "email": "rob@example.com",
            }
        })
        with patch.object(client.session, "get", return_value=mock_resp):
            result = client.get_user("u_002")
        assert result["name"] == "Rob"
        assert result["email"] == "rob@example.com"


class TestUpdateEmail:
    """FAILING — bug in how the response is parsed."""

    def test_returns_updated_email(self, client):
        mock_resp = make_mock_response(200, {
            "updated": {
                "user_id": "u_001",
                "email": "new@example.com",
            }
        })
        with patch.object(client.session, "post", return_value=mock_resp):
            result = client.update_email("u_001", "new@example.com")
        assert result["updated_email"] == "new@example.com"

    def test_returns_user_id(self, client):
        mock_resp = make_mock_response(200, {
            "updated": {
                "user_id": "u_002",
                "email": "updated@example.com",
            }
        })
        with patch.object(client.session, "post", return_value=mock_resp):
            result = client.update_email("u_002", "updated@example.com")
        assert result["user_id"] == "u_002"
