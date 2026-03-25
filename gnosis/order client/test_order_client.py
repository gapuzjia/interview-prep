"""
Test suite for OrderClient.

To run: python -m pytest test_order_client.py -v

Some tests pass, some are failing.
Fix order_client.py to make the failing tests pass.
Do NOT modify this file.
"""

import pytest
from unittest.mock import MagicMock, patch, call
from order_client import OrderClient, OrderError


# ── Fixtures ────────────────────────────────────────────────────────────────

@pytest.fixture
def client():
    return OrderClient(api_key="test-key-999")


def make_mock_response(status_code, json_data):
    mock = MagicMock()
    mock.status_code = status_code
    mock.json.return_value = json_data
    return mock


# ── Passing tests ────────────────────────────────────────────────────────────

class TestOrderClientInit:
    def test_api_key_stored(self, client):
        assert client.api_key == "test-key-999"

    def test_session_created(self, client):
        assert client.session is not None


class TestGetOrderErrors:
    def test_404_raises_order_error(self, client):
        mock_resp = make_mock_response(404, {})
        with patch.object(client.session, "get", return_value=mock_resp):
            with pytest.raises(OrderError, match="Order not found"):
                client.get_order("ord_999")

    def test_500_raises_api_error(self, client):
        mock_resp = make_mock_response(500, {})
        with patch.object(client.session, "get", return_value=mock_resp):
            with pytest.raises(OrderError, match="API error: 500"):
                client.get_order("ord_001")


# ── Failing tests ─────────────────────────────────────────────────────────────

class TestGetOrder:
    """FAILING — bug in total_price calculation."""

    def test_total_price_single_item(self, client):
        mock_resp = make_mock_response(200, {
            "order": {
                "id": "ord_001",
                "status": "pending",
                "items": [
                    {"name": "Widget", "quantity": 3, "unit_price": 10},
                ]
            }
        })
        with patch.object(client.session, "get", return_value=mock_resp):
            result = client.get_order("ord_001")
        # 3 widgets at $10 each = $30
        assert result["total_price"] == 30

    def test_total_price_multiple_items(self, client):
        mock_resp = make_mock_response(200, {
            "order": {
                "id": "ord_002",
                "status": "confirmed",
                "items": [
                    {"name": "Widget", "quantity": 2, "unit_price": 15},
                    {"name": "Gadget", "quantity": 4, "unit_price": 5},
                ]
            }
        })
        with patch.object(client.session, "get", return_value=mock_resp):
            result = client.get_order("ord_002")
        # 2 widgets at $15 = $30, 4 gadgets at $5 = $20, total = $50
        assert result["total_price"] == 50

    def test_returns_order_fields(self, client):
        mock_resp = make_mock_response(200, {
            "order": {
                "id": "ord_003",
                "status": "shipped",
                "items": [
                    {"name": "Thing", "quantity": 1, "unit_price": 100},
                ]
            }
        })
        with patch.object(client.session, "get", return_value=mock_resp):
            result = client.get_order("ord_003")
        assert result["order_id"] == "ord_003"
        assert result["status"] == "shipped"


class TestCancelOrder:
    """FAILING — bug in the status check logic."""

    def test_pending_order_can_be_cancelled(self, client):
        get_resp = make_mock_response(200, {
            "order": {"id": "ord_001", "status": "pending"}
        })
        cancel_resp = make_mock_response(200, {
            "order": {"id": "ord_001", "status": "cancelled"}
        })
        with patch.object(client.session, "get", return_value=get_resp):
            with patch.object(client.session, "post", return_value=cancel_resp):
                result = client.cancel_order("ord_001")
        assert result["status"] == "cancelled"

    def test_confirmed_order_cannot_be_cancelled(self, client):
        get_resp = make_mock_response(200, {
            "order": {"id": "ord_002", "status": "confirmed"}
        })
        with patch.object(client.session, "get", return_value=get_resp):
            with pytest.raises(OrderError, match="cannot be cancelled"):
                client.cancel_order("ord_002")

    def test_shipped_order_cannot_be_cancelled(self, client):
        get_resp = make_mock_response(200, {
            "order": {"id": "ord_003", "status": "shipped"}
        })
        with patch.object(client.session, "get", return_value=get_resp):
            with pytest.raises(OrderError, match="cannot be cancelled"):
                client.cancel_order("ord_003")


class TestGetCancellableOrders:
    """FAILING — wrong status being filtered."""

    def test_returns_only_pending_orders(self, client):
        orders = [
            {"order_id": "ord_001", "status": "pending"},
            {"order_id": "ord_002", "status": "confirmed"},
            {"order_id": "ord_003", "status": "pending"},
            {"order_id": "ord_004", "status": "shipped"},
        ]
        result = client.get_cancellable_orders(orders)
        assert result == ["ord_001", "ord_003"]

    def test_empty_list_returns_empty(self, client):
        result = client.get_cancellable_orders([])
        assert result == []

    def test_no_pending_returns_empty(self, client):
        orders = [
            {"order_id": "ord_001", "status": "confirmed"},
            {"order_id": "ord_002", "status": "shipped"},
        ]
        result = client.get_cancellable_orders(orders)
        assert result == []
