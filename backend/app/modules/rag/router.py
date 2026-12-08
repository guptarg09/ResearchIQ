from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_db_user, get_db
from app.modules.rag.schemas import RagQueryRequest, RagQueryResponse
from app.modules.rag.service import RagService
from app.modules.users.models import User

router = APIRouter(tags=["RAG"])


@router.post(
    "/projects/{project_id}/rag/query",
    response_model=RagQueryResponse,
    status_code=status.HTTP_200_OK,
    summary="Execute a citation-grounded RAG query against project literature",
)
def query_project_rag(
    project_id: int,
    request: RagQueryRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_db_user),
) -> RagQueryResponse:
    return RagService.query_project(
        db,
        project_id=project_id,
        user_id=current_user.id,
        request=request,
    )
