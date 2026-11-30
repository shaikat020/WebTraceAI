from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import StreamingResponse

from app.routes.auth import get_current_user
from app.schemas.auth import UserPublic
from app.schemas.research import (
    AssignCollectionRequest,
    CollectionCreate,
    CollectionResponse,
    FollowUpRequest,
    ResearchRequest,
    ResearchTaskResponse,
)
from app.services.orchestrator import ResearchOrchestrator

router = APIRouter(prefix="/api", tags=["research"])


def _get_orchestrator(request: Request) -> ResearchOrchestrator:
    return request.app.state.orchestrator


@router.get("/collections", response_model=list[CollectionResponse])
async def list_collections(
    request: Request,
    current_user: UserPublic = Depends(get_current_user),
) -> list[CollectionResponse]:
    """List research collections belonging to the authenticated user."""
    orchestrator = _get_orchestrator(request)
    return orchestrator.list_collections(user_id=current_user.user_id)


@router.post("/collections", response_model=CollectionResponse, status_code=status.HTTP_201_CREATED)
async def create_collection(
    payload: CollectionCreate,
    request: Request,
    current_user: UserPublic = Depends(get_current_user),
) -> CollectionResponse:
    """Create a new research collection/project for organizing tasks."""
    orchestrator = _get_orchestrator(request)
    return orchestrator.create_collection(
        user_id=current_user.user_id,
        name=payload.name,
        description=payload.description,
    )


@router.delete("/collections/{collection_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_collection(
    collection_id: str,
    request: Request,
    current_user: UserPublic = Depends(get_current_user),
) -> None:
    """Delete a collection without deleting its research tasks."""
    orchestrator = _get_orchestrator(request)
    if not orchestrator.delete_collection(collection_id, user_id=current_user.user_id):
        raise HTTPException(status_code=404, detail=f"Collection '{collection_id}' not found.")


@router.post("/research", response_model=ResearchTaskResponse, status_code=status.HTTP_202_ACCEPTED)
async def start_research(
    payload: ResearchRequest,
    request: Request,
    current_user: UserPublic = Depends(get_current_user),
) -> ResearchTaskResponse:
    """Start a new background web research task for the authenticated user."""
    orchestrator = _get_orchestrator(request)
    return orchestrator.create_task(payload, user_id=current_user.user_id)


@router.get("/research", response_model=list[ResearchTaskResponse])
async def list_research_history(
    request: Request,
    limit: int = 25,
    current_user: UserPublic = Depends(get_current_user),
) -> list[ResearchTaskResponse]:
    """Return recent research tasks belonging to the authenticated user."""
    orchestrator = _get_orchestrator(request)
    return orchestrator.list_tasks(user_id=current_user.user_id, limit=limit)


@router.get("/research/{task_id}", response_model=ResearchTaskResponse)
async def get_research_task(
    task_id: str,
    request: Request,
    current_user: UserPublic = Depends(get_current_user),
) -> ResearchTaskResponse:
    """Retrieve status, evidence, and final answer for a specific research task."""
    orchestrator = _get_orchestrator(request)
    task = orchestrator.get_task(task_id, user_id=current_user.user_id)
    if task is None:
        raise HTTPException(status_code=404, detail=f"Research task '{task_id}' not found.")
    return task


@router.patch("/research/{task_id}/collection", response_model=ResearchTaskResponse)
async def assign_task_collection(
    task_id: str,
    payload: AssignCollectionRequest,
    request: Request,
    current_user: UserPublic = Depends(get_current_user),
) -> ResearchTaskResponse:
    """Assign or unassign a research task to a collection."""
    orchestrator = _get_orchestrator(request)
    try:
        updated = orchestrator.assign_task_collection(
            task_id=task_id,
            user_id=current_user.user_id,
            collection_id=payload.collection_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    if updated is None:
        raise HTTPException(status_code=404, detail=f"Research task '{task_id}' not found.")
    return updated


@router.post("/research/{task_id}/follow-up", response_model=ResearchTaskResponse)
async def ask_followup_question(
    task_id: str,
    payload: FollowUpRequest,
    request: Request,
    current_user: UserPublic = Depends(get_current_user),
) -> ResearchTaskResponse:
    """Answer a follow-up question grounded in the completed task's verified evidence."""
    orchestrator = _get_orchestrator(request)
    try:
        return await orchestrator.answer_followup(
            task_id=task_id,
            user_id=current_user.user_id,
            question=payload.question,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/research/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_research_task(
    task_id: str,
    request: Request,
    current_user: UserPublic = Depends(get_current_user),
) -> None:
    """Delete a saved research task belonging to the authenticated user."""
    orchestrator = _get_orchestrator(request)
    deleted = orchestrator.delete_task(task_id, user_id=current_user.user_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Research task '{task_id}' not found.")


@router.get("/research/{task_id}/events")
async def stream_research_events(
    task_id: str,
    request: Request,
    current_user: UserPublic = Depends(get_current_user),
) -> StreamingResponse:
    """Stream real-time progress and completion updates via Server-Sent Events."""
    orchestrator = _get_orchestrator(request)
    if orchestrator.get_task(task_id, user_id=current_user.user_id) is None:
        raise HTTPException(status_code=404, detail=f"Research task '{task_id}' not found.")

    return StreamingResponse(
        orchestrator.subscribe(task_id, user_id=current_user.user_id),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
