from io import BytesIO
import pytest
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject
from rag.document_loader import extract
from test_flows import pair as paired, workflow  # noqa: F401,good
from agents.supervisor import route

from agents import supervisor


def test_pdf():
    pdf = PdfWriter()
    page = pdf.add_blank_page(width=300, height=300)
    font = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        }
    )
    page[NameObject("/Resources")] = DictionaryObject(
        {NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})}
    )
    content = DecodedStreamObject()
    content.set_data(b"BT /F1 12 Tf 10 120 Td (Python and SQL) Tj ET")
    page[NameObject("/Contents")] = content
    buf = BytesIO()
    pdf.write(buf)
    assert extract("sample.pdf", buf.getvalue()).strip() == "Python and SQL"


@pytest.mark.parametrize(
    "message,expected",
    [
        ("upcoming deadlines", "Applications"),
        ("my resume", "Resume context"),
        ("job search", "Openings"),
        ("interview tips", "Practice"),
    ],
)
def test_routes(message, expected):
    assert route("Career Assistant", message) == [expected, "Retrieval", "Assistant"]


def test_failure_recovery(user, paired, monkeypatch):
    original = supervisor.execute

    def fail(stage, *args):
        if stage == "Matching":
            raise ValueError
        return original(stage, *args)

    monkeypatch.setattr(supervisor, "execute", fail)
    r = workflow(user, "Resume Intelligence", **paired)
    assert r["status"] == "failed"
    monkeypatch.setattr(supervisor, "execute", original)
    good(user.post("/workflows/1/resume"))
    r = good(user.get("/workflows/1"))
    assert (
        r["status"] == "completed"
        and sum(e["agent"] == "Resume" for e in r["events"]) == 1
    )


def test_decline(user, paired):
    r = workflow(user, "Internship Discovery", **paired)
    good(user.post("/approvals/" + str(r["results"]["approval_id"]), json={}))
    assert not good(user.get("/applications"))
    assert good(user.get("/workflows/1"))["status"] == "declined"


def test_manual(user):
    body = dict(
        company="Demo",
        title="Engineer",
        description="Python, SQL",
        link="https://example.org",
    )
    a = good(user.post("/jobs", json=body))
    assert good(user.post("/jobs", json=body))["id"] == a["id"]
    good(user.post("/jobs/1/save"))
    assert good(user.get("/jobs?skill=SQL"))[0]["saved"]
    assert not good(user.get("/jobs?skill=React"))
