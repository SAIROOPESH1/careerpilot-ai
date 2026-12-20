import hashlib
from sqlalchemy import select
from backend.db import add, owned, public
from backend.models import Job, Document, Resume, Saved, Match, Application
from ml.matching import compare, normalize
from backend.llm import advise

DEMO = [
    (
        "Backend Intern",
        "Example Labs",
        "Remote",
        "Student",
        "Python, SQL and Git. Preferred Docker and FastAPI",
    ),
    (
        "ML Intern",
        "Sample Analytics",
        "Bengaluru",
        "Student",
        "Python, Statistics, Machine Learning, Pandas. Preferred PyTorch",
    ),
    (
        "Frontend Developer",
        "Demo Studio",
        "Hyderabad",
        "Entry",
        "JavaScript, CSS, HTML. Preferred React",
    ),
    (
        "Data Analyst",
        "Example Insights",
        "Remote",
        "Entry",
        "SQL, Excel and Statistics. Preferred Tableau",
    ),
]


def create_job(db, uid, body, source="Manual"):
    desc = body.pop("description")
    fp = hashlib.sha256(
        normalize(
            " ".join([body["title"], body["company"], body["location"], desc])
        ).encode()
    ).hexdigest()
    existing = db.scalar(select(Job).where(Job.user_id == uid, Job.fingerprint == fp))
    if existing:
        return existing
    d = add(db, Document, user_id=uid, kind="Job", name=body["title"], body=desc)
    return add(
        db, Job, user_id=uid, document_id=d.id, source=source, fingerprint=fp, **body
    )


def discover(db, uid, filters):
    result = []
    for j in db.scalars(
        select(Job).where(Job.user_id == uid).order_by(Job.id.desc()).limit(250)
    ):
        desc = owned(db, Document, uid, j.document_id).body
        if all(
            normalize(v) in normalize(desc if k == "skill" else getattr(j, k))
            for k, v in filters.items()
        ):
            result.append(
                {
                    **public(j),
                    "description": desc,
                    "saved": bool(
                        db.scalar(
                            select(Saved.id).where(
                                Saved.user_id == uid, Saved.job_id == j.id
                            )
                        )
                    ),
                }
            )
    return result


def match_job(db, uid, rid, jid):
    r = owned(db, Resume, uid, rid)
    j = owned(db, Job, uid, jid)
    result = compare(
        owned(db, Document, uid, r.document_id).body,
        owned(db, Document, uid, j.document_id).body,
    )
    add(db, Match, user_id=uid, resume_id=rid, job_id=jid, result=result)
    return result


def track(db, uid, jid):
    job = owned(db, Job, uid, jid)
    return add(
        db,
        Application,
        user_id=uid,
        company=job.company,
        title=job.title,
        status="Saved",
    ).id


def draft(app):
    return advise(
        "Draft a short polite application status enquiry. No invented details or sending.",
        [app.title, app.company, app.status],
        f"Hello {app.company} team,\n\nI’m writing to follow up on the {app.title} opportunity. Could you share any updates on the next steps? Thank you for your time.\n\nBest,\n[Your name]",
    )
