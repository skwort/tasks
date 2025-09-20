import flask
import http
import sqlalchemy
from datetime import datetime
from typing import Optional
from .db import Task, Project, TimeEntry


main = flask.Blueprint("main", __name__)


def get_tasks_by_category(category: str, project_id: Optional[int] = None):
    stmt = sqlalchemy.select(Task)
    stmt = stmt.where(Task.category == category)
    if project_id:
        stmt = stmt.where(Task.project_id == project_id)
    stmt = stmt.order_by(Task.category_rank)
    return list(flask.current_app.db_session.scalars(stmt))


def get_task_by_id(id: int):
    stmt = sqlalchemy.select(Task)
    stmt = stmt.where(Task.id == id)
    return flask.current_app.db_session.scalar(stmt)


def get_project_by_id(id: int):
    stmt = sqlalchemy.select(Project)
    stmt = stmt.where(Project.id == id)
    return flask.current_app.db_session.scalar(stmt)


def get_default_project():
    """Get the first project or create one if none exist"""
    stmt = sqlalchemy.select(Project).limit(1)
    project = flask.current_app.db_session.scalar(stmt)

    if not project:
        # Create default project if none exist
        project = Project(
            name="Personal Tasks",
            description="Default project for personal task management",
        )
        flask.current_app.db_session.add(project)
        flask.current_app.db_session.commit()

    return project


def get_time_entry_by_id(id: int):
    """Get time entry by ID"""
    stmt = sqlalchemy.select(TimeEntry)
    stmt = stmt.where(TimeEntry.id == id)
    return flask.current_app.db_session.scalar(stmt)


def get_active_timer_globally():
    """Get any currently active timer across all tasks"""
    stmt = sqlalchemy.select(TimeEntry).where(TimeEntry.end_time.is_(None))
    return flask.current_app.db_session.scalar(stmt)


def get_task_time_entries(task_id: int):
    """Get all time entries for a task"""
    stmt = sqlalchemy.select(TimeEntry)
    stmt = stmt.where(TimeEntry.task_id == task_id)
    stmt = stmt.order_by(TimeEntry.start_time.desc())
    return list(flask.current_app.db_session.scalars(stmt))


@main.route("/")
def index():
    # Redirect to default project
    default_project = get_default_project()
    return flask.redirect(f"/projects/{default_project.id}")


@main.route("/projects/<int:project_id>")
def project_view(project_id: int) -> flask.Response:
    project = get_project_by_id(project_id)
    if not project:
        flask.abort(404)

    # Get all projects for the selector
    all_projects_stmt = sqlalchemy.select(Project).order_by(Project.name)
    all_projects = list(
        flask.current_app.db_session.scalars(all_projects_stmt)
    )

    # Get tasks for this project
    must_do = get_tasks_by_category("must-do", project_id)
    should_do = get_tasks_by_category("should-do", project_id)
    will_do = get_tasks_by_category("will-do", project_id)
    unsched = get_tasks_by_category("unsched", project_id)

    return flask.render_template(
        "index.html",
        current_project=project,
        all_projects=all_projects,
        must_do=must_do,
        should_do=should_do,
        will_do=will_do,
        unsched=unsched,
    )


@main.route("/api/tasks", methods=["GET"])
def get_tasks() -> flask.Response:
    """
    Handle GET requests to fetch all tasks.
    """
    stmt = sqlalchemy.select(Task)
    tasks = flask.current_app.db_session.scalars(stmt)
    tasks = [t.to_dict() for t in tasks]

    response_data = flask.jsonify(tasks)
    response = flask.make_response(response_data, http.HTTPStatus.OK)
    return response


@main.route("/api/tasks", methods=["POST"])
def create_task() -> flask.Response:
    """
    Handle POST requests to create a new task.
    """
    new_task = flask.request.get_json()

    task = get_task_by_id(int(new_task["id"]))
    if task is not None:
        response = flask.make_response(
            {"error": "Task already exists. Use PATCH to update."},
            http.HTTPStatus.CONFLICT,
        )
        return response

    # Get project_id from request or use default
    project_id = new_task.get("project_id")
    if not project_id:
        default_project = get_default_project()
        project_id = default_project.id

    task = Task(
        id=int(new_task["id"]),
        category=new_task["category"],
        category_rank=int(new_task["category_rank"]),
        title=new_task["title"],
        body=new_task["body"],
        project_id=project_id,
    )
    flask.current_app.db_session.add(task)
    flask.current_app.db_session.commit()

    response = flask.make_response(
        {"message": "Task created successfully."}, http.HTTPStatus.CREATED
    )
    return response


