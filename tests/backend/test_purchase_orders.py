"""
Tests for purchase order API endpoints.
"""
import pytest

from mock_data import backlog_items, purchase_orders


@pytest.fixture(autouse=True)
def restore_purchase_orders():
    """Purchase orders are stored in memory, so restore them around every test."""
    original = list(purchase_orders)
    purchase_orders.clear()
    yield
    purchase_orders.clear()
    purchase_orders.extend(original)


@pytest.fixture
def backlog_item_id():
    assert len(backlog_items) > 0
    return backlog_items[0]["id"]


def make_payload(backlog_item_id, **overrides):
    payload = {
        "backlog_item_id": backlog_item_id,
        "supplier_name": "Acme Supply",
        "quantity": 100,
        "unit_cost": 12.5,
        "expected_delivery_date": "2025-11-01",
        "notes": "Rush order",
    }
    payload.update(overrides)
    return payload


class TestPurchaseOrderEndpoints:
    """Test suite for purchase order endpoints."""

    def test_create_purchase_order(self, client, backlog_item_id):
        """Test creating a purchase order for a backlog item."""
        response = client.post("/api/purchase-orders", json=make_payload(backlog_item_id))
        assert response.status_code == 201

        po = response.json()
        assert po["id"].startswith("PO-")
        assert po["backlog_item_id"] == backlog_item_id
        assert po["supplier_name"] == "Acme Supply"
        assert po["quantity"] == 100
        assert po["status"] == "Pending"
        assert "T" in po["created_date"]

    def test_get_purchase_order_by_backlog_item(self, client, backlog_item_id):
        """Test fetching the PO created for a backlog item."""
        created = client.post("/api/purchase-orders", json=make_payload(backlog_item_id)).json()

        response = client.get(f"/api/purchase-orders/{backlog_item_id}")
        assert response.status_code == 200
        assert response.json() == created

    def test_backlog_flags_item_with_purchase_order(self, client, backlog_item_id):
        """Test that /api/backlog reports has_purchase_order after creation."""
        client.post("/api/purchase-orders", json=make_payload(backlog_item_id))

        backlog = client.get("/api/backlog").json()
        flagged = {b["id"]: b["has_purchase_order"] for b in backlog}
        assert flagged[backlog_item_id] is True
        assert sum(flagged.values()) == 1

    def test_get_purchase_order_none(self, client, backlog_item_id):
        """Test fetching a PO for a backlog item without one."""
        response = client.get(f"/api/purchase-orders/{backlog_item_id}")
        assert response.status_code == 404
        assert "detail" in response.json()

    def test_create_duplicate_purchase_order(self, client, backlog_item_id):
        """Test that a second PO for the same backlog item is rejected."""
        client.post("/api/purchase-orders", json=make_payload(backlog_item_id))
        response = client.post("/api/purchase-orders", json=make_payload(backlog_item_id))
        assert response.status_code == 400

    def test_create_purchase_order_unknown_backlog_item(self, client):
        """Test creating a PO for a backlog item that doesn't exist."""
        response = client.post("/api/purchase-orders", json=make_payload("nonexistent-999"))
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    @pytest.mark.parametrize("overrides", [
        {"quantity": 0},
        {"unit_cost": -1},
        {"supplier_name": "  "},
        {"expected_delivery_date": "next week"},
    ])
    def test_create_purchase_order_invalid_input(self, client, backlog_item_id, overrides):
        """Test that invalid PO input is rejected."""
        response = client.post("/api/purchase-orders", json=make_payload(backlog_item_id, **overrides))
        assert response.status_code == 400
        assert "detail" in response.json()
