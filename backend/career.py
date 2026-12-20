from fastapi import APIRouter, UploadFile, HTTPException, Query
from sqlalchemy import select, delete
from .auth import DB, UID, Confirm, verify
from .models import (
    User,
    Profile,
    UserSkill,
    Skill,
    Resume,
    Analysis,
    Document,
    Job,
    Saved,
    Interview,
    Question,
    Task,
    Plan,
    Application,
    Change,
    Run,
    Chat,
)
from .db import add, rows, owned, public
from . import schemas as s
from .llm import advise
from agents import (
    job_agent as jobs,
    roadmap_agent as roadmap,
    interview_agent as interviews,
)
from agents.supervisor import user_skills
from agents.resume_agent import analyze
from rag.document_loader import extract
from rag.retrieval import remove
from ml.matching import skills

router = APIRouter(tags=["Career"])


@router.get("/profile")
def profile(db: DB, uid: UID):
    return {
        **public(rows(db, Profile, uid)[0]),
        "skills": user_skills(db, uid),
        "email": db.get(User, uid).email,
    }


@router.put("/profile")
def edit(db: DB, uid: UID, body: s.ProfileIn):
    p = rows(db, Profile, uid)[0]
    for k, v in body.model_dump(exclude={"skills"}).items():
        setattr(p, k, v)
    db.execute(delete(UserSkill).where(UserSkill.user_id == uid))
    for name in {value.lower() for value in body.skills}:
        skill = db.scalar(select(Skill).where(Skill.name == name)) or add(
            db, Skill, name=name
        )
        add(db, UserSkill, user_id=uid, skill_id=skill.id)
    db.commit()
    return profile(db, uid)


@router.delete("/account")
def account(db: DB, uid: UID, body: Confirm):
    u = db.get(User, uid)
    if not verify(u, body.password):
        raise HTTPException(403, "Password required")
    if db.scalar(select(Run.id).where(Run.user_id == uid, Run.status == "running")):
        raise HTTPException(409, "Finish active workflows before deletion")
    for d in db.scalars(select(Document).where(Document.user_id == uid)):
        remove(d)
    db.delete(u)
    db.flush()
    db.execute(delete(Skill).where(~Skill.id.in_(select(UserSkill.skill_id))))
    db.commit()
    return {"deleted": True}


@router.post("/documents", status_code=201)
def upload(db: DB, uid: UID, file: UploadFile, kind: s.Kind = "Resume"):
    name = (file.filename or "")[-200:]
    text = extract(name, file.file.read(5000001))
    doc = add(db, Document, user_id=uid, name=name, kind=kind, body=text)
    result = {"document_id": doc.id}
    if kind == "Resume":
        result["resume_id"] = add(db, Resume, user_id=uid, document_id=doc.id).id
    db.commit()
    return result


@router.get("/documents")
def documents(db: DB, uid: UID):
    return [
        dict(id=d.id, name=d.name, kind=d.kind, indexed=bool(d.indexed))
        for d in rows(db, Document, uid, 250)
    ]


@router.delete("/documents/{key}")
def delete_document(db: DB, uid: UID, key: int):
    d = owned(db, Document, uid, key)
    if db.scalar(select(Run).where(Run.user_id == uid, Run.status == "running")):
        raise HTTPException(409, "Wait for active workflows")
    remove(d)
    db.delete(d)
    db.execute(delete(Run).where(Run.user_id == uid))
    db.execute(delete(Chat).where(Chat.user_id == uid))
    db.commit()
    return {"deleted": True}


@router.get("/resumes")
def resumes(db: DB, uid: UID):
    return [
        dict(id=r.id, name=owned(db, Document, uid, r.document_id).name)
        for r in rows(db, Resume, uid)
    ]


@router.post("/resumes/{key}/analysis")
def analysis(db: DB, uid: UID, key: int, job_id: int | None = None):
    doc = owned(db, Document, uid, owned(db, Resume, uid, key).document_id)
    job = owned(db, Job, uid, job_id) if job_id else None
    role = job.title if job else rows(db, Profile, uid)[0].role
    result = analyze(
        doc.body, role, owned(db, Document, uid, job.document_id).body if job else ""
    )
    result["advice"] = advise(
        "Improve one resume bullet for the target role. Preserve facts.",
        [role, result],
        result["bullet"],
    )
    add(db, Analysis, user_id=uid, resume_id=key, report=result)
    db.commit()
    return result


@router.post("/jobs", status_code=201)
def create(db: DB, uid: UID, body: s.JobIn):
    job = jobs.create_job(db, uid, body.model_dump())
    db.commit()
    return public(job)


