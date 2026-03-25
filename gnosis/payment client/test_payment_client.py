"""
Test suite for PaymentClient.

To run: python -m pytest test_payment_client.py -v

Some tests pass, some are failing.
Fix payment_client.py to make the failing tests pass.
Do NOT modify this file.
"""

import pytest
from unittest.mock import MagicMock, patch
from payment_client import PaymentClient, PaymentError


# ── Fixtures ────────────────────────────────────────────────────────────────

@pytest.fixture
def client():
    return PaymentClient(api_key="test-key-xyz")


def make_mock_response(status_code, json_data):
    mock = MagicMock()
    mock.status_code = status_code
    mock.json.return_value = json_data
    return mock


# ── Passing tests ────────────────────────────────────────────────────────────

class TestPaymentClientInit:
    def test_api_key_stored(self, client):
        assert client.api_key == "test-key-xyz"

    def test_session_created(self, client):
        assert client.session is not None


class TestChargeValidation:
    def test_zero_amount_raises_error(self, client):
        with pytest.raises(PaymentError, match="greater than zero"):
            client.charge(0, "USD", "tok_123")

    def test_negative_amount_raises_error(self, client):
        with pytest.raises(PaymentError, match="greater than zero"):
            client.charge(-50, "USD", "tok_123")

    def test_402_raises_declined_error(self, client):
        mock_resp = make_mock_response(402, {})
        with patch.object(client.session, "post", return_value=mock_resp):
            with pytest.raises(PaymentError, match="Payment declined"):
                client.charge(100, "USD", "tok_bad")

    def test_500_raises_api_error(self, client):
        mock_resp = make_mock_response(500, {})
        with patch.object(client.session, "post", return_value=mock_resp):
            with pytest.raises(PaymentError, match="API error: 500"):
                client.charge(100, "USD", "tok_123")


# ── Failing tests ─────────────────────────────────────────────────────────────

class TestCharge:
    """FAILING — bug in how the response is parsed."""

    def test_returns_charge_id(self, client):
        mock_resp = make_mock_response(200, {
            "charge": {
                "id": "ch_001",
                "amount": 5000,
                "currency": "USD",
                "status": "succeeded",
            }
        })
        with patch.object(client.session, "post", return_value=mock_resp):
            result = client.charge(5000, "USD", "tok_123")
        assert result["charge_id"] == "ch_001"

    def test_returns_amount_and_status(self, client):
        mock_resp = make_mock_response(200, {
            "charge": {
                "id": "ch_002",
                "amount": 2000,
                "currency": "GBP",
                "status": "succeeded",
            }
        })
        with patch.object(client.session, "post", return_value=mock_resp):
            result = client.charge(2000, "GBP", "tok_456")
        assert result["amount"] == 2000
        assert result["currency"] == "GBP"
        assert result["status"] == "succeeded"


class TestRefund:
    """FAILING — bug in how the response is parsed."""

    def test_returns_refund_id_and_amount(self, client):
        mock_resp = make_mock_response(200, {
            "refund": {
                "id": "re_001",
                "amount_refunded": 5000,
            }
        })
        with patch.object(client.session, "post", return_value=mock_resp):
            result = client.refund("ch_001")
        assert result["refund_id"] == "re_001"
        assert result["amount_refunded"] == 5000

    def test_404_raises_error(self, client):
        mock_resp = make_mock_response(404, {})
        with patch.object(client.session, "post", return_value=mock_resp):
            with pytest.raises(PaymentError, match="Charge not found"):
                client.refund("bad_id")


class TestGetCharge:
    """FAILING — bug in the URL being called."""

    def test_returns_charge_details(self, client):
        mock_resp = make_mock_response(200, {
            "charge": {
                "id": "ch_001",
                "amount": 5000,
                "status": "succeeded",
            }
        })
        with patch.object(client.session, "get", return_value=mock_resp) as mock_get:
            result = client.get_charge("ch_001")
        # Check the correct URL was called
        called_url = mock_get.call_args[0][0]
        assert "ch_001" in called_url

    def test_returns_correct_fields(self, client):
        mock_resp = make_mock_response(200, {
            "charge": {
                "id": "ch_002",
                "amount": 1500,
                "status": "pending",
            }
        })
        with patch.object(client.session, "get", return_value=mock_resp):
            result = client.get_charge("ch_002")
        assert result["charge_id"] == "ch_002"
        assert result["amount"] == 1500
        assert result["status"] == "pending"

    def test_404_raises_error(self, client):
        mock_resp = make_mock_response(404, {})
        with patch.object(client.session, "get", return_value=mock_resp):
            with pytest.raises(PaymentError, match="Charge not found"):
                client.get_charge("bad_id")
