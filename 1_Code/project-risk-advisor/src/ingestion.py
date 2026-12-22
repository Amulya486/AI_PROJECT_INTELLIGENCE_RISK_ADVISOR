"""MILESTONE 1 - Task 3: Document Ingestion Module.

Reads project documents in four formats (PDF, DOCX, CSV, TXT/MD) and converts each one into the
same simple structure:

    Document
      name      file name
      file_type pdf / docx / csv / txt
      doc_type  proposal / meeting_notes / progress_report / task_list / other
      sections  list of Section(heading, text)
      rows      only for CSV task lists: one dict per row
"""

import csv
import os
from dataclasses import dataclass, field

SUPPORTED = (".pdf", ".docx", ".csv", ".txt", ".md")


@dataclass
class Section:
    heading: str
    text: str


@dataclass
class Document:
    name: str
    file_type: str
    doc_type: str
    sections: list = field(default_factory=list)
    rows: list = field(default_factory=list)

    def full_text(self):
        return "\n".join(f"{s.heading}\n{s.text}" for s in self.sections)


# ---------------------------------------------------------------- reading each format
def _is_heading(line):
    """A heading is a short line ending with ':' (e.g. 'Action Items:') or a Markdown '# Title'."""
    line = line.strip()
    return line.startswith("#") or (line.endswith(":") and len(line) <= 40)


def _lines_to_sections(lines, first_heading):
    """Group lines under the heading that comes before them."""
    sections, heading, body = [], first_heading, []
    for line in lines:
        if _is_heading(line):
            if body:
                sections.append(Section(heading, "\n".join(body)))
            heading, body = line.strip("#: ").strip(), []
        elif line.strip():
            body.append(line.strip())
    if body:
        sections.append(Section(heading, "\n".join(body)))
    return sections


def read_txt(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        lines = f.read().splitlines()
    return _lines_to_sections(lines, "General")


def read_pdf(path):
    from pypdf import PdfReader
    reader = PdfReader(path)
    lines = []
    for page in reader.pages:
        lines.extend((page.extract_text() or "").splitlines())
    if not any(l.strip() for l in lines):
        raise ValueError(f"{os.path.basename(path)}: no text found (scanned PDFs are not supported)")
    return _lines_to_sections(lines, "General")


def read_docx(path):
    import docx
    d = docx.Document(path)
    lines = []
    for p in d.paragraphs:
        text = p.text.strip()
        if not text:
            continue
        # Word headings become 'Heading:' so they are treated like headings in text files
        if p.style.name.startswith("Heading") or p.style.name == "Title":
            text = text.rstrip(":") + ":"
        lines.append(text)
    for table in d.tables:
        for row in table.rows:
            lines.append(" | ".join(c.text.strip() for c in row.cells))
    return _lines_to_sections(lines, "General")


def read_csv(path):
    with open(path, encoding="utf-8-sig", errors="replace", newline="") as f:
        rows = [{k.strip(): (v or "").strip() for k, v in r.items() if k} for r in csv.DictReader(f)]
    text = "\n".join(", ".join(f"{k}: {v}" for k, v in r.items() if v) for r in rows)
    return [Section("Tasks", text)], rows


# ---------------------------------------------------------------- document type
TYPE_KEYWORDS = {
    "task_list": ["task id", "assignee", "status", "due date"],
    "meeting_notes": ["meeting", "attendees", "action items", "agenda", "minutes"],
    "progress_report": ["progress", "completed", "blockers", "next steps", "status update"],
    "proposal": ["proposal", "objectives", "milestones", "scope", "team"],
    "srs": ["requirement", "shall", "functional"],
}


def detect_doc_type(name, text):
    """Pick the type whose keywords appear most often in the file name + text."""
    content = (name + " " + text).lower()
    scores = {t: sum(content.count(k) for k in kws) for t, kws in TYPE_KEYWORDS.items()}
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else "other"


# ---------------------------------------------------------------- public functions
def load_document(path):
    """Read one file and return a Document."""
    name = os.path.basename(path)
    ext = os.path.splitext(name)[1].lower()
    rows = []
    if ext == ".pdf":
        sections = read_pdf(path)
    elif ext == ".docx":
        sections = read_docx(path)
    elif ext == ".csv":
        sections, rows = read_csv(path)
    elif ext in (".txt", ".md"):
        sections = read_txt(path)
    else:
        raise ValueError(f"{name}: unsupported file type (use PDF, DOCX, CSV or TXT)")
    doc = Document(name, ext.lstrip("."), "other", sections, rows)
    doc.doc_type = "task_list" if rows else detect_doc_type(name, doc.full_text())
    return doc


def load_folder(folder):
    """Read every supported file in a folder."""
    docs = []
    for name in sorted(os.listdir(folder)):
        if name.lower().endswith(SUPPORTED):
            docs.append(load_document(os.path.join(folder, name)))
    return docs
