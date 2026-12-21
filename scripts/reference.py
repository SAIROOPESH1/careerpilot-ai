"""Regenerate database and endpoint references from application definitions."""

from pathlib import Path

from sqlalchemy.dialects.mysql import dialect
from sqlalchemy.schema import CreateTable

from backend.main import app
from backend.models import Base

lines = [
    "# Database",
    "",
    "Use MySQL 8.4 with InnoDB and utf8mb4. Production requires a mysql+pymysql URL or MYSQL_* credentials. A fresh database needs `python -m alembic upgrade head`. Apply migrations once per release and back up before downgrade. Tests rebuild private temporary SQLite tables. All timestamps are UTC.",
    "",
    "## Ownership",
    "",
    "An account owns its records directly or through a parent foreign key. Child rows use ON DELETE CASCADE. The skills vocabulary is shared. Passwords are hashed and user tokens are invalidated by a version change. Document text lives in SQL. Chroma keeps embeddings and references only.",
    "",
    "\u0060\u0060\u0060mermaid",
    "erDiagram",
]
for table in Base.metadata.sorted_tables:
    str(CreateTable(table).compile(dialect=dialect()))
    lines.append("    " + table.name + " {")
    for col in table.c:
        lines.append(
            "        "
            + col.type.__class__.__name__
            + " "
            + col.name
            + (" PK" if col.primary_key else " FK" if col.foreign_keys else "")
        )
    lines.append("    }")
    for key in sorted(table.foreign_keys, key=lambda fk: fk.parent.name):
        lines.append(
            "    "
            + key.column.table.name
            + " ||--"
            + ("o|" if table.name in ("profiles", "interview_responses") else "o{")
            + " "
            + table.name
            + " : "
            + key.parent.name
        )
Path("docs/DATABASE.md").write_text(
    "\n".join(lines + ["\u0060\u0060\u0060", ""]), encoding="utf8"
)
spec = app.openapi()
rows = [
    "# REST guide",
    "",
    "Use http://127.0.0.1:8000/docs for interactive request schemas. Register with email and password, log in with the same JSON and use the access_token as a Bearer token. Swagger Authorize takes the token alone. Session expiry or logout returns 401. Validation returns 422, missing or foreign records 404, conflicts 409 and throttling 429.",
    "",
    "Upload a multipart file named file. POST /workflows returns 202 and an id. Poll GET /workflows/{key}. For review, post the chosen job id in selection to /approvals/{key} or send null to decline. Finish each interview question before resuming a workflow. Application dates use YYYY-MM-DD. List applications with offset and limit up to 250.",
    "",
    "Method | Route | Authentication | Operation",
    "---|---|---|---",
]
for path, methods in spec["paths"].items():
    for verb, op in methods.items():
        rows.append(
            f"{verb.upper()} | `{path}` | {'Bearer' if op.get('security') else 'Public'} | {op['summary']}"
        )
Path("docs/API_GUIDE.md").write_text("\n".join(rows) + "\n", encoding="utf8")
