import os
import time

import httpx
import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import dotenv_values
from reports import build_pdf

local_url = dotenv_values(".env").get("BACKEND_API_URL")
BASE = os.getenv("BACKEND_API_URL", local_url or "http://127.0.0.1:8000").rstrip("/")
ss = st.session_state
levels = ["Beginner", "Intermediate", "Advanced"]
categories = ["Technical", "HR", "Behavioral", "Aptitude", "Programming", "Coding"]
statuses = [
    "Interested",
    "Saved",
    "Applied",
    "Online Assessment",
    "Interview Scheduled",
    "Interview Completed",
    "Offer Received",
    "Rejected",
    "Withdrawn",
]


@st.cache_resource
def transport():
    return httpx.Client(timeout=100, limits=httpx.Limits(max_keepalive_connections=10))


def api(path, method="GET", body=None, **kwargs):
    headers = {"Authorization": "Bearer " + ss.token} if ss.get("token") else {}
    try:
        r = transport().request(
            method, BASE + path, json=body, headers=headers, timeout=100, **kwargs
        )
    except httpx.HTTPError:
        st.error(
            "The service is starting or temporarily unavailable. Please try again shortly."
        )
        st.stop()
    if r.status_code == 401 and ss.get("token"):
        ss.clear()
        st.rerun()
    if not r.is_success:
        st.error(
            r.json().get("detail", "Request failed")
            if "json" in r.headers.get("content-type", "")
            else "Service error"
        )
        st.stop()
    return r.json()


def post(path, body=None, **kw):
    return api(path, "POST", body, **kw)


def refresh(msg):
    ss.flash = msg
    st.rerun()


def heading(title, subtitle):
    st.title(title)
    st.caption(subtitle)


def metric(items):
    with st.container(horizontal=True):
        for name, value in items.items():
            st.metric(name, "—" if value is None else value, border=True, width=184)


def chart(counts, title):
    if not counts:
        st.info("Your chart will appear as you add records.")
        return
    frame = pd.DataFrame(counts.items(), columns=["Group", "Count"])
    fig = px.bar(
        frame,
        x="Group",
        y="Count",
        text_auto=True,
        color="Group",
        color_discrete_sequence=["#5558D9", "#2887C8", "#7C58CB", "#139F93", "#6E85EA"],
    )
    fig.update_layout(
        title=title,
        height=270,
        margin=dict(t=48, l=10, r=10, b=10),
        xaxis_title=None,
        yaxis_title=None,
        showlegend=False,
    )
    st.plotly_chart(fig, width="stretch")


def tags(items):
    if items:
        st.text("  ·  ".join(items))
    else:
        st.caption("None identified")


def choose(label, items, key=None, optional=False):
    if not items and not optional:
        st.info(
            "Upload a resume in Resume analyzer."
            if label == "Resume"
            else "Add a role or load examples in Job discovery."
        )
        st.stop()
    labels = {
        i["id"]: i.get("name") or i["title"] + " · " + i["company"] for i in items
    }
    return st.selectbox(
        label,
        ([None] if optional else []) + list(labels),
        format_func=lambda x: f"{labels[x]}  ·  #{x}" if x else "None",
        key=key,
    )


def pair():
    return dict(
        resume_id=choose("Resume", api("/resumes")),
        job_id=choose("Target role", api("/jobs")),
    )


def export(label, result):
    st.download_button(
        f"Download {label} PDF",
        data=build_pdf(label, result),
        file_name=f"careerpilot-{label}.pdf",
        mime="application/pdf",
        on_click="ignore",
    )


def run(body):
    rid = post("/workflows", body)["id"]
    with st.spinner("Coordinating agents…"):
        for _ in range(60):
            time.sleep(0.65)
            r = api(f"/workflows/{rid}")
            if r["status"] != "running":
                return r
    return r
