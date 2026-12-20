# Verification

Use the virtual environment from the project root. Set APP_ENV=demo for scripts importing application configuration if there is no .env. The tests override the database with a temporary directory and disable paid calls. No user database is reset.

```powershell
$env:APP_ENV="demo"
.venv\Scripts\python -m pytest -q
.venv\Scripts\ruff check .
.venv\Scripts\python -m alembic check
.venv\Scripts\python -m scripts.check_vectors
.venv\Scripts\python -m scripts.smoke
.venv\Scripts\python -m ml.evaluation
```

## Coverage
- Authentication, validation, expiry, revocation, deleted-account id reuse and foreign record access.
- DOCX and PDF extraction, malformed files, file limits, normalized skill aliases, weighted preferences, ranking, duplicates, recommendations, account isolation and deletion.
- All five workflows, specialist routing, step budget, user review, decline, repeated approval, interview pauses, deliberately failed step and resume.
- Mocked Gemini SSE and OpenAI JSON, prompt boundary and redaction, invalid provider responses, API error handling and throttling.
- Streamlit AppTest with a temporary Uvicorn server uses HTTPX against real routes. It exercises the landing page, registration, dashboard and rendering of protected modules. This is a component-level UI test. No browser screenshot or pixel-level visual comparison was performed.

## Real model checks
The vector check uses isolated storage to index two owners with identical text, filter by owner, retrieve and delete both. The API smoke test migrates a fresh SQLite database and uses a generated DOCX with Python, SQL and Git. The backend internship ranked first at 57.0. A career assistant workflow retrieved the resume and account deletion cleared Chroma. These checks require the local MiniLM weights.

## Ranking fixture
data/demo/evaluation.json contains six original synthetic queries. Each row stores a query, three candidate descriptions and the zero-based index of the intended match. Ties keep input order. Top-1 is the fraction where the labeled match ranks first. MRR averages 1 / rank. The fixture has easy negatives and frequent lexical ties.

Method | Top-1 | MRR | Labeled ranks
---|---|---|---
Pairwise TF-IDF | 2/6 | 0.611 | 1, 2, 3, 1, 2, 3
MiniLM cosine | 6/6 | 1.000 | 1, 1, 1, 1, 1, 1
Combined | 6/6 | 1.000 | 1, 1, 1, 1, 1, 1

These are observed smoke results on hand-written data. They do not measure production accuracy. No model training, external hiring data or real applicant outcomes were used.

## Outstanding verification
Run the CI migration job against MySQL, verify Render disk permissions, build both images, test Streamlit Cloud routing, and opt into a small live provider request only after reviewing privacy and pricing. Full dependency versions for Windows are in windows-lock.txt. See PROJECT_PROGRESS.md for the latest local run.
