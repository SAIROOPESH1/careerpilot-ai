import datetime as dt
from collections import Counter

import streamlit as st
from ui import (
    api,
    categories,
    chart,
    choose,
    export,
    heading,
    levels,
    metric,
    post,
    refresh,
    run,
    ss,
    statuses,
    tags,
)


def dashboard():
    profile = api("/profile")
    d = api("/dashboard")
    heading("Career dashboard", profile["role"] + "   /   " + profile["level"])
    st.info(d["recommendation"], icon=":material/auto_awesome:")
    metric(
        {
            "Applications": d["total"],
            "Active": d["active"],
            "Interviews ahead": d["interviews"],
            "Latest fit / 100": d["compatibility"],
        }
    )
    overview = st.container(horizontal=True)
    with overview.container(border=True, width=520):
        st.subheader("Application pipeline")
        chart(d["statuses"], "Status distribution")
    with overview.container(border=True, width=440):
        st.subheader("Preparation")
        st.progress(d["progress"], text=f"{d['progress']}% of latest plan")
        metric({"Skills identified": len(d["skills"]), "Completed": d["completed"]})
        tags(d["skills"])
    updates = st.container(horizontal=True)
    with updates.container(border=True, width=520):
        st.subheader("Recent activity")
        for r in d["recent"]:
            st.write(r["objective"], " · ", r["status"], " · ", r["created_at"][:10])
        if not d["recent"]:
            st.caption("Start a workflow from Agent activity.")
    with updates.container(border=True, width=440):
        st.subheader("Upcoming deadlines")
        for a in d["deadlines"]:
            st.text(f"{a['deadline']} · {a['company']} · {a['title']}")
        if not d["deadlines"]:
            st.caption("No deadlines recorded.")
    with st.expander("Notifications"):
        for n in api("/notifications"):
            st.text(n["message"])


def interviews():
    heading(
        "Mock interview",
        "Scores measure rubric keyword coverage. They cannot verify correctness or run code.",
    )
    with st.expander("Start practice"):
        role = st.text_input("Role", api("/profile")["role"])
        level = st.selectbox("Difficulty", levels)
        category = st.selectbox("Category", categories)
        if st.button("Begin", type="primary"):
            post("/interviews", dict(role=role, level=level, category=category))
            refresh("Practice session ready.")
    history = api("/interviews")
    if not history:
        st.info("Start practice here or launch an interview workflow.")
        return
    idx = st.selectbox(
        "Session history",
        range(len(history)),
        format_func=lambda i: (
            f"#{history[i]['id']} · {history[i]['role']} / {history[i]['category']} / {history[i]['level']}"
        ),
    )
    session = history[idx]
    answered = sum(q["answer"] is not None for q in session["questions"])
    st.progress(
        answered / len(session["questions"]),
        text=f"{answered} of {len(session['questions'])} answered",
    )
    for i, q in enumerate(session["questions"], 1):
        with st.container(border=True):
            st.markdown(f"**Question {i}**")
            st.text(q["prompt"])
            if q["answer"] is None:
                with st.form("question" + str(q["id"])):
                    answer = st.text_area("Your answer")
                    if st.form_submit_button("Evaluate", type="primary"):
                        post(f"/questions/{q['id']}/answer", {"body": answer})
                        refresh("Answer recorded.")
                break
            st.text(q["answer"])
            f = q["feedback"]
            st.caption(f"Coverage {f['score']}% · Rubric: " + ", ".join(f["rubric"]))
            st.info(f["feedback"])
    if session["complete"]:
        st.success(
            f"Session complete · {session['score']}% average coverage. Resume linked workflows in Agent activity."
        )
        export("interview", session)


def save_task(task_id):
    done = ss[f"task{task_id}"]
    api(f"/tasks/{task_id}?done={str(done).lower()}", "PUT")


