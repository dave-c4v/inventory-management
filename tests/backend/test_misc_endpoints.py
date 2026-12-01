"""
Tests for miscellaneous API endpoints (demand, backlog, spending).
"""
import pytest


class TestDemandEndpoints:
    """Test suite for demand forecast endpoints."""

    def test_get_demand_forecasts(self, client):
        """Test getting demand forecasts."""
        response = client.get("/api/demand")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)

        # Check structure if data exists
        if len(data) > 0:
            forecast = data[0]
            assert "id" in forecast
            assert "item_sku" in forecast
            assert "item_name" in forecast
            assert "current_demand" in forecast
            assert "forecasted_demand" in forecast
            assert "trend" in forecast
            assert "period" in forecast

    def test_demand_forecast_trends(self, client):
        """Test that demand forecasts have valid trend values."""
        response = client.get("/api/demand")
        data = response.json()

        valid_trends = ["increasing", "stable", "decreasing"]

        for forecast in data:
            assert forecast["trend"].lower() in valid_trends

    def test_demand_forecast_values(self, client):
        """Test that demand forecast values are non-negative."""
        response = client.get("/api/demand")
        data = response.json()

        for forecast in data:
            assert forecast["current_demand"] >= 0
            assert forecast["forecasted_demand"] >= 0

    def test_stable_demand_items_have_small_changes(self, client):
        """Test that items with 'stable' trend have less than 2% change."""
        response = client.get("/api/demand")
        data = response.json()

        stable_items = [item for item in data if item["trend"].lower() == "stable"]

        # Should have at least 5 stable items
        assert len(stable_items) >= 5, f"Expected at least 5 stable items, found {len(stable_items)}"

        for item in stable_items:
            current = item["current_demand"]
            forecasted = item["forecasted_demand"]

            # Calculate percentage change
            if current > 0:
                percent_change = abs((forecasted - current) / current) * 100
                assert percent_change < 2.0, \
                    f"Item {item['item_name']} has {percent_change:.2f}% change, expected < 2%"

    def test_demand_forecast_has_new_items(self, client):
        """Test that new demand forecast items exist."""
        response = client.get("/api/demand")
        data = response.json()

        # Check for the new items we added
        skus = [item["item_sku"] for item in data]

        # Should have Temperature Sensor Module and Logic Controller Board
        assert "SNR-420" in skus, "Missing Temperature Sensor Module"
        assert "CTL-330" in skus, "Missing Logic Controller Board"

        # Verify they are marked as stable
        for item in data:
            if item["item_sku"] in ["SNR-420", "CTL-330"]:
                assert item["trend"].lower() == "stable", \
                    f"New item {item['item_name']} should have stable trend"


