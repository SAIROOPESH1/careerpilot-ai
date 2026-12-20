import pytest
from conftest import good, signin, upload

from backend.config import cfg


def workflow(c, name, **params):
    key = good(c.post("/workflows", json=dict(objective=name, **params)))["id"]
    return good(c.get(f"/workflows/{key}"))


def test_pipeline(user, pair):
    assert "Python" in good(user.post("/resumes/1/analysis"))["skills"]
    assert good(user.post("/gaps", json=pair))["gaps"]
    assert good(user.post("/match", json=pair))["matched"]
    run = workflow(user, "Resume Intelligence", **pair)
    assert run["status"] == "completed", run
    assert len(run["events"]) == 5
    task = good(user.get("/plans"))[0]["tasks"][0]
    good(user.put(f"/tasks/{task['id']}?done=true"))
    assert good(user.get("/dashboard"))["progress"] > 0


def test_demo_consistency(user, pair):
    good(
        user.put(
            "/profile",
            json=dict(
                role="Intern", level="Beginner", minutes=30, skills=["git", "python"]
            ),
        )
    )
    result = good(user.post("/gaps", json=pair))
    assert result["current"] == ["Git", "Python"]
    run = workflow(user, "Resume Intelligence", **pair)
    assert (
        sorted(run["results"]["match"]["missing"])
        == run["results"]["resume"]["missing"]
    )
    response = workflow(
        user, "Career Assistant", message="Review my Python resume", kind="Resume"
    )
    answer = response["results"]["answer"]
    assert "cv.docx" in answer and "Python" in answer and "{'skills'" not in answer


def test_approval(user, pair):
    r = workflow(user, "Internship Discovery", **pair)
    assert r["status"] == "review", r
    assert good(user.get("/applications")) == []
    path = "/approvals/" + str(r["results"]["approval_id"])
    assert user.post(path, json={"selection": 999}).status_code == 422
    good(user.post(path, json={"selection": pair["job_id"]}))
    assert len(good(user.get("/applications"))) == 1
    assert user.post(path, json={}).status_code == 409


@pytest.mark.parametrize("name", ["Interview Preparation", "Career Improvement"])
def test_interview(user, pair, name):
    r = workflow(user, name, **pair)
    assert r["status"] == "interview", r
    path = "/workflows/1/resume"
    assert user.post(path).status_code == 409
    for q in good(user.get("/interviews"))[0]["questions"]:
        good(
            user.post(
                f"/questions/{q['id']}/answer",
                json={"body": "measure index query plan"},
            )
        )
    good(user.post(path))
    assert good(user.get("/workflows/1"))["status"] == "completed"


def test_limit(user, pair, monkeypatch):
    monkeypatch.setattr(cfg, "max_agent_steps", 1)
    assert workflow(user, "Resume Intelligence", **pair)["status"] == "limit"


def test_isolation(user, pair):
    r = workflow(user, "Career Assistant", message="Python projects in my resume")
    assert r["results"]["sources"]
    assert len(good(user.get("/messages"))) == 2
    signin(user, "other@example.com")
    assert user.post("/match", json=pair).status_code == 404
    assert user.delete("/documents/1").status_code == 404
    assert user.get("/workflows/1").status_code == 404
    assert (
        workflow(user, "Career Assistant", message="Python projects")["results"][
            "sources"
        ]
        == []
    )


def test_documents(user):
    assert (
        user.post("/documents", files={"file": ("fake.pdf", b"bad")}).status_code == 422
    )
    upload(user)
    good(user.delete("/documents/1"))
    assert good(user.get("/resumes")) == []


def test_tracker(user):
    body = dict(company="Demo", title="Intern", status="Saved")
    good(user.post("/applications", json=body))
    good(user.put("/applications/1", json={**body, "status": "Applied"}))
    assert len(good(user.get("/applications"))[0]["timeline"]) == 2
    assert "[Local]" in good(user.post("/applications/1/draft"))["draft"]
    good(user.delete("/applications/1"))
    good(user.request("DELETE", "/account", json={"password": "sample-account42"}))
    assert user.get("/dashboard").status_code == 401
