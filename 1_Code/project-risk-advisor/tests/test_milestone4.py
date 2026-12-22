"""Milestone 4 unit tests: incremental knowledge base, change detection, decisions, dashboard data."""

import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import insights  # noqa: E402
from src.analysis import run_all  # noqa: E402
from src.changes import compare  # noqa: E402
from src.ingestion import load_document, load_folder  # noqa: E402
from src.rag import KnowledgeBase  # noqa: E402

START = os.path.join(ROOT, "sample_project_4")
WEEK7 = os.path.join(ROOT, "sample_project_4_updates", "week7")


@pytest.fixture()
def kb():
    return KnowledgeBase.build(load_folder(START))


def test_add_new_file_keeps_old_chunks(kb):
    old = {(c.doc_name, c.text) for c in kb.chunks}
    entry = kb.add_documents([load_document(os.path.join(WEEK7, "festflow_progress_week7.txt"))])
    assert entry["added"] == ["festflow_progress_week7.txt"] and entry["replaced"] == []
    assert old <= {(c.doc_name, c.text) for c in kb.chunks}               # nothing old was lost
    assert entry["total_chunks"] == len(kb.chunks) == len(old) + entry["new_chunks"]


def test_same_name_replaces_old_version(kb):
    entry = kb.add_documents([load_document(os.path.join(WEEK7, "festflow_tasks.csv"))])
    assert entry["replaced"] == ["festflow_tasks.csv"] and len(kb.documents) == 5
    assert any(r["Task ID"] == "F25" for r in kb.task_rows())             # new version is used
    assert sum(d.name == "festflow_tasks.csv" for d in kb.documents) == 1


def test_search_finds_new_content_after_update(kb):
    assert not any("festflow_meeting_week7" in c.doc_name for c, _ in kb.search("payment gateway account", 3))
    kb.add_documents(load_folder(WEEK7))
    assert any("week7" in c.doc_name for c, _ in kb.search("payment gateway account", 3))


def test_history_is_saved_and_loaded(kb, tmp_path):
    kb.add_documents(load_folder(WEEK7))
    kb.save(tmp_path)
    again = KnowledgeBase.load(tmp_path)
    assert [h["action"] for h in again.history] == ["Project created", "Documents added"]


def test_decisions_are_settled_by_later_documents(kb):
    before = run_all(kb)
    kb.add_documents(load_folder(WEEK7))
    after = run_all(kb)
    ch = compare(before, after)
    assert ch["health"]["before"] == 40 and ch["health"]["after"] == 64
    assert any("sponsor logos" in d["decided_by"].lower() for d in ch["decided"])
    assert any("college cloud server" in i["issue"] for i in ch["resolved_issues"])


def test_completed_line_must_match_the_action(kb):
    acts = {x["action"]: x["status"] for x in run_all(kb)["blockers"]["action_items"]}
    assert acts["write the test plan"] == "Done"                  # 'wrote' counts as 'write'
    assert acts["finish the event registration screen"] == "Open"   # not the 'event list' screen


def test_dashboard_data(kb):
    a = run_all(kb)
    ins = insights.build(kb, a)
    assert ins["total"] == 24 and sum(ins["counts"].values()) == 24 and ins["counts"]["Done"] == 7
    assert sum(len(c["ids"]) for row in ins["matrix"] for c in row) == len(a["documents"]["risk_register"])
    assert [t["code"] for t in ins["timeline"]] == ["M1", "M2", "M3", "M4"]
    assert all(x["status"] != "Done" for x in ins["open_actions"])
    md = insights.to_markdown(kb, a, ins, kb.history)
    assert md.startswith("# FestFlow - Project Insights and Risk Summary") and "## Top risks" in md
