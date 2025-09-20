import os
from datetime import datetime
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column
from sqlalchemy.orm import scoped_session
from sqlalchemy.orm import sessionmaker
from sqlalchemy.orm import relationship
from sqlalchemy import create_engine
from sqlalchemy import String, Integer, DateTime, ForeignKey, Text
from typing import Optional, List


class Base(DeclarativeBase):
    pass


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(64))
    description: Mapped[Optional[str]] = mapped_column(String(256))
    created_date: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow
    )

    # Relationship to tasks
    tasks: Mapped[List["Task"]] = relationship(back_populates="project")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "created_date": self.created_date.isoformat()
            if self.created_date
            else None,
            "task_count": len(self.tasks) if self.tasks else 0,
        }

    def __repr__(self) -> str:
        return (
            f"Project("
            f"id={self.id!r}, "
            f"name={self.name!r}, "
            f"task_count={len(self.tasks) if self.tasks else 0}"
            f")"
        )


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(primary_key=True)
    category: Mapped[str] = mapped_column(String(10))
    category_rank: Mapped[int] = mapped_column(Integer())
    title: Mapped[Optional[str]] = mapped_column(String(64))
    body: Mapped[Optional[str]] = mapped_column(String(256))
    project_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("projects.id")
    )

    # Relationship to project
    project: Mapped[Optional["Project"]] = relationship(back_populates="tasks")

    # Relationship to time entries
    time_entries: Mapped[List["TimeEntry"]] = relationship(
        back_populates="task", cascade="all, delete-orphan"
    )

    def get_total_time_seconds(self) -> int:
        """Calculate total time from all completed time entries"""
        total = 0
        for entry in self.time_entries:
            if entry.duration_seconds:
                total += entry.duration_seconds
        return total

    def get_active_timer(self) -> Optional["TimeEntry"]:
        """Get currently running timer for this task"""
        for entry in self.time_entries:
            if entry.is_active():
                return entry
        return None

    def to_dict(self) -> dict:
        active_timer = self.get_active_timer()
        return {
            "id": self.id,
            "category": self.category,
            "category_rank": self.category_rank,
            "title": self.title,
            "body": self.body,
            "project_id": self.project_id,
            "total_time_seconds": self.get_total_time_seconds(),
            "active_timer": active_timer.to_dict() if active_timer else None,
        }

    def __repr__(self) -> str:
        return (
            f"Task(\n"
            f"    id={self.id!r},\n"
            f"    category={self.category!r},\n"
            f"    category_rank={self.category_rank!r},\n"
            f"    title={self.title!r}\n"
            f")"
        )


class TimeEntry(Base):
    __tablename__ = "time_entries"

    id: Mapped[int] = mapped_column(primary_key=True)
    task_id: Mapped[int] = mapped_column(
        ForeignKey("tasks.id", ondelete="CASCADE")
    )
    start_time: Mapped[datetime] = mapped_column(DateTime)
    end_time: Mapped[Optional[datetime]] = mapped_column(DateTime)
    duration_seconds: Mapped[Optional[int]] = mapped_column(Integer)
    notes: Mapped[Optional[str]] = mapped_column(Text)
    created_date: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow
    )

    # Relationship to task
    task: Mapped["Task"] = relationship(back_populates="time_entries")

    def calculate_duration(self):
        """Calculate duration if end_time exists"""
        if self.end_time and self.start_time:
            delta = self.end_time - self.start_time
            self.duration_seconds = int(delta.total_seconds())

    def is_active(self) -> bool:
        """Check if this is an active timer (no end_time)"""
        return self.end_time is None

    def get_elapsed_seconds(self) -> int:
        """Get elapsed seconds for active timer or duration for completed timer"""
        if self.is_active():
            # Calculate elapsed time from start_time to now
            delta = datetime.utcnow() - self.start_time
            return int(delta.total_seconds())
        elif self.duration_seconds:
            return self.duration_seconds
        return 0

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "task_id": self.task_id,
            "start_time": self.start_time.isoformat()
            if self.start_time
            else None,
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "duration_seconds": self.duration_seconds,
            "notes": self.notes,
            "is_active": self.is_active(),
            "elapsed_seconds": self.get_elapsed_seconds(),
        }

    def __repr__(self) -> str:
        status = "ACTIVE" if self.is_active() else "COMPLETED"
        duration = self.get_elapsed_seconds()
        return (
            f"TimeEntry("
            f"id={self.id!r}, "
            f"task_id={self.task_id!r}, "
            f"status={status}, "
            f"duration={duration}s"
            f")"
        )


def setup_db(db_uri, echo=True):
    engine = create_engine(db_uri, echo=echo)
    session = scoped_session(sessionmaker(bind=engine))

    if not os.path.exists(db_uri.split("/")[-1]):
        Base.metadata.create_all(engine)

        # Create default project for new installations
        from sqlalchemy.orm import Session

        with Session(engine) as temp_session:
            default_project = Project(
                name="Personal Tasks",
                description="Default project for personal task management",
            )
            temp_session.add(default_project)
            temp_session.commit()

    return engine, session
