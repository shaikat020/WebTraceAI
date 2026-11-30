from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import StreamingResponse

from app.routes.auth import get_current_user
from app.schemas.auth import UserPublic
from app.schemas.research import ResearchRequest, ResearchTaskResponse
from app.services.orchestrator import ResearchOrchestrator

router = APIRouter(prefix="/api", tags=["research"])


def _get_orchestrator(request: Request) -> ResearchOrchestrator:
    return request.app.state.orchestrator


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
