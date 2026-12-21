# CareerPilot AI
**Autonomous Career & Internship Intelligence Platform**

Students often have a resume, a folder of job descriptions and a study plan that never changes with interview feedback. CareerPilot connects those inputs. Compare a resume with a target, inspect the gaps, practice a question and turn the result into a schedule you can actually follow.

## Run on Windows
This checkout has a Python 3.12 environment. From PowerShell in the project root run

```powershell
.\start_all.bat
```

Open [CareerPilot](http://127.0.0.1:8501), register with an email and a password of at least ten characters including letters and a number or symbol. The [API docs](http://127.0.0.1:8000/docs) and [readiness check](http://127.0.0.1:8000/health) are served separately. Close both terminals with Ctrl+C. If the ports are occupied, change the Uvicorn port and BACKEND_API_URL together, or pass a different Streamlit server port.

For a **fresh checkout**, install [uv](https://docs.astral.sh/uv/) and run `setup.bat` before starting. Setup creates one environment, copies the example only when .env is absent, installs CPU dependencies, migrates the configured database and downloads MiniLM. Review your selected database before running setup. Equivalent commands for a new directory follow.

```powershell
uv venv --python 3.12 .venv
uv pip install --torch-backend cpu -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
.venv\Scripts\python -m alembic upgrade head
.venv\Scripts\python scripts\download_model.py
.venv\Scripts\python -m uvicorn backend.main:app --no-access-log
# Second terminal
.venv\Scripts\python -m streamlit run frontend/app.py --server.address 127.0.0.1
```

**Demo mode** uses local SQLite under .storage and an ephemeral signing key if none is supplied. Sessions then expire on API restart. Windows start_backend.bat selects demo when .env is absent. The application itself defaults to production and rejects SQLite there. Each demo listing is fictional. No accounts, email, applications or cloud resources are created externally.

## Five-minute demo
1. Run `.venv\Scripts\python -m scripts.sample`. Upload [.storage/sample.docx](.storage/sample.docx) under Resume analyzer. The generated file is fictional and ignored by Git.
2. In Job discovery load demo listings or paste a job with a source URL. Select a resume to rank opportunities. Save one and inspect the original requirements in Job matching.
3. In Agent activity start Resume Intelligence with the backend internship. Refresh to inspect tool durations and recommendations. Mark a task in Learning roadmap. In Internship Discovery approve a ranked job to create a local tracking record.
4. Start Interview Preparation. Open the named session in Mock interview, answer all three questions and resume the workflow in Agent activity. Use the PDF download buttons in Resume analyzer, Job matching and Mock interview to save your reports.
5. Ask Career assistant about your Python projects and inspect the cited chunks. Add study guides under Profile & settings. Review application deadlines and progress on the dashboard.

## System architecture
```mermaid
flowchart LR
 UI[Streamlit and Plotly] -->|HTTPX and JWT| API[FastAPI]
 API --> DB[(MySQL)]
 API --> G[LangGraph supervisor]
 G --> ML[TF-IDF and MiniLM]
 G --> R[LangChain retrieval]
 R --> V[(Chroma)]
 G --> L[Gemini or OpenAI]
 G --> DB
```
Python throughout. SQLAlchemy and Alembic manage SQL data. Pydantic validates inputs. Scikit-learn, NumPy and Sentence Transformers compute fit. Streamlit uses Pandas to prepare chart data. See [design](docs/ARCHITECTURE.md), [agent behavior](docs/AGENT_WORKFLOWS.md) and [API](docs/API_GUIDE.md).

## Agent workflows
```mermaid
flowchart TD
 A[Resume] --> B[Match] --> C[Skill gap] --> D[Roadmap] --> E[Summary]
 F[Discovery] --> G[Ranking] --> H{User review} -->|Accept| I[Tracker]
 H -->|Decline| X[Stop]
 B --> J[Interview] --> K[Evaluation] --> D
 D -->|Improvement| J
 K --> E
 S[Assistant] --> T[Specialist] --> R[Retrieval] --> U[Cited response]
```

## Database ER diagram
```mermaid
erDiagram
 users ||--|| profiles : owns
 users ||--o{ documents : uploads
 documents ||--o| resumes : contains
 documents ||--o| jobs : describes
 resumes ||--o{ job_matches : scores
 jobs ||--o{ job_matches : targets
 users ||--o{ applications : tracks
 users ||--o{ interviews : practices
 users ||--o{ learning_roadmaps : plans
 users ||--o{ agent_executions : starts
 agent_executions ||--o{ agent_execution_events : records
```
[Full ER diagram with fields and relationships](docs/DATABASE.md)

## Configuration and production setup
Copy [.env.example](.env.example) to .env. Set APP_ENV=production, supply a random JWT_SECRET_KEY of at least 32 characters and provision an empty MySQL database. Set MYSQL_HOST, MYSQL_PORT, MYSQL_DATABASE, MYSQL_USER and MYSQL_PASSWORD or a mysql+pymysql DATABASE_URL. Run Alembic before starting. See [deployment](docs/DEPLOYMENT.md) for TLS, persistence, secrets, Docker Compose, Render and Streamlit Community Cloud. For a free public demo without a database or provider key, build [Dockerfile.app](Dockerfile.app): it serves the API on loopback and Streamlit on the platform port in demo mode, and render.yaml and railway.json already target it. On Windows, `scripts/serve_public.ps1` publishes the same demo temporarily through a cloudflared quick tunnel.

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/SAIROOPESH1/careerpilot-ai)

Render reads [render.yaml](render.yaml): one free Docker web service from [Dockerfile.app](Dockerfile.app) in demo mode, with a generated JWT secret and no database, disk or provider key to configure. The free instance sleeps after idle traffic, so allow a cold start. Vercel is not suitable: its functions cap the bundle below torch alone and Streamlit needs a long-lived WebSocket server. Streamlit Community Cloud cannot run the FastAPI backend, so it would need BACKEND_API_URL pointing at a separately hosted API.

Gemini is the default provider. Configure both GEMINI_API_KEY and GEMINI_MODEL or use LLM_PROVIDER=openai and the equivalent OPENAI_* values. The API checks the configured model with its provider. Missing configuration, unavailable models and invalid outputs use labeled [Local] guidance. Set LLM_PROVIDER=offline to avoid generation requests. Never place provider secrets in Streamlit Cloud. Review [security](docs/SECURITY.md) before uploading personal data.

## Testing
Run `run_tests.bat`, then `.venv\Scripts\python -m ml.evaluation` and `.venv\Scripts\python -m scripts.check_vectors` in demo mode. See [test evidence](docs/TESTING.md) and [development ledger](docs/PROJECT_PROGRESS.md).

## Screenshots
No browser captures are bundled. For portfolio screenshots, use only the fictional sample and capture the dashboard after completing a task, the comparison breakdown, and the paused review in Agent activity.

## Limitations and next work
- Job sources are manual and demo. A permitted job feed is future work. There is no submission or email integration.
- Text extraction requires selectable text. Scores are heuristics, never ATS verdicts or hiring probabilities. Keyword rubrics cannot grade executable code. Voice interviews and OCR are future work.
- Local retrieval and scoring work without a provider. Generative quality requires live provider evaluation. The six-query fixture is a smoke test.
- Single API process, bounded lists, local rate limiter and embedded Chroma suit a small demo. Before multi-tenant launch add a durable worker queue, shared quotas, parser sandbox, retention monitoring and a production security review.

[Interview notes](docs/INTERVIEW_PREPARATION.md) · [Error log](docs/ERROR_LOG.md) · [Continuation](docs/RESUME_CONTINUATION.md)
