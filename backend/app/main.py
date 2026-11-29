from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.routes.currency import router as currency_router
from app.routes.health import router as health_router
from app.routes.research import router as research_router
from app.services.orchestrator import ResearchOrchestrator


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    settings.resolved_database_path.parent.mkdir(parents=True, exist_ok=True)
    app.state.orchestrator = ResearchOrchestrator(settings=settings)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Intelligent Web Information Retrieval Agent backend.",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health_router)
    app.include_router(research_router)
    app.include_router(currency_router)
    return app


app = create_app()
