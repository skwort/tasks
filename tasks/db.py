import os
from datetime import datetime
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column
from sqlalchemy.orm import scoped_session
from sqlalchemy.orm import sessionmaker
from sqlalchemy.orm import relationship
from sqlalchemy import create_engine
from sqlalchemy import String, Integer, DateTime, ForeignKey
from typing import Optional, List


class Base(DeclarativeBase):
    pass


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(64))
    description: Mapped[Optional[str]] = mapped_column(String(256))
    created_date: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationship to tasks
    tasks: Mapped[List["Task"]] = relationship(back_populates="project")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "created_date": self.created_date.isoformat() if self.created_date else None,
            "task_count": len(self.tasks) if self.tasks else 0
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
    project_id: Mapped[Optional[int]] = mapped_column(ForeignKey("projects.id"))

    # Relationship to project
    project: Mapped[Optional["Project"]] = relationship(back_populates="tasks")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "category": self.category,
            "category_rank": self.category_rank,
            "title": self.title,
            "body": self.body,
            "project_id": self.project_id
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
                description="Default project for personal task management"
            )
            temp_session.add(default_project)
            temp_session.commit()

    return engine, session
