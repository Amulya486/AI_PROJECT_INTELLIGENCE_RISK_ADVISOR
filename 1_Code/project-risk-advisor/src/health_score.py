"""MILESTONE 3 - Task 2: Project Health Scoring Module.

Gives the project an overall health score from 0 to 100, built from three dimensions
(each also 0-100, higher = healthier):

  1. Scope clarity (30%)  - are the goals, milestones and responsibilities written down?
        +25 goals found, +25 milestones with due dates found, +25 people with roles found,
        +25 x (share of tasks that have an owner AND a due date)
  2. Timeline risk (40%)  - is the project on schedule?
        starts from the delivery forecast: On Track 100, At Risk 60, Likely Delayed 30
        -10 for every overdue task, -10 if work done is behind the time passed
  3. Blocker count (30%)  - how much is stuck?
        100 - 20 per open issue - 10 per pending decision - 15 per overdue action item

  Overall = 0.3 x scope + 0.4 x timeline + 0.3 x blockers
  80-100 Healthy  |  50-79 Needs attention  |  0-49 Critical
"""

from src.utils import find_dates

WEIGHTS = {"scope_clarity": 0.3, "timeline_risk": 0.4, "blocker_count": 0.3}


def label(score):
    return "Healthy" if score >= 80 else "Needs attention" if score >= 50 else "Critical"


def scope_clarity(kb, scope):
    score, reasons = 0, []
    for key, name in (("goals", "goals"), ("milestones", "milestones with due dates")):
        if scope[key]:
            score += 25
            reasons.append(f"+25: {len(scope[key])} {name} found")
        else:
            reasons.append(f"+0: no {name} found")
    with_role = [p for p in scope["responsibilities"] if p["role"]]
    if with_role:
        score += 25
        reasons.append(f"+25: {len(with_role)} team members with roles")
    else:
        reasons.append("+0: no team roles found")
    rows = kb.task_rows()
    if rows:
        ok = sum(1 for r in rows if r.get("Assignee") and find_dates(r.get("Due Date", "")))
        pts = round(25 * ok / len(rows))
        score += pts
        reasons.append(f"+{pts}: {ok} of {len(rows)} tasks have an owner and a due date")
    else:
        reasons.append("+0: no task list uploaded")
    return score, reasons


def timeline_risk(risks, has_tasks):
    f = risks["forecast"]
    if not has_tasks:
        return 50, ["50: no task list, so the schedule cannot be checked"]
    base = {"On Track": 100, "At Risk": 60, "Likely Delayed": 30}[f["status"]]
    reasons = [f"{base}: delivery forecast is {f['status']}"]
    overdue = sum(1 for r in risks["risks"] if r["category"] == "Overdue task")
    score = base - 10 * overdue
    if overdue:
        reasons.append(f"-{10 * overdue}: {overdue} overdue task(s)")
    if f["expected_percent"] is not None and f["completed_percent"] < f["expected_percent"]:
        score -= 10
        reasons.append(f"-10: {f['completed_percent']}% done but {f['expected_percent']}% of the time passed")
    return max(score, 0), reasons


def blocker_count(blockers):
    open_issues = [i for i in blockers["issues"] if i["status"] == "Open"]
    pending = [d for d in blockers["pending_decisions"] if d["status"] == "Pending"]
    overdue = [a for a in blockers["action_items"] if a["status"] == "Overdue"]
    score = 100 - 20 * len(open_issues) - 10 * len(pending) - 15 * len(overdue)
    reasons = [f"-{20 * len(open_issues)}: {len(open_issues)} open issue(s)",
               f"-{10 * len(pending)}: {len(pending)} pending decision(s)",
               f"-{15 * len(overdue)}: {len(overdue)} overdue action item(s)"]
    return max(score, 0), reasons, {"open_issues": len(open_issues), "pending_decisions": len(pending),
                                    "overdue_actions": len(overdue)}


def run(kb, scope, risks, blockers):
    s, s_why = scope_clarity(kb, scope)
    t, t_why = timeline_risk(risks, bool(kb.task_rows()))
    b, b_why, counts = blocker_count(blockers)
    overall = round(WEIGHTS["scope_clarity"] * s + WEIGHTS["timeline_risk"] * t + WEIGHTS["blocker_count"] * b)
    return {"overall": overall, "label": label(overall),
            "dimensions": [
                {"name": "Scope clarity", "key": "scope_clarity", "score": s, "weight": "30%", "label": label(s), "reasons": s_why},
                {"name": "Timeline risk", "key": "timeline_risk", "score": t, "weight": "40%", "label": label(t), "reasons": t_why},
                {"name": "Blocker count", "key": "blocker_count", "score": b, "weight": "30%", "label": label(b), "reasons": b_why},
            ], "blocker_counts": counts}
