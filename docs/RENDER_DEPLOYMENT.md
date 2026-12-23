# Render backend deployment

The API is FastAPI, exported as backend.main:app. backend contains routes, authentication, settings and SQLAlchemy models. agents contains the registered LangGraph workflows. rag handles document extraction and retrieval. ml supplies matching. migrations contains Alembic migrations. frontend is the separate Streamlit application.

## Free hosting profile
render.yaml deploys only the API. render.demo.yaml preserves the earlier combined disposable demo. requirements.txt remains the full development installation. requirements-render.txt is the API dependency file for the constrained host. The existing full backend dependency file and Docker image preserve MiniLM and Chroma support.

The free profile explicitly disables local embeddings with EMBEDDING_MODEL empty. Retrieval uses the existing SQL-backed TF-IDF path. Gemini generation and agent workflows remain available. This changes semantic matching quality. All durable records and extracted document text must reside in external MySQL. No persistent local files or SQLite are used in production. Render free instances cannot attach disks and have 512 MB RAM. Capacity under real traffic has not been measured. This is a preview configuration, not a production availability guarantee.

## Exact Render values
Create a Web Service from SAIROOPESH1/careerpilot-ai, branch main.
- Root directory left blank
- Runtime Python
- Instance Free
- Build command pip install -r requirements-render.txt
- Start command alembic upgrade head && uvicorn backend.main:app --host 0.0.0.0 --port $PORT --workers 1 --no-access-log
- Health check /health
- Python version 3.12.12
- APP_ENV production
- EMBEDDING_MODEL empty
- LLM_PROVIDER gemini
- OMP_NUM_THREADS and OPENBLAS_NUM_THREADS both 1

The Blueprint supplies these values automatically. Do not set a pre-deploy command for the free service. Migration runs before the API starts. The existing /health returns 503 when the database or schema is unavailable.

In Render's environment settings supply DATABASE_URL, a stable random JWT_SECRET_KEY of at least 32 characters, GEMINI_API_KEY and GEMINI_MODEL. Blueprint generates the JWT secret. Choose a Gemini model available to your account with generateContent and structured JSON support. No key belongs in Git or Streamlit. /health reporting Gemini means configured, not a successful live provider verification.

DATABASE_URL must use mysql+pymysql with percent-encoded credentials and utf8mb4. For external MySQL require provider-verified TLS, for example ssl_ca=/etc/secrets/mysql-ca.pem&ssl_verify_cert=true&ssl_verify_identity=true in the query string. Upload the provider CA as a Render secret file. Use a dedicated schema-scoped database account, restrict access to Render's documented outbound IPs, and configure backups with the database host. MySQL provisioning requires a separately available database. No free MySQL host or credentials are supplied by this repository. Never point integration tests at that database.

## Streamlit connection
In the deployed Streamlit app choose Settings, Secrets and set the top-level value below, substituting the actual successful Render address.

BACKEND_API_URL = "https://YOUR-SERVICE.onrender.com"

Save and restart the app. Streamlit exposes top-level secrets as environment variables, which frontend/ui.py already reads. Only local development falls back to loopback. All HTTP requests originate from the Streamlit server, so browser CORS configuration is unnecessary for this architecture. No real deployed URL was available during this repository preparation.

## Verification and operating limits
After deployment verify /health returns ready, production and mysql. Register a disposable account, sign in, upload a synthetic PDF and DOCX, exercise matching, plans, interviews, tracking, chat and workflows, then download the PDF reports. Check provider metadata for successful Gemini generation because offline fallback alone does not prove a live provider call. Restart the service and confirm saved records survive. Confirm a second account cannot access the first account's documents or child records.

Local tests use isolated temporary databases and mocked provider responses. Run .venv\Scripts\python -m pytest -q, Ruff checks and Alembic checks. A local pass does not prove external MySQL connectivity, TLS configuration, Render memory capacity or Gemini account quota.

Render may sleep and restart the free service. In-process background workflows can be interrupted. Resume or retry interrupted workflows explicitly. Public production still needs centralized quotas, verified account recovery, isolated document parsing and operational monitoring as described in SECURITY.md. Do not purchase a paid service automatically.

References
- https://render.com/docs/free
- https://render.com/docs/disks
- https://render.com/docs/deploy-fastapi

The existing frontend is https://careerpilot-ai-d3sxqzjycxakfze4cdhyan.streamlit.app/. Update its BACKEND_API_URL only after the Render API health check succeeds.
