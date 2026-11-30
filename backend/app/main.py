from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.routes.auth import router as auth_router
from app.routes.currency import router as currency_router
from app.routes.health import router as health_router
from app.routes.research import router as research_router
from app.services.auth import AuthService
from app.services.orchestrator import ResearchOrchestrator
from app.services.storage import ResearchStorage


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    if not settings.database_url.strip():
        settings.resolved_database_path.parent.mkdir(parents=True, exist_ok=True)
    storage = ResearchStorage(
        settings.resolved_database_path,
        database_url=settings.database_url,
    )
    storage.init_db()
    app.state.storage = storage
    app.state.auth_service = AuthService(storage=storage, settings=settings)
    app.state.orchestrator = ResearchOrchestrator(settings=settings, storage=storage)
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
    app.include_router(auth_router)
    app.include_router(research_router)
    app.include_router(currency_router)
    return app


app = create_app()
