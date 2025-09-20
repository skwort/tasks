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
    # Task should include the project_id assigned automatically
    expected_task = {**task, "project_id": 1}  # Default project ID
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
    # Task should include the project_id assigned automatically
    expected_update = {**update, "project_id": 1}  # Default project ID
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
