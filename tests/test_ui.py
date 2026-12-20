import socket
import threading
import time
from pathlib import Path

import uvicorn
from conftest import good, upload
from streamlit.testing.v1 import AppTest

from backend.main import app


def test_streamlit_against_api(user, monkeypatch):
    monkeypatch.syspath_prepend(str(Path("frontend").resolve()))
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        monkeypatch.setenv(
            "BACKEND_API_URL", f"http://127.0.0.1:{sock.getsockname()[1]}"
        )
        writes = []

        async def observed(scope, receive, send):
            if scope.get("method") == "PUT" and scope["path"].startswith("/tasks/"):
                writes.append(scope["query_string"])
            await app(scope, receive, send)

        server = uvicorn.Server(uvicorn.Config(observed, log_level="error"))
        worker = threading.Thread(
            target=server.run, kwargs={"sockets": [sock]}, daemon=True
        )
        worker.start()
        try:
            for _ in range(100):
                if server.started:
                    break
                time.sleep(0.05)
            assert server.started
            ui = AppTest.from_file(
                str(Path("frontend/app.py").resolve()), default_timeout=30
            ).run()
            assert not ui.exception
            ui.button[0].click().run()
            assert not ui.exception
            ui.text_input[0].set_value("demo-ui@example.com")
            ui.text_input[1].set_value("demo-password42")
            ui.button[0].click().run()
            assert not ui.error and ui.title[0].value == "Career dashboard"
            token = user.headers["Authorization"].split()[1]
            ui.session_state["token"] = token
            ui.run()
            assert (
                not ui.exception
                and not ui.error
                and ui.title[0].value == "Career dashboard"
            )
            upload(user)
            good(user.post("/jobs/demo"))
            good(user.post("/plans", json=dict(resume_id=1, job_id=1)))
            good(user.post("/jobs/1/track"))
            good(
                user.post(
                    "/interviews",
                    json=dict(role="Engineer", level="Beginner", category="Technical"),
                )
            )
            for page in "studio.resume studio.discovery studio.match studio.gap workspace.plans workspace.interviews workspace.tracker workspace.profile workspace.assistant workspace.activity".split():
                view = AppTest.from_string(
                    f"import studio,workspace\n{page}()", default_timeout=30
                )
                view.session_state["token"] = token
                view.run()
                assert not view.exception and not view.error, page
                if page == "workspace.plans":
                    view.checkbox[0].check().run()
                    assert not view.exception and not view.error
                    assert "1/7" in view.expander[1].label
                    view.run()
                    assert writes == [b"done=true"]
                    view.checkbox[0].uncheck().run()
                    assert "0/7" in view.expander[1].label
                    assert writes == [b"done=true", b"done=false"]
        finally:
            server.should_exit = True
            worker.join(10)
