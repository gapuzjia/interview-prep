"""
Test suite for InventoryClient.

To run: python -m pytest test_inventory_client.py -v

Some tests pass, some are failing.
Fix inventory_client.py to make the failing tests pass.
Do NOT modify this file.
"""

import pytest
from unittest.mock import MagicMock, patch
from inventory_client import InventoryClient, InventoryError


# ── Fixtures ────────────────────────────────────────────────────────────────

@pytest.fixture
def client():
    return InventoryClient(api_key="test-key-inv")


def make_mock_response(status_code, json_data):
    mock = MagicMock()
    mock.status_code = status_code
    mock.json.return_value = json_data
    return mock


# ── Passing tests ────────────────────────────────────────────────────────────

class TestInventoryClientInit:
    def test_api_key_stored(self, client):
        assert client.api_key == "test-key-inv"


class TestGetProductErrors:
    def test_404_raises_error(self, client):
        mock_resp = make_mock_response(404, {})
        with patch.object(client.session, "get", return_value=mock_resp):
            with pytest.raises(InventoryError, match="Product not found"):
                client.get_product("prod_999")


class TestRestockValidation:
    def test_zero_amount_raises_error(self, client):
        with pytest.raises(InventoryError, match="greater than zero"):
            client.restock_product("prod_001", 0)

    def test_negative_amount_raises_error(self, client):
        with pytest.raises(InventoryError, match="greater than zero"):
            client.restock_product("prod_001", -5)


# ── Failing tests ─────────────────────────────────────────────────────────────

class TestGetProduct:
    """FAILING — stock_status logic is incomplete."""

    def test_ok_status_when_above_threshold(self, client):
        mock_resp = make_mock_response(200, {
            "product": {
                "id": "prod_001",
                "name": "Widget",
                "quantity": 100,
                "reorder_threshold": 10,
            }
        })
        with patch.object(client.session, "get", return_value=mock_resp):
            result = client.get_product("prod_001")
        assert result["stock_status"] == "ok"

    def test_low_stock_status_when_at_threshold(self, client):
        mock_resp = make_mock_response(200, {
            "product": {
                "id": "prod_002",
                "name": "Gadget",
                "quantity": 5,
                "reorder_threshold": 10,
            }
        })
        with patch.object(client.session, "get", return_value=mock_resp):
            result = client.get_product("prod_002")
        assert result["stock_status"] == "low_stock"

    def test_out_of_stock_status_when_zero(self, client):
        mock_resp = make_mock_response(200, {
            "product": {
                "id": "prod_003",
                "name": "Doohickey",
                "quantity": 0,
                "reorder_threshold": 10,
            }
        })
        with patch.object(client.session, "get", return_value=mock_resp):
            result = client.get_product("prod_003")
        assert result["stock_status"] == "out_of_stock"


class TestRestockProduct:
    """FAILING — new_quantity should be calculated, not pulled from API."""

    def test_new_quantity_is_previous_plus_amount(self, client):
        mock_resp = make_mock_response(200, {
            "result": {
                "product_id": "prod_001",
                "previous_quantity": 20,
            }
        })
        with patch.object(client.session, "post", return_value=mock_resp):
            result = client.restock_product("prod_001", 30)
        assert result["new_quantity"] == 50

    def test_returns_previous_quantity(self, client):
        mock_resp = make_mock_response(200, {
            "result": {
                "product_id": "prod_002",
                "previous_quantity": 5,
            }
        })
        with patch.object(client.session, "post", return_value=mock_resp):
            result = client.restock_product("prod_002", 10)
        assert result["previous_quantity"] == 5
        assert result["new_quantity"] == 15


class TestReserveStock:
    """FAILING — remaining should be calculated, not pulled from API."""

    def test_remaining_is_calculated_correctly(self, client):
        get_resp = make_mock_response(200, {
            "product": {"id": "prod_001", "quantity": 50}
        })
        reserve_resp = make_mock_response(200, {
            "product_id": "prod_001",
        })
        with patch.object(client.session, "get", return_value=get_resp):
            with patch.object(client.session, "post", return_value=reserve_resp):
                result = client.reserve_stock("prod_001", 20)
        assert result["remaining"] == 30

    def test_exceeding_stock_raises_error(self, client):
        get_resp = make_mock_response(200, {
            "product": {"id": "prod_001", "quantity": 10}
        })
        with patch.object(client.session, "get", return_value=get_resp):
            with pytest.raises(InventoryError, match="Not enough stock"):
                client.reserve_stock("prod_001", 25)

    def test_reserved_amount_returned(self, client):
        get_resp = make_mock_response(200, {
            "product": {"id": "prod_002", "quantity": 100}
        })
        reserve_resp = make_mock_response(200, {
            "product_id": "prod_002",
        })
        with patch.object(client.session, "get", return_value=get_resp):
            with patch.object(client.session, "post", return_value=reserve_resp):
                result = client.reserve_stock("prod_002", 40)
        assert result["reserved"] == 40
