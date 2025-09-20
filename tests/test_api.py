import os
import pytest
from tasks import create_app
import http


@pytest.fixture()
def app():
    config = {
        "DATABASE_URI": "sqlite:///pytest.db"
    }
    app = create_app(config)

    yield app

    os.remove("pytest.db")


@pytest.fixture()
def client(app):
    return app.test_client()


def test_api_tasks_get_ok(client):
    """
    Test the GET /api/tasks endpoint.
    """
    # Initially no tasks
    response = client.get("/api/tasks")
    assert response.status_code == http.HTTPStatus.OK
    assert response.json == []

    # Add a task
    task = {
        "id": 12345,
        "category": "unsched",
        "category_rank": 0,
        "title": "Test Task",
        "body": "This is some test body",
    }
    client.post("/api/tasks", json=task)

    # Fetch tasks again
    response = client.get("/api/tasks")
    assert response.status_code == http.HTTPStatus.OK
    assert len(response.json) == 1
    # Task should include the project_id assigned automatically and timer fields
    expected_task = {**task, "project_id": 1, "total_time_seconds": 0, "active_timer": None}  # Default project ID
    assert response.json[0] == expected_task


def test_api_tasks_post_ok(client):
    task = {
        "id": 12345,
        "category": "unsched",
        "category_rank": 0,
        "title": "Test Task",
        "body": "This is some test body",
    }

    response = client.post("/api/tasks", json=task)
    assert response.status_code == http.HTTPStatus.CREATED


def test_api_tasks_post_conflict(client):
    """
    Test POST fails when id already exists (task id is unique).
    """
    task = {
        "id": 12345,
        "category": "unsched",
        "category_rank": 0,
        "title": "Test Task",
        "body": "This is some test body",
    }

    response = client.post("/api/tasks", json=task)
    assert response.status_code == http.HTTPStatus.CREATED

    # POST a task with the same id
    response = client.post("/api/tasks", json=task)
    assert response.status_code == http.HTTPStatus.CONFLICT


def test_api_tasks_patch_ok(client):
    task = {
        "id": 12345,
        "category": "unsched",
        "category_rank": 0,
        "title": "Test Task",
        "body": "This is some test body",
    }

    response = client.post("/api/tasks", json=task)
    assert response.status_code == http.HTTPStatus.CREATED

    # Update mutable fields
    update = {
        "id": 12345,
        "category": "must_do",
        "category_rank": 0,
        "title": "Updated Task",
        "body": "This is the updated test body",
    }
    response = client.patch("/api/tasks", json=update)
    assert response.status_code == http.HTTPStatus.OK

    # Check fields were patched
    response = client.get("/api/tasks")
    assert response.status_code == http.HTTPStatus.OK
    assert len(response.json) == 1
    # Task should include the project_id assigned automatically and timer fields
    expected_update = {**update, "project_id": 1, "total_time_seconds": 0, "active_timer": None}  # Default project ID
    assert response.json[0] == expected_update


def test_api_tasks_patch_not_found(client):
    """
    Test PATCH /api/tasks when the task is not found.
    """
    task = {
        "id": 12345,
        "category": "unsched",
        "category_rank": 0,
        "title": "Test Task",
        "body": "This is some test body",
    }
    response = client.patch("/api/tasks", json=task)
    assert response.status_code == http.HTTPStatus.NOT_FOUND


def test_api_tasks_delete_ok(client):
    """
    Test the DELETE /api/tasks endpoint.
    """
    # Add a task
    task = {
        "id": 12345,
        "category": "unsched",
        "category_rank": 0,
        "title": "Test Task",
        "body": "This is some test body",
    }
    client.post("/api/tasks", json=task)

    # Ensure the task is added
    response = client.get("/api/tasks")
    assert len(response.json) == 1

    # Delete the task
    response = client.delete("/api/tasks?id=12345")
    assert response.status_code == http.HTTPStatus.OK

    # Ensure the task is deleted
    response = client.get("/api/tasks")
    assert response.status_code == http.HTTPStatus.OK
    assert len(response.json) == 0


def test_api_tasks_delete_not_found(client):
    """
    Test DELETE /api/tasks when the task is not found.
    """
    response = client.delete("/api/tasks?id=99999")
    assert response.status_code == http.HTTPStatus.NOT_FOUND


# Project API Tests

