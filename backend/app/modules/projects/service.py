import logging
import os

from sqlalchemy.orm import Session

from app.modules.documents.repository import DocumentRepository
from app.modules.projects.models import Project
from app.modules.projects.repository import ProjectRepository
from app.modules.projects.schemas import ProjectCreate, ProjectUpdate

logger = logging.getLogger(__name__)


class ProjectService:
    """
    Business logic layer for managing research workspaces (projects).
    Coordinates validation and delegates database persistence to ProjectRepository.
    """

    @classmethod
    def create_project(
        cls,
        db: Session,
        project_in: ProjectCreate,
        owner_id: int,
    ) -> Project:
        return ProjectRepository.create(
            db=db,
            name=project_in.name,
            description=project_in.description,
            owner_id=owner_id,
        )

    @classmethod
    def get_projects(
        cls,
        db: Session,
        owner_id: int,
        skip: int = 0,
        limit: int = 100,
    ) -> list[Project]:
        return ProjectRepository.get_all_by_owner(
            db=db,
            owner_id=owner_id,
            skip=skip,
            limit=limit,
        )

    @classmethod
    def get_project_by_id(
        cls,
        db: Session,
        project_id: int,
        owner_id: int,
    ) -> Project | None:
        return ProjectRepository.get_by_id(
            db=db,
            project_id=project_id,
            owner_id=owner_id,
        )

    @classmethod
    def update_project(
        cls,
        db: Session,
        project: Project,
        project_in: ProjectUpdate,
    ) -> Project:
        return ProjectRepository.update(
            db=db,
            project=project,
            name=project_in.name,
            description=project_in.description,
        )

    @classmethod
    def delete_project(
        cls,
        db: Session,
        project: Project,
    ) -> None:
        """
        Deletes a project and removes all its associated physical document files.

        File cleanup order:
        1. Collect document file paths from the database before deletion.
        2. Delete the project record; PostgreSQL CASCADE removes document rows.
        3. After successful commit, delete physical files from disk.
        4. Log any filesystem errors at WARNING level — never raise to abort HTTP 204.
        """
        file_paths = DocumentRepository.get_file_paths_by_project(
            db=db,
            project_id=project.id,
            owner_id=project.owner_id,
        )

        ProjectRepository.delete(db=db, project=project)

        for file_path in file_paths:
            try:
                if os.path.exists(file_path):
                    os.remove(file_path)
            except OSError as exc:
                logger.warning(
                    "Failed to delete document file after project deletion "
                    "(project_id=%d): %s — %s",
                    project.id,
                    file_path,
                    exc,
                )


# Top-level functional aliases for complete backward compatibility with existing callers
create_project = ProjectService.create_project
get_projects = ProjectService.get_projects
get_project_by_id = ProjectService.get_project_by_id
update_project = ProjectService.update_project
delete_project = ProjectService.delete_project

__all__ = [
    "ProjectService",
    "create_project",
    "get_projects",
    "get_project_by_id",
    "update_project",
    "delete_project",
]
