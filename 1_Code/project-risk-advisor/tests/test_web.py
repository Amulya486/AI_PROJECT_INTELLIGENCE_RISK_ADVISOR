"""Website tests (Flask test client - no browser needed).  Run:  python -m pytest -q"""

import io
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import app as web  # noqa: E402

PAGES = ["/", "/upload", "/scope", "/risks", "/blockers",
         "/documents", "/health", "/assistant", "/validation"]


@pytest.fixture()
def client():
    web.STATE.update(kb=None, analysis=None, analysed_at=None, chat=[], changes=None, sample=None)
    return web.app.test_client()


@pytest.fixture()
def loaded(client):
    client.post("/sample/bookbuddy")
    return client


def test_empty_site_asks_for_upload(client):
    r = client.get("/")
    assert r.status_code == 200 and b"Upload project documents" in r.data


def test_every_page_opens_after_loading_sample(loaded):
    for page in PAGES:
        r = loaded.get(page)
        assert r.status_code == 200, page
        assert b"AI Project Intelligence" in r.data and b"BookBuddy" in r.data


def test_overview_shows_health_and_forecast(loaded):
    html = loaded.get("/").data
    assert b'id="dashboard"' in html and b"71" in html and b"At Risk" in html


def test_upload_files(client):
    folder = os.path.join(ROOT, "sample_project_2")
    files = [(open(os.path.join(folder, n), "rb"), n) for n in sorted(os.listdir(folder))]
    r = client.post("/upload", data={"files": files}, content_type="multipart/form-data", follow_redirects=True)
    for f, _ in files:
        f.close()
    assert r.status_code == 200 and b"CanteenGo" in r.data


def test_upload_errors(client):
    r = client.post("/upload", data={}, content_type="multipart/form-data")
    assert b'id="error"' in r.data and b"Choose at least one file" in r.data
    r = client.post("/upload", data={"files": [(io.BytesIO(b"x"), "photo.png")]}, content_type="multipart/form-data")
    assert b'id="error"' in r.data


def test_knowledge_base_tab_removed_and_documents_listed_on_upload_page(loaded):
    assert loaded.get("/knowledge").status_code == 404
    html = loaded.get("/upload").data
    assert b"Knowledge Base</a>" not in html
    assert b'id="kb-docs"' in html and b"proposal.pdf" in html and b'id="history"' in html


def test_generated_documents_and_downloads(loaded):
    html = loaded.get("/documents").data
    assert b"US-1" in html and b"RR-1" in html and b"ACT-1" in html
    for name in ["generated_documents.md", "user_stories.csv", "risk_register.csv", "action_items.csv"]:
        r = loaded.get("/download/" + name)
        assert r.status_code == 200 and "attachment" in r.headers["Content-Disposition"]
    assert loaded.get("/download/app.py").status_code == 404


def test_health_page(loaded):
    html = loaded.get("/health").data
    assert b"Scope clarity" in html and b"Timeline risk" in html and b"Blocker count" in html


def test_assistant_answers_and_refuses(loaded):
    r = loaded.post("/assistant", data={"q": "Are we on track?"}, follow_redirects=True)
    assert b"At Risk" in r.data
    r = loaded.post("/assistant", data={"q": "Who won the cricket match yesterday?"}, follow_redirects=True)
    assert b"could not find this in the uploaded documents" in r.data
    r = loaded.post("/assistant/clear", follow_redirects=True)
    assert b"cricket" not in r.data


def test_assistant_escapes_html(loaded):
    r = loaded.post("/assistant", data={"q": "<script>alert(1)</script>"}, follow_redirects=True)
    assert b"<script>alert(1)" not in r.data


def test_validation_page(loaded):
    r = loaded.post("/validation/run")
    assert b"24/24" in r.data and b"100%" in r.data


def test_reset(loaded):
    r = loaded.post("/reset", follow_redirects=True)
    assert b"Nothing loaded yet" in r.data