def test_api_projects_get_ok(client):
    """
    Test the GET /api/projects endpoint.
    """
    response = client.get("/api/projects")
    assert response.status_code == http.HTTPStatus.OK

    # Should have default project created automatically
    projects = response.json
    assert len(projects) == 1
    assert projects[0]["name"] == "Personal Tasks"
    assert projects[0]["description"] == "Default project for personal task management"
    assert "id" in projects[0]
    assert "created_date" in projects[0]
    assert projects[0]["task_count"] == 0


def test_api_projects_post_ok(client):
    """
    Test POST /api/projects endpoint.
    """
    project_data = {
        "name": "Test Project",
        "description": "A test project for unit testing"
    }

    response = client.post("/api/projects", json=project_data)
    assert response.status_code == http.HTTPStatus.CREATED

    result = response.json
    assert result["message"] == "Project created successfully."
    assert "project" in result
    assert result["project"]["name"] == "Test Project"
    assert result["project"]["description"] == "A test project for unit testing"
    assert "id" in result["project"]


def test_api_projects_post_missing_name(client):
    """
    Test POST /api/projects fails when name is missing.
    """
    project_data = {
        "description": "A project without a name"
    }

    response = client.post("/api/projects", json=project_data)
    assert response.status_code == http.HTTPStatus.BAD_REQUEST
    assert "Project name is required" in response.json["error"]


def test_api_projects_get_single_ok(client):
    """
    Test GET /api/projects/<id> endpoint.
    """
    # Get the default project ID
    response = client.get("/api/projects")
    default_project_id = response.json[0]["id"]

    # Get specific project
    response = client.get(f"/api/projects/{default_project_id}")
    assert response.status_code == http.HTTPStatus.OK

    project = response.json
    assert project["name"] == "Personal Tasks"
    assert project["id"] == default_project_id


def test_api_projects_get_single_not_found(client):
    """
    Test GET /api/projects/<id> when project doesn't exist.
    """
    response = client.get("/api/projects/99999")
    assert response.status_code == http.HTTPStatus.NOT_FOUND
    assert "Project not found" in response.json["error"]


def test_api_projects_patch_ok(client):
    """
    Test PATCH /api/projects/<id> endpoint.
    """
    # Create a project
    project_data = {"name": "Original Name", "description": "Original description"}
    response = client.post("/api/projects", json=project_data)
    project_id = response.json["project"]["id"]

    # Update the project
    update_data = {
        "name": "Updated Name",
        "description": "Updated description"
    }
    response = client.patch(f"/api/projects/{project_id}", json=update_data)
    assert response.status_code == http.HTTPStatus.OK

    result = response.json
    assert result["message"] == "Project updated successfully."
    assert result["project"]["name"] == "Updated Name"
    assert result["project"]["description"] == "Updated description"


def test_api_projects_patch_not_found(client):
    """
    Test PATCH /api/projects/<id> when project doesn't exist.
    """
    update_data = {"name": "New Name"}
    response = client.patch("/api/projects/99999", json=update_data)
    assert response.status_code == http.HTTPStatus.NOT_FOUND


def test_api_projects_delete_ok(client):
    """
    Test DELETE /api/projects/<id> endpoint.
    """
    # Create a second project (can't delete the last one)
    project_data = {"name": "Project to Delete"}
    response = client.post("/api/projects", json=project_data)
    project_id = response.json["project"]["id"]

    # Create a task in this project
    task_data = {
        "id": 12345,
        "category": "unsched",
        "category_rank": 0,
        "title": "Task in project",
        "body": "Test task",
        "project_id": project_id
    }
    client.post("/api/tasks", json=task_data)

    # Delete the project
    response = client.delete(f"/api/projects/{project_id}")
    assert response.status_code == http.HTTPStatus.OK

    result = response.json
    assert "Project deleted successfully" in result["message"]
    assert "Tasks moved to" in result["message"]

    # Verify project is deleted
    response = client.get(f"/api/projects/{project_id}")
    assert response.status_code == http.HTTPStatus.NOT_FOUND

    # Verify task was moved to remaining project
    response = client.get("/api/tasks")
    tasks = response.json
    assert len(tasks) == 1
    assert tasks[0]["project_id"] != project_id  # Task moved to different project


def test_api_projects_delete_last_project_fails(client):
    """
    Test DELETE /api/projects/<id> fails when trying to delete the last project.
    """
    # Get the default project ID
    response = client.get("/api/projects")
    project_id = response.json[0]["id"]

    # Try to delete the only project
    response = client.delete(f"/api/projects/{project_id}")
    assert response.status_code == http.HTTPStatus.BAD_REQUEST
    assert "Cannot delete the last remaining project" in response.json["error"]


