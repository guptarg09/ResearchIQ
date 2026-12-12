from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_db_user, get_db
from app.modules.search.schemas import SearchRequest, SearchResponse
from app.modules.search.service import SearchService
from app.modules.users.models import User

router = APIRouter(
    prefix="/projects",
    tags=["Search"],
)


@router.post(
    "/{project_id}/search",
    response_model=SearchResponse,
    status_code=status.HTTP_200_OK,
    summary="Semantic literature search across project documents",
    description=(
        "Executes natural-language semantic retrieval across all completed document chunks "
        "in the specified project using 1024-dimensional Cloudflare Workers AI "
        "(@cf/qwen/qwen3-embedding-0.6b) query embeddings and cosine-distance "
        "nearest-neighbor search. Strictly isolated by project ownership."
    ),
)
def search_project_literature(
    project_id: int,
    request: SearchRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_db_user),
) -> SearchResponse:
    """
    Project-scoped semantic literature search endpoint.
    """
    return SearchService.search_project_literature(
        db,
        project_id=project_id,
        user_id=current_user.id,
        query=request.query,
        limit=request.limit,
    )

