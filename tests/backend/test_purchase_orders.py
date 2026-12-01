"""
Tests for purchase order API endpoints.
"""
import pytest

pytestmark = pytest.mark.usefixtures("reset_mutable_state")


def _po_payload(backlog_item_id, **overrides):
    payload = {
        "backlog_item_id": backlog_item_id,
        "supplier_name": "FilterMax Inc",
        "quantity": 350,
        "unit_cost": 12.5,
        "expected_delivery_date": "2025-12-15",
        "notes": "Expedite",
    }
    payload.update(overrides)
    return payload


def _first_backlog_id(client):
    backlog = client.get("/api/backlog").json()
    assert len(backlog) > 0
    return backlog[0]["id"]


class TestPurchaseOrderEndpoints:
    """Test suite for purchase-order-related endpoints."""

    def test_create_purchase_order(self, client):
        """Test creating a purchase order for a backlog item."""
        backlog_id = _first_backlog_id(client)
        response = client.post("/api/purchase-orders", json=_po_payload(backlog_id))
        assert response.status_code == 201

        po = response.json()
        assert po["id"].startswith("PO-")
        assert po["backlog_item_id"] == backlog_id
        assert po["supplier_name"] == "FilterMax Inc"
        assert po["quantity"] == 350
        assert abs(po["unit_cost"] - 12.5) < 0.01
        assert po["expected_delivery_date"] == "2025-12-15"
        assert po["status"] == "pending"
        assert "T" in po["created_date"]
        assert po["notes"] == "Expedite"

    def test_get_purchase_order_by_backlog_item(self, client):
        """Test fetching a created PO by its backlog item ID."""
        backlog_id = _first_backlog_id(client)
        created = client.post("/api/purchase-orders", json=_po_payload(backlog_id)).json()

        response = client.get(f"/api/purchase-orders/{backlog_id}")
        assert response.status_code == 200
        assert response.json() == created

    def test_backlog_reflects_purchase_order(self, client):
        """Test that the backlog exposes has_purchase_order and purchase_order_id."""
        backlog_id = _first_backlog_id(client)
        before = next(b for b in client.get("/api/backlog").json() if b["id"] == backlog_id)
        assert before["has_purchase_order"] is False
        assert before["purchase_order_id"] is None

        po = client.post("/api/purchase-orders", json=_po_payload(backlog_id)).json()

        after = next(b for b in client.get("/api/backlog").json() if b["id"] == backlog_id)
        assert after["has_purchase_order"] is True
        assert after["purchase_order_id"] == po["id"]

    def test_purchase_order_ids_unique(self, client):
        """Test that POs for different backlog items get distinct IDs."""
        backlog = client.get("/api/backlog").json()
        assert len(backlog) >= 2
        ids = {
            client.post("/api/purchase-orders", json=_po_payload(item["id"])).json()["id"]
            for item in backlog[:2]
        }
        assert len(ids) == 2

    def test_create_duplicate_purchase_order(self, client):
        """Test that a second PO for the same backlog item is rejected."""
        backlog_id = _first_backlog_id(client)
        assert client.post("/api/purchase-orders", json=_po_payload(backlog_id)).status_code == 201

        response = client.post("/api/purchase-orders", json=_po_payload(backlog_id))
        assert response.status_code == 409
        assert "already exists" in response.json()["detail"].lower()

    def test_create_purchase_order_nonexistent_backlog_item(self, client):
        """Test creating a PO for a backlog item that doesn't exist."""
        response = client.post("/api/purchase-orders", json=_po_payload("nonexistent-999"))
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_get_nonexistent_purchase_order(self, client):
        """Test fetching a PO for a backlog item that has none."""
        response = client.get("/api/purchase-orders/nonexistent-999")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    @pytest.mark.parametrize("override", [
        {"quantity": 0},
        {"quantity": -5},
        {"unit_cost": 0},
        {"supplier_name": ""},
        {"expected_delivery_date": "not-a-date"},
    ])
    def test_create_purchase_order_validation(self, client, override):
        """Test that invalid PO fields are rejected."""
        backlog_id = _first_backlog_id(client)
        response = client.post("/api/purchase-orders", json=_po_payload(backlog_id, **override))
        assert response.status_code == 422
