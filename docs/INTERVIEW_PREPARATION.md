# Presenting CareerPilot AI

## A 90-second walkthrough
Start with a fictional resume. Explain why a single similarity number is hard to act on. Open a backend internship and compare the three score components. Point out a missing prerequisite. Run Resume Intelligence, open its plan and check one task. Launch Internship Discovery, pause at review, accept one result and show that only a local tracker entry was created. End with an assistant answer and open the source chunk. Mention whether generation is local or provider-backed.

## Architecture choices
Streamlit keeps the UI in Python. FastAPI isolates authentication, model access and database transactions behind an independently testable interface. SQLAlchemy supports the MySQL production schema and temporary SQLite tests. Chroma accelerates approximate retrieval without requiring a second server. Embedded storage simplifies setup but restricts scaling. LangGraph expresses conditional, resumable work. It is useful because interview answers and user review can take hours.

## Questions to rehearse

**Why combine lexical and semantic scores?**
Exact terminology like SQL carries signal. MiniLM can recognize paraphrases without an exact token match. Neither proves competence. Explicit coverage gives required skills double the weight of preferred ones. The weighted score is 45% skills, 30% nonnegative embedding cosine and 25% TF-IDF cosine. Missing components are excluded and the weights renormalized. Never present it as a hiring probability.

**What did you train?**
No classifier was trained. TF-IDF is fitted to each document pair and a pretrained encoder runs on the CPU. Per-pair IDF is cheap but less consistent across jobs. A larger product could use a versioned corpus vocabulary and evaluate retrieval with blinded human judgments.

**How did you measure quality?**
Each synthetic query has three candidates and one intended match. Report top-1 and mean reciprocal rank, including ties. The tiny fixture checks behavior. It is too small and too easy for a generalization claim. Expand it with ambiguous negatives, multiple acceptable answers and annotations from different reviewers.

**How does RAG differ from a generic chat prompt?**
The current user and optional material type constrain retrieval. Chroma returns chunk references. SQL ownership checks gate source resolution. Recent messages, profile context and excerpts form a bounded prompt. The UI lists retrieved sources. Relevance does not guarantee that every generated sentence is supported.

**Why a supervisor instead of autonomous model tool selection?**
A deterministic route is testable and bounded. The supervisor dispatches specialized tools conditionally. The model handles natural language, while the server controls identities, approvals and writes. A language model never receives credentials or arbitrary code execution.

**What happens if a run crashes?**
Each successful stage records its outputs, remaining route and event in one SQL transaction. Resume picks up the next committed step. A provider call might be repeated after a crash. External actions would require durable idempotency keys before enabling them.

**How do you prevent cross-account leaks?**
Authentication derives identity from an expiring signed token. Queries include owner checks or a parent join. Retrieval applies metadata scope and rechecks ownership. Tests use two accounts and also verify revocation, tampering boundaries and deletion. A security review would still be required before public use.

**What was difficult?**
The offline model loader attempted optional metadata lookups. A separate download step and offline runtime removed the cold-start network dependency. A UI integration test also needed an absolute entry path. A more subtle issue came from SQLite reusing ids after account deletion. Tokens now include an account-specific binding and tests cover the case.

**What would you change next?**
Benchmark larger realistic resumes, replace keyword grading with calibrated human-reviewed rubrics, add a permitted job feed, harden parsing in a sandbox and separate the worker process from the API. Only discuss features you can explain and reproduce.
