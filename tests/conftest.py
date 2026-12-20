import os, tempfile
from pathlib import Path
import pytest

temp = tempfile.TemporaryDirectory()
root = Path(temp.name)
os.environ.update(
    APP_ENV="test",
    DATABASE_URL="sqlite:///" + (root / "tests.db").as_posix(),
    LLM_PROVIDER="offline",
    CHROMA_PERSIST_DIRECTORY=str(root / "vectors"),
    EMBEDDING_MODEL="",
)
from fastapi.testclient import TestClient
from backend.main import app
from backend.db import engine
from backend.models import Base


@pytest.fixture
def client():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with TestClient(app) as c:
        yield c
    engine.dispose()


def signin(c, email="pilot@example.com"):
    body = dict(email=email, password="sample-account42")
    assert c.post("/auth/register", json=body).status_code == 201
    c.headers["Authorization"] = (
        "Bearer " + c.post("/auth/login", json=body).json()["access_token"]
    )


@pytest.fixture
def user(client):
    signin(client)
    return client
