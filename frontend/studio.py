import streamlit as st
from ui import api, chart, choose, export, heading, metric, pair, post, refresh, tags


def resume():
    heading(
        "Resume analyzer",
        "Section completeness is a heuristic, not an official ATS score.",
    )
    with st.container(border=True):
        file = st.file_uploader(
            "Text-based PDF or DOCX · up to 5 MB", type=["pdf", "docx"]
        )
        if st.button("Upload resume", type="primary", disabled=file is None):
            post("/documents", files={"file": (file.name, file.getvalue())})
            refresh("Resume added. Select a target for tailored feedback.")
    rid = choose("Resume", api("/resumes"))
    jid = choose("Target role", api("/jobs"), optional=True)
    if st.button("Analyze resume", type="primary"):
        result = post(f"/resumes/{rid}/analysis" + (f"?job_id={jid}" if jid else ""))
        metric(
            {
                "Completeness": str(result["quality"]) + "%",
                "Sections": len(result["sections"]),
                "Skills": len(result["skills"]),
            }
        )
        st.progress(result["quality"])
        st.subheader("Skills")
        tags(result["skills"])
        for title, body in result["sections"].items():
            with st.expander(title):
                st.text(body)
        st.subheader("Keywords to review")
        tags(result["missing"])
        for tip in result["tips"]:
            st.write(tip)
        st.info(result["advice"])
        export("analysis", result)


def manual():
    with st.form("manual"):
        title = st.text_input("Job title")
        company = st.text_input("Company")
        description = st.text_area("Job description", height=160)
        left, r = st.columns(2)
        location = left.text_input("Location")
        experience = r.text_input("Experience")
        link = st.text_input("Original posting URL (optional)")
        if st.form_submit_button("Save description", type="primary"):
            job = post(
                "/jobs",
                dict(
                    title=title,
                    company=company,
                    description=description,
                    location=location,
                    experience=experience,
                    link=link,
                ),
            )
            refresh(f"Job #{job['id']} ready to compare.")


def discovery():
    heading(
        "Job discovery",
        "Your listings and fictional practice data. Ranking considers the 20 newest matching entries.",
    )
    with st.expander("Add a job or internship"):
        manual()
    if st.button("Load demo listings"):
        post("/jobs/demo")
        refresh("Practice listings loaded.")
    with st.container(border=True):
        with st.container(horizontal=True):
            params = {
                k: st.text_input(label, width=180)
                for k, label in zip(
                    ["title", "skill", "location", "experience"],
                    ["Role", "Skill", "Location", "Experience"],
                )
            }
        rid = choose("Rank by resume", api("/resumes"), optional=True)
        if rid:
            params["resume_id"] = rid
    jobs = api("/jobs", params=params)
    if not jobs:
        st.info("Add a posting, load demo listings or broaden the search.")
    for j in jobs:
        with st.container(border=True):
            a, b = st.columns([2, 1])
            a.subheader(j["title"])
            a.text(
                " · ".join(filter(None, [j["company"], j["location"], j["experience"]]))
            )
            a.caption(j["source"] + " · Added " + j["created_at"][:10])
            if "score" in j:
                b.metric("Fit estimate", str(j["score"]) + "%")
            st.text(j["description"][:700])
            actions = st.container(horizontal=True)
            key = str(j["id"])
            if actions.button(
                "Saved" if j["saved"] else "Save", key="s" + key, disabled=j["saved"]
            ):
                post("/jobs/" + key + "/save")
                refresh("Saved.")
            if actions.button("Track application", key="a" + key):
                post("/jobs/" + key + "/track")
                refresh("Added to tracker.")
            if j["link"]:
                actions.link_button("View posting", j["link"])


def match():
    heading(
        "Job matching",
        "Compatibility estimates describe text and skill overlap. They do not predict hiring.",
    )
    with st.expander("Paste a new job description"):
        manual()
    body = pair()
    if st.button("Compare", type="primary"):
        r = post("/match", body)
        metric(
            {
                "Fit / 100": r["score"],
                "TF-IDF": r["tfidf"],
                "Semantic": r["semantic"],
                "Skill coverage": r["coverage"],
            }
        )
        if r["semantic"] is None:
            st.warning("Embeddings unavailable. Remaining components are reweighted.")
        st.caption(
            "Weights · "
            + "   /   ".join(f"{k} {v:.0%}" for k, v in r["weights"].items())
        )
        for k in ["required", "preferred", "matched", "missing", "keywords"]:
            st.markdown("**" + k.title() + "**")
            tags(r[k])
        st.info(r["recommendation"])
        export("comparison", r)


def gap():
    heading(
        "Skill gaps",
        "Start with prerequisites, then address required skills before preferences.",
    )
    body = pair()
    if st.button("Find gaps", type="primary"):
        r = post("/gaps", body)
        tags(r["current"])
        m = r["match"]
        chart(
            {
                k.title(): len(m[k])
                for k in ["matched", "missing", "required", "preferred"]
            },
            "Resume vs. requirements",
        )
        for item in r["gaps"]:
            st.markdown(
                f"**{item['skill']}** · {item['priority']} · [Study resource]({item['resource']})"
            )
        if not r["gaps"]:
            st.success("No recognized skill gaps.")
