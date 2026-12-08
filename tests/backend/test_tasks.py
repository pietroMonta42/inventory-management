"""
Tests for task API endpoints.
"""
import pytest

from mock_data import tasks


@pytest.fixture(autouse=True)
def clear_tasks():
    """Tasks are stored in memory, so reset them around every test."""
    tasks.clear()
    yield
    tasks.clear()


def create_task(client, **overrides):
    payload = {"title": "Check Q4 stock", "priority": "high", "dueDate": "2025-10-08"}
    payload.update(overrides)
    return client.post("/api/tasks", json=payload)


class TestTasksEndpoints:
    """Test suite for task endpoints."""

    def test_get_tasks_empty(self, client):
        """Test that the task list starts empty."""
        response = client.get("/api/tasks")
        assert response.status_code == 200
        assert response.json() == []

    def test_create_task(self, client):
        """Test creating a task returns it as pending with a string ID."""
        response = create_task(client)
        assert response.status_code == 201

        task = response.json()
        assert isinstance(task["id"], str)
        assert task["title"] == "Check Q4 stock"
        assert task["priority"] == "high"
        assert task["dueDate"] == "2025-10-08"
        assert task["status"] == "pending"

    def test_create_task_defaults_priority_and_trims_title(self, client):
        """Test that priority defaults to medium and the title is trimmed."""
        response = client.post("/api/tasks", json={"title": "  Approve order  ", "dueDate": "2025-10-06"})
        assert response.status_code == 201
        assert response.json()["priority"] == "medium"
        assert response.json()["title"] == "Approve order"

    def test_get_tasks_newest_first(self, client):
        """Test that tasks are listed newest first."""
        create_task(client, title="First")
        create_task(client, title="Second")

        data = client.get("/api/tasks").json()
        assert [t["title"] for t in data] == ["Second", "First"]

    def test_create_task_blank_title(self, client):
        """Test that a blank title is rejected."""
        response = create_task(client, title="   ")
        assert response.status_code == 400
        assert "detail" in response.json()

    def test_create_task_invalid_due_date(self, client):
        """Test that a malformed due date is rejected."""
        response = create_task(client, dueDate="10/08/2025")
        assert response.status_code == 400

    def test_create_task_invalid_priority(self, client):
        """Test that an unknown priority fails validation."""
        response = create_task(client, priority="urgent")
        assert response.status_code == 422

    def test_toggle_task(self, client):
        """Test toggling a task between pending and completed."""
        task_id = create_task(client).json()["id"]

        response = client.patch(f"/api/tasks/{task_id}")
        assert response.status_code == 200
        assert response.json()["status"] == "completed"

        response = client.patch(f"/api/tasks/{task_id}")
        assert response.json()["status"] == "pending"

    def test_delete_task(self, client):
        """Test deleting a task removes it from the list."""
        task_id = create_task(client).json()["id"]

        response = client.delete(f"/api/tasks/{task_id}")
        assert response.status_code == 200
        assert response.json()["id"] == task_id
        assert client.get("/api/tasks").json() == []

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
