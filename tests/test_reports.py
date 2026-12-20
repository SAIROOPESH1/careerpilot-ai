from io import BytesIO

from pypdf import PdfReader

from agents.resume_agent import analyze
from frontend.reports import build_pdf
from ml.matching import compare


def read(kind, data):
    raw = build_pdf(kind, data)
    assert raw.startswith(b"%PDF-")
    return [p.extract_text() for p in PdfReader(BytesIO(raw), strict=True).pages]


def test_analysis_pdf_escapes_markup():
    result = analyze(
        "Projects\n- Built <parser> & tools in Python", "Intern", "Python and SQL"
    )
    result["advice"] = result["bullet"]
    (page,) = read("analysis", result)
    assert "Built <parser> & tools" in page
    assert "SQL" in page and "Completeness" in page


def test_fallback_comparison_pdf():
    (page,) = read("comparison", compare("Python", "Python and SQL"))
    assert "SQL" in page and "N/A" in page and "Score weights" in page


def test_long_interview_pdf():
    question = dict(
        prompt="Compare the numbers.",
        answer="if a < b:\n    return a\n" * 150 + "Final line",
        feedback=dict(
            score=75, rubric=["return"], missing=[], feedback="Review edge cases."
        ),
    )
    pages = read(
        "interview",
        dict(
            score=75,
            role="Engineer",
            level="Intermediate",
            category="Coding",
            questions=[question],
        ),
    )
    assert len(pages) > 1
    assert "if a < b:" in pages[0] and "Final line" in "".join(pages)
    assert "Review edge cases." in pages[-1]
    assert all(f"Page {i}" in page for i, page in enumerate(pages, 1))
