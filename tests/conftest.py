import os
import tempfile
from io import BytesIO
from pathlib import Path

import pytest
from docx import Document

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

from backend.db import engine
from backend.main import app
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


def good(r):
    assert r.is_success, r.text
    return r.json()


def upload(c, text="Education\nBTech\nProjects\nPython and Git"):
    stream = BytesIO()
    Document().save(stream)
    doc = Document(stream)
    doc.add_paragraph(text)
    stream = BytesIO()
    doc.save(stream)
    return good(c.post("/documents", files={"file": ("cv.docx", stream.getvalue())}))


@pytest.fixture
def pair(user):
    rid = upload(user)["resume_id"]
    good(user.post("/jobs/demo"))
    good(user.post("/jobs/demo"))
    jobs = good(user.get("/jobs?title=Backend"))
    assert len(jobs) == 1
    return dict(resume_id=rid, job_id=jobs[0]["id"])
