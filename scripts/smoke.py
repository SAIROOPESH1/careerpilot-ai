"""Start an isolated local database and exercise the API with real MiniLM."""

import os
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from docx import Document


def main(root):
    os.environ.update(
        APP_ENV="test",
        LLM_PROVIDER="offline",
        HF_HUB_OFFLINE="1",
        EMBEDDING_MODEL="sentence-transformers/all-MiniLM-L6-v2",
        DATABASE_URL="sqlite:///" + (root / "smoke.db").as_posix(),
        CHROMA_PERSIST_DIRECTORY=str(root / "chroma"),
    )
    from alembic import command
    from alembic.config import Config
    from fastapi.testclient import TestClient

    from backend.db import engine
    from backend.main import app
    from rag.retrieval import collection

    command.upgrade(Config("alembic.ini"), "head")
    with TestClient(app) as api:

        def call(path, method="GET", **kw):
            result = api.request(method, path, **kw)
            result.raise_for_status()
            return result.json()

        assert call("/health")["database"] == "sqlite"
        body = dict(email="student@example.org", password="sample-user42")
        call("/auth/register", "POST", json=body)
        api.headers["Authorization"] = (
            "Bearer " + call("/auth/login", "POST", json=body)["access_token"]
        )
        doc = Document()
        doc.add_paragraph(
            "Projects\nPython API for an inventory system with SQL and Git."
        )
        raw = BytesIO()
        doc.save(raw)
        call("/documents", "POST", files={"file": ("student.docx", raw.getvalue())})
        call("/jobs/demo", "POST")
        result = call("/jobs?resume_id=1")
        print("Ranked listings", [(j["title"], j["score"]) for j in result])
        assert result[0]["title"] == "Backend Intern"
        assert (
            call("/match", "POST", json=dict(resume_id=1, job_id=1))["semantic"]
            is not None
        )
        call(
            "/workflows",
            "POST",
            json=dict(
                objective="Career Assistant",
                message="Which inventory API did I build?",
                kind="Resume",
            ),
        )
        run = call("/workflows/1")
        assert (
            run["status"] == "completed"
            and run["results"]["sources"][0]["source"] == "student.docx"
        )
        assert collection().count() == 1
        call("/account", "DELETE", json={"password": body["password"]})
        assert collection().count() == 0
        print("Migrated database, ranking, retrieval, citation and deletion verified")
    engine.dispose()


if __name__ == "__main__":
    with TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        main(Path(temp))
