from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_db_user, get_db
from app.modules.conversations.schemas import (
    ConversationCreateRequest,
    ConversationDetailResponse,
    ConversationSummaryResponse,
)
from app.modules.conversations.service import ConversationService
from app.modules.users.models import User

router = APIRouter(tags=["Conversations"])


@router.get(
    "/projects/{project_id}/conversations",
    response_model=list[ConversationSummaryResponse],
    status_code=status.HTTP_200_OK,
    summary="List persistent RAG conversations in a project",
)
def list_project_conversations(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_db_user),
) -> list[ConversationSummaryResponse]:
    return ConversationService.list_conversations(
        db,
        project_id=project_id,
        user_id=current_user.id,
    )


@router.post(
    "/projects/{project_id}/conversations",
    response_model=ConversationSummaryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new project RAG conversation thread",
)
def create_project_conversation(
    project_id: int,
    request: ConversationCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_db_user),
) -> ConversationSummaryResponse:
    return ConversationService.create_conversation(
        db,
        project_id=project_id,
        user_id=current_user.id,
        title=request.title,
    )


@router.get(
    "/conversations/{conversation_id}",
    response_model=ConversationDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Fetch a conversation thread and ordered message history",
)
def get_conversation_detail(
    conversation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_db_user),
) -> ConversationDetailResponse:
    return ConversationService.get_conversation_detail(
        db,
        conversation_id=conversation_id,
        user_id=current_user.id,
    )


@router.delete(
    "/conversations/{conversation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a conversation thread and all its messages",
)
def delete_conversation(
    conversation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_db_user),
) -> Response:
    ConversationService.delete_conversation(
        db,
        conversation_id=conversation_id,
        user_id=current_user.id,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
