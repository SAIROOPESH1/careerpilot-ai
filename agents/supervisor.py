"""Bounded LangGraph with SQL checkpoints committed atomically with each tool result."""

import logging
import time
from typing import TypedDict

from langchain_core.tools import tool
from langgraph.graph import END, START, StateGraph
from sqlalchemy import select
from sqlalchemy.exc import OperationalError

from backend.config import cfg
from backend.db import Session, add, owned, rows
from backend.llm import advise
from backend.models import (
    Analysis,
    Application,
    Approval,
    Chat,
    Document,
    Event,
    Interview,
    Job,
    Message,
    Notification,
    Profile,
    Resume,
    Run,
    Skill,
    UserSkill,
)
from ml.matching import skills
from rag.retrieval import retrieve

from .interview_agent import report, start
from .job_agent import discover, match_job, rank, track
from .resume_agent import analyze
from .roadmap_agent import build, gaps

ROUTES = {
    "Resume Intelligence": ["Resume", "Matching", "Skill gap", "Roadmap", "Summary"],
    "Internship Discovery": ["Discovery", "Ranking", "Review", "Tracking", "Summary"],
    "Interview Preparation": [
        "Resume",
        "Matching",
        "Interview",
        "Evaluation",
        "Roadmap",
        "Summary",
    ],
    "Career Improvement": [
        "Skill gap",
        "Roadmap",
        "Interview",
        "Evaluation",
        "Summary",
    ],
}


def route(objective, message=""):
    if objective in ROUTES:
        return ROUTES[objective].copy()
    text = message.lower()
    agent = next(
        (
            name
            for name, terms in [
                ("Applications", ["application", "deadline"]),
                ("Practice", ["interview", "question"]),
                ("Openings", ["job", "internship"]),
                ("Profile skills", ["skill", "learn", "roadmap"]),
                ("Resume context", ["resume", "cv"]),
            ]
            if any(k in text for k in terms)
        ),
        "Profile skills",
    )
    return [agent, "Retrieval", "Assistant"]


class State(TypedDict):
    uid: int
    rid: int
    stage: str
    status: str
    steps: int


def user_skills(db, uid):
    return list(
        db.scalars(select(Skill.name).join(UserSkill).where(UserSkill.user_id == uid))
    )


