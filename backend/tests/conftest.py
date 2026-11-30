import pytest
from fastapi.testclient import TestClient
from src.engine.world_loader import load_world, create_initial_state
from src.engine.rule_engine import DeterministicRuleEngine
from src.api.app import create_app


@pytest.fixture(autouse=True)
def temp_database_env(tmp_path, monkeypatch):
    """Ensure every test uses an isolated temporary SQLite database."""
    db_file = tmp_path / "test_game_master.db"
    monkeypatch.setenv("DATABASE_PATH", str(db_file))
    return db_file


@pytest.fixture(scope="session")
def world():
    return load_world("world/world.yaml")


@pytest.fixture
def initial_state(world):
    return create_initial_state(world)


@pytest.fixture
def engine(world):
    return DeterministicRuleEngine(world)


@pytest.fixture
def client(world, temp_database_env):
    app = create_app(world=world, db_path=str(temp_database_env))
    return TestClient(app)