class TestBacklogEndpoints:
    """Test suite for backlog endpoints."""

    def test_get_backlog(self, client):
        """Test getting backlog items."""
        response = client.get("/api/backlog")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)

        # Check structure if data exists
        if len(data) > 0:
            backlog_item = data[0]
            assert "id" in backlog_item
            assert "order_id" in backlog_item
            assert "item_sku" in backlog_item
            assert "item_name" in backlog_item
            assert "quantity_needed" in backlog_item
            assert "quantity_available" in backlog_item
            assert "days_delayed" in backlog_item
            assert "priority" in backlog_item

    def test_backlog_priority_values(self, client):
        """Test that backlog items have valid priority values."""
        response = client.get("/api/backlog")
        data = response.json()

        valid_priorities = ["high", "medium", "low"]

        for item in data:
            assert item["priority"].lower() in valid_priorities

    def test_backlog_quantity_logic(self, client):
        """Test that backlog quantities are non-negative."""
        response = client.get("/api/backlog")
        data = response.json()

        for item in data:
            # Quantities should be non-negative
            assert item["quantity_needed"] >= 0
            assert item["quantity_available"] >= 0

    def test_backlog_days_delayed(self, client):
        """Test that days delayed is non-negative."""
        response = client.get("/api/backlog")
        data = response.json()

        for item in data:
            assert item["days_delayed"] >= 0

    def test_backlog_references_real_data(self, client):
        """Test that every backlog item points at a real order and inventory SKU."""
        backlog = client.get("/api/backlog").json()
        order_numbers = {o["order_number"] for o in client.get("/api/orders").json()}
        inventory_skus = {i["sku"] for i in client.get("/api/inventory").json()}

        assert len(backlog) > 0
        for item in backlog:
            assert item["order_id"] in order_numbers
            assert item["item_sku"] in inventory_skus
            assert item["quantity_needed"] > item["quantity_available"]

    def _orders_by_number(self, client, query=""):
        orders = client.get(f"/api/orders?{query}").json()
        return {o["order_number"]: o for o in orders}

    def test_get_backlog_by_warehouse(self, client):
        """Test filtering backlog by the parent order's warehouse."""
        all_backlog = client.get("/api/backlog").json()
        orders = self._orders_by_number(client)

        for warehouse in ["San Francisco", "London", "Tokyo"]:
            data = client.get(f"/api/backlog?warehouse={warehouse}").json()
            expected = [b["id"] for b in all_backlog if orders[b["order_id"]]["warehouse"] == warehouse]
            assert [b["id"] for b in data] == expected

    def test_get_backlog_by_category(self, client):
        """Test filtering backlog by the parent order's category."""
        data = client.get("/api/backlog?category=Sensors").json()
        orders = self._orders_by_number(client, "category=Sensors")

        assert len(data) > 0
        for item in data:
            assert item["order_id"] in orders

    def test_get_backlog_by_month_and_quarter(self, client):
        """Test filtering backlog by month and by quarter."""
        all_backlog = client.get("/api/backlog").json()
        orders = self._orders_by_number(client)

        for month in ["2025-05", "Q4-2025"]:
            matching = self._orders_by_number(client, f"month={month}")
            data = client.get(f"/api/backlog?month={month}").json()
            expected = [b["id"] for b in all_backlog if b["order_id"] in matching]
            assert [b["id"] for b in data] == expected
            assert len(data) > 0

    def test_get_backlog_by_status(self, client):
        """Test that a status no backlog order has returns no items."""
        assert client.get("/api/backlog?status=Delivered").json() == []
        assert len(client.get("/api/backlog?status=Backordered").json()) > 0

    def test_get_backlog_all_filter_values(self, client):
        """Test that 'all' filter values return the unfiltered backlog."""
        unfiltered = client.get("/api/backlog").json()
        all_values = client.get(
            "/api/backlog?warehouse=all&category=all&status=all&month=all"
        ).json()
        assert unfiltered == all_values

    def test_dashboard_backlog_count_matches_filter(self, client):
        """Test that the dashboard backlog count uses the same filters as /api/backlog."""
        for query in ["", "warehouse=Tokyo", "category=Actuators", "month=Q2-2025"]:
            summary = client.get(f"/api/dashboard/summary?{query}").json()
            backlog = client.get(f"/api/backlog?{query}").json()
            assert summary["total_backlog_items"] == len(backlog)


class TestSpendingEndpoints:
    """Test suite for spending-related endpoints."""

    def test_get_spending_summary(self, client):
        """Test getting spending summary."""
        response = client.get("/api/spending/summary")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, dict)

    def test_get_monthly_spending(self, client):
        """Test getting monthly spending data."""
        response = client.get("/api/spending/monthly")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)

        # Check structure if data exists
        if len(data) > 0:
            month_data = data[0]
            assert "month" in month_data or "period" in month_data

    def test_monthly_spending_has_all_cost_categories(self, client):
        """Test that monthly spending includes all cost categories."""
        response = client.get("/api/spending/monthly")
        data = response.json()

        required_fields = ["procurement", "operational", "labor", "overhead"]

        for month_data in data:
            for field in required_fields:
                assert field in month_data, f"Missing {field} in monthly spending"
                assert isinstance(month_data[field], (int, float))
                assert month_data[field] >= 0

    def test_monthly_spending_has_variety(self, client):
        """Test that monthly spending data has variety (not all the same)."""
        response = client.get("/api/spending/monthly")
        data = response.json()

        # Collect all procurement values
        procurement_values = [month["procurement"] for month in data]

        # Should have at least 3 different values (variety)
        unique_values = set(procurement_values)
        assert len(unique_values) >= 3, \
            "Monthly spending should have variety, not all the same values"

        # Same for other categories
        operational_values = set(month["operational"] for month in data)
        assert len(operational_values) >= 3, \
            "Operational costs should have variety across months"

    def test_get_category_spending(self, client):
        """Test getting spending by category."""
        response = client.get("/api/spending/categories")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)

        # Check structure if data exists
        if len(data) > 0:
            category_data = data[0]
            assert "category" in category_data or "name" in category_data

    def test_get_recent_transactions(self, client):
        """Test getting recent transactions."""
        response = client.get("/api/spending/transactions")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)

        # Check structure if data exists
        if len(data) > 0:
            transaction = data[0]
            # Transactions should have some identifying fields
            assert isinstance(transaction, dict)


class TestRootEndpoint:
    """Test suite for root endpoint."""

    def test_root_endpoint(self, client):
        """Test the root endpoint returns API info."""
        response = client.get("/")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, dict)
        assert "message" in data or "version" in data

    def test_root_endpoint_structure(self, client):
        """Test root endpoint has expected structure."""
        response = client.get("/")
        data = response.json()

        # Should have message and version
        assert "message" in data
        assert "version" in data
        assert isinstance(data["message"], str)
        assert isinstance(data["version"], str)
