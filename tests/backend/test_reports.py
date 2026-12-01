"""
Tests for reports API endpoints (quarterly performance and monthly trends).
"""
import pytest


class TestQuarterlyReportsEndpoints:
    """Test suite for /api/reports/quarterly."""

    def test_get_quarterly_reports(self, client):
        """Test getting quarterly reports without filters."""
        response = client.get("/api/reports/quarterly")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0

        for q in data:
            for field in (
                "quarter", "total_orders", "total_revenue",
                "delivered_orders", "avg_order_value", "fulfillment_rate",
            ):
                assert field in q

    def test_quarterly_reports_sorted(self, client):
        """Test that quarters come back in chronological order."""
        data = client.get("/api/reports/quarterly").json()
        quarters = [q["quarter"] for q in data]
        assert quarters == ["Q1-2025", "Q2-2025", "Q3-2025", "Q4-2025"]

    def test_quarterly_reports_match_orders(self, client):
        """Test that quarterly totals add up to the raw orders data."""
        orders = client.get("/api/orders").json()
        data = client.get("/api/reports/quarterly").json()

        assert sum(q["total_orders"] for q in data) == len(orders)
        expected_revenue = sum(o["total_value"] for o in orders)
        assert abs(sum(q["total_revenue"] for q in data) - expected_revenue) < 0.05

    def test_quarterly_reports_calculations(self, client):
        """Test avg order value and fulfillment rate are derived correctly."""
        data = client.get("/api/reports/quarterly").json()

        for q in data:
            assert q["total_orders"] > 0
            assert abs(q["avg_order_value"] - q["total_revenue"] / q["total_orders"]) < 0.01
            expected_rate = q["delivered_orders"] / q["total_orders"] * 100
            assert abs(q["fulfillment_rate"] - expected_rate) < 0.1
            assert 0 <= q["fulfillment_rate"] <= 100

    def test_quarterly_reports_by_warehouse(self, client):
        """Test filtering quarterly reports by warehouse."""
        orders = client.get("/api/orders?warehouse=Tokyo").json()
        data = client.get("/api/reports/quarterly?warehouse=Tokyo").json()

        assert sum(q["total_orders"] for q in data) == len(orders)

    def test_quarterly_reports_by_category(self, client):
        """Test filtering quarterly reports by category."""
        orders = client.get("/api/orders?category=Sensors").json()
        data = client.get("/api/reports/quarterly?category=Sensors").json()

        assert sum(q["total_orders"] for q in data) == len(orders)

    def test_quarterly_reports_by_status(self, client):
        """Test that a Delivered status filter yields 100% fulfillment."""
        data = client.get("/api/reports/quarterly?status=Delivered").json()
        assert len(data) > 0

        for q in data:
            assert q["delivered_orders"] == q["total_orders"]
            assert q["fulfillment_rate"] == 100.0

    def test_quarterly_reports_by_quarter(self, client):
        """Test filtering by quarter returns only that quarter."""
        data = client.get("/api/reports/quarterly?month=Q2-2025").json()
        assert [q["quarter"] for q in data] == ["Q2-2025"]

    def test_quarterly_reports_by_month(self, client):
        """Test filtering by a single month returns its parent quarter only."""
        orders = client.get("/api/orders?month=2025-05").json()
        data = client.get("/api/reports/quarterly?month=2025-05").json()

        assert [q["quarter"] for q in data] == ["Q2-2025"]
        assert data[0]["total_orders"] == len(orders)

    def test_quarterly_reports_all_filter_value(self, client):
        """Test that 'all' filter values are treated as no filter."""
        unfiltered = client.get("/api/reports/quarterly").json()
        all_values = client.get(
            "/api/reports/quarterly?warehouse=all&category=all&status=all&month=all"
        ).json()
        assert unfiltered == all_values

    def test_quarterly_reports_no_matches(self, client):
        """Test that filters matching nothing return an empty list."""
        response = client.get("/api/reports/quarterly?warehouse=Nowhere")
        assert response.status_code == 200
        assert response.json() == []


class TestMonthlyTrendsEndpoints:
    """Test suite for /api/reports/monthly-trends."""

    def test_get_monthly_trends(self, client):
        """Test getting monthly trends without filters."""
        response = client.get("/api/reports/monthly-trends")
        assert response.status_code == 200

        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 12

        for m in data:
            assert "month" in m
            assert "order_count" in m
            assert "revenue" in m
            assert "delivered_count" in m
            assert isinstance(m["order_count"], int)
            assert isinstance(m["revenue"], (int, float))

    def test_monthly_trends_sorted(self, client):
        """Test that months are sorted chronologically in YYYY-MM format."""
        data = client.get("/api/reports/monthly-trends").json()
        months = [m["month"] for m in data]
        assert months == sorted(months)
        for month in months:
            assert len(month) == 7 and month[4] == "-"

    def test_monthly_trends_revenue_rounded(self, client):
        """Test that summed revenue is rounded to cents (no float artifacts)."""
        data = client.get("/api/reports/monthly-trends").json()
        for m in data:
            assert m["revenue"] == round(m["revenue"], 2)

    def test_monthly_trends_match_orders(self, client):
        """Test that monthly totals add up to the raw orders data."""
        orders = client.get("/api/orders").json()
        data = client.get("/api/reports/monthly-trends").json()
        assert sum(m["order_count"] for m in data) == len(orders)

    def test_monthly_trends_by_warehouse(self, client):
        """Test filtering monthly trends by warehouse."""
        orders = client.get("/api/orders?warehouse=London").json()
        data = client.get("/api/reports/monthly-trends?warehouse=London").json()
        assert sum(m["order_count"] for m in data) == len(orders)

    def test_monthly_trends_by_month(self, client):
        """Test filtering monthly trends to a single month."""
        data = client.get("/api/reports/monthly-trends?month=2025-03").json()
        assert [m["month"] for m in data] == ["2025-03"]

    def test_monthly_trends_by_quarter(self, client):
        """Test filtering monthly trends to a quarter."""
        data = client.get("/api/reports/monthly-trends?month=Q3-2025").json()
        assert [m["month"] for m in data] == ["2025-07", "2025-08", "2025-09"]

    def test_monthly_trends_multiple_filters(self, client):
        """Test combined filters match the orders endpoint."""
        query = "warehouse=San Francisco&category=Sensors&status=Shipped"
        orders = client.get(f"/api/orders?{query}").json()
        data = client.get(f"/api/reports/monthly-trends?{query}").json()
        assert sum(m["order_count"] for m in data) == len(orders)
