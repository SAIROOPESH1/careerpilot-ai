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
