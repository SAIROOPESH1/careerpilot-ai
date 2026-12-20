from sqlalchemy import func, select

from backend.db import add
from backend.llm import advise
from backend.models import Plan, Task

RESOURCES = {
    "Python": "https://docs.python.org/3/tutorial/",
    "SQL": "https://www.postgresql.org/docs/current/tutorial.html",
    "Git": "https://git-scm.com/book/en/v2",
    "Docker": "https://docs.docker.com/get-started/",
    "Machine Learning": "https://scikit-learn.org/stable/user_guide.html",
    "JavaScript": "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide",
    "FastAPI": "https://fastapi.tiangolo.com/tutorial/",
}


def gaps(match, current):
    known = {s.casefold() for s in current}
    missing = [k for k in match["missing"] if k.casefold() not in known]
    foundations = {
        "FastAPI": "Python",
        "Django": "Python",
        "PyTorch": "Python",
        "Pandas": "Python",
        "Machine Learning": "Statistics",
        "React": "JavaScript",
        "PostgreSQL": "SQL",
        "Kubernetes": "Docker",
    }
    base = sorted(
        {
            foundations[k]
            for k in missing
            if k in foundations and foundations[k].casefold() not in known
        }
        - set(current)
    )
    ordered = list(dict.fromkeys(base + missing))
    return [
        dict(
            skill=k,
            priority="Foundation"
            if k in base
            else "Required"
            if k in match["required"]
            else "Preferred",
            resource=RESOURCES.get(k, "https://www.freecodecamp.org/learn/"),
        )
        for k in ordered
    ]


def build(db, uid, p, role, targets, performance):
    finished = set(
        db.scalars(
            select(Task.skill)
            .join(Plan)
            .where(Plan.user_id == uid, Plan.role == role)
            .group_by(Task.skill)
            .having(func.min(Task.done) == 1)
        )
    )
    targets = [t for t in targets if t["skill"] not in finished] or [
        {"skill": role, "resource": "https://github.com/skills"}
    ]
    advice = advise(
        "Propose a compact weekly study schedule with measurable outcomes.",
        [role, p.level, p.minutes, targets, performance],
        f"Study {p.minutes} minutes a day. Review your project every seventh day and revisit weak interview answers.",
    )
    plan = add(db, Plan, user_id=uid, role=role, advice=advice)
    activities = [
        "Review documentation and take notes",
        "Reproduce a worked example",
        "Build a small feature",
        "Test two edge cases",
        "Explain the solution aloud",
        "Review and refactor",
        "Milestone · publish a private project write-up",
    ]
    if p.level == "Advanced":
        activities[0] = "Compare architectures and benchmark trade-offs"
    elif p.level == "Intermediate":
        activities[0] = "Audit a sample implementation"
    for week, item in enumerate(targets[:12]):
        for day, activity in enumerate(activities, 1):
            add(
                db,
                Task,
                plan_id=plan.id,
                skill=item["skill"],
                day=week * 7 + day,
                activity=f"{p.minutes} min · {activity}",
                resource=item["resource"],
            )
    return {"plan_id": plan.id, "weeks": min(12, len(targets)), "advice": advice}
