from collections import Counter
from datetime import date, timedelta

from fastapi import APIRouter, BackgroundTasks, HTTPException
from sqlalchemy import select, update

from agents.interview_agent import report
from agents.supervisor import launch, route

from .auth import DB, UID
from .db import add, owned, public, rows
from .models import (
    Analysis,
    Application,
    Approval,
    Chat,
    Event,
    Interview,
    Job,
    Match,
    Message,
    Notification,
    Plan,
    Resume,
    Run,
    Task,
    now,
)
from .schemas import Decision, Workflow

router = APIRouter(tags=["Intelligence"])


@router.post("/workflows", status_code=202)
def start(db: DB, uid: UID, body: Workflow, tasks: BackgroundTasks):
    if body.objective == "Career Assistant":
        if not body.message:
            raise HTTPException(422, "Ask a question")
    else:
        owned(db, Resume, uid, body.resume_id)
        if body.objective != "Internship Discovery":
            job = owned(db, Job, uid, body.job_id)
            if not body.role:
                body.role = job.title
    path = route(body.objective, body.message)
    c = dict(**body.model_dump(), remaining=path, route=path[0], steps=0)
    run = add(
        db,
        Run,
        user_id=uid,
        status="running",
        objective=body.objective,
        stage="Supervisor",
        checkpoint=c,
    )
    db.commit()
    tasks.add_task(launch, uid, run.id)
    return {"id": run.id}


def details(db, r):
    return {
        **public(r),
        "events": [
            public(e)
            for e in db.scalars(
                select(Event).where(Event.run_id == r.id).order_by(Event.id)
            )
        ],
        "results": {
            k: v
            for k, v in r.checkpoint.items()
            if k not in Workflow.model_fields and k not in ("remaining", "context")
        },
    }


@router.get("/workflows")
def workflow_list(db: DB, uid: UID):
    return [details(db, r) for r in rows(db, Run, uid, 30)]


@router.get("/workflows/{key}")
def status(db: DB, uid: UID, key: int):
    return details(db, owned(db, Run, uid, key))


@router.post("/approvals/{key}")
def review(db: DB, uid: UID, key: int, body: Decision, tasks: BackgroundTasks):
    a = owned(db, Approval, uid, key)
    r = owned(db, Run, uid, a.run_id)
    if (
        r.status != "review"
        or db.execute(
            update(Approval)
            .where(Approval.id == key, Approval.status == "pending")
            .values(status="accepted" if body.selection else "declined")
        ).rowcount
        != 1
    ):
        raise HTTPException(409, "Already reviewed")
    if body.selection is None:
        r.status = "declined"
    else:
        if body.selection not in [j["id"] for j in r.checkpoint["jobs"]]:
            raise HTTPException(422, "Choose a ranked job")
        r.checkpoint = {**r.checkpoint, "selection": body.selection}
        r.status = "running"
        tasks.add_task(launch, uid, r.id)
    db.commit()
    return {"id": r.id}


@router.post("/workflows/{key}/resume")
def resume(db: DB, uid: UID, key: int, tasks: BackgroundTasks):
    r = owned(db, Run, uid, key)
    if r.status == "interview":
        if not report(db, owned(db, Interview, uid, r.checkpoint["interview_id"]))[
            "complete"
        ]:
            raise HTTPException(409, "Complete this interview first")
    elif r.status != "failed" and not (
        r.status == "running" and now() - r.updated_at > timedelta(minutes=15)
    ):
        raise HTTPException(409, "Cannot resume this run")
    if (
        db.execute(
            update(Run)
            .where(
                Run.id == key, Run.updated_at == r.updated_at, Run.status == r.status
            )
            .values(status="running", updated_at=now())
        ).rowcount
        != 1
    ):
        raise HTTPException(409, "Already resumed")
    db.commit()
    tasks.add_task(launch, uid, key)
    return {"id": key}


@router.get("/messages")
def messages(db: DB, uid: UID):
    return [
        public(m)
        for m in db.scalars(
            select(Message)
            .join(Chat)
            .where(Chat.user_id == uid)
            .order_by(Message.id.desc())
            .limit(60)
        )
    ][::-1]


@router.get("/notifications")
def notifications(db: DB, uid: UID):
    return [public(n) for n in rows(db, Notification, uid, 10)]


@router.get("/dashboard")
def dashboard(db: DB, uid: UID):
    apps = list(db.scalars(select(Application).where(Application.user_id == uid)))
    active = [
        a for a in apps if a.status not in ("Rejected", "Withdrawn", "Offer Received")
    ]
    deadlines = sorted(
        [a for a in active if a.deadline and a.deadline >= date.today()],
        key=lambda a: a.deadline,
    )
    recent = rows(db, Analysis, uid, 1)
    match = rows(db, Match, uid, 1)
    plans = rows(db, Plan, uid, 1)
    tasks = (
        list(db.scalars(select(Task).where(Task.plan_id == plans[0].id)))
        if plans
        else []
    )
    done = sum(t.done for t in tasks)
    return dict(
        total=len(apps),
        active=len(active),
        interviews=sum(
            1 for a in active if a.interview and a.interview >= date.today()
        ),
        deadlines=[public(a) for a in deadlines[:5]],
        statuses=Counter(a.status for a in apps),
        compatibility=match[0].result["score"] if match else None,
        skills=recent[0].report["skills"] if recent else [],
        completed=len(
            {t.skill for t in tasks} - {t.skill for t in tasks if not t.done}
        ),
        progress=round(100 * done / max(1, len(tasks))),
        recommendation=match[0].result["recommendation"]
        if match
        else "Upload a resume and compare it with a target role.",
        recent=[public(r) for r in rows(db, Run, uid, 5)],
    )