def execute(stage, db, run, c):
    uid = run.user_id
    p = rows(db, Profile, uid)[0]
    role = c.get("role") or p.role
    rid, jid = c.get("resume_id"), c.get("job_id")

    def resume():
        return owned(db, Document, uid, owned(db, Resume, uid, rid).document_id).body

    if stage == "Resume":
        job = owned(db, Job, uid, jid)
        result = analyze(resume(), role, owned(db, Document, uid, job.document_id).body)
        add(db, Analysis, user_id=uid, resume_id=rid, report=result)
        c["resume"] = result
    elif stage == "Matching":
        c["match"] = match_job(db, uid, rid, jid)
    elif stage == "Skill gap":
        if "match" not in c:
            c["match"] = match_job(db, uid, rid, jid)
        c["gaps"] = gaps(c["match"], skills(resume()) + user_skills(db, uid))
    elif stage == "Roadmap":
        targets = (
            c["gaps"]
            if "gaps" in c
            else gaps(c["match"], skills(resume()) + user_skills(db, uid))
        )
        if c.get("performance", {}).get("score", 100) < 70:
            targets = [
                {
                    "skill": "Interview practice",
                    "resource": "https://www.freecodecamp.org/learn/",
                }
            ] + targets
        c["plan"] = build(db, uid, p, role, targets, c.get("performance"))
    elif stage == "Discovery" or stage == "Openings":
        c["jobs"] = [
            dict(id=j["id"], title=j["title"], company=j["company"], source=j["source"])
            for j in discover(db, uid, c.get("filters", {}))[:12]
        ]
    elif stage == "Ranking":
        candidates = discover(db, uid, c.get("filters", {}))
        chosen = {j["id"] for j in c["jobs"]}
        ranked = rank(db, uid, rid, [j for j in candidates if j["id"] in chosen])
        c["jobs"] = [
            {k: j[k] for k in ("id", "company", "title", "source", "score")}
            for j in ranked
        ]
    elif stage == "Review":
        if not c["jobs"]:
            c["remaining"] = ["Summary"]
            return
        c["approval_id"] = add(db, Approval, user_id=uid, run_id=run.id).id
        run.status = "review"
    elif stage == "Tracking":
        c["application_id"] = track(db, uid, c["selection"])
    elif stage == "Interview":
        c["interview_id"] = start(
            db,
            uid,
            role,
            p.level,
            c.get("category", "Technical"),
            c["match"]["missing"],
        )
        run.status = "interview"
    elif stage == "Evaluation":
        perf = report(db, owned(db, Interview, uid, c["interview_id"]))
        if not perf["complete"]:
            raise ValueError("Incomplete")
        c["performance"] = dict(
            score=perf["score"],
            review=[q["feedback"]["missing"] for q in perf["questions"]],
        )
    elif stage == "Applications":
        c["context"] = [
            (a.company, a.title, a.status, a.deadline.isoformat() if a.deadline else "")
            for a in rows(db, Application, uid, 10)
        ]
    elif stage == "Practice":
        c["context"] = [report(db, i)["score"] for i in rows(db, Interview, uid, 3)]
    elif stage == "Profile skills":
        c["context"] = user_skills(db, uid)
    elif stage == "Resume context":
        c["context"] = [a.report for a in rows(db, Analysis, uid, 1)]
    elif stage == "Retrieval":

        @tool
        def search_documents(query: str) -> list:
            """Search only the current account's career documents."""
            return retrieve(db, uid, query, c.get("kind"))

        c["sources"] = search_documents.invoke({"query": c["message"]})
    elif stage == "Assistant":
        chats = rows(db, Chat, uid, 1)
        chat = chats[0] if chats else add(db, Chat, user_id=uid)
        history = [
            (m.author, m.body[:350])
            for m in db.scalars(
                select(Message)
                .where(Message.chat_id == chat.id)
                .order_by(Message.id.desc())
                .limit(6)
            )
        ][::-1]
        context = c.get("context", c.get("jobs"))
        evidence = c["sources"]
        fallback = {
            "Practice": "Practice a role-specific problem aloud. Explain assumptions, solution and trade-offs.",
            "Applications": "Review the nearest deadline and draft a follow-up for applications awaiting a response.",
            "Openings": "Use Job discovery to rank your saved descriptions against your resume.",
            "Resume context": "Lead with your strongest relevant project and a verifiable result.",
        }.get(
            c["route"],
            f"Choose one {role} requirement and spend {p.minutes} minutes building a small example today.",
        )
        if context:
            if c["route"] == "Resume context":
                report_data = context[0]
                if report_data.get("skills"):
                    fallback += (
                        "\nResume skills: " + ", ".join(report_data["skills"]) + "."
                    )
                if report_data.get("missing"):
                    fallback += (
                        "\nAdd evidence if available for "
                        + ", ".join(report_data["missing"])
                        + "."
                    )
            elif c["route"] == "Applications":
                fallback += "\n" + "\n".join(
                    f"{title} at {company} · {status}"
                    + (f" · due {deadline}" if deadline else "")
                    for company, title, status, deadline in context[:5]
                )
            elif c["route"] == "Practice":
                fallback += (
                    "\nRecent rubric coverage: "
                    + ", ".join(
                        "pending" if score is None else f"{score}%" for score in context
                    )
                    + "."
                )
            elif c["route"] == "Openings":
                fallback += "\n" + "\n".join(
                    f"{job['title']} at {job['company']} ({job['source']})"
                    for job in context[:5]
                )
            else:
                fallback += "\nSkills in your profile: " + ", ".join(context[:15]) + "."
        if evidence:
            source = evidence[0]
            fallback += (
                f"\n{source['source']} · chunk {source['chunk']}\n"
                + source["text"][:300]
            )
        answer = advise(
            "Answer the latest career question using evidence and history. Cite relevant chunk numbers. State uncertainty.",
            dict(
                question=c["message"],
                role=role,
                preferences=p.preferences,
                context=context,
                evidence=evidence,
                history=history,
            ),
            fallback,
        )
        add(db, Message, chat_id=chat.id, author="user", body=c["message"], sources=[])
        add(
            db,
            Message,
            chat_id=chat.id,
            author="assistant",
            body=answer,
            sources=evidence,
        )
        c["answer"] = answer
    elif stage == "Summary":
        perf = c.get("performance", {})
        summary = c.get("match", {}).get(
            "recommendation",
            "Review ranked opportunities in Job discovery."
            if c.get("jobs")
            else "Add jobs or broaden the filters.",
        )
        if perf:
            topics = list(
                dict.fromkeys(term for terms in perf["review"] for term in terms)
            )
            summary += f" Interview coverage {perf['score']}%."
            if topics:
                summary += " Revisit " + ", ".join(topics) + "."
        c["summary"] = advise(
            "Summarize results and propose one next step.", c, summary
        )
    else:
        raise ValueError("Unregistered agent")


