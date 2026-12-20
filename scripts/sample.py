"""Generate a fictional input for the offline demo."""

from pathlib import Path

from docx import Document

doc = Document()
doc.add_heading("Example student | Fictional practice resume", 0)
for heading, body in {
    "Education": "Sample University, B.Tech Computer Science",
    "Skills": "Python, Git, HTML",
    "Projects": "- Built a Python study timer with a local history view.",
    "Certifications": "Example workshop in accessibility",
}.items():
    doc.add_heading(heading, 1)
    doc.add_paragraph(body)
Path(".storage").mkdir(exist_ok=True)
doc.save(".storage/sample.docx")
print("Practice file: .storage/sample.docx")
