from io import BytesIO
from zipfile import ZipFile

from docx import Document
from fastapi import HTTPException
from pypdf import PdfReader


def extract(name, raw):
    if len(raw) > 5_000_000:
        raise HTTPException(413, "Maximum file size is 5 MB")
    try:
        if name.lower().endswith(".pdf") and raw.startswith(b"%PDF-"):
            pdf = PdfReader(BytesIO(raw))
            if pdf.is_encrypted or len(pdf.pages) > 30:
                raise ValueError
            text = "\n".join(p.extract_text() or "" for p in pdf.pages)
        elif name.lower().endswith(".docx") and raw.startswith(b"PK"):
            with ZipFile(BytesIO(raw)) as z:
                if (
                    len(z.infolist()) > 500
                    or sum(i.file_size for i in z.infolist()) > 20_000_000
                    or any(i.filename.endswith(".bin") for i in z.infolist())
                ):
                    raise ValueError
            doc = Document(BytesIO(raw))
            text = "\n".join(
                [p.text for p in doc.paragraphs]
                + [c.text for t in doc.tables for r in t.rows for c in r.cells]
            )
        else:
            raise ValueError
        text = text.replace("\0", "").strip()
        if not text or len(text.encode()) > 60000:
            raise ValueError
        return text
    except Exception:
        raise HTTPException(
            422,
            "Use an unencrypted, text-based PDF or DOCX up to 30 pages and 60 KB of text",
        ) from None