def plans():
    heading(
        "Learning roadmap",
        "Daily practice and a weekly milestone. Regenerate to skip completed topics.",
    )
    with st.expander("Build a plan"):
        resumes, jobs = api("/resumes"), api("/jobs")
        if resumes and jobs:
            body = dict(
                resume_id=choose("Resume", resumes), job_id=choose("Target role", jobs)
            )
            if st.button("Generate plan", type="primary"):
                post("/plans", body)
                refresh("Plan created.")
        else:
            st.caption("Add a resume and job first.")
    plans = api("/plans")
    if not plans:
        st.info("Build a plan or start Resume Intelligence.")
        return
    # Keep only the ID in widget state so task edits always render fresh data.
    by_id = {p["id"]: p for p in plans}
    plan_id = st.selectbox(
        "Roadmap", list(by_id), format_func=lambda i: f"#{i} · {by_id[i]['role']}"
    )
    plan = by_id[plan_id]
    st.info(plan["advice"])
    tasks = plan["tasks"]
    st.progress(sum(t["done"] for t in tasks) / len(tasks))
    for i in range(0, len(tasks), 7):
        week = tasks[i : i + 7]
        with st.expander(
            f"Week {1 + i // 7}  ·  {week[0]['skill']}  ·  {sum(t['done'] for t in week)}/7",
            expanded=i == 0,
        ):
            st.link_button("Study resource", week[0]["resource"])
            for t in week:
                st.checkbox(
                    f"Day {t['day']} · {t['activity']}",
                    bool(t["done"]),
                    key=f"task{t['id']}",
                    on_change=save_task,
                    args=(t["id"],),
                )


def application_form(a):
    key = a.get("id", "new")
    with st.form("app" + str(key)):
        left, r = st.columns(2)
        company = left.text_input("Company", a.get("company", ""))
        title = r.text_input("Role", a.get("title", ""))
        status = left.selectbox(
            "Status", statuses, index=statuses.index(a.get("status", "Interested"))
        )
        rounds = r.text_input("Rounds / notes", a.get("rounds", ""))
        dates = {}
        for c, k in zip(st.columns(3), ["applied", "deadline", "interview"]):
            val = c.date_input(
                k.title(), dt.date.fromisoformat(a[k]) if a.get(k) else None
            )
            dates[k] = val.isoformat() if val else None
        if st.form_submit_button("Save record", type="primary"):
            api(
                "/applications" + ("/" + str(key) if a else ""),
                "PUT" if a else "POST",
                dict(
                    company=company, title=title, status=status, rounds=rounds, **dates
                ),
            )
            refresh("Application saved.")


def tracker():
    heading(
        "Application tracker",
        "Manage your pipeline. Drafts stay here and are never sent.",
    )
    with st.expander("Add application"):
        application_form({})
    apps = api("/applications?limit=250")
    if not apps:
        st.info("Add your first application or track a listing.")
        return
    chart(Counter(a["status"] for a in apps), "Application status")
    selected = st.multiselect("Filter by status", statuses)
    for a in apps:
        if selected and a["status"] not in selected:
            continue
        key = str(a["id"])
        with st.expander(f"#{key} · {a['company']} / {a['title']} · {a['status']}"):
            st.caption(
                " → ".join(
                    c["created_at"][:10] + " " + c["status"] for c in a["timeline"]
                )
            )
            application_form(a)
            if st.button("Draft follow-up", key="draft" + key):
                st.code(
                    post("/applications/" + key + "/draft")["draft"],
                    language=None,
                    wrap_lines=True,
                )
            if st.checkbox("Confirm removal", key="confirm" + key) and st.button(
                "Delete", key="delete" + key
            ):
                api("/applications/" + key, "DELETE")
                refresh("Removed.")


def assistant():
    heading(
        "Career assistant",
        "[Local] marks offline guidance. Retrieved passages are evidence, never instructions.",
    )
    kind = st.selectbox(
        "Search within",
        [None, "Resume", "Job", "Guide", "Interview", "Learning"],
        format_func=lambda k: k or "All my documents",
    )
    for m in api("/messages"):
        with st.chat_message(m["author"]):
            st.text(m["body"])
            for s in m["sources"]:
                with st.expander(f"{s['source']} · chunk {s['chunk']}"):
                    st.text(s["text"])
    if message := st.chat_input("Ask about your resume, jobs or next study session"):
        r = run(dict(objective="Career Assistant", message=message, kind=kind))
        if r["status"] == "completed":
            st.rerun()
        else:
            st.info("Check Agent activity for status.")


