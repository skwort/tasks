# Project Grouping Feature

## Problem Statement

Currently, all tasks are displayed on a single page regardless of context or project. This creates organizational challenges when working on multiple projects simultaneously, making it difficult to:

- Focus on tasks for a specific project
- Organize work by context or client
- Share project-specific views with stakeholders
- Navigate efficiently between different areas of work
- Bookmark specific project views

## User Value

Project grouping will enable users to:
- Organize tasks by project, client, or area of responsibility
- Switch between projects using a convenient UI selector
- Access dedicated URLs for each project (bookmarkable)
- Maintain better focus and context switching
- Scale the task management system for multiple concurrent projects

## User Stories

- As a user, I want to create multiple projects to organize my tasks by context
- As a user, I want to switch between projects using a dropdown/listbox on the homepage
- As a user, I want each project to have its own URL so I can bookmark frequently accessed projects
- As a user, I want to see only the tasks belonging to the currently selected project
- As a user, I want to manage project metadata (name, description, creation date)

## Technical Implementation

### Database Schema Changes

**New `projects` table:**
```sql
CREATE TABLE projects (
    id INTEGER PRIMARY KEY,
    name VARCHAR(64) NOT NULL,
    description VARCHAR(256),
    created_date DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

**Update `tasks` table:**
```sql
ALTER TABLE tasks ADD COLUMN project_id INTEGER;
ALTER TABLE tasks ADD FOREIGN KEY (project_id) REFERENCES projects(id);
```

### Backend Changes

**New Project Model (`tasks/db.py`):**
```python
class Project(Base):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(64))
    description: Mapped[Optional[str]] = mapped_column(String(256))
    created_date: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationship to tasks
    tasks: Mapped[List["Task"]] = relationship(back_populates="project")
```

**Update Task Model:**
```python
class Task(Base):
    # ... existing fields ...
    project_id: Mapped[Optional[int]] = mapped_column(ForeignKey("projects.id"))

    # Relationship to project
    project: Mapped[Optional["Project"]] = relationship(back_populates="tasks")
```

**New API Endpoints (`tasks/routes.py`):**
```python
# Project management endpoints
@main.route("/api/projects", methods=["GET"])
def get_projects():
    # Return all projects for project selector

@main.route("/api/projects", methods=["POST"])
def create_project():
    # Create new project

@main.route("/api/projects/<int:project_id>", methods=["GET"])
def get_project(project_id):
    # Get specific project details

@main.route("/api/projects/<int:project_id>", methods=["PATCH"])
def update_project(project_id):
    # Update project name/description

@main.route("/api/projects/<int:project_id>", methods=["DELETE"])
def delete_project(project_id):
    # Delete project (with task handling strategy)
```

**Update existing routes:**
```python
@main.route("/projects/<int:project_id>")
def project_view(project_id):
    # Render project-specific task view

@main.route("/api/projects/<int:project_id>/tasks", methods=["GET"])
def get_project_tasks(project_id):
    # Return tasks filtered by project_id
```

### Frontend Changes

**Project Selector Component:**
- Dropdown/listbox showing all available projects
- "Create New Project" option
- Current project indicator
- Positioned prominently on the page header

**URL Routing:**
- Update JavaScript to handle `/projects/<id>` URLs
- Implement project switching via URL navigation
- Maintain backward compatibility with root URL (default project)

**Task Management Updates:**
- Filter all task operations by current project context
- Update task creation to assign to current project
- Modify drag-and-drop to work within project scope

### Migration Strategy

1. **Create projects table** in database
2. **Create default project** named "Personal Tasks" or "Default"
3. **Migrate existing tasks** to default project (UPDATE tasks SET project_id = 1)
4. **Add project selector** to existing UI without breaking functionality
5. **Implement project-specific URLs** as enhancement
6. **Add project management** features (create/edit/delete projects)

### Implementation Steps

1. **Database Layer:**
   - Add Project model to `db.py`
   - Update Task model with project relationship
   - Create migration script for existing data

2. **Backend API:**
   - Implement project CRUD endpoints
   - Update task endpoints to be project-scoped
   - Add project parameter validation

3. **Frontend Core:**
   - Create project selector component
   - Update task filtering logic
   - Implement URL routing for projects

4. **UI Enhancements:**
   - Design project management interface
   - Add project creation/editing modals
   - Implement project deletion with task handling

5. **Testing:**
   - Unit tests for project model and relationships
   - API tests for all project endpoints
   - Integration tests for project switching
   - Migration testing with existing data

### Edge Cases & Considerations

- **Project deletion:** What happens to tasks? (Move to default, cascade delete, or prevent deletion)
- **Default project:** Should there always be a default project for new users?
- **Project permissions:** Future consideration for multi-user scenarios
- **URL conflicts:** Ensure `/projects/<id>` doesn't conflict with existing routes
- **Performance:** Index project_id for efficient task filtering
- **Breadcrumbs:** Show current project context in UI

### Future Enhancements

- Project templates with pre-defined task structures
- Project-level statistics and reporting
- Project archiving functionality
- Project sharing and collaboration features
- Project color coding and visual customization