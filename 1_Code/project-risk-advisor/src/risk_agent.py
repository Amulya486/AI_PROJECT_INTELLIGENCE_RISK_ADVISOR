"""MILESTONE 2 - Task 2: Risk Detection and Delivery Forecasting Agent.

Finds SCHEDULE RISKS, DEPENDENCY GAPS and DELIVERY CHALLENGES, and gives a DELIVERY FORECAST.

How it works:
  A) Task list checks (from the CSV):
       - Blocked task                         -> High risk
       - Overdue task (due date passed, not done) -> High risk
       - Dependency gap: a task depends on a task that is blocked,
         or that is due AFTER it                -> Medium risk
  B) Document checks (RAG search for risk-related chunks, then keyword rules):
       'pending', 'waiting', 'approval'            -> External dependency (High)
       'delay', 'behind schedule', 'late'          -> Schedule (High)
       'exam', 'holiday', 'leave', 'unavailable'   -> Team availability (Medium)
       'bug', 'error', 'crash', 'not working'      -> Technical (Medium)
     Issues that a later 'Completed' line says are fixed are ignored.
     The same problem mentioned in several documents is shown once, with all its sources.
  C) Delivery forecast:
       completed %  = done tasks / all tasks
       expected %   = time passed / total project time (first date -> final milestone)
       Likely Delayed if completed % is 20+ points behind expected %, or 2+ tasks are overdue
       At Risk        if behind expected %, or any task is blocked / overdue
       On Track       otherwise
"""

from datetime import date

from src.utils import find_dates, is_fixed, keywords, report_date, retrieve_lines, similar

QUESTIONS = ["risks delays behind schedule problems",
             "pending approval waiting dependency blocked",
             "exams holidays leave availability constraints",
             "bugs errors technical issues"]

TEXT_RULES = [  # (category, words, severity)
    ("External dependency", ["pending", "waiting", "approval", "not approved"], "High"),
    ("Schedule", ["delay", "behind schedule", "late", "slipped", "missed deadline"], "High"),
    ("Team availability", ["exam", "holiday", "leave", "unavailable", "vacation"], "Medium"),
    ("Technical", ["bug", "error", "crash", "not working", "fails"], "Medium"),
]


def _is_done(status):
    return status.strip().lower() in ("done", "completed", "complete", "closed")


def task_risks(rows, today):
    risks = []
    by_id = {r.get("Task ID"): r for r in rows}
    for r in rows:
        tid, name, status = r.get("Task ID", ""), r.get("Task", ""), r.get("Status", "")
        due = find_dates(r.get("Due Date", ""))
        due = due[0] if due else None

        if status.lower() == "blocked":
            risks.append({"risk": f"Task {tid} '{name}' is blocked", "category": "Blocked task",
                          "severity": "High", "sources": [r["_file"]]})
        if due and due < today and not _is_done(status):
            risks.append({"risk": f"Task {tid} '{name}' is overdue (due {due}, status '{status}')",
                          "category": "Overdue task", "severity": "High", "sources": [r["_file"]]})
        for dep_id in [d.strip() for d in r.get("Depends On", "").replace(";", ",").split(",") if d.strip()]:
            dep = by_id.get(dep_id)
            if dep is None or _is_done(status) or _is_done(dep.get("Status", "")):
                continue
            dep_due = find_dates(dep.get("Due Date", ""))
            if dep.get("Status", "").lower() == "blocked":
                risks.append({"risk": f"Task {tid} '{name}' depends on {dep_id}, which is blocked",
                              "category": "Dependency gap", "severity": "Medium", "sources": [r["_file"]]})
            elif due and dep_due and dep_due[0] > due:
                risks.append({"risk": f"Task {tid} is due {due} but depends on {dep_id}, which is only due {dep_due[0]}",
                              "category": "Dependency gap", "severity": "Medium", "sources": [r["_file"]]})
    return risks


def document_risks(kb):
    found = []
    for line, chunk in retrieve_lines(kb, QUESTIONS):
        if chunk.doc_type == "task_list" or chunk.section.lower() in ("completed", "decisions"):
            continue
        low = line.lower()
        for category, words, severity in TEXT_RULES:
            if any(w in low for w in words):
                if not is_fixed(line, kb.documents):
                    found.append({"risk": line, "category": category, "severity": severity,
                                  "sources": [chunk.source()]})
                break
    # the same problem in several documents -> one risk with all sources
    merged = []
    for r in found:
        same = next((m for m in merged if m["category"] == r["category"] and similar(m["risk"], r["risk"])), None)
        if same:
            same["sources"] += [s for s in r["sources"] if s not in same["sources"]]
        else:
            merged.append(r)
    return merged


def forecast(kb, rows, today, final_deadline):
    total = len(rows)
    done = sum(1 for r in rows if _is_done(r.get("Status", "")))
    blocked = sum(1 for r in rows if r.get("Status", "").lower() == "blocked")
    overdue = sum(1 for r in rows if (d := find_dates(r.get("Due Date", ""))) and d[0] < today
                  and not _is_done(r.get("Status", "")))
    completed_pct = round(100 * done / total) if total else 0

    all_dates = [d for doc in kb.documents for d in find_dates(doc.full_text())]
    start = min(all_dates) if all_dates else today
    if final_deadline and final_deadline > start:
        expected_pct = round(100 * min(max((today - start).days, 0), (final_deadline - start).days)
                             / (final_deadline - start).days)
    else:
        expected_pct = None

    reasons = []
    if expected_pct is not None and completed_pct < expected_pct:
        reasons.append(f"Only {completed_pct}% of tasks are done but {expected_pct}% of the time has passed")
    if blocked:
        reasons.append(f"{blocked} task(s) blocked")
    if overdue:
        reasons.append(f"{overdue} task(s) overdue")

    if (expected_pct is not None and completed_pct < expected_pct - 20) or overdue >= 2:
        status = "Likely Delayed"
    elif reasons:
        status = "At Risk"
    else:
        status = "On Track"
    return {"status": status, "tasks_done": f"{done} of {total}", "completed_percent": completed_pct,
            "expected_percent": expected_pct, "analysis_date": today.isoformat(),
            "final_deadline": final_deadline.isoformat() if final_deadline else None,
            "days_left": (final_deadline - today).days if final_deadline else None,
            "reasons": reasons or ["No blocked or overdue tasks and progress matches the time passed"]}


def run(kb, scope, today=None):
    today = today or report_date(kb.documents)
    rows = kb.task_rows()
    deadlines = [date.fromisoformat(m["due_date"]) for m in scope["milestones"]]
    final_deadline = max(deadlines) if deadlines else None
    risks = task_risks(rows, today) + document_risks(kb)
    order = {"High": 0, "Medium": 1, "Low": 2}
    risks.sort(key=lambda r: order[r["severity"]])
    for i, r in enumerate(risks, 1):
        r["id"] = f"R{i}"
    return {"risks": risks, "forecast": forecast(kb, rows, today, final_deadline)}