class Limit(Exception):
    pass


def supervisor(state: State):
    with Session() as db:
        run = owned(db, Run, state["uid"], state["rid"])
        c = run.checkpoint
        if not c["remaining"]:
            run.status = "completed"
            run.stage = "Complete"
            add(
                db,
                Notification,
                user_id=run.user_id,
                message=run.objective + " completed",
            )
        else:
            if c["steps"] >= cfg.max_agent_steps:
                raise Limit
            run.stage = c["remaining"][0]
        db.commit()
        return {"stage": run.stage, "status": run.status}


def worker(state: State):
    start_time = time.monotonic()
    for attempt in range(2):
        try:
            with Session() as db:
                run = owned(db, Run, state["uid"], state["rid"])
                c = {
                    **run.checkpoint,
                    "remaining": run.checkpoint["remaining"][1:],
                    "steps": run.checkpoint["steps"] + 1,
                }
                execute(state["stage"], db, run, c)
                elapsed = int((time.monotonic() - start_time) * 1000)
                if run.duration + elapsed > cfg.workflow_timeout_seconds * 1000:
                    raise Limit
                run.duration += elapsed
                run.checkpoint = c
                add(
                    db,
                    Event,
                    run_id=run.id,
                    agent=run.stage,
                    tool=TOOLS[run.stage],
                    duration=elapsed,
                    status=run.status if run.status != "running" else "done",
                )
                db.commit()
                return {"status": run.status, "steps": c["steps"]}
        except OperationalError:
            if attempt:
                raise
            time.sleep(0.3)


TOOLS = {
    "Matching": "compare",
    "Ranking": "rank",
    "Review": "request approval",
    "Tracking": "save application",
    "Interview": "question bank",
    "Evaluation": "rubric",
    "Discovery": "filter listings",
    "Roadmap": "schedule",
    "Skill gap": "prioritize",
    "Resume": "extract",
    "Assistant": "career guidance",
    "Retrieval": "search_documents",
    "Summary": "summarize",
    "Applications": "timeline",
    "Openings": "search jobs",
    "Practice": "history",
    "Profile skills": "skills",
    "Resume context": "analysis",
}
builder = StateGraph(State)
builder.add_node("Supervisor", supervisor)
builder.add_edge(START, "Supervisor")
for name in TOOLS:
    builder.add_node(name, worker)
    builder.add_conditional_edges(
        name, lambda s: "Supervisor" if s["status"] == "running" else END
    )
builder.add_conditional_edges(
    "Supervisor", lambda s: s["stage"] if s["status"] == "running" else END
)
graph = builder.compile()


def launch(uid, rid):
    try:
        graph.invoke(
            dict(uid=uid, rid=rid, status="running", stage="Supervisor", steps=0),
            {"recursion_limit": 2 * cfg.max_agent_steps + 4},
        )
    except Exception as exc:
        logging.error("workflow %s failed: %s", rid, type(exc).__name__)
        with Session() as db:
            run = db.get(Run, rid)
            if run and run.user_id == uid:
                run.status = "limit" if isinstance(exc, Limit) else "failed"
                add(
                    db,
                    Event,
                    run_id=rid,
                    agent=run.stage,
                    tool="halt",
                    duration=0,
                    status=run.status,
                )
                db.commit()
