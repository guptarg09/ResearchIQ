from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.projects.models import Project


class ProjectRepository:
    """
    Data access layer for projects table.
    Enforces tenant/user ownership isolation on all queries.
    """

    @staticmethod
    def create(
        db: Session,
        *,
        name: str,
        description: str | None,
        owner_id: int,
    ) -> Project:
        project = Project(
            name=name,
            description=description,
            owner_id=owner_id,
        )
        db.add(project)
        db.commit()
        db.refresh(project)
        return project

    @staticmethod
    def get_by_id(
        db: Session,
        project_id: int,
        owner_id: int,
    ) -> Project | None:
        statement = select(Project).where(
            Project.id == project_id,
            Project.owner_id == owner_id,
        )
        return db.scalar(statement)

    @staticmethod
    def get_all_by_owner(
        db: Session,
        owner_id: int,
        skip: int = 0,
        limit: int = 100,
    ) -> list[Project]:
        statement = (
            select(Project)
            .where(Project.owner_id == owner_id)
            .order_by(Project.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(db.scalars(statement).all())

    @staticmethod
    def update(
        db: Session,
        project: Project,
        *,
        name: str | None = None,
        description: str | None = None,
    ) -> Project:
        if name is not None:
            project.name = name
        if description is not None:
            project.description = description
        db.commit()
        db.refresh(project)
        return project

    @staticmethod
    def delete(
        db: Session,
        project: Project,
    ) -> None:
        db.delete(project)
        db.commit()

