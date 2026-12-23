# Deployment playbook

## Local setup
Use setup.bat then start_all.bat. start_backend.bat migrates before starting Uvicorn. start_frontend.bat starts Streamlit. Run run_tests.bat from a separate terminal. Use Python 3.12 and the same environment for both processes. The Windows environment measured 1,542,097,798 bytes, about 1.44 GiB. Allow extra space for the Python runtime, MiniLM weights (roughly 90 MB), uv cache, uploaded text and Chroma. Docker builds require additional storage.

## Production API
1. Provision a MySQL 8 database with utf8mb4, private connectivity and encrypted backups. Create a dedicated schema and credentials. Give migration credentials DDL privileges only on that schema. Use an application user limited to SELECT, INSERT, UPDATE and DELETE after migration if deploying separately.
2. In the backend secret manager set APP_ENV=production. Set JWT_SECRET_KEY using a securely generated secret such as the output of `python -c "import secrets; print(secrets.token_urlsafe(48))"`. Use JWT_ALGORITHM=HS256. Set ACCESS_TOKEN_EXPIRE_MINUTES to the desired lifetime.
3. Set DATABASE_URL to a mysql+pymysql SQLAlchemy URL with percent-encoded credentials. For external hosts use the provider CA, for example `mysql+pymysql://USER:PASSWORD@HOST:3306/careerpilot?charset=utf8mb4&ssl_ca=/etc/secrets/mysql-ca.pem&ssl_verify_cert=true&ssl_verify_identity=true`. Validate TLS against your provider. Alternatively use MYSQL_HOST, MYSQL_PORT, MYSQL_DATABASE, MYSQL_USER and MYSQL_PASSWORD on a private local network. DATABASE_URL wins.
4. Mount persistent writable storage at CHROMA_PERSIST_DIRECTORY and give each environment a distinct directory. Keep one process per embedded Chroma directory. Original files are discarded after extraction. Keep SQL and vectors backed up together and test restores.
5. Use `uv pip install --system --torch-backend cpu -r requirements-backend.txt` inside a clean container. Run `python scripts/download_model.py` during build. Default EMBEDDING_MODEL is sentence-transformers/all-MiniLM-L6-v2. Keep HF_HOME readable at runtime. Set EMBEDDING_MODEL empty to disable semantic retrieval. Avoid switching models on populated data until the store is reindexed.
6. Run `alembic upgrade head` then `uvicorn backend.main:app --host 0.0.0.0 --port 8000 --no-access-log`. Terminate TLS at the ingress, cap request bodies and enforce shared quotas. Check GET /health for ready and mysql. Review docs/SECURITY.md before exposing the service.

## Generation
For Gemini obtain your own key from [Google AI Studio](https://aistudio.google.com/apikey) and choose an identifier from [available models](https://ai.google.dev/api/models) that supports generateContent and structured JSON. Use the bare model id without the models/ prefix. Set LLM_PROVIDER=gemini, GEMINI_API_KEY and GEMINI_MODEL. For OpenAI use [API keys](https://platform.openai.com/api-keys), [model discovery](https://platform.openai.com/docs/api-reference/models/list) and a chat-completions model with JSON mode. Set LLM_PROVIDER=openai, OPENAI_API_KEY and OPENAI_MODEL. Verification is lazy and cached on success. Configure LLM_TIMEOUT_SECONDS, MAX_AGENT_STEPS and WORKFLOW_TIMEOUT_SECONDS for each environment. A 429 immediately falls back. Provider calls can incur usage fees. Never include API keys in URLs, committed files or frontend secrets.

## Docker Compose
Set MYSQL_PASSWORD and JWT_SECRET_KEY in a local .env copied from the example. Use distinct random values. Run `docker compose config --quiet` then `docker compose up --build`. Compose forces production MySQL, uses named volumes and exposes ports only on loopback. It overrides DATABASE_URL. Stop via `docker compose down` without removing volumes. Inspect image user permissions before adopting an existing disk.

## Render and Streamlit Community Cloud
After separate authorization to publish, review render.yaml, select a Docker web service and attach a [persistent disk](https://render.com/docs/disks) at /app/.storage writable by UID 10001. Set DATABASE_URL, secrets and optional provider settings. Review the plan before provisioning. Render injects PORT. The backend image runs migrations and Uvicorn. Keep one replica. Use the external HTTPS URL for BACKEND_API_URL.

For [Streamlit Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies) choose frontend/app.py and Python 3.12. The nearby frontend/requirements.txt points to the frontend-only dependencies. Set BACKEND_API_URL as a top-level secret and verify the app can reach the API. No document or database persistence depends on the frontend filesystem.

## Single-container free deployment
Dockerfile.app builds one image that runs the API on loopback and Streamlit on the platform port. It defaults to APP_ENV=demo, so it needs no MySQL server, no provider key and no persistent disk. Demo accounts, vectors and uploads live in SQLite under /app/.storage and reset when the instance restarts. scripts/run_app.sh runs the migrations, waits for GET /health, then starts Streamlit and forwards termination.

Any Docker host can run it. The optional Render demo uses render.demo.yaml and Railway uses railway.json, targeting Dockerfile.app. The default render.yaml now deploys the separate production-mode API. See RENDER_DEPLOYMENT.md for the external MySQL requirement and free-tier limitations. Set PORT when the host requires a specific port, JWT_SECRET_KEY to keep sessions valid across restarts, LLM_PROVIDER=gemini with GEMINI_API_KEY and GEMINI_MODEL for live generation, and APP_ENV=production with MySQL settings to use the production profile instead.

Free plans sleep after idle traffic and cap memory. Measured resident memory on Windows was about 210 MB for Uvicorn and 80 MB for Streamlit before the first embedding request; the MiniLM weights add roughly 90 MB, so a 512 MB plan is tight and 1 GB or more is safer. Allow a cold start of up to a minute. Hugging Face Spaces offers the largest free memory: choose the Docker SDK, set app_port 7860 and push this repository.

For a temporary public link from Windows, run `powershell -ExecutionPolicy Bypass -File scripts/serve_public.ps1`. It migrates a separate SQLite file under .storage, starts the API on loopback and Streamlit on port 7860, downloads cloudflared into .storage/tools when absent, prints the trycloudflare.com address and stops every process on Ctrl+C. Pass -ApiPort, -UiPort or -NoTunnel to change ports or skip the tunnel. It stops when the window, process or machine stops, so treat it as a demo, not hosting.

Hosting, persistent disks, managed MySQL, traffic and generation may incur charges. Check the selected plan before enabling resources. No paid resource has been provisioned.
