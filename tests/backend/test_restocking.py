"""
Tests for restocking API endpoints.
"""
import pytest

from mock_data import restock_orders


@pytest.fixture(autouse=True)
def clear_restock_orders():
    """Restock orders are stored in memory, so reset them around every test."""
    restock_orders.clear()
    yield
    restock_orders.clear()


def make_payload(budget=10000, items=None):
    """Build a valid restock order request."""
    if items is None:
        items = [
            {"sku": "WDG-001", "name": "Industrial Widget Type A", "category": "Actuators",
             "quantity": 100, "unit_cost": 42.5},
            {"sku": "GSK-203", "name": "High-Temperature Gasket", "category": "Sensors",
             "quantity": 50, "unit_cost": 9.9},
        ]
    return {"items": items, "budget": budget}


class TestRestockingEndpoints:
    """Test suite for restocking order endpoints."""

    def test_create_restock_order(self, client):
        """A valid order is created with computed total and status."""
        response = client.post("/api/restocking/orders", json=make_payload())
        assert response.status_code == 201

        order = response.json()
        assert order["order_number"].startswith("RST-")
        assert order["status"] == "Submitted"
        assert order["total_cost"] == pytest.approx(100 * 42.5 + 50 * 9.9)
        assert len(order["items"]) == 2

    def test_lead_time_is_longest_line_item(self, client):
        """Order lead time is the max of the per-category lead times."""
        order = client.post("/api/restocking/orders", json=make_payload()).json()

        lead_times = {line["sku"]: line["lead_time_days"] for line in order["items"]}
        assert lead_times == {"WDG-001": 21, "GSK-203": 10}
        assert order["lead_time_days"] == 21

    def test_unknown_category_uses_default_lead_time(self, client):
        """Items without a known category fall back to the default lead time."""
        items = [{"sku": "X-1", "name": "Mystery", "quantity": 1, "unit_cost": 5.0}]
        order = client.post("/api/restocking/orders", json=make_payload(items=items)).json()
        assert order["lead_time_days"] == 14

    def test_over_budget_rejected(self, client):
        """An order whose total exceeds the budget returns 400."""
        response = client.post("/api/restocking/orders", json=make_payload(budget=100))
        assert response.status_code == 400
        assert "budget" in response.json()["detail"].lower()

    def test_empty_items_rejected(self, client):
        """An order with no items returns 400."""
        response = client.post("/api/restocking/orders", json=make_payload(items=[]))
        assert response.status_code == 400

    def test_non_positive_quantity_rejected(self, client):
        """Zero or negative quantities return 400."""
        items = [{"sku": "X-1", "name": "Bad", "category": "Sensors", "quantity": 0, "unit_cost": 5.0}]
        response = client.post("/api/restocking/orders", json=make_payload(items=items))
        assert response.status_code == 400

    def test_list_orders_newest_first(self, client):
        """Submitted orders are listed newest first."""
        first = client.post("/api/restocking/orders", json=make_payload()).json()
        second = client.post("/api/restocking/orders", json=make_payload()).json()

        response = client.get("/api/restocking/orders")
        assert response.status_code == 200
        numbers = [o["order_number"] for o in response.json()]
        assert numbers == [second["order_number"], first["order_number"]]

    def test_list_orders_empty(self, client):
        """No submitted orders returns an empty list."""
        response = client.get("/api/restocking/orders")
        assert response.status_code == 200
        assert response.json() == []


class TestDemandForecastCosting:
    """Demand forecasts must carry the cost data restocking relies on."""

    def test_forecasts_have_cost_and_category(self, client):
        for forecast in client.get("/api/demand").json():
            assert forecast["unit_cost"] > 0
            assert forecast["category"]