def test_api_projects_delete_not_found(client):
    """
    Test DELETE /api/projects/<id> when project doesn't exist.
    """
    response = client.delete("/api/projects/99999")
    assert response.status_code == http.HTTPStatus.NOT_FOUND


def test_api_project_tasks_get_ok(client):
    """
    Test GET /api/projects/<id>/tasks endpoint.
    """
    # Get default project ID
    response = client.get("/api/projects")
    project_id = response.json[0]["id"]

    # Add tasks to the project
    task1 = {
        "id": 11111,
        "category": "must-do",
        "category_rank": 0,
        "title": "Task 1",
        "body": "First task",
        "project_id": project_id
    }
    task2 = {
        "id": 22222,
        "category": "should-do",
        "category_rank": 0,
        "title": "Task 2",
        "body": "Second task",
        "project_id": project_id
    }

    client.post("/api/tasks", json=task1)
    client.post("/api/tasks", json=task2)

    # Get tasks for the project
    response = client.get(f"/api/projects/{project_id}/tasks")
    assert response.status_code == http.HTTPStatus.OK

    tasks = response.json
    assert len(tasks) == 2
    assert all(task["project_id"] == project_id for task in tasks)


def test_api_project_tasks_get_not_found(client):
    """
    Test GET /api/projects/<id>/tasks when project doesn't exist.
    """
    response = client.get("/api/projects/99999/tasks")
    assert response.status_code == http.HTTPStatus.NOT_FOUND


# Integration Tests

def test_task_creation_with_project(client):
    """
    Test that tasks are automatically assigned to default project when no project_id specified.
    """
    task = {
        "id": 12345,
        "category": "unsched",
        "category_rank": 0,
        "title": "Test Task",
        "body": "This is some test body",
    }

    response = client.post("/api/tasks", json=task)
    assert response.status_code == http.HTTPStatus.CREATED

    # Verify task was assigned to default project
    response = client.get("/api/tasks")
    tasks = response.json
    assert len(tasks) == 1
    assert tasks[0]["project_id"] == 1  # Default project ID


def test_task_creation_with_specific_project(client):
    """
    Test that tasks can be assigned to specific projects.
    """
    # Create a new project
    project_data = {"name": "Specific Project"}
    response = client.post("/api/projects", json=project_data)
    project_id = response.json["project"]["id"]

    # Create task with specific project
    task = {
        "id": 12345,
        "category": "unsched",
        "category_rank": 0,
        "title": "Test Task",
        "body": "This is some test body",
        "project_id": project_id
    }

    response = client.post("/api/tasks", json=task)
    assert response.status_code == http.HTTPStatus.CREATED

    # Verify task was assigned to correct project
    response = client.get("/api/tasks")
    tasks = response.json
    assert len(tasks) == 1
    assert tasks[0]["project_id"] == project_id


# Route Tests

def test_root_redirect_to_default_project(client):
    """
    Test that root route redirects to default project.
    """
    response = client.get("/", follow_redirects=False)
    assert response.status_code == http.HTTPStatus.FOUND  # 302 redirect
    assert response.location.endswith("/projects/1")


def test_project_view_route_ok(client):
    """
    Test that project view route renders successfully.
    """
    response = client.get("/projects/1")
    assert response.status_code == http.HTTPStatus.OK
    # Should contain HTML with project selector
    assert b"project-select" in response.data
    assert b"Personal Tasks" in response.data


def test_project_view_route_not_found(client):
    """
    Test that project view route returns 404 for non-existent project.
    """
    response = client.get("/projects/99999")
    assert response.status_code == http.HTTPStatus.NOT_FOUND


# Time Tracking API Tests

def test_timer_start_ok(client):
    """
    Test POST /api/tasks/<id>/timer/start endpoint.
    """
    # Create a task first
    task = {
        "id": 12345,
        "category": "unsched",
        "category_rank": 0,
        "title": "Test Task",
        "body": "This is some test body",
    }
    client.post("/api/tasks", json=task)

    # Start timer
    response = client.post("/api/tasks/12345/timer/start")
    assert response.status_code == http.HTTPStatus.CREATED

    result = response.json
    assert result["message"] == "Timer started successfully."
    assert "timer" in result
    assert result["timer"]["task_id"] == 12345
    assert result["timer"]["start_time"] is not None
    assert result["timer"]["end_time"] is None
    assert result["timer"]["is_active"] is True


