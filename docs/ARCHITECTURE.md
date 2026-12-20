# Architecture

Streamlit reruns each view on interactions. User-specific values, including the bearer token, live in session state. Only the HTTP client is cached across sessions. Each request supplies its own headers. The UI never connects directly to SQL, Chroma or model providers. Navigation is gated for convenience. FastAPI enforces ownership independently.

```mermaid
sequenceDiagram
 participant UI as Streamlit
 participant API as FastAPI
 participant SQL as MySQL
 participant G as LangGraph
 participant V as Chroma
 UI->>API: POST /workflows
 API->>SQL: Validate ownership and insert execution
 API-->>UI: 202 with run ID
 API->>G: Background task
 G->>SQL: Read next step and user scope
 opt Document search
 G->>V: Filter by owner and optional kind
 V-->>G: Chunk references
 G->>SQL: Resolve owned text
 end
 G->>SQL: Commit results, checkpoint and event
 UI->>API: GET /workflows/{key}
 API-->>UI: Status and observable results
```

## Layout
- frontend/app.py registers 13 pages. studio.py groups resume and role tools. workspace.py groups progress, preparation and account views. ui.py shares chart and HTTP helpers. These modules avoid 13 near-identical entry scripts.
- backend/main.py installs middleware and routes. auth.py implements identity. career.py and activity.py separate feature transactions from longer workflows. db.py, models.py, schemas.py and config.py hold persistence and boundaries.
- agents/supervisor.py builds the conditional graph. Related specialists share modules. Discovery, ranking and tracking live in job_agent.py. Skill gaps and scheduling share roadmap_agent.py. Interview questions and scoring share interview_agent.py.
- ml/matching.py normalizes terms, extracts aliases and computes lexical, semantic and weighted skill scores. Text chunks are encoded in CPU batches. The ranking service encodes the resume once per batch.
- rag/document_loader.py validates files. retrieval.py chunks text and searches only the latest 60 owned documents. Vectors are generated lazily. Chroma stores metadata and embeddings. Cited text is resolved against SQL again. Without embeddings the fallback compares character n-grams.
- backend/llm.py uses a LangChain prompt template, HTTPX adapters, Pydantic output validation, a token cap and limited retry. Gemini streaming is buffered until validation. The UI receives completed, validated messages.
- migrations, scripts, tests, data/demo and docs contain schema evolution, utilities, verification, labeled examples and reference material.

## Consistency
SQL writes per agent and event commit together. Chroma is a separate store and cannot share this transaction. Index operations are idempotent within a model namespace. Back up SQL and vectors together. Changing embedding models requires reindexing. For a large deployment move indexing to a transactional outbox and run a reconciliation job.
