"""Milestone 4 - Task 3: end-to-end tests.

Every sample project is uploaded through the website the way a user does it (real file upload),
then every page, the generated documents, the assistant conversation and the downloads are checked.
The incremental upload is tested through the website and through the command line.

    python -m pytest -q tests/test_end_to_end.py
"""

import os
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import app as web  # noqa: E402

# project folder -> (name, words the dashboard must show, a question and words its answer must contain)
PROJECTS = {
    "sample_project": ("BookBuddy", ["71", "At Risk"], ("Are we on track?", "At Risk")),
    "sample_project_2": ("CanteenGo", ["71", "At Risk"], ("What is blocking us?", "Payment gateway")),
    "sample_project_3": ("HostelCare", ["30", "Likely Delayed"], ("What are the non-functional requirements?", "2 seconds")),
    "sample_project_4": ("FestFlow", ["40", "Likely Delayed"], ("When is M2 due?", "2027-02-05")),
}
PAGES = ["/", "/upload", "/scope", "/risks", "/blockers", "/documents", "/health", "/assistant", "/validation"]
DOWNLOADS = ["generated_documents.md", "user_stories.csv", "risk_register.csv", "action_items.csv", "insights_summary.md"]


@pytest.fixture()
def client():
    web.STATE.update(kb=None, analysis=None, analysed_at=None, chat=[], changes=None, sample=None)
    return web.app.test_client()


def upload(client, folder, mode="add"):
    folder = os.path.join(ROOT, folder)
    files = [(open(os.path.join(folder, n), "rb"), n) for n in sorted(os.listdir(folder))]
    try:
        return client.post("/upload", data={"files": files, "mode": mode},
                           content_type="multipart/form-data", follow_redirects=True)
    finally:
        for f, _ in files:
            f.close()


@pytest.mark.parametrize("folder", list(PROJECTS))
def test_project_end_to_end(client, folder):
    name, dash_words, (question, expected) = PROJECTS[folder]
    r = upload(client, folder)
    assert r.status_code == 200 and name.encode() in r.data
    for w in dash_words:                                           # insights dashboard
        assert w.encode() in r.data
    for marker in ["dashboard", "heatmap", "scope-summary", "open-actions", "tasks-card"]:
        assert f'id="{marker}"'.encode() in r.data
    for page in PAGES:                                             # every page opens with this project
        p = client.get(page)
        assert p.status_code == 200 and name.encode() in p.data, page
    docs = client.get("/documents").data                           # generated documents
    assert b"US-1" in docs and b"RR-1" in docs and b"ACT-1" in docs
    for d in DOWNLOADS:
        assert client.get("/download/" + d).status_code == 200, d
    # conversational workflow: several questions, an out-of-scope one, then clear
    for q in [question, "What are our biggest risks?", "Who won the cricket match yesterday?"]:
        client.post("/assistant", data={"q": q})
    chat = client.get("/assistant").data
    assert expected.encode() in chat and b"could not find this in the uploaded documents" in chat
    assert len(web.STATE["chat"]) == 3
    client.post("/assistant/clear")
    assert web.STATE["chat"] == []


def test_incremental_upload_through_the_website(client):
    upload(client, "sample_project_4")
    assert len(web.STATE["kb"].documents) == 5
    r = upload(client, "sample_project_4_updates/week7")           # mode = add (default)
    assert len(web.STATE["kb"].documents) == 7
    assert b'id="changes"' in r.data and b"Blocker resolved" in r.data and b"Health score 40" in r.data
    r = upload(client, "sample_project_4_updates/week8")
    assert len(web.STATE["kb"].documents) == 9 and web.STATE["analysis"]["health"]["overall"] == 70
    hist = client.get("/upload").data
    assert hist.count(b"change(s)") == 2 and b"festflow_meeting_week8.docx" in hist
    r = upload(client, "sample_project", mode="new")               # start a new project = replace everything
    assert len(web.STATE["kb"].documents) == 4 and b"BookBuddy" in r.data
    assert len(web.STATE["kb"].history) == 1


def test_incremental_sample_buttons(client):
    client.post("/sample/festflow")
    client.post("/sample/festflow/next-update")
    client.post("/sample/festflow/next-update")
    assert web.STATE["analysis"]["health"]["overall"] == 70
    assert client.post("/sample/festflow/next-update").status_code == 404     # no more updates
    assert b"All weekly updates of FestFlow are added" in client.get("/upload").data


def test_mixed_document_types_from_different_folders(client):
    """Any combination of inputs: an SRS, a PDF proposal, a CSV, DOCX notes and a TXT update."""
    upload(client, "sample_project_3")
    types = sorted(d.doc_type for d in web.STATE["kb"].documents)
    assert types == ["meeting_notes", "progress_report", "proposal", "srs", "task_list"]


def test_validation_page_runs_all_three_checks(client):
    client.post("/sample/bookbuddy")
    html = client.post("/validation/run").data
    assert b"24/24" in html and b"37/37" in html and html.count(b">100%<") >= 3


def test_command_line_incremental(tmp_path):
    run = lambda *args: subprocess.run([sys.executable, os.path.join(ROOT, "main.py"), *args], cwd=tmp_path,
                                       capture_output=True, text=True, check=True).stdout
    run("build", os.path.join(ROOT, "sample_project_4"))
    out = run("add", os.path.join(ROOT, "sample_project_4_updates", "week7"))
    assert "Health score 40 -> 64" in out and "Blocker resolved" in out and "Replaced : festflow_tasks.csv" in out
    out = run("add", os.path.join(ROOT, "sample_project_4_updates", "week8", "festflow_progress_week8.txt"))
    assert "Added    : festflow_progress_week8.txt" in out
    out = run("history")
    assert out.count("Documents added") == 2
    out = run("chat", "Which decisions are still pending?")
    assert "Sponsor logos appear only inside the app" in out
