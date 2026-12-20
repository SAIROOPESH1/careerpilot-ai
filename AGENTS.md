# CareerPilot development

Use Python 3.12 and the single .venv. Keep production on MySQL. The demo database is private local state, never a test fixture. Keep SQL, provider keys and embedding code out of the frontend. All user resources require server-side ownership checks, including child objects and vector metadata. Restrict agent actions to registered tools. Never send mail or apply for jobs.

Run `.venv\Scripts\python -m pytest -q`, Ruff and Alembic checks after changes. For CPU model work run scripts.smoke and ml.evaluation in demo mode. Regenerate ER and route references with scripts.reference. Record outcomes, remaining blockers and next task in docs/PROJECT_PROGRESS.md. Use local commits only unless publishing is authorized.
