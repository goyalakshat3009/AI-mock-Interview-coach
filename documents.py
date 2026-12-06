"""Turn an uploaded resume or job description into plain text."""
import io
from pathlib import Path

from docx import Document
from docx.table import Table
from pypdf import PdfReader

MAX_BYTES = 5 * 1024 * 1024


def _docx_lines(container):
    """Paragraphs and table cells in order (many resumes are built with tables)."""
    for block in container.iter_inner_content():
        if isinstance(block, Table):
            for row in block.rows:
                seen = []
                for cell in row.cells:
                    if cell._tc in seen:  # merged cells repeat
                        continue
                    seen.append(cell._tc)
                    yield from _docx_lines(cell)
        else:
            yield block.text


def extract_text(filename, data):
    """Return clean text, or raise ValueError with a message for the user."""
    if len(data) > MAX_BYTES:
        raise ValueError("File is larger than 5 MB.")
    suffix = Path(filename).suffix.lower()
    if suffix not in (".pdf", ".docx", ".txt"):
        raise ValueError("Use a PDF, DOCX or TXT file.")
    try:
        if suffix == ".pdf":
            pages = PdfReader(io.BytesIO(data)).pages
            text = "\n".join(page.extract_text() or "" for page in pages)
        elif suffix == ".docx":
            text = "\n".join(_docx_lines(Document(io.BytesIO(data))))
        else:
            text = data.decode("utf-8-sig", errors="replace")
    except Exception as error:
        raise ValueError(f"Could not read this file: {error}") from error
    lines = (" ".join(line.split()) for line in text.splitlines())
    text = "\n".join(line for line in lines if line)
    if not text:
        raise ValueError("No text found. A scanned or image-only PDF will not work.")
    return text
