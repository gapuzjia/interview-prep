"""
Test suite for NotificationClient.

To run: python -m pytest test_notification_client.py -v

Some tests pass, some are failing.
Fix notification_client.py to make the failing tests pass.
Do NOT modify this file.
"""

import pytest
from unittest.mock import MagicMock, patch
from notification_client import NotificationClient, NotificationError


# ── Fixtures ────────────────────────────────────────────────────────────────

@pytest.fixture
def client():
    return NotificationClient(api_key="test-key-abc")


def make_mock_response(status_code, json_data):
    mock = MagicMock()
    mock.status_code = status_code
    mock.json.return_value = json_data
    return mock


# ── Passing tests ────────────────────────────────────────────────────────────

class TestNotificationClientInit:
    def test_api_key_stored(self, client):
        assert client.api_key == "test-key-abc"

    def test_session_created(self, client):
        assert client.session is not None


class TestSendEmailValidation:
    def test_missing_recipient_raises_error(self, client):
        with pytest.raises(NotificationError, match="Invalid recipient"):
            client.send_email("", "Hello", "Body text")

    def test_invalid_email_raises_error(self, client):
        with pytest.raises(NotificationError, match="Invalid recipient"):
            client.send_email("notanemail", "Hello", "Body text")

    def test_api_422_raises_error(self, client):
        mock_resp = make_mock_response(422, {})
        with patch.object(client.session, "post", return_value=mock_resp):
            with pytest.raises(NotificationError, match="Invalid request data"):
                client.send_email("user@example.com", "Hi", "Body")

    def test_api_500_raises_error(self, client):
        mock_resp = make_mock_response(500, {})
        with patch.object(client.session, "post", return_value=mock_resp):
            with pytest.raises(NotificationError, match="API error: 500"):
                client.send_email("user@example.com", "Hi", "Body")


# ── Failing tests ─────────────────────────────────────────────────────────────

class TestSendEmail:
    """FAILING — bug in how the response is parsed."""

    def test_returns_message_id(self, client):
        mock_resp = make_mock_response(200, {
            "message": {
                "id": "msg-001",
                "status": "pending",
                "recipient": "user@example.com",
            }
        })
        with patch.object(client.session, "post", return_value=mock_resp):
            result = client.send_email("user@example.com", "Hello", "Body text")
        assert result["message_id"] == "msg-001"

    def test_returns_status_and_recipient(self, client):
        mock_resp = make_mock_response(200, {
            "message": {
                "id": "msg-002",
                "status": "pending",
                "recipient": "jane@example.com",
            }
        })
        with patch.object(client.session, "post", return_value=mock_resp):
            result = client.send_email("jane@example.com", "Hey", "Body")
        assert result["status"] == "pending"
        assert result["recipient"] == "jane@example.com"


class TestGetDeliveryStatus:
    """FAILING — bug in how the response is parsed."""

    def test_returns_delivered_status(self, client):
        mock_resp = make_mock_response(200, {
            "result": {
                "status": "delivered"
            }
        })
        with patch.object(client.session, "get", return_value=mock_resp):
            status = client.get_delivery_status("msg-001")
        assert status == "delivered"

    def test_returns_failed_status(self, client):
        mock_resp = make_mock_response(200, {
            "result": {
                "status": "failed"
            }
        })
        with patch.object(client.session, "get", return_value=mock_resp):
            status = client.get_delivery_status("msg-002")
        assert status == "failed"

    def test_404_raises_error(self, client):
        mock_resp = make_mock_response(404, {})
        with patch.object(client.session, "get", return_value=mock_resp):
            with pytest.raises(NotificationError, match="Message not found"):
                client.get_delivery_status("bad-id")


class TestSendBulk:
    """FAILING — validation logic is wrong."""

    def test_empty_list_raises_error(self, client):
        with pytest.raises(NotificationError, match="cannot be empty"):
            client.send_bulk([], "Hello", "Body")

    def test_valid_recipients_returns_ids(self, client):
        mock_resp = make_mock_response(200, {
            "message": {
                "id": "msg-999",
                "status": "pending",
                "recipient": "a@example.com",
            }
        })
        with patch.object(client.session, "post", return_value=mock_resp):
            result = client.send_bulk(["a@example.com", "b@example.com"], "Hi", "Body")
        assert len(result) == 2

    def test_invalid_recipients_are_skipped(self, client):
        mock_resp = make_mock_response(200, {
            "message": {
                "id": "msg-100",
                "status": "pending",
                "recipient": "good@example.com",
            }
        })
        with patch.object(client.session, "post", return_value=mock_resp):
            result = client.send_bulk(["good@example.com", "bademail"], "Hi", "Body")
        assert len(result) == 1