@main.route("/api/tasks", methods=["PATCH"])
def update_task() -> flask.Response:
    """
    Handle PATCH requests to update a task.
    """
    new_task = flask.request.get_json()

    print(new_task)

    task = get_task_by_id(int(new_task["id"]))
    if task is None:
        response = flask.make_response(
            {"error": "Task not found."}, http.HTTPStatus.NOT_FOUND
        )
        return response

    category = new_task.get("category")
    if category is not None:
        task.category = category

    category_rank = new_task.get("category_rank")
    if category_rank is not None:
        print(new_task["id"], category_rank)
        task.category_rank = int(category_rank)

    title = new_task.get("title")
    if title is not None:
        task.title = title

    body = new_task.get("body")
    if body is not None:
        task.body = body

    flask.current_app.db_session.commit()

    response = flask.make_response(
        {"message": "Task updated successfully."}, http.HTTPStatus.OK
    )
    return response


@main.route("/api/tasks", methods=["DELETE"])
def delete_task() -> flask.Response:
    """
    Handle DELETE requests to delete a task.
    """
    task_id = flask.request.args.get("id")

    task = get_task_by_id(int(task_id))
    if task is None:
        response = flask.make_response(
            {"error": "Task not found."}, http.HTTPStatus.NOT_FOUND
        )
        return response

    flask.current_app.db_session.delete(task)
    flask.current_app.db_session.commit()
    response = flask.make_response(
        {"message": "Task deleted successfully."}, http.HTTPStatus.OK
    )
    return response


# Project API Endpoints


@main.route("/api/projects", methods=["GET"])
def get_projects() -> flask.Response:
    """Get all projects for project selector"""
    stmt = sqlalchemy.select(Project).order_by(Project.name)
    projects = flask.current_app.db_session.scalars(stmt)
    projects_data = [p.to_dict() for p in projects]

    response_data = flask.jsonify(projects_data)
    response = flask.make_response(response_data, http.HTTPStatus.OK)
    return response


@main.route("/api/projects", methods=["POST"])
def create_project() -> flask.Response:
    """Create a new project"""
    project_data = flask.request.get_json()

    if not project_data.get("name"):
        return flask.make_response(
            {"error": "Project name is required."}, http.HTTPStatus.BAD_REQUEST
        )

    project = Project(
        name=project_data["name"],
        description=project_data.get("description", ""),
    )

    flask.current_app.db_session.add(project)
    flask.current_app.db_session.commit()

    response = flask.make_response(
        {
            "message": "Project created successfully.",
            "project": project.to_dict(),
        },
        http.HTTPStatus.CREATED,
    )
    return response


@main.route("/api/projects/<int:project_id>", methods=["GET"])
def get_project(project_id: int) -> flask.Response:
    """Get specific project details"""
    project = get_project_by_id(project_id)
    if not project:
        return flask.make_response(
            {"error": "Project not found."}, http.HTTPStatus.NOT_FOUND
        )

    response_data = flask.jsonify(project.to_dict())
    response = flask.make_response(response_data, http.HTTPStatus.OK)
    return response


@main.route("/api/projects/<int:project_id>", methods=["PATCH"])
def update_project(project_id: int) -> flask.Response:
    """Update project name/description"""
    project = get_project_by_id(project_id)
    if not project:
        return flask.make_response(
            {"error": "Project not found."}, http.HTTPStatus.NOT_FOUND
        )

    project_data = flask.request.get_json()

    name = project_data.get("name")
    if name is not None:
        project.name = name

    description = project_data.get("description")
    if description is not None:
        project.description = description

    flask.current_app.db_session.commit()

    response = flask.make_response(
        {
            "message": "Project updated successfully.",
            "project": project.to_dict(),
        },
        http.HTTPStatus.OK,
    )
    return response


@main.route("/api/projects/<int:project_id>", methods=["DELETE"])
def delete_project(project_id: int) -> flask.Response:
    """Delete project and move tasks to default project"""
    project = get_project_by_id(project_id)
    if not project:
        return flask.make_response(
            {"error": "Project not found."}, http.HTTPStatus.NOT_FOUND
        )

    # Check if this is the only project (prevent deleting all projects)
    project_count_stmt = sqlalchemy.select(sqlalchemy.func.count(Project.id))
    project_count = flask.current_app.db_session.scalar(project_count_stmt)

    if project_count <= 1:
        return flask.make_response(
            {"error": "Cannot delete the last remaining project."},
            http.HTTPStatus.BAD_REQUEST,
        )

    # Move all tasks to default project (first project that's not this one)
    default_project_stmt = (
        sqlalchemy.select(Project).where(Project.id != project_id).limit(1)
    )
    default_project = flask.current_app.db_session.scalar(default_project_stmt)

    if default_project:
        task_update_stmt = (
            sqlalchemy.update(Task)
            .where(Task.project_id == project_id)
            .values(project_id=default_project.id)
        )
        flask.current_app.db_session.execute(task_update_stmt)

    flask.current_app.db_session.delete(project)
    flask.current_app.db_session.commit()

    response = flask.make_response(
        {
            "message": f"Project deleted successfully. Tasks moved to '{default_project.name}'."
        },
        http.HTTPStatus.OK,
    )
    return response


