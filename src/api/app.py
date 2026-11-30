"""FastAPI Application factory with local LLM integration."""

from typing import Optional
from fastapi import FastAPI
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

    return app


# Default app instance
app = create_app()
