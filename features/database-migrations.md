# Database Migrations with Alembic

## Problem Statement

Currently, any database schema changes require manually dropping and recreating the database, which results in:

- **Data loss** on every schema change during development
- **No version control** for database schema evolution
- **Manual migration process** that's error-prone and time-consuming
- **Difficult deployment** of schema changes to production environments
- **No rollback capability** when migrations go wrong
- **Team collaboration issues** when multiple developers make schema changes

## User Value

Adding Alembic migrations will enable:
- **Preserve existing data** during schema changes
- **Version-controlled schema evolution** with git-trackable migration files
- **Automated database upgrades** and downgrades
- **Safe production deployments** with tested migration scripts
- **Rollback capability** for problematic schema changes
- **Team synchronization** of database schema across environments

## User Stories

- As a developer, I want to add new columns without losing existing task data
- As a developer, I want to version control my database schema changes
- As a developer, I want to safely deploy schema changes to production
- As a developer, I want to roll back problematic migrations
- As a team member, I want to easily sync database schema with other developers
- As a deployer, I want automated database migration during application startup

## Technical Implementation

### Dependencies

**Add to `pyproject.toml`:**
```toml
[project]
dependencies = [
  "flask",
  "gunicorn",
  "sqlalchemy",
  "alembic",  # Add this
]
```

### Alembic Configuration

**Initialize Alembic in project root:**
```bash
# Run this command to set up Alembic
alembic init alembic
```

**Configure `alembic.ini`:**
```ini
# alembic.ini
[alembic]
script_location = alembic
prepend_sys_path = .

# Template used to generate migration files
file_template = %%(year)d%%(month).2d%%(day).2d_%%(hour).2d%%(minute).2d_%%(rev)s_%%(slug)s

# Timezone for migration timestamps
timezone =

sqlalchemy.url = sqlite:///tasks.db

[post_write_hooks]
# Automatically format migration files with ruff
hooks = ruff_format
ruff_format.type = console_scripts
ruff_format.entrypoint = ruff
ruff_format.options = format REVISION_SCRIPT_FILENAME

[loggers]
keys = root,sqlalchemy,alembic

[handlers]
keys = console

[formatters]
keys = generic

[logger_root]
level = WARN
handlers = console
qualname =

[logger_sqlalchemy]
level = WARN
handlers =
qualname = sqlalchemy.engine

[logger_alembic]
level = INFO
handlers =
qualname = alembic

[handler_console]
class = StreamHandler
args = (sys.stderr,)
level = NOTSET
formatter = generic

[formatter_generic]
format = %(levelname)-5.5s [%(name)s] %(message)s
datefmt = %H:%M:%S
```

**Configure `alembic/env.py`:**
```python
from logging.config import fileConfig
from sqlalchemy import engine_from_config
from sqlalchemy import pool
from alembic import context
import os
import sys

# Add project root to path so we can import our models
sys.path.append(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))

from tasks.db import Base  # Import our declarative base

# This is the Alembic Config object
config = context.config

# Set up logging
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Set the target metadata for autogenerate support
target_metadata = Base.metadata

def get_database_url():
    """Get database URL from environment or config"""
    # Allow override via environment variable
    db_url = os.environ.get('DATABASE_URL')
    if db_url:
        return db_url

    # Fallback to alembic.ini setting
    return config.get_main_option("sqlalchemy.url")

def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = get_database_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()

def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    configuration = config.get_section(config.config_ini_section)
    configuration["sqlalchemy.url"] = get_database_url()

    connectable = engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection, target_metadata=target_metadata
        )

        with context.begin_transaction():
            context.run_migrations()

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
```

### Database Setup Integration

**Update `tasks/db.py`:**
```python
import os
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column
from sqlalchemy.orm import scoped_session
from sqlalchemy.orm import sessionmaker
from sqlalchemy import create_engine
from sqlalchemy import String, Integer
from typing import Optional

class Base(DeclarativeBase):
    pass

# Keep existing Task model unchanged initially

def setup_db(db_uri, echo=True):
    """Setup database with Alembic-aware initialization"""
    engine = create_engine(db_uri, echo=echo)
    session = scoped_session(sessionmaker(bind=engine))

    # Remove the auto-create logic since Alembic will handle it
    # if not os.path.exists(db_uri.split("/")[-1]):
    #     Task.metadata.create_all(engine)

    return engine, session

def create_tables_if_not_exist(engine):
    """Fallback table creation for non-Alembic environments"""
    # Only create tables if alembic_version table doesn't exist
    # This indicates Alembic hasn't been initialized
    from sqlalchemy import inspect
    inspector = inspect(engine)

    if 'alembic_version' not in inspector.get_table_names():
        print("Warning: Creating tables without Alembic. Run 'alembic upgrade head' instead.")
        Base.metadata.create_all(engine)
```

**Update application factory (`tasks/__init__.py`):**
```python
import flask
from .db import setup_db, create_tables_if_not_exist

def create_app(config=None) -> flask.Flask:
    app = flask.Flask(__name__)

    if config is not None:
        app.config["DATABASE_URI"] = config["DATABASE_URI"]
    else:
        app.config["DATABASE_URI"] = "sqlite:///tasks.db"

    engine, session = setup_db(app.config["DATABASE_URI"])
    app.db_engine = engine
    app.db_session = session

    # Create tables if Alembic hasn't been initialized
    # In production, always use: alembic upgrade head
    create_tables_if_not_exist(engine)

    @app.teardown_appcontext
    def shutdown_session(exception=None):
        app.db_session.remove()

    # Register blueprints
    from .routes import main
    app.register_blueprint(main)

    return app
```

### Migration Workflow

**Initial Migration (Creating baseline):**
```bash
# 1. Initialize Alembic (one-time setup)
alembic init alembic

# 2. Create initial migration from current schema
alembic revision --autogenerate -m "Initial migration - create tasks table"

# 3. Mark current database as up-to-date (if data exists)
alembic stamp head
```

**Future Schema Changes:**
```bash
# 1. Modify models in tasks/db.py
# 2. Generate migration automatically
alembic revision --autogenerate -m "Add project_id to tasks table"

# 3. Review generated migration file
# 4. Apply migration
alembic upgrade head

# 5. Rollback if needed
alembic downgrade -1
```

### CLI Integration

**Add migration commands to development workflow:**

**Create `migrate.py` script:**
```python
#!/usr/bin/env python3
"""Database migration helper script"""
import subprocess
import sys
import os

def run_command(cmd, description):
    """Run shell command with error handling"""
    print(f"🔄 {description}...")
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)

    if result.returncode != 0:
        print(f"❌ Error: {result.stderr}")
        sys.exit(1)

    print(f"✅ {description} completed")
    if result.stdout.strip():
        print(result.stdout)

def main():
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python migrate.py init     - Initialize Alembic")
        print("  python migrate.py create   - Create new migration")
        print("  python migrate.py upgrade  - Apply migrations")
        print("  python migrate.py downgrade - Rollback last migration")
        print("  python migrate.py current  - Show current revision")
        print("  python migrate.py history  - Show migration history")
        sys.exit(1)

    command = sys.argv[1]

    if command == "init":
        run_command("alembic init alembic", "Initializing Alembic")

    elif command == "create":
        message = input("Migration message: ")
        run_command(f'alembic revision --autogenerate -m "{message}"', "Creating migration")

    elif command == "upgrade":
        run_command("alembic upgrade head", "Applying migrations")

    elif command == "downgrade":
        run_command("alembic downgrade -1", "Rolling back last migration")

    elif command == "current":
        run_command("alembic current", "Showing current revision")

    elif command == "history":
        run_command("alembic history --verbose", "Showing migration history")

    else:
        print(f"Unknown command: {command}")
        sys.exit(1)

if __name__ == "__main__":
    main()
```

### Implementation Steps

1. **Install Alembic:**
   - Add alembic to pyproject.toml dependencies
   - Run `pip install -e .[dev]` to install

2. **Initialize Alembic:**
   - Run `alembic init alembic`
   - Configure `alembic.ini` and `alembic/env.py`

3. **Create Initial Migration:**
   - Generate baseline migration for existing Task model
   - Stamp existing database as current

4. **Update Application Code:**
   - Modify database setup to be Alembic-aware
   - Remove auto-table-creation logic

