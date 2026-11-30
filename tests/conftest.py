import pytest
from fastapi.testclient import TestClient
from src.engine.world_loader import load_world, create_initial_state
from src.engine.rule_engine import DeterministicRuleEngine
from src.api.app import create_app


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
def client(world):
    app = create_app(world=world)
    return TestClient(app)
