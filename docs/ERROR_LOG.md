# Development issues

Issue | Diagnosis and resolution | Verification
---|---|---
Missing Python interpreter | Windows alias was inaccessible. uv installed a managed Python 3.12.13 environment | Python version, imports and pytest
Git metadata permissions | Sandbox protected .git. Used authorized local Git operations | Local log, no remote push
Dependency cache | Sandbox denied uv interpreter cache persistence. Reran dependency check with authorized cache access | All 152 packages compatible
Cross-drive hardlinks | uv cache and workspace on different drives. uv copied packages instead | Installation complete, CPU torch installed
Slow embedding startup | Transformer optional metadata probes tried reaching the network despite local files | Separate snapshot download and offline inference. Real vector and API smoke passed
UI script lookup | AppTest resolved the relative script under tests | Changed to absolute path. AppTest passed against Uvicorn
Token reuse risk | Demo SQLite could recycle a deleted account id | Bound JWT to account hash, regression test passed
Regression helper | Inline lint comment swallowed the good helper import, which caused three NameErrors. Importing the fixture also shadowed its name | Moved reusable fixtures to conftest.py and reran tests
Ranking overhead | Searching wrote transient records and repeatedly encoded the resume | Joined listing query, batched vectors and read-only ranking. Real API smoke passed

Outstanding environment dependencies include a live MySQL server, Docker engine, provider credentials and remote hosting access. The application does not require them for the local offline demo.

## Local demo follow-up
- A fixed three-line resume excerpt included subsequent headings. The parser now splits nonempty sections at heading boundaries. Workflow analysis now uses the selected job description. Case-insensitive merging removes duplicate skills.
- Offline chat and performance summaries rendered raw Python collections. Responses now use readable text and source names. Existing historical records were preserved. A lexical retrieval test initially asked for a citation with no shared terms. The fixture query now explicitly mentions Python. Live semantic retrieval was checked independently.
- Narrow dashboard cards truncated labels. Controls and metrics now wrap. Download buttons preserve the current report.
- Checking a roadmap task returned a stale plan object on reruns and repeated writes until HTTP 429. The selector now stores an ID and an on-change callback writes only once. The normal quota recovered without disabling throttling. Verified the request count in Streamlit AppTest and both directions in the live browser.
- A Windows socket reset was logged once during browser disconnection. No repeat occurred during the remaining checks. The Streamlit server remained healthy.
