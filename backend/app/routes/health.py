from fastapi import APIRouter, Depends
from app.config import Settings, get_settings
from app.schemas.research import HealthResponse

router = APIRouter(prefix="/api", tags=["health"])


@router.api_route("/health", methods=["GET", "HEAD"], response_model=HealthResponse)
def health_check(settings: Settings = Depends(get_settings)) -> HealthResponse:
    """Return service health and configuration status without exposing secrets."""
    return HealthResponse(
        status="ok",
        app_name=settings.app_name,
        version=settings.app_version,
        gemini_configured=settings.is_gemini_configured,
        gemini_model=settings.gemini_model,
    )
