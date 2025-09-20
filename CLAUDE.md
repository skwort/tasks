# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Development Commands

### Local Development
```bash
# Setup virtual environment and install dependencies
python -m venv .venv
source .venv/bin/activate
pip install -e .[dev]

# Run development server with debug mode
flask -A tasks run --debug
```

### Production Deployment
```bash
# Run with Gunicorn WSGI server
gunicorn -w 2 -b 0.0.0.0:8000 "tasks:create_app()"
```

### Testing and Code Quality
```bash
# Run tests with coverage
pytest -v --cov=app --cov-report=html

# Run individual test file
pytest tests/test_api.py -v

# Linting and formatting
ruff check .
ruff format .

# Type checking
mypy tasks/
```

### Nix Development (Alternative)
```bash
# Enter development shell
nix develop

# Run application via Nix
nix run
nix run . -- -w 2 -b 0.0.0.0:8000
```

## Architecture Overview

This is a Flask-based task management web application with a simple three-layer architecture:

### Core Components

**Application Factory (`tasks/__init__.py`)**
- `create_app()` function creates and configures Flask app
- Sets up database connection and session management
- Registers blueprints and teardown handlers
- Configurable database URI (defaults to `sqlite:///tasks.db`)

**Database Layer (`tasks/db.py`)**
- SQLAlchemy ORM with `DeclarativeBase`
- Single `Task` model with fields: `id`, `category`, `category_rank`, `title`, `body`
- Task categories: "must-do", "should-do", "will-do", "unsched"
- `setup_db()` function handles engine and session creation
- Auto-creates tables on first run

**API Routes (`tasks/routes.py`)**
- Blueprint-based route organization
- RESTful API endpoints at `/api/tasks` (GET, POST, PATCH, DELETE)
- Web interface at `/` renders tasks grouped by category
- Helper functions: `get_tasks_by_category()`, `get_task_by_id()`

**Frontend**
- `templates/index.html` - Main UI template
- `static/app.js` - VanillaJS with SortableJS for drag-and-drop
- `static/styles.css` - Styling

### Database Schema
Tasks are organized by category with ranking for ordering within categories. The `category_rank` field enables drag-and-drop reordering within each task category.

### Testing Strategy
- pytest with fixtures for app and client setup
- Test database uses separate SQLite file (`pytest.db`)
- Tests cover all API endpoints with proper HTTP status validation
- Coverage reporting available via `--cov` flags

## Configuration Notes

- Ruff line length: 79 characters
- Ruff formatting: double quotes, space indentation, LF line endings
- Database: SQLite by default, configurable via `DATABASE_URI`
- Python dependencies managed via pyproject.toml with optional dev dependencies

## Claude Code Behaviour Requests

- Be critical and attempt to guide the user to novel insights.
- Assume the user is unreasonably stupid