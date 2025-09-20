#!/usr/bin/env python3
"""
Migration script to add project support to existing tasks database.
This script should be run ONCE after updating the code to add project functionality.
"""
import sqlite3
import os
from datetime import datetime

def migrate_database(db_path="tasks.db"):
    """Migrate existing database to add project support"""

    if not os.path.exists(db_path):
        print(f"Database {db_path} does not exist. No migration needed.")
        return

    print(f"Migrating database: {db_path}")

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    try:
        # Check if projects table already exists
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='projects';")
        if cursor.fetchone():
            print("Projects table already exists. Checking if migration is needed...")

            # Check if tasks already have project_id
            cursor.execute("PRAGMA table_info(tasks);")
            columns = [column[1] for column in cursor.fetchall()]
            if 'project_id' in columns:
                print("Migration already completed. No action needed.")
                return

        print("Creating projects table...")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY,
                name VARCHAR(64) NOT NULL,
                description VARCHAR(256),
                created_date DATETIME DEFAULT CURRENT_TIMESTAMP
            );
        """)

        print("Creating default project...")
        cursor.execute("""
            INSERT INTO projects (name, description, created_date)
            VALUES (?, ?, ?);
        """, ("Personal Tasks", "Default project for personal task management", datetime.utcnow()))

        default_project_id = cursor.lastrowid
        print(f"Created default project with ID: {default_project_id}")

        print("Adding project_id column to tasks table...")
        cursor.execute("ALTER TABLE tasks ADD COLUMN project_id INTEGER;")

        print("Updating existing tasks to use default project...")
        cursor.execute("""
            UPDATE tasks
            SET project_id = ?
            WHERE project_id IS NULL;
        """, (default_project_id,))

        updated_count = cursor.rowcount
        print(f"Updated {updated_count} existing tasks to use default project.")

        # Create foreign key constraint (SQLite doesn't enforce FK constraints by default)
        print("Note: Foreign key constraint will be enforced by SQLAlchemy in the application.")

        conn.commit()
        print("Migration completed successfully!")

    except Exception as e:
        print(f"Error during migration: {e}")
        conn.rollback()
        raise
    finally:
        conn.close()

def verify_migration(db_path="tasks.db"):
    """Verify that the migration was successful"""

    if not os.path.exists(db_path):
        print(f"Database {db_path} does not exist.")
        return False

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    try:
        # Check projects table exists
        cursor.execute("SELECT COUNT(*) FROM projects;")
        project_count = cursor.fetchone()[0]
        print(f"Projects table has {project_count} project(s)")

        # Check tasks have project_id
        cursor.execute("SELECT COUNT(*) FROM tasks WHERE project_id IS NOT NULL;")
        tasks_with_project = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM tasks;")
        total_tasks = cursor.fetchone()[0]

        print(f"Tasks: {tasks_with_project}/{total_tasks} have project_id assigned")

        if project_count > 0 and tasks_with_project == total_tasks:
            print("✅ Migration verification successful!")
            return True
        else:
            print("❌ Migration verification failed!")
            return False

    except Exception as e:
        print(f"Error during verification: {e}")
        return False
    finally:
        conn.close()

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Migrate tasks database to add project support")
    parser.add_argument("--db", default="tasks.db", help="Database file path (default: tasks.db)")
    parser.add_argument("--verify-only", action="store_true", help="Only verify migration, don't perform it")

    args = parser.parse_args()

    if args.verify_only:
        verify_migration(args.db)
    else:
        migrate_database(args.db)
        verify_migration(args.db)