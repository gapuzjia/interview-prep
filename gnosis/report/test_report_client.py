"""
Test suite for ReportClient.

To run: python -m pytest test_report_client.py -v

Some tests pass, some are failing.
Fix report_client.py to make the failing tests pass.
Do NOT modify this file.
"""

import pytest
from unittest.mock import MagicMock, patch
from report_client import ReportClient, ReportError


# ── Fixtures ────────────────────────────────────────────────────────────────

@pytest.fixture
def client():
    return ReportClient(api_key="test-key-rep")


def make_mock_response(status_code, json_data):
    mock = MagicMock()
    mock.status_code = status_code
    mock.json.return_value = json_data
    return mock


# ── Passing tests ────────────────────────────────────────────────────────────

class TestReportClientInit:
    def test_api_key_stored(self, client):
        assert client.api_key == "test-key-rep"


class TestGetTransactionsErrors:
    def test_400_raises_invalid_date(self, client):
        mock_resp = make_mock_response(400, {})
        with patch.object(client.session, "get", return_value=mock_resp):
            with pytest.raises(ReportError, match="Invalid date"):
                client.get_transactions("not-a-date")

    def test_500_raises_api_error(self, client):
        mock_resp = make_mock_response(500, {})
        with patch.object(client.session, "get", return_value=mock_resp):
            with pytest.raises(ReportError, match="API error: 500"):
                client.get_transactions("2025-03-25")


class TestSummariseTransactions:
    def test_empty_list_returns_is_empty_true(self, client):
        result = client.summarise_transactions([])
        assert result["is_empty"] == True
        assert result["average_transaction_value"] == 0

    def test_filters_out_non_completed(self, client):
        transactions = [
            {"transaction_id": "t1", "amount": 500, "status": "pending", "is_high_value": False},
            {"transaction_id": "t2", "amount": 200, "status": "cancelled", "is_high_value": False},
        ]
        result = client.summarise_transactions(transactions)
        assert result["is_empty"] == True
        assert result["transaction_count"] == 0


# ── Failing tests ─────────────────────────────────────────────────────────────

class TestGetTransactions:
    """FAILING — off-by-one bug in is_high_value threshold."""

    def test_amount_above_1000_is_high_value(self, client):
        mock_resp = make_mock_response(200, {
            "transactions": [
                {"id": "t1", "amount": 1500, "status": "completed"},
            ]
        })
        with patch.object(client.session, "get", return_value=mock_resp):
            result = client.get_transactions("2025-03-25")
        assert result[0]["is_high_value"] == True

    def test_amount_exactly_1000_is_not_high_value(self, client):
        mock_resp = make_mock_response(200, {
            "transactions": [
                {"id": "t2", "amount": 1000, "status": "completed"},
            ]
        })
        with patch.object(client.session, "get", return_value=mock_resp):
            result = client.get_transactions("2025-03-25")
        assert result[0]["is_high_value"] == False

    def test_amount_below_1000_is_not_high_value(self, client):
        mock_resp = make_mock_response(200, {
            "transactions": [
                {"id": "t3", "amount": 500, "status": "completed"},
            ]
        })
        with patch.object(client.session, "get", return_value=mock_resp):
            result = client.get_transactions("2025-03-25")
        assert result[0]["is_high_value"] == False


class TestSummariseTransactionsCalculations:
    """FAILING — loop bug, total_sales not accumulating correctly."""

    def test_total_sales_multiple_transactions(self, client):
        transactions = [
            {"transaction_id": "t1", "amount": 100, "status": "completed", "is_high_value": False},
            {"transaction_id": "t2", "amount": 200, "status": "completed", "is_high_value": False},
            {"transaction_id": "t3", "amount": 300, "status": "completed", "is_high_value": False},
        ]
        result = client.summarise_transactions(transactions)
        assert result["total_sales"] == 600

    def test_average_is_correct(self, client):
        transactions = [
            {"transaction_id": "t1", "amount": 200, "status": "completed", "is_high_value": False},
            {"transaction_id": "t2", "amount": 400, "status": "completed", "is_high_value": False},
        ]
        result = client.summarise_transactions(transactions)
        assert result["average_transaction_value"] == 300

    def test_pending_transactions_excluded_from_total(self, client):
        transactions = [
            {"transaction_id": "t1", "amount": 500, "status": "completed", "is_high_value": False},
            {"transaction_id": "t2", "amount": 999, "status": "pending", "is_high_value": False},
        ]
        result = client.summarise_transactions(transactions)
        assert result["total_sales"] == 500


class TestGetDailyReport:
    """FAILING — wrong key used when building high_value_transactions list."""

    def test_high_value_transaction_ids_returned(self, client):
        mock_resp = make_mock_response(200, {
            "transactions": [
                {"id": "t1", "amount": 1500, "status": "completed"},
                {"id": "t2", "amount": 200, "status": "completed"},
            ]
        })
        with patch.object(client.session, "get", return_value=mock_resp):
            result = client.get_daily_report("2025-03-25")
        assert result["high_value_transactions"] == ["t1"]

    def test_no_transactions_raises_error(self, client):
        mock_resp = make_mock_response(200, {"transactions": []})
        with patch.object(client.session, "get", return_value=mock_resp):
            with pytest.raises(ReportError, match="No transactions found"):
                client.get_daily_report("2025-03-25")

    def test_date_included_in_report(self, client):
        mock_resp = make_mock_response(200, {
            "transactions": [
                {"id": "t1", "amount": 100, "status": "completed"},
            ]
        })
        with patch.object(client.session, "get", return_value=mock_resp):
            result = client.get_daily_report("2025-03-25")
        assert result["date"] == "2025-03-25"
