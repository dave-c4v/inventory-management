"""
Tests for task API endpoints.
"""
import pytest

pytestmark = pytest.mark.usefixtures("reset_mutable_state")


def _create_task(client, **overrides):
    payload = {"title": "Review Q4 stock", "priority": "high", "dueDate": "2025-12-10"}
    payload.update(overrides)
    response = client.post("/api/tasks", json=payload)
    assert response.status_code == 201
    return response.json()


class TestTaskEndpoints:
    """Test suite for task-related endpoints."""

    def test_get_all_tasks(self, client):
        """Test getting all tasks."""
        response = client.get("/api/tasks")
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_create_task(self, client):
        """Test creating a task."""
        task = _create_task(client, title="  Review Q4 stock  ")
        assert isinstance(task["id"], str)
        assert task["title"] == "Review Q4 stock"  # whitespace trimmed
        assert task["priority"] == "high"
        assert task["dueDate"] == "2025-12-10"
        assert task["status"] == "pending"

        all_ids = [t["id"] for t in client.get("/api/tasks").json()]
        assert task["id"] in all_ids

    def test_create_task_default_priority(self, client):
        """Test that priority defaults to medium."""
        response = client.post("/api/tasks", json={"title": "Call supplier", "dueDate": "2025-12-10"})
        assert response.status_code == 201
        assert response.json()["priority"] == "medium"

    def test_task_ids_unique(self, client):
        """Test that each created task gets a distinct ID."""
        first = _create_task(client)
        second = _create_task(client)
        assert first["id"] != second["id"]

    def test_toggle_task(self, client):
        """Test toggling a task to completed and back to pending."""
        task = _create_task(client)

        response = client.patch(f"/api/tasks/{task['id']}")
        assert response.status_code == 200
        assert response.json()["status"] == "completed"

        response = client.patch(f"/api/tasks/{task['id']}")
        assert response.json()["status"] == "pending"

    def test_delete_task(self, client):
        """Test deleting a task."""
        task = _create_task(client)

        response = client.delete(f"/api/tasks/{task['id']}")
        assert response.status_code == 200

        all_ids = [t["id"] for t in client.get("/api/tasks").json()]
        assert task["id"] not in all_ids

    def test_toggle_nonexistent_task(self, client):
        """Test toggling a task that doesn't exist."""
        response = client.patch("/api/tasks/nonexistent-999")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_delete_nonexistent_task(self, client):
        """Test deleting a task that doesn't exist."""
        response = client.delete("/api/tasks/nonexistent-999")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    @pytest.mark.parametrize("payload", [
        {"title": "", "dueDate": "2025-12-10"},
        {"title": "No date"},
        {"title": "Bad date", "dueDate": "tomorrow"},
        {"title": "Bad priority", "priority": "urgent", "dueDate": "2025-12-10"},
    ])
    def test_create_task_validation(self, client, payload):
        """Test that invalid task payloads are rejected."""
        response = client.post("/api/tasks", json=payload)
        assert response.status_code == 422
