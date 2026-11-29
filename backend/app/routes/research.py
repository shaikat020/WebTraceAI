from fastapi import APIRouter, HTTPException, Request, status
from fastapi.responses import StreamingResponse

from app.schemas.research import ResearchRequest, ResearchTaskResponse
from app.services.orchestrator import ResearchOrchestrator

router = APIRouter(prefix="/api", tags=["research"])


def _get_orchestrator(request: Request) -> ResearchOrchestrator:
    return request.app.state.orchestrator


@router.post("/research", response_model=ResearchTaskResponse, status_code=status.HTTP_202_ACCEPTED)
async def start_research(payload: ResearchRequest, request: Request) -> ResearchTaskResponse:
    """Start a new background web research task."""
    orchestrator = _get_orchestrator(request)
    return orchestrator.create_task(payload)


@router.get("/research", response_model=list[ResearchTaskResponse])
async def list_research_history(request: Request, limit: int = 25) -> list[ResearchTaskResponse]:
    """Return recent research tasks from SQLite history."""
    orchestrator = _get_orchestrator(request)
    return orchestrator.list_tasks(limit=limit)


@router.get("/research/{task_id}", response_model=ResearchTaskResponse)
async def get_research_task(task_id: str, request: Request) -> ResearchTaskResponse:
    """Retrieve status, evidence, and final answer for a specific research task."""
    orchestrator = _get_orchestrator(request)
    task = orchestrator.get_task(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail=f"Research task '{task_id}' not found.")
    return task


@router.delete("/research/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_research_task(task_id: str, request: Request) -> None:
    """Delete a saved research task from history."""
    orchestrator = _get_orchestrator(request)
    deleted = orchestrator.delete_task(task_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Research task '{task_id}' not found.")


@router.get("/research/{task_id}/events")
async def stream_research_events(task_id: str, request: Request) -> StreamingResponse:
    """Stream real-time progress and completion updates via Server-Sent Events."""
    orchestrator = _get_orchestrator(request)
    if orchestrator.get_task(task_id) is None:
        raise HTTPException(status_code=404, detail=f"Research task '{task_id}' not found.")

    return StreamingResponse(
        orchestrator.subscribe(task_id),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
