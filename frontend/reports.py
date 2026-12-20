"""Build a private, in-memory PDF for a single report download."""

from datetime import date
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

import reportlab
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    CondPageBreak,
    Paragraph,
    SimpleDocTemplate,
    Table,
    TableStyle,
)

FONTS = Path(reportlab.__file__).parent / "fonts"
pdfmetrics.registerFont(TTFont("Pilot", str(FONTS / "Vera.ttf")))
pdfmetrics.registerFont(TTFont("PilotBold", str(FONTS / "VeraBd.ttf")))

NAVY = HexColor("#16254B")
BLUE = HexColor("#4549BE")
GRAY = HexColor("#516180")
PALE = HexColor("#EEF1FF")
BODY = ParagraphStyle(
    "body", fontName="Pilot", fontSize=10, leading=15, textColor=NAVY, spaceAfter=5
)
HEADING = ParagraphStyle(
    "heading",
    parent=BODY,
    fontName="PilotBold",
    fontSize=12,
    leading=16,
    textColor=BLUE,
    spaceBefore=10,
)
TITLE = ParagraphStyle(
    "title", parent=HEADING, fontSize=24, leading=30, textColor=NAVY, spaceBefore=0
)
NOTE = ParagraphStyle(
    "note", parent=BODY, fontSize=9, leading=13, textColor=GRAY, spaceAfter=13
)


def _page(canvas, doc):
    width, height = A4
    left, right = doc.leftMargin + 6, width - doc.rightMargin - 6
    canvas.saveState()
    canvas.setFillColor(BLUE)
    canvas.setFont("PilotBold", 10)
    canvas.drawString(left, height - 44, "CAREERPILOT AI")
    canvas.setFillColor(GRAY)
    canvas.setFont("Pilot", 9)
    canvas.drawRightString(right, height - 44, date.today().strftime("%d %b %Y"))
    canvas.setStrokeColor(HexColor("#CDD5EB"))
    canvas.line(left, height - 56, right, height - 56)
    canvas.line(left, 48, right, 48)
    canvas.drawString(left, 31, doc.title)
    canvas.drawRightString(right, 31, f"Page {doc.page}")
    canvas.restoreState()


def _text(value, style=BODY):
    # Keep resume content, code snippets and model output out of ReportLab markup.
    clean = str(value).translate(str.maketrans("–—‑", "---")).expandtabs(4)
    lines = []
    for line in clean.splitlines():
        indent = len(line) - len(line.lstrip(" "))
        lines.append("&#160;" * indent + escape(line[indent:]))
    return Paragraph("<br/>".join(lines), style)


def _metrics(items, width):
    table = Table(
        [list(items), list(items.values())],
        colWidths=[width / len(items)] * len(items),
        spaceAfter=7,
    )
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), PALE),
                ("FONT", (0, 0), (-1, 0), "Pilot", 9),
                ("FONT", (0, 1), (-1, 1), "PilotBold", 16),
                ("TEXTCOLOR", (0, 0), (-1, 0), GRAY),
                ("TEXTCOLOR", (0, 1), (-1, 1), NAVY),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("TOPPADDING", (0, 0), (-1, 0), 11),
                ("TOPPADDING", (0, 1), (-1, 1), 9),
                ("BOTTOMPADDING", (0, 1), (-1, 1), 12),
            ]
        )
    )
    return table


def _percent(value):
    return "N/A" if value is None else f"{value}%"


def build_pdf(kind, data):
    title = {
        "analysis": "Resume analysis",
        "comparison": "Job comparison",
        "interview": "Mock interview",
    }[kind]
    output = BytesIO()
    doc = SimpleDocTemplate(
        output,
        pagesize=A4,
        title=title,
        author="CareerPilot AI",
        leftMargin=40,
        rightMargin=40,
        topMargin=70,
        bottomMargin=60,
    )
    story = [_text(title, TITLE)]

    def summary(note, items):
        story.extend([_text(note, NOTE), _metrics(items, doc.width - 12)])

    def section(name, content):
        # Reserve a heading and two lines, but let a long response split across pages.
        story.extend([CondPageBreak(65), _text(name, HEADING), _text(content)])

    if kind == "analysis":
        summary(
            "Completeness estimates section coverage. It is not an official ATS score.",
            {
                "Completeness": _percent(data["quality"]),
                "Sections": len(data["sections"]),
                "Skills": len(data["skills"]),
            },
        )
        section("Skills identified", ", ".join(data["skills"]) or "None identified")
        for name, value in data["sections"].items():
            if name != "Skills" or not data["skills"]:
                section(name, value)
        section("Keywords to review", ", ".join(data["missing"]) or "None identified")
        section(
            "Recommended changes",
            "\n".join(f"{i}. {tip}" for i, tip in enumerate(data["tips"], 1)),
        )
        section("Suggested bullet", data["advice"])
    elif kind == "comparison":
        summary(
            "Compatibility measures overlap with the role. It does not predict hiring.",
            {
                "Fit / 100": data["score"],
                "TF-IDF": _percent(data["tfidf"]),
                "Semantic": _percent(data["semantic"]),
                "Skill coverage": _percent(data["coverage"]),
            },
        )
        section(
            "Score weights",
            "   /   ".join(
                f"{name} {value:.1%}" for name, value in data["weights"].items()
            ),
        )
        for key, name in [
            ("required", "Required skills"),
            ("preferred", "Preferred skills"),
            ("matched", "Matched skills"),
            ("missing", "Missing skills"),
            ("keywords", "Keywords to review"),
        ]:
            section(name, ", ".join(data[key]) or "None identified")
        section("Next step", data["recommendation"])
    else:
        summary(
            "Scores measure rubric keyword coverage. They do not verify correctness.",
            {
                "Average coverage": _percent(data["score"]),
                "Questions": len(data["questions"]),
            },
        )
        section(data["role"], f"{data['category']}  /  {data['level']}")
        for i, q in enumerate(data["questions"], 1):
            feedback = q["feedback"]
            section(f"Question {i}  /  {_percent(feedback['score'])}", q["prompt"])
            section("Your answer", q["answer"])
            story.extend(
                [
                    _text("Rubric: " + ", ".join(feedback["rubric"])),
                    _text(
                        "To review: "
                        + (", ".join(feedback["missing"]) or "No missing terms")
                    ),
                    _text(feedback["feedback"]),
                ]
            )
    doc.build(story, onFirstPage=_page, onLaterPages=_page)
    return output.getvalue()