def test_timer_start_task_not_found(client):
    """
    Test POST /api/tasks/<id>/timer/start when task doesn't exist.
    """
    response = client.post("/api/tasks/99999/timer/start")
    assert response.status_code == http.HTTPStatus.NOT_FOUND
    assert "Task not found" in response.json["error"]


def test_timer_start_already_active(client):
    """
    Test POST /api/tasks/<id>/timer/start when another timer is already running.
    """
    # Create two tasks
    task1 = {"id": 11111, "category": "unsched", "category_rank": 0, "title": "Task 1", "body": "Body 1"}
    task2 = {"id": 22222, "category": "unsched", "category_rank": 0, "title": "Task 2", "body": "Body 2"}
    client.post("/api/tasks", json=task1)
    client.post("/api/tasks", json=task2)

    # Start timer on first task
    response = client.post("/api/tasks/11111/timer/start")
    assert response.status_code == http.HTTPStatus.CREATED

    # Try to start timer on second task (should fail)
    response = client.post("/api/tasks/22222/timer/start")
    assert response.status_code == http.HTTPStatus.CONFLICT
    assert "Another timer is already running" in response.json["error"]
    assert "active_timer" in response.json


def test_timer_stop_ok(client):
    """
    Test POST /api/tasks/<id>/timer/stop endpoint.
    """
    # Create a task and start timer
    task = {"id": 12345, "category": "unsched", "category_rank": 0, "title": "Test Task", "body": "Test body"}
    client.post("/api/tasks", json=task)
    client.post("/api/tasks/12345/timer/start")

    # Stop timer
    response = client.post("/api/tasks/12345/timer/stop")
    assert response.status_code == http.HTTPStatus.OK

    result = response.json
    assert result["message"] == "Timer stopped successfully."
    assert "timer" in result
    assert result["timer"]["task_id"] == 12345
    assert result["timer"]["start_time"] is not None
    assert result["timer"]["end_time"] is not None
    assert result["timer"]["duration_seconds"] is not None
    assert result["timer"]["is_active"] is False


def test_timer_stop_task_not_found(client):
    """
    Test POST /api/tasks/<id>/timer/stop when task doesn't exist.
    """
    response = client.post("/api/tasks/99999/timer/stop")
    assert response.status_code == http.HTTPStatus.NOT_FOUND
    assert "Task not found" in response.json["error"]


def test_timer_stop_no_active_timer(client):
    """
    Test POST /api/tasks/<id>/timer/stop when no active timer exists.
    """
    # Create a task without starting timer
    task = {"id": 12345, "category": "unsched", "category_rank": 0, "title": "Test Task", "body": "Test body"}
    client.post("/api/tasks", json=task)

    # Try to stop timer
    response = client.post("/api/tasks/12345/timer/stop")
    assert response.status_code == http.HTTPStatus.NOT_FOUND
    assert "No active timer found for this task" in response.json["error"]


def test_timer_status_ok(client):
    """
    Test GET /api/tasks/<id>/timer endpoint.
    """
    # Create a task and start timer
    task = {"id": 12345, "category": "unsched", "category_rank": 0, "title": "Test Task", "body": "Test body"}
    client.post("/api/tasks", json=task)
    client.post("/api/tasks/12345/timer/start")

    # Get timer status
    response = client.get("/api/tasks/12345/timer")
    assert response.status_code == http.HTTPStatus.OK

    result = response.json
    assert result["task_id"] == 12345
    assert result["active_timer"] is not None
    assert result["active_timer"]["task_id"] == 12345
    assert result["active_timer"]["is_active"] is True


def test_timer_status_no_active_timer(client):
    """
    Test GET /api/tasks/<id>/timer when no timer is active.
    """
    # Create a task without starting timer
    task = {"id": 12345, "category": "unsched", "category_rank": 0, "title": "Test Task", "body": "Test body"}
    client.post("/api/tasks", json=task)

    # Get timer status
    response = client.get("/api/tasks/12345/timer")
    assert response.status_code == http.HTTPStatus.OK

    result = response.json
    assert result["task_id"] == 12345
    assert result["active_timer"] is None


def test_timer_status_task_not_found(client):
    """
    Test GET /api/tasks/<id>/timer when task doesn't exist.
    """
    response = client.get("/api/tasks/99999/timer")
    assert response.status_code == http.HTTPStatus.NOT_FOUND
    assert "Task not found" in response.json["error"]


