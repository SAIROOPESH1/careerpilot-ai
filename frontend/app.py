import streamlit as st

st.set_page_config(page_title="CareerPilot AI", page_icon="🧭", layout="wide")
import studio
import workspace
from ui import api, heading, post, ss

st.html("""<style>
h1,h2,h3{letter-spacing:-.035em}
.pilot{padding:clamp(24px,5vw,68px);background:radial-gradient(ellipse at 95% 0%,#8472ff 0%,transparent 48%),linear-gradient(115deg,#101e45,#323a93);color:#fff;border-radius:24px;margin:14px 0 26px;box-shadow:0 16px 34px #25326718}
.pilot b{font-size:12px;letter-spacing:.18em;color:#d5e4ff}
.pilot h1{color:white;font-size:clamp(34px,5vw,64px);line-height:1.05;margin:18px 0}
.pilot p{max-width:550px;line-height:1.55;font-size:18px;color:#edf0ff}
</style>""")


def landing():
    st.html(
        """<div class="pilot"><b>CAREERPILOT AI &nbsp; / &nbsp; STUDENT WORKSPACE</b><h1>From a job description<br>to a plan for tomorrow.</h1><p>Compare your resume with a role, practice the interview and track every application in one place.</p></div>"""
    )
    with st.container(horizontal=True):
        if st.button("Create account", type="primary", width=160):
            ss.register = True
            st.switch_page(auth_page)
        if st.button("Sign in", width=140):
            ss.register = False
            st.switch_page(auth_page)
    st.subheader("How it works")
    for col, (icon, title, description) in zip(
        st.columns(3),
        [
            (
                "document_scanner",
                "01   Find your fit",
                "Upload a resume and compare the skills you have with the ones a job asks for.",
            ),
            (
                "route",
                "02   Close the gaps",
                "Turn the missing skills into weekly milestones and practice questions.",
            ),
            (
                "insights",
                "03   Track progress",
                "Review agent activity, interview feedback and deadlines as you go.",
            ),
        ],
    ):
        with col.container(border=True):
            st.markdown(f":blue[:material/{icon}:]")
            st.markdown("**" + title + "**")
            st.write(description)


def auth():
    with st.container(horizontal_alignment="center"):
        with st.container(border=True, width=520):
            mode = st.radio(
                "Account",
                ["Sign in", "Register"],
                index=int(ss.get("register", False)),
                horizontal=True,
            )
            heading(mode, "Use 10–128 characters with letters and numbers or symbols.")
            with st.form("auth", clear_on_submit=True):
                email = st.text_input("Email")
                password = st.text_input("Password", type="password", max_chars=128)
                if st.form_submit_button(mode, type="primary", width="stretch"):
                    data = dict(email=email, password=password)
                    if mode == "Register":
                        post("/auth/register", data)
                    ss.token = post("/auth/login", data)["access_token"]
                    st.rerun()


def page(fn, title, icon):
    return st.Page(fn, title=title, icon=":material/" + icon + ":")


st.sidebar.markdown("### :material/explore: CareerPilot AI")
if ss.get("token"):
    health = api("/health")
    st.sidebar.caption(
        f"{health['environment'].upper()}  /  {health['database']}  /  {health['generation']}"
    )
    nav = {
        "Workspace": [
            page(workspace.dashboard, "Career dashboard", "space_dashboard"),
            page(studio.resume, "Resume analyzer", "description"),
            page(studio.discovery, "Job discovery", "travel_explore"),
            page(studio.match, "Job matching", "compare_arrows"),
            page(studio.gap, "Skill gaps", "target"),
        ],
        "Preparation": [
            page(workspace.interviews, "Mock interview", "forum"),
            page(workspace.plans, "Learning roadmap", "route"),
            page(workspace.tracker, "Application tracker", "work"),
        ],
        "Intelligence": [
            page(workspace.assistant, "Career assistant", "auto_awesome"),
            page(workspace.activity, "Agent activity", "account_tree"),
            page(workspace.profile, "Profile & settings", "manage_accounts"),
        ],
    }
    if st.sidebar.button("Sign out", icon=":material/logout:"):
        try:
            post("/auth/logout")
        finally:
            ss.clear()
            st.rerun()
else:
    auth_page = page(auth, "Sign in or register", "login")
    nav = [page(landing, "Welcome", "home"), auth_page]
pg = st.navigation(nav)
if "flash" in ss:
    st.success(ss.pop("flash"))
pg.run()
