import hashlib

from sqlalchemy import and_, select

from backend.db import add, owned, public
from backend.llm import advise
from backend.models import Application, Change, Document, Job, Match, Resume, Saved
from ml.matching import compare, normalize
from rag.embeddings import encode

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
    stmt = (
        select(Job, Document.body, Saved.id)
        .join(Document, Job.document_id == Document.id)
        .outerjoin(Saved, and_(Saved.job_id == Job.id, Saved.user_id == uid))
        .where(Job.user_id == uid, Document.user_id == uid)
        .order_by(Job.id.desc())
        .limit(250)
    )
    return [
        {**public(j), "description": desc, "saved": saved is not None}
        for j, desc, saved in db.execute(stmt)
        if all(
            normalize(v) in normalize(desc if k == "skill" else getattr(j, k))
            for k, v in filters.items()
        )
    ]


def rank(db, uid, rid, items):
    """Encode the resume once per search. Ranking never creates match history."""
    r = owned(db, Resume, uid, rid)
    text = owned(db, Document, uid, r.document_id).body
    docs = [text] + [item["description"] for item in items]
    vectors = encode([normalize(doc) for doc in docs])
    for i, j in enumerate(items, 1):
        pair = None if vectors is None else (vectors[0], vectors[i])
        j["score"] = compare(text, j["description"], vectors=pair)["score"]
    return sorted(items, key=lambda j: -j["score"])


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
    record = add(
        db,
        Application,
        user_id=uid,
        company=job.company,
        title=job.title,
        status="Saved",
    )
    add(db, Change, application_id=record.id, status="Saved")
    return record.id


def draft(app):
    return advise(
        "Draft a short polite application status enquiry. No invented details or sending.",
        [app.title, app.company, app.status],
        f"Hello {app.company} team,\n\nI’m writing to follow up on the {app.title} opportunity. Could you share any updates on the next steps? Thank you for your time.\n\nBest,\n[Your name]",
    )