@main.route("/api/projects/<int:project_id>/tasks", methods=["GET"])
def get_project_tasks(project_id: int) -> flask.Response:
    """Get all tasks for a specific project"""
    project = get_project_by_id(project_id)
    if not project:
        return flask.make_response(
            {"error": "Project not found."}, http.HTTPStatus.NOT_FOUND
        )

    stmt = sqlalchemy.select(Task).where(Task.project_id == project_id)
    tasks = flask.current_app.db_session.scalars(stmt)
    tasks_data = [t.to_dict() for t in tasks]

    response_data = flask.jsonify(tasks_data)
    response = flask.make_response(response_data, http.HTTPStatus.OK)
    return response


# Time Tracking API Endpoints


@main.route("/api/tasks/<int:task_id>/timer/start", methods=["POST"])
def start_timer(task_id: int) -> flask.Response:
    """Start a new timer for the task"""
    # Check if task exists
    task = get_task_by_id(task_id)
    if not task:
        return flask.make_response(
            {"error": "Task not found."}, http.HTTPStatus.NOT_FOUND
        )

    # Check if there's already an active timer globally
    active_timer = get_active_timer_globally()
    if active_timer:
        return flask.make_response(
            {
                "error": "Another timer is already running. Stop it first.",
                "active_timer": {
                    "task_id": active_timer.task_id,
                    "start_time": active_timer.start_time.isoformat(),
                },
            },
            http.HTTPStatus.CONFLICT,
        )

    # Create new TimeEntry
    new_timer = TimeEntry(task_id=task_id, start_time=datetime.utcnow())

    flask.current_app.db_session.add(new_timer)
    flask.current_app.db_session.commit()

    return flask.make_response(
        {
            "message": "Timer started successfully.",
            "timer": new_timer.to_dict(),
        },
        http.HTTPStatus.CREATED,
    )


@main.route("/api/tasks/<int:task_id>/timer/stop", methods=["POST"])
def stop_timer(task_id: int) -> flask.Response:
    """Stop the active timer for the task"""
    # Check if task exists
    task = get_task_by_id(task_id)
    if not task:
        return flask.make_response(
            {"error": "Task not found."}, http.HTTPStatus.NOT_FOUND
        )

    # Find active timer for this task
    active_timer = task.get_active_timer()
    if not active_timer:
        return flask.make_response(
            {"error": "No active timer found for this task."},
            http.HTTPStatus.NOT_FOUND,
        )

    # Stop the timer
    active_timer.end_time = datetime.utcnow()
    active_timer.calculate_duration()

    flask.current_app.db_session.commit()

    return flask.make_response(
        {
            "message": "Timer stopped successfully.",
            "timer": active_timer.to_dict(),
        },
        http.HTTPStatus.OK,
    )


@main.route("/api/tasks/<int:task_id>/timer", methods=["GET"])
def get_timer_status(task_id: int) -> flask.Response:
    """Get current timer status for task"""
    # Check if task exists
    task = get_task_by_id(task_id)
    if not task:
        return flask.make_response(
            {"error": "Task not found."}, http.HTTPStatus.NOT_FOUND
        )

    # Get active timer for this task
    active_timer = task.get_active_timer()

    response_data = {
        "task_id": task_id,
        "active_timer": active_timer.to_dict() if active_timer else None,
    }

    return flask.make_response(
        flask.jsonify(response_data), http.HTTPStatus.OK
    )


@main.route("/api/tasks/<int:task_id>/time-entries", methods=["GET"])
def get_time_entries(task_id: int) -> flask.Response:
    """Get all time entries for a task"""
    # Check if task exists
    task = get_task_by_id(task_id)
    if not task:
        return flask.make_response(
            {"error": "Task not found."}, http.HTTPStatus.NOT_FOUND
        )

    # Get time entries for this task
    time_entries = get_task_time_entries(task_id)
    time_entries_data = [entry.to_dict() for entry in time_entries]

    response_data = {
        "task_id": task_id,
        "total_time_seconds": task.get_total_time_seconds(),
        "time_entries": time_entries_data,
    }

    return flask.make_response(
        flask.jsonify(response_data), http.HTTPStatus.OK
    )


@main.route("/api/time-entries/active", methods=["GET"])
def get_active_timers() -> flask.Response:
    """Get all currently active timers across all tasks"""
    active_timer = get_active_timer_globally()

    response_data = {
        "active_timer": active_timer.to_dict() if active_timer else None
    }

    return flask.make_response(
        flask.jsonify(response_data), http.HTTPStatus.OK
    )