5. **Test Migration Workflow:**
   - Create test migration (add column)
   - Apply and rollback migration
   - Verify data preservation

6. **Documentation & Scripts:**
   - Create migration helper script
   - Update CLAUDE.md with migration commands
   - Document deployment process

### Migration Examples

**Example 1: Adding project_id to tasks (for project grouping feature):**
```python
# Generated migration file: alembic/versions/001_add_project_id_to_tasks.py
from alembic import op
import sqlalchemy as sa

def upgrade() -> None:
    # Create projects table
    op.create_table('projects',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=64), nullable=False),
        sa.Column('description', sa.String(length=256), nullable=True),
        sa.Column('created_date', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )

    # Add project_id to tasks
    op.add_column('tasks', sa.Column('project_id', sa.Integer(), nullable=True))
    op.create_foreign_key('fk_tasks_project_id', 'tasks', 'projects', ['project_id'], ['id'])

    # Create default project and assign existing tasks
    connection = op.get_bind()
    connection.execute(sa.text(
        "INSERT INTO projects (name, description) VALUES ('Default Project', 'Default project for existing tasks')"
    ))
    connection.execute(sa.text(
        "UPDATE tasks SET project_id = 1 WHERE project_id IS NULL"
    ))

def downgrade() -> None:
    op.drop_constraint('fk_tasks_project_id', 'tasks', type_='foreignkey')
    op.drop_column('tasks', 'project_id')
    op.drop_table('projects')
```

**Example 2: Adding time tracking tables:**
```python
# Generated migration file: alembic/versions/002_add_time_tracking.py
def upgrade() -> None:
    op.create_table('time_entries',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('task_id', sa.Integer(), nullable=False),
        sa.Column('start_time', sa.DateTime(), nullable=False),
        sa.Column('end_time', sa.DateTime(), nullable=True),
        sa.Column('duration_seconds', sa.Integer(), nullable=True),
        sa.Column('created_date', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['task_id'], ['tasks.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )

def downgrade() -> None:
    op.drop_table('time_entries')
```

### Deployment Integration

**Production deployment process:**
```bash
# 1. Deploy new code
git pull origin main

# 2. Apply database migrations
alembic upgrade head

# 3. Restart application
sudo systemctl restart tasks
```

**Environment-specific configurations:**
```bash
# Development
export DATABASE_URL="sqlite:///tasks_dev.db"

# Production
export DATABASE_URL="sqlite:///tasks_prod.db"

# Testing
export DATABASE_URL="sqlite:///tasks_test.db"
```

### Benefits & Considerations

**Benefits:**
- **Data preservation** during schema evolution
- **Version control** integration for schema changes
- **Automated deployments** with database migrations
- **Rollback capability** for failed migrations
- **Team collaboration** with shared schema evolution

**Considerations:**
- **Learning curve** for Alembic concepts and commands
- **Migration review** required before applying to production
- **Backup strategy** still important before major migrations
- **SQLite limitations** for some advanced migration operations
- **Migration file management** in version control

### Future Enhancements

- **Automated migration testing** in CI/CD pipeline
- **Migration approval workflow** for production changes
- **Database backup integration** before migrations
- **Migration performance monitoring** for large datasets
- **Cross-environment migration validation**
- **Integration with deployment tools** (Docker, systemd)

### Testing Strategy

**Migration Testing:**
```python
# tests/test_migrations.py
import pytest
import tempfile
import os
from alembic import command
from alembic.config import Config
from tasks import create_app

def test_migration_upgrade_downgrade():
    """Test that migrations can be applied and rolled back"""
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as tmp:
        db_path = tmp.name

    try:
        # Set up Alembic config for test database
        alembic_cfg = Config("alembic.ini")
        alembic_cfg.set_main_option("sqlalchemy.url", f"sqlite:///{db_path}")

        # Apply all migrations
        command.upgrade(alembic_cfg, "head")

        # Create test data
        app = create_app({"DATABASE_URI": f"sqlite:///{db_path}"})
        # ... add test data ...

        # Rollback one migration
        command.downgrade(alembic_cfg, "-1")

        # Apply again
        command.upgrade(alembic_cfg, "head")

        # Verify data integrity
        # ... check test data still exists ...

    finally:
        os.unlink(db_path)
```