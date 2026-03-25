"""
Test suite for SubscriptionClient.

To run: python -m pytest test_subscription_client.py -v

Fix subscription_client.py to make all tests pass.
Do NOT modify this file.
"""

import pytest
from unittest.mock import MagicMock, patch
from subscription_client import SubscriptionClient, SubscriptionError


# ── Fixtures ────────────────────────────────────────────────────────────────

@pytest.fixture
def client():
    return SubscriptionClient(api_key="test-key-sub")


def make_mock_response(status_code, json_data):
    mock = MagicMock()
    mock.status_code = status_code
    mock.json.return_value = json_data
    return mock


# ── Tests ────────────────────────────────────────────────────────────────────

class TestSubscriptionClientInit:
    def test_api_key_stored(self, client):
        assert client.api_key == "test-key-sub"


class TestGetSubscription:
    def test_404_raises_error(self, client):
        mock_resp = make_mock_response(404, {})
        with patch.object(client.session, "get", return_value=mock_resp):
            with pytest.raises(SubscriptionError, match="Customer not found"):
                client.get_subscription("cust_999")

    def test_active_subscription(self, client):
        mock_resp = make_mock_response(200, {
            "subscription": {
                "customer_id": "cust_001",
                "plan": "pro",
                "status": "active",
                "days_remaining": 20,
            }
        })
        with patch.object(client.session, "get", return_value=mock_resp):
            result = client.get_subscription("cust_001")
        assert result["is_active"] == True
        assert result["is_expiring_soon"] == False

    def test_expiring_soon_when_7_days_remaining(self, client):
        mock_resp = make_mock_response(200, {
            "subscription": {
                "customer_id": "cust_002",
                "plan": "basic",
                "status": "active",
                "days_remaining": 7,
            }
        })
        with patch.object(client.session, "get", return_value=mock_resp):
            result = client.get_subscription("cust_002")
        assert result["is_expiring_soon"] == True

    def test_not_active_when_zero_days_remaining(self, client):
        mock_resp = make_mock_response(200, {
            "subscription": {
                "customer_id": "cust_003",
                "plan": "pro",
                "status": "active",
                "days_remaining": 0,
            }
        })
        with patch.object(client.session, "get", return_value=mock_resp):
            result = client.get_subscription("cust_003")
        assert result["is_active"] == False
        assert result["is_expiring_soon"] == False


class TestUpgradePlan:
    def test_invalid_plan_raises_error(self, client):
        with pytest.raises(SubscriptionError, match="Invalid plan"):
            client.upgrade_plan("cust_001", "premium")

    def test_enterprise_cannot_upgrade(self, client):
        mock_resp = make_mock_response(200, {
            "subscription": {"customer_id": "cust_001", "plan": "enterprise"}
        })
        with patch.object(client.session, "get", return_value=mock_resp):
            with pytest.raises(SubscriptionError, match="Cannot upgrade from enterprise"):
                client.upgrade_plan("cust_001", "pro")

    def test_cannot_upgrade_to_same_plan(self, client):
        mock_resp = make_mock_response(200, {
            "subscription": {"customer_id": "cust_001", "plan": "pro"}
        })
        with patch.object(client.session, "get", return_value=mock_resp):
            with pytest.raises(SubscriptionError, match="Cannot upgrade"):
                client.upgrade_plan("cust_001", "pro")

    def test_cannot_downgrade(self, client):
        mock_resp = make_mock_response(200, {
            "subscription": {"customer_id": "cust_001", "plan": "pro"}
        })
        with patch.object(client.session, "get", return_value=mock_resp):
            with pytest.raises(SubscriptionError, match="Cannot upgrade"):
                client.upgrade_plan("cust_001", "basic")

    def test_valid_upgrade_returns_correct_fields(self, client):
        get_resp = make_mock_response(200, {
            "subscription": {"customer_id": "cust_001", "plan": "basic"}
        })
        upgrade_resp = make_mock_response(200, {})
        with patch.object(client.session, "get", return_value=get_resp):
            with patch.object(client.session, "post", return_value=upgrade_resp):
                result = client.upgrade_plan("cust_001", "pro")
        assert result["old_plan"] == "basic"
        assert result["new_plan"] == "pro"


class TestCalculateCost:
    def test_invalid_plan_raises_error(self, client):
        with pytest.raises(SubscriptionError, match="Invalid plan"):
            client.calculate_cost("ultra", "monthly")

    def test_invalid_billing_cycle_raises_error(self, client):
        with pytest.raises(SubscriptionError, match="Invalid billing cycle"):
            client.calculate_cost("basic", "weekly")

    def test_monthly_basic_cost(self, client):
        result = client.calculate_cost("basic", "monthly")
        assert result["cost"] == 29

    def test_monthly_pro_cost(self, client):
        result = client.calculate_cost("pro", "monthly")
        assert result["cost"] == 79

    def test_annual_basic_cost(self, client):
        result = client.calculate_cost("basic", "annual")
        assert result["cost"] == pytest.approx(278.4)

    def test_annual_enterprise_cost(self, client):
        result = client.calculate_cost("enterprise", "annual")
        assert result["cost"] == pytest.approx(1910.4)


class TestGetExpiringSubscriptions:
    def test_returns_only_expiring_soon(self, client):
        subscriptions = [
            {"customer_id": "cust_001", "is_active": True, "is_expiring_soon": True},
            {"customer_id": "cust_002", "is_active": True, "is_expiring_soon": False},
            {"customer_id": "cust_003", "is_active": False, "is_expiring_soon": False},
            {"customer_id": "cust_004", "is_active": True, "is_expiring_soon": True},
        ]
        result = client.get_expiring_subscriptions(subscriptions)
        assert result == ["cust_001", "cust_004"]

    def test_empty_list_returns_empty(self, client):
        result = client.get_expiring_subscriptions([])
        assert result == []

    def test_none_expiring_returns_empty(self, client):
        subscriptions = [
            {"customer_id": "cust_001", "is_active": True, "is_expiring_soon": False},
            {"customer_id": "cust_002", "is_active": False, "is_expiring_soon": False},
        ]
        result = client.get_expiring_subscriptions(subscriptions)
        assert result == []
