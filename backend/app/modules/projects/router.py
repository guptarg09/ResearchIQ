from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_db_user, get_db
from app.modules.projects.schemas import ProjectCreate, ProjectResponse, ProjectUpdate
from app.modules.users.models import User
from app.modules.projects import service as project_service

router = APIRouter(
    prefix="/projects",
    tags=["Projects"],
)


@router.post(
    "/",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new project",
)
def create_new_project(
    project_in: ProjectCreate,
    current_user: User = Depends(get_current_db_user),
    db: Session = Depends(get_db),
):
    """
    Creates a new research project owned by the currently authenticated user.
    """
    return project_service.create_project(
        db=db,
        project_in=project_in,
        owner_id=current_user.id,
    )


@router.get(
    "/",
    response_model=list[ProjectResponse],
    summary="List all user projects",
)
def list_projects(
    skip: int = Query(0, ge=0, description="Number of projects to skip"),
    limit: int = Query(100, ge=1, le=100, description="Max number of projects to return"),
    current_user: User = Depends(get_current_db_user),
    db: Session = Depends(get_db),
):
    """
    Returns all projects owned by the currently authenticated user.
    """
    return project_service.get_projects(
        db=db,
        owner_id=current_user.id,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/{project_id}",
    response_model=ProjectResponse,
    summary="Get project details",
)
def get_project(
    project_id: int,
    current_user: User = Depends(get_current_db_user),
    db: Session = Depends(get_db),
):
    """
    Returns details of a specific project owned by the authenticated user.
    Returns 404 if the project does not exist or does not belong to the user.
    """
    project = project_service.get_project_by_id(
        db=db,
        project_id=project_id,
        owner_id=current_user.id,
    )
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )
    return project


@router.patch(
    "/{project_id}",
    response_model=ProjectResponse,
    summary="Update project details",
)
@router.put(
    "/{project_id}",
    response_model=ProjectResponse,
    summary="Update project details (PUT)",
    include_in_schema=False,
)
def update_project(
    project_id: int,
    project_in: ProjectUpdate,
    current_user: User = Depends(get_current_db_user),
    db: Session = Depends(get_db),
):
    """
    Updates the name or description of an existing project owned by the user.
    """
    project = project_service.get_project_by_id(
        db=db,
        project_id=project_id,
        owner_id=current_user.id,
    )
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )
    return project_service.update_project(
        db=db,
        project=project,
        project_in=project_in,
    )


@router.delete(
    "/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a project",
)
def delete_project(
    project_id: int,
    current_user: User = Depends(get_current_db_user),
    db: Session = Depends(get_db),
):
    """
    Deletes a project owned by the user.
    Delegates database deletion and associated filesystem cleanup to ProjectService.
    """
    project = project_service.get_project_by_id(
        db=db,
        project_id=project_id,
        owner_id=current_user.id,
    )
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )

    project_service.delete_project(db=db, project=project)
    return None