def test_time_entries_get_ok(client):
    """
    Test GET /api/tasks/<id>/time-entries endpoint.
    """
    # Create a task, start and stop timer to create time entry
    task = {"id": 12345, "category": "unsched", "category_rank": 0, "title": "Test Task", "body": "Test body"}
    client.post("/api/tasks", json=task)
    client.post("/api/tasks/12345/timer/start")
    client.post("/api/tasks/12345/timer/stop")

    # Get time entries
    response = client.get("/api/tasks/12345/time-entries")
    assert response.status_code == http.HTTPStatus.OK

    result = response.json
    assert result["task_id"] == 12345
    assert result["total_time_seconds"] >= 0
    assert len(result["time_entries"]) == 1
    assert result["time_entries"][0]["task_id"] == 12345
    assert result["time_entries"][0]["duration_seconds"] is not None


def test_time_entries_get_task_not_found(client):
    """
    Test GET /api/tasks/<id>/time-entries when task doesn't exist.
    """
    response = client.get("/api/tasks/99999/time-entries")
    assert response.status_code == http.HTTPStatus.NOT_FOUND
    assert "Task not found" in response.json["error"]


def test_active_timers_get_ok(client):
    """
    Test GET /api/time-entries/active endpoint.
    """
    # Initially no active timers
    response = client.get("/api/time-entries/active")
    assert response.status_code == http.HTTPStatus.OK
    assert response.json["active_timer"] is None

    # Create a task and start timer
    task = {"id": 12345, "category": "unsched", "category_rank": 0, "title": "Test Task", "body": "Test body"}
    client.post("/api/tasks", json=task)
    client.post("/api/tasks/12345/timer/start")

    # Check active timer
    response = client.get("/api/time-entries/active")
    assert response.status_code == http.HTTPStatus.OK
    assert response.json["active_timer"] is not None
    assert response.json["active_timer"]["task_id"] == 12345
    assert response.json["active_timer"]["is_active"] is True


def test_task_serialization_includes_timer_data(client):
    """
    Test that GET /api/tasks includes timer data in task serialization.
    """
    # Create a task and add some timer activity
    task = {"id": 12345, "category": "unsched", "category_rank": 0, "title": "Test Task", "body": "Test body"}
    client.post("/api/tasks", json=task)
    client.post("/api/tasks/12345/timer/start")
    client.post("/api/tasks/12345/timer/stop")

    # Get tasks and verify timer data is included
    response = client.get("/api/tasks")
    assert response.status_code == http.HTTPStatus.OK

    tasks = response.json
    assert len(tasks) == 1
    task_data = tasks[0]

    # Check timer-related fields are present
    assert "total_time_seconds" in task_data
    assert "active_timer" in task_data
    assert task_data["total_time_seconds"] >= 0  # Should have recorded time
    assert task_data["active_timer"] is None  # Timer was stopped


def test_timer_integration_workflow(client):
    """
    Test complete timer workflow: start -> check status -> stop -> verify data.
    """
    # Create a task
    task = {"id": 12345, "category": "unsched", "category_rank": 0, "title": "Test Task", "body": "Test body"}
    response = client.post("/api/tasks", json=task)
    assert response.status_code == http.HTTPStatus.CREATED

    # Start timer
    response = client.post("/api/tasks/12345/timer/start")
    assert response.status_code == http.HTTPStatus.CREATED
    start_response = response.json

    # Check timer status
    response = client.get("/api/tasks/12345/timer")
    assert response.status_code == http.HTTPStatus.OK
    assert response.json["active_timer"] is not None

    # Check global active timer
    response = client.get("/api/time-entries/active")
    assert response.status_code == http.HTTPStatus.OK
    assert response.json["active_timer"]["task_id"] == 12345

    # Stop timer
    response = client.post("/api/tasks/12345/timer/stop")
    assert response.status_code == http.HTTPStatus.OK
    stop_response = response.json

    # Verify timer was stopped
    response = client.get("/api/tasks/12345/timer")
    assert response.status_code == http.HTTPStatus.OK
    assert response.json["active_timer"] is None

    # Verify no global active timer
    response = client.get("/api/time-entries/active")
    assert response.status_code == http.HTTPStatus.OK
    assert response.json["active_timer"] is None

    # Check time entries were created
    response = client.get("/api/tasks/12345/time-entries")
    assert response.status_code == http.HTTPStatus.OK
    entries_data = response.json
    assert entries_data["total_time_seconds"] >= 0
    assert len(entries_data["time_entries"]) == 1

    # Verify task includes timer data
    response = client.get("/api/tasks")
    task_data = response.json[0]
    assert task_data["total_time_seconds"] >= 0
    assert task_data["active_timer"] is None
