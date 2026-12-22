"""MILESTONE 2 - Task 3: Blocker and Action Item Identification Agent.

Finds ACTION ITEMS (who must do what, by when), PENDING DECISIONS and UNRESOLVED ISSUES
from meeting notes and progress updates.

How it works:
  1. Asks the knowledge base for action items, decisions and blockers (RAG search).
  2. Rules:
       action item       -> line in an 'Action Items' section, e.g. 'Ravi: email the librarian by 2026-04-03'
                            owner = name before ':'  (or before 'will' / 'to'), due date = date in the line
       pending decision  -> line with 'decide', 'not yet decided', 'TBD', 'to be decided'
       unresolved issue  -> line in a 'Blockers' / 'Issues' section, or a line with words like
                            'blocked', 'pending', 'bug', 'waiting'  + every 'Blocked' task in the CSV
  3. Status:
       action item -> Done if a 'Completed' line talks about the same thing, Overdue if the date
                      has passed, otherwise Open
       issue       -> Resolved if a 'Completed' line says it was fixed / approved, otherwise Open
"""

import re

from src.utils import find_dates, is_done, is_fixed, report_date, retrieve_lines, similar

QUESTIONS = ["action items owner due date", "decisions decide pending decision",
             "blockers issues problems pending", "next steps"]

ACTION_SECTIONS = ("action items", "action points", "actions", "next steps", "to do", "todo")
ISSUE_SECTIONS = ("blockers", "issues", "problems", "impediments")
DECISION_WORDS = ("decide", "not yet decided", "to be decided", "tbd", "undecided")
ISSUE_WORDS = ("blocked", "pending", "bug", "waiting", "not working", "error", "issue")


def _owner_and_task(line):
    m = re.match(r"^([A-Z][a-z]+)\s*:\s*(.+)$", line) or re.match(r"^([A-Z][a-z]+)\s+(?:will|to|should)\s+(.+)$", line)
    return (m.group(1), m.group(2)) if m else (None, line)


def run(kb, today=None):
    today = today or report_date(kb.documents)
    actions, decisions, issues = [], [], []
    people = sorted({r.get("Assignee") or r.get("Owner") for r in kb.task_rows()} - {None, ""})

    for line, chunk in retrieve_lines(kb, QUESTIONS):
        section, low = chunk.section.lower(), line.lower()
        if chunk.doc_type == "task_list" or section in ("completed", "done"):
            continue

        if any(w in low for w in DECISION_WORDS):
            decisions.append({"decision": line, "status": "Pending", "source": chunk.source()})
            continue

        if section in ACTION_SECTIONS:
            owner, task = _owner_and_task(line)
            due = find_dates(task)
            task_text = re.sub(r"\s+(?:by|before|on)\s+\S+.*$", "", task).strip(" .") if due else task.strip(" .")
            done_by = is_done(task_text, kb.documents, owner, people + ([owner] if owner else []))
            status = "Done" if done_by else ("Overdue" if due and due[0] < today else "Open")
            actions.append({"owner": owner or "Not assigned", "action": task_text,
                            "due_date": due[0].isoformat() if due else None, "status": status,
                            "source": chunk.source(), "evidence_of_completion": done_by})
            continue

        if section in ISSUE_SECTIONS or any(w in low for w in ISSUE_WORDS):
            if section == "decisions":
                continue
            fixed_by = is_fixed(line, kb.documents)
            issues.append({"issue": line, "status": "Resolved" if fixed_by else "Open",
                           "sources": [chunk.source()], "resolved_by": fixed_by})

    for row in kb.task_rows():
        if row.get("Status", "").lower() == "blocked":
            issues.append({"issue": f"Task {row.get('Task ID')} '{row.get('Task')}' is blocked "
                                    f"(owner {row.get('Assignee', '?')})",
                           "status": "Open", "sources": [row["_file"]], "resolved_by": None})

    # the same issue in several documents -> one issue with all sources
    # (words like 'still pending' are in many different issues, so they do not count as 'the same')
    merged = []
    for i in issues:
        same = next((m for m in merged if len(_topic(m["issue"]) & _topic(i["issue"])) >= 2), None)
        if same:
            same["sources"] += [s for s in i["sources"] if s not in same["sources"]]
            if i["status"] == "Open":
                same["status"], same["resolved_by"] = "Open", None
        else:
            merged.append(i)
    return {"action_items": actions, "pending_decisions": _settle(decisions, kb.documents), "issues": merged}


STATUS_WORDS = {"still", "pending", "approval", "waiting", "blocked", "owner", "task", "cannot", "yet"}


def _topic(text):
    """Important words of an issue without the status words."""
    from src.utils import keywords
    return keywords(text) - STATUS_WORDS


def _settle(decisions, documents):
    """A pending decision becomes 'Decided' when a 'Decisions' or 'Completed' line in any document
    talks about the same thing without being undecided (e.g. a later meeting decided it).
    The same decision written in several documents is listed once."""
    from src.utils import DONE_SECTIONS
    settled_lines = [line.strip("- ").strip() for d in documents for s in d.sections
                     if s.heading.lower() in ("decisions", "decision", "decisions made") + DONE_SECTIONS
                     for line in s.text.splitlines()
                     if line.strip() and not any(w in line.lower() for w in DECISION_WORDS)]
    out = []
    for d in decisions:
        if any(similar(d["decision"], o["decision"], 3) for o in out):
            continue
        by = next((line for line in settled_lines if similar(d["decision"], line, 3)), None)
        out.append({**d, "status": "Decided" if by else "Pending", "decided_by": by})
    return out
