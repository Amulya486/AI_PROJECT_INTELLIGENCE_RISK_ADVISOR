"""Unit tests.  Run:  python -m pytest -q"""

import os
import sys
from datetime import date

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
SAMPLE = os.path.join(ROOT, "sample_project")

from src import blocker_agent, risk_agent, scope_agent  # noqa: E402
from src.ingestion import load_document, load_folder  # noqa: E402
from src.rag import KnowledgeBase, chunk_documents  # noqa: E402
from src.utils import find_dates, similar  # noqa: E402


@pytest.fixture(scope="module")
def kb():
    return KnowledgeBase.build(load_folder(SAMPLE))


# ---------------- Milestone 1: ingestion
@pytest.mark.parametrize("name,ftype,dtype", [
    ("proposal.pdf", "pdf", "proposal"), ("meeting_notes.docx", "docx", "meeting_notes"),
    ("progress_update.txt", "txt", "progress_report"), ("tasks.csv", "csv", "task_list")])
def test_each_format_is_read(name, ftype, dtype):
    d = load_document(os.path.join(SAMPLE, name))
    assert d.file_type == ftype and d.doc_type == dtype and d.sections


def test_sections_found_in_pdf_and_docx():
    pdf = load_document(os.path.join(SAMPLE, "proposal.pdf"))
    assert [s.heading for s in pdf.sections][1:] == ["Objectives", "Milestones", "Team", "Constraints"]
    docx = load_document(os.path.join(SAMPLE, "meeting_notes.docx"))
    assert "Action Items" in [s.heading for s in docx.sections]


def test_csv_rows_kept():
    d = load_document(os.path.join(SAMPLE, "tasks.csv"))
    assert len(d.rows) == 6 and d.rows[1]["Status"] == "Blocked"


def test_unsupported_file(tmp_path):
    f = tmp_path / "photo.png"
    f.write_bytes(b"x")
    with pytest.raises(ValueError, match="unsupported"):
        load_document(str(f))


@pytest.mark.parametrize("text,expected", [
    ("by 2026-04-03", date(2026, 4, 3)), ("by 10 April 2026", date(2026, 4, 10)),
    ("on 05/04/2026", date(2026, 4, 5)), ("April 30, 2026", date(2026, 4, 30))])
def test_find_dates(text, expected):
    assert find_dates(text)[0] == expected


def test_date_without_year_takes_year_from_same_line():
    assert find_dates("from 20 April to 25 April 2026") == [date(2026, 4, 20), date(2026, 4, 25)]


# ---------------- Milestone 1: RAG
def test_chunks_keep_their_section():
    chunks = chunk_documents(load_folder(SAMPLE))
    assert all(c.section and c.doc_name for c in chunks)
    assert len(chunks) == 15


def test_search_returns_relevant_chunk(kb):
    chunk, score = kb.search("Why is the database blocked?", k=1)[0]
    assert "pending approval" in chunk.text and score > 0


def test_save_and_load(kb, tmp_path):
    kb.save(str(tmp_path))
    kb2 = KnowledgeBase.load(str(tmp_path))
    assert len(kb2.chunks) == len(kb.chunks)
    assert kb2.search("exams", k=1)[0][0].text == kb.search("exams", k=1)[0][0].text


# ---------------- Milestone 2: agents
def test_scope_agent(kb):
    s = scope_agent.run(kb)
    assert len(s["goals"]) == 2
    assert [m["due_date"] for m in s["milestones"]] == ["2026-04-10", "2026-04-30"]
    roles = {p["person"]: p["role"] for p in s["responsibilities"]}
    assert roles == {"Ravi": "backend developer", "Neha": "mobile developer"}


def test_risk_agent(kb):
    r = risk_agent.run(kb, scope_agent.run(kb))
    cats = [x["category"] for x in r["risks"]]
    assert cats.count("Blocked task") == 1 and cats.count("Overdue task") == 1
    assert "Dependency gap" in cats and "External dependency" in cats
    ext = next(x for x in r["risks"] if x["category"] == "External dependency")
    assert len(ext["sources"]) == 3                       # same issue from 3 documents merged
    assert r["forecast"]["status"] == "At Risk"


def test_risk_agent_with_earlier_date(kb):
    r = risk_agent.run(kb, scope_agent.run(kb), today=date(2026, 4, 2))
    assert not any(x["category"] == "Overdue task" for x in r["risks"])


def test_blocker_agent(kb):
    b = blocker_agent.run(kb)
    status = {a["action"]: a["status"] for a in b["action_items"]}
    assert status["email the librarian about database access"] == "Done"
    assert status["start the reservation screen"] == "Open"
    assert b["pending_decisions"][0]["status"] == "Pending"
    issues = {i["issue"]: i["status"] for i in b["issues"]}
    assert issues["Neha found a bug in the login screen."] == "Resolved"
    assert any("library database" in i and s == "Open" for i, s in issues.items())


def test_similar():
    assert similar("fix the login screen bug", "Neha fixed the login screen bug.")
    assert not similar("decide SMS or email", "Ravi emailed the librarian")


# ---------------- defects found while testing (see Defect Tracker)
def test_empty_folder_gives_clear_error(tmp_path):
    with pytest.raises(ValueError, match="No PDF, DOCX, CSV or TXT files"):
        KnowledgeBase.build(load_folder(str(tmp_path)))


def test_risk_source_uses_real_csv_name(tmp_path):
    (tmp_path / "backlog.csv").write_text("Task ID,Task,Assignee,Status,Due Date\nA1,Write tests,Asha,Blocked,2026-04-03\n")
    (tmp_path / "notes.txt").write_text("Date: 2026-04-05\nBlockers:\n- Waiting for the lab server.\n")
    kb = KnowledgeBase.build(load_folder(str(tmp_path)))
    r = risk_agent.run(kb, scope_agent.run(kb))
    assert r["risks"][0]["sources"] == ["backlog.csv"]
