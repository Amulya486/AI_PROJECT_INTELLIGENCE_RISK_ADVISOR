"""Milestone 3 tests: documentation agent, health score, assistant.  Run:  python -m pytest -q"""

import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src.analysis import run_all  # noqa: E402
from src.assistant import NOT_FOUND, answer  # noqa: E402
from src.doc_agent import to_csv, to_markdown  # noqa: E402
from src.ingestion import load_folder  # noqa: E402
from src.rag import KnowledgeBase  # noqa: E402


def build(folder):
    kb = KnowledgeBase.build(load_folder(os.path.join(ROOT, folder)))
    return kb, run_all(kb)


@pytest.fixture(scope="module")
def book():
    return build("sample_project")


@pytest.fixture(scope="module")
def canteen():
    return build("sample_project_2")


def text(result):
    return " ".join(result["answer"])


# ---------------- Task 1: documentation agent
def test_user_story_format(book):
    stories = book[1]["documents"]["user_stories"]
    assert len(stories) == 2
    for s in stories:
        assert s["story"].startswith("As a ") and ", I want to " in s["story"] and ", so that " in s["story"]
        assert s["acceptance_criteria"] and s["source"]


def test_risk_register_has_rating_owner_mitigation(book):
    reg = book[1]["documents"]["risk_register"]
    assert len(reg) == 5
    for r in reg:
        assert r["rating"] in ("High", "Medium", "Low") and r["owner"] and r["mitigation"]
    assert reg[0]["owner"] == "Ravi"


def test_action_items_have_ids_and_proof(book):
    items = book[1]["documents"]["action_items"]
    assert [x["id"] for x in items] == ["ACT-1", "ACT-2", "ACT-3", "ACT-4"]
    done = [x for x in items if x["status"] == "Done"]
    assert done and all(x["proof"] for x in done)


def test_exports(book):
    md = to_markdown(book[1]["project"], book[1]["documents"])
    assert md.startswith("# BookBuddy") and "User stories" in md
    assert to_csv(book[1]["documents"]["risk_register"]).startswith("id,risk")


# ---------------- Task 2: health score
def test_health_score_dimensions(book):
    h = book[1]["health"]
    assert [d["key"] for d in h["dimensions"]] == ["scope_clarity", "timeline_risk", "blocker_count"]
    assert h["overall"] == 71 and h["label"] == "Needs attention"
    assert all(0 <= d["score"] <= 100 and d["reasons"] for d in h["dimensions"])


def test_health_on_second_project(canteen):
    assert canteen[1]["project"] == "CanteenGo"
    assert canteen[1]["health"]["label"] in ("Needs attention", "Critical")


# ---------------- Task 3: assistant
@pytest.mark.parametrize("question,expected", [
    ("Are we on track?", "At Risk"),
    ("What are our biggest risks?", "Connect library database"),
    ("What is Neha working on?", "mobile developer"),
    ("When is M2 due?", "2026-04-30")])
def test_assistant_answers_from_documents(book, question, expected):
    r = answer(book[0], book[1], question)
    assert expected in text(r) and r["cited"]


def test_assistant_second_project(canteen):
    r = answer(canteen[0], canteen[1], "What is blocking us?")
    assert "payment" in text(r).lower()


@pytest.mark.parametrize("question", ["Who won the cricket match yesterday?", "What is the capital of France?"])
def test_assistant_refuses_out_of_scope(book, question):
    assert text(answer(book[0], book[1], question)).startswith(NOT_FOUND)


# ---------------- Task 4: validation
def test_assistant_validation_all_pass():
    import validate_assistant
    os.chdir(ROOT)
    s = validate_assistant.run(verbose=False)
    assert s["accuracy"] == 100 and s["relevance"] == 100 and s["no_guessing"] == 100


# ---------------- Third project: 5 files incl. an SRS (any combination of inputs)
@pytest.fixture(scope="module")
def hostel():
    return build("sample_project_3")


def test_all_five_document_types_detected(hostel):
    types = {d.name: d.doc_type for d in hostel[0].documents}
    assert types == {"hostelcare_proposal.pdf": "proposal", "hostelcare_srs.docx": "srs",
                     "hostelcare_meeting_notes.docx": "meeting_notes",
                     "hostelcare_progress_update.txt": "progress_report", "hostelcare_tasks.csv": "task_list"}


def test_srs_requirements_become_user_stories(hostel):
    stories = hostel[1]["documents"]["user_stories"]
    texts = " ".join(s["story"] for s in stories)
    assert len(stories) == 10                                   # 4 goals + 6 new requirements
    assert "As a maintenance worker, I want to mark a complaint" in texts
    assert "As a warden, I want to export the monthly report as a PDF file" in texts
    assert "Let users" not in texts and "shall" not in texts


def test_stories_list_only_their_own_tasks(hostel):
    notify = next(s for s in hostel[1]["documents"]["user_stories"] if "notification" in s["story"])
    assert [c.split("'")[1] for c in notify["acceptance_criteria"] if c.startswith("Task")] == \
        ["SMS notification service", "In-app notifications"]


def test_pending_decisions_not_listed_as_made(hostel):
    r = text(answer(hostel[0], hostel[1], "Which decisions are still pending?"))
    made, pending = r.split("still pending:")
    assert "Use Flutter" in made and "delete complaints" not in made and "delete complaints" in pending


def test_question_about_a_section(hostel):
    r = answer(hostel[0], hostel[1], "What are the non-functional requirements?")
    assert "2 seconds" in text(r) and r["cited"] == ["hostelcare_srs.docx > Non-Functional Requirements"]


def test_hostelcare_health_is_critical(hostel):
    assert hostel[1]["health"]["overall"] == 30 and hostel[1]["health"]["label"] == "Critical"