@router.post("/jobs/demo")
def demo(db: DB, uid: UID):
    for title, company, location, experience, description in jobs.DEMO:
        jobs.create_job(
            db,
            uid,
            dict(
                title=title,
                company=company,
                location=location,
                experience=experience,
                description=description,
            ),
            "Demo",
        )
    db.commit()
    return {"loaded": True}


@router.get("/jobs")
def listings(
    db: DB,
    uid: UID,
    resume_id: int | None = None,
    title: str = "",
    experience: str = "",
    location: str = "",
    skill: str = "",
):
    found = jobs.discover(
        db,
        uid,
        dict(title=title, location=location, experience=experience, skill=skill),
    )
    if resume_id:
        for j in found[:20]:
            j["score"] = jobs.match_job(db, uid, resume_id, j["id"])["score"]
        db.rollback()
        found = sorted(found[:20], key=lambda j: -j["score"])
    return found


@router.post("/jobs/{key}/save")
def save(db: DB, uid: UID, key: int):
    owned(db, Job, uid, key)
    add(db, Saved, user_id=uid, job_id=key)
    db.commit()
    return {"saved": True}


@router.post("/jobs/{key}/track")
def track(db: DB, uid: UID, key: int):
    key = jobs.track(db, uid, key)
    db.commit()
    return {"application_id": key}


@router.post("/match")
def match(db: DB, uid: UID, body: s.Pair):
    result = jobs.match_job(db, uid, body.resume_id, body.job_id)
    db.commit()
    return result


@router.post("/gaps")
def gap(db: DB, uid: UID, body: s.Pair):
    result = match(db, uid, body)
    text = owned(
        db, Document, uid, owned(db, Resume, uid, body.resume_id).document_id
    ).body
    current = sorted(set(skills(text) + user_skills(db, uid)))
    return dict(current=current, match=result, gaps=roadmap.gaps(result, current))


@router.post("/plans")
def new_plan(db: DB, uid: UID, body: s.Pair):
    result = gap(db, uid, body)
    plan = roadmap.build(
        db,
        uid,
        rows(db, Profile, uid)[0],
        owned(db, Job, uid, body.job_id).title,
        result["gaps"],
        None,
    )
    db.commit()
    return plan


@router.get("/plans")
def plans(db: DB, uid: UID):
    return [
        {
            **public(p),
            "tasks": [
                public(t)
                for t in db.scalars(
                    select(Task).where(Task.plan_id == p.id).order_by(Task.day)
                )
            ],
        }
        for p in rows(db, Plan, uid, 10)
    ]


@router.put("/tasks/{key}")
def toggle(db: DB, uid: UID, key: int, done: bool):
    task = db.scalar(select(Task).join(Plan).where(Plan.user_id == uid, Task.id == key))
    if not task:
        raise HTTPException(404, "Task unavailable")
    task.done = int(done)
    db.commit()
    return public(task)


@router.post("/interviews")
def practice(db: DB, uid: UID, body: s.Practice):
    iid = interviews.start(db, uid, **body.model_dump())
    db.commit()
    return {"id": iid}


@router.get("/interviews")
def history(db: DB, uid: UID):
    return [interviews.report(db, i) for i in rows(db, Interview, uid, 30)]


@router.post("/questions/{key}/answer")
def respond(db: DB, uid: UID, key: int, body: s.Response):
    q = db.scalar(
        select(Question)
        .join(Interview)
        .where(Interview.user_id == uid, Question.id == key)
    )
    if not q:
        raise HTTPException(404, "Question unavailable")
    result = interviews.evaluate(db, q, body.body)
    db.commit()
    return result


@router.get("/applications")
def applications(
    db: DB,
    uid: UID,
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=250),
):
    return [
        {
            **public(a),
            "timeline": [
                public(c)
                for c in db.scalars(
                    select(Change)
                    .where(Change.application_id == a.id)
                    .order_by(Change.id)
                )
            ],
        }
        for a in rows(db, Application, uid, limit, offset)
    ]


@router.post("/applications", status_code=201)
def new_application(db: DB, uid: UID, body: s.ApplicationIn):
    a = add(db, Application, user_id=uid, **body.model_dump())
    add(db, Change, application_id=a.id, status=a.status)
    db.commit()
    return public(a)


@router.put("/applications/{key}")
def update(db: DB, uid: UID, key: int, body: s.ApplicationIn):
    a = owned(db, Application, uid, key)
    if a.status != body.status:
        add(db, Change, application_id=a.id, status=body.status)
    for k, v in body.model_dump().items():
        setattr(a, k, v)
    db.commit()
    return public(a)


@router.delete("/applications/{key}")
def discard(db: DB, uid: UID, key: int):
    db.delete(owned(db, Application, uid, key))
    db.commit()
    return {"deleted": True}


@router.post("/applications/{key}/draft")
def followup(db: DB, uid: UID, key: int):
    return {"draft": jobs.draft(owned(db, Application, uid, key))}
