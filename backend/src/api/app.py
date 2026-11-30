"""FastAPI Application factory with local LLM integration."""

from pathlib import Path
from typing import Optional
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from src.models.world import World
from src.engine.world_loader import load_world
from src.db.database import create_db_engine, create_session_factory, init_db
from src.api.session import SessionManager
from src.api.routes import create_api_router
from src.llm.config import LLMSettings, get_llm_settings
from src.llm.client import BaseLLMClient, OllamaClient, MockLLMClient
from src.llm.parser import ActionParser
from src.llm.narrator import NarrationGenerator


def create_app(
    world: Optional[World] = None,
    world_path: str = "world/world.yaml",
    settings: Optional[LLMSettings] = None,
    llm_client: Optional[BaseLLMClient] = None,
    db_path: Optional[str] = None,
    frontend_dist_dir: Optional[str] = None,
) -> FastAPI:
    if world is None:
        world = load_world(world_path)

    if settings is None:
        settings = get_llm_settings()

    # Initialize SQLite database and tables on startup
    db_engine = create_db_engine(db_path)
    init_db(db_engine)
    session_factory = create_session_factory(db_engine)

    # Determine LLM client
    if llm_client is None:
        if settings.mock_llm:
            llm_client = MockLLMClient(settings)
        else:
            llm_client = OllamaClient(settings)

    action_parser = ActionParser(llm_client=llm_client, world=world)
    narrator = NarrationGenerator(
        llm_client=llm_client, world=world, use_llm=not settings.mock_llm
    )

    app = FastAPI(
        title=world.meta.title,
        version=world.meta.version,
        description=world.meta.description,
    )

    @app.exception_handler(HTTPException)
    def http_exception_handler(_request: Request, exc: HTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail, "error": exc.detail},
        )

    session_manager = SessionManager(session_factory=session_factory)
    api_router = create_api_router(
        world=world,
        session_manager=session_manager,
        action_parser=action_parser,
        narrator=narrator,
    )
    app.include_router(api_router)

    # Attach components to app.state for testing / inspection
    app.state.world = world
    app.state.db_engine = db_engine
    app.state.session_manager = session_manager
    app.state.llm_settings = settings
    app.state.llm_client = llm_client
    app.state.action_parser = action_parser
    app.state.narrator = narrator

    # Serve production Vite build if present (keeps /api/* routes isolated)
    dist_dir = (
        Path(frontend_dist_dir)
        if frontend_dist_dir is not None
        else Path(__file__).resolve().parents[3] / "frontend" / "dist"
    )
    if dist_dir.is_dir():
        dist_root = dist_dir.resolve()
        assets_dir = dist_root / "assets"
        if assets_dir.is_dir():
            app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="frontend-assets")

        index_file = dist_root / "index.html"

        @app.get("/", include_in_schema=False)
        def serve_spa_root():
            if index_file.is_file():
                return FileResponse(str(index_file))
            raise HTTPException(status_code=404, detail="Frontend build not found")

        @app.get("/{full_path:path}", include_in_schema=False)
        def serve_spa_fallback(full_path: str):
            if full_path == "api" or full_path.startswith("api/"):
                raise HTTPException(status_code=404, detail="Not found")
            candidate = (dist_root / full_path).resolve()
            if candidate.is_relative_to(dist_root) and candidate.is_file():
                return FileResponse(str(candidate))
            if index_file.is_file():
                return FileResponse(str(index_file))
            raise HTTPException(status_code=404, detail="Frontend build not found")

    return app


# Default app instance
app = create_app()