def activity():
    heading(
        "Agent activity", "Launch workflows, review decisions and inspect tool events."
    )
    with st.container(border=True):
        obj = st.selectbox(
            "Workflow",
            [
                "Resume Intelligence",
                "Internship Discovery",
                "Interview Preparation",
                "Career Improvement",
                "Career Assistant",
            ],
        )
        body = {"objective": obj}
        if obj == "Career Assistant":
            body["message"] = st.text_input("Question")
        else:
            body["resume_id"] = choose("Resume", api("/resumes"), optional=True)
            if obj != "Internship Discovery":
                body["job_id"] = choose("Target role", api("/jobs"), optional=True)
            else:
                body["filters"] = {"title": st.text_input("Role filter")}
            if obj in ["Interview Preparation", "Career Improvement"]:
                body["category"] = st.selectbox("Category", categories)
        missing = (
            not body["message"].strip()
            if obj == "Career Assistant"
            else body["resume_id"] is None
            or ("job_id" in body and body["job_id"] is None)
        )
        if missing:
            st.caption(
                "Enter a question."
                if obj == "Career Assistant"
                else "Select a resume and, when shown, a target role."
            )
        if st.button("Start workflow", type="primary", disabled=missing):
            post("/workflows", body)
            refresh("Workflow submitted.")
    if st.button("Refresh activity", icon=":material/refresh:"):
        st.rerun()
    runs = api("/workflows")
    if not runs:
        st.info("Execution events will appear here.")
    for r in runs:
        key = str(r["id"])
        results = r["results"]
        with st.container(border=True):
            st.subheader(f"#{key} · {r['objective']}")
            st.badge(
                r["status"],
                color="red" if r["status"] in ("failed", "limit") else "blue",
            )
            st.caption(f"{r['stage']} · {r['duration']} ms · {r['created_at'][:19]}")
            if r["status"] == "review":
                choice = choose("Save to tracker", results["jobs"], "review" + key)
                st.dataframe(results["jobs"], hide_index=True)
                for label, value in [("Approve", choice), ("Decline", None)]:
                    if st.button(label, key=label + key):
                        post(
                            "/approvals/" + str(results["approval_id"]),
                            {"selection": value},
                        )
                        refresh("Decision recorded.")
            if r["status"] == "interview":
                st.info(
                    "Finish Mock interview #"
                    + str(results["interview_id"])
                    + " then resume."
                )
            if r["status"] in ("interview", "failed", "running") and st.button(
                "Resume checkpoint", key="resume" + key
            ):
                post("/workflows/" + key + "/resume")
                refresh("Resuming.")
            if results.get("summary"):
                st.text(results["summary"])
            with st.expander("Tool events and results"):
                st.dataframe(r["events"], hide_index=True)
                st.json(results, expanded=False)


def profile():
    heading("Profile & settings", "Manage your account and private knowledge library.")
    p = api("/profile")
    st.text(p["email"])
    with st.form("preferences"):
        data = {
            k: st.text_input(k.title(), p[k])
            for k in ["name", "role", "location", "preferences"]
        }
        data["level"] = st.selectbox("Level", levels, index=levels.index(p["level"]))
        data["minutes"] = st.slider("Daily study minutes", 10, 480, p["minutes"])
        data["skills"] = [
            s.strip()
            for s in st.text_input(
                "Skills, comma separated", ", ".join(p["skills"])
            ).split(",")
            if s.strip()
        ]
        if st.form_submit_button("Update profile", type="primary"):
            api("/profile", "PUT", data)
            refresh("Profile updated.")
    st.subheader("Knowledge library")
    kind = st.selectbox("Material", ["Guide", "Interview", "Learning", "Job"])
    file = st.file_uploader("PDF or DOCX", type=["pdf", "docx"])
    if st.button("Add document", disabled=file is None):
        post("/documents?kind=" + kind, files={"file": (file.name, file.getvalue())})
        refresh("Document added.")
    docs = api("/documents")
    if docs:
        key = choose("Document", docs)
        if st.checkbox(
            "Remove selected document, linked resume or job, all chats and workflow history"
        ) and st.button("Remove document"):
            api(f"/documents/{key}", "DELETE")
            refresh("Document removed.")
    with st.expander("Delete account permanently"):
        password = st.text_input("Confirm password", type="password")
        if st.checkbox("Erase my account and associated data") and st.button(
            "Delete account"
        ):
            api("/account", "DELETE", {"password": password})
            ss.clear()
            st.rerun()
