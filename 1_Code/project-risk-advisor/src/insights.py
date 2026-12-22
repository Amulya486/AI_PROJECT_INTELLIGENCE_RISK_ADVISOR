"""MILESTONE 4 - Task 1: data for the Project Insights and Risk Summary Dashboard.

The dashboard shows, on one page:
  - health score with its three dimensions                      (Milestone 3 health module)
  - task status breakdown and team workload                     (task list)
  - risk heat map: likelihood x impact, plus the top risks       (risk register)
  - scope summary: goals, milestone timeline with 'today' marker (scope agent)
  - open action items (overdue first), open blockers, pending decisions
This module only arranges results that the agents already produced; it adds no new analysis.
"""

from datetime import date

LEVELS = ["High", "Medium", "Low"]
BUCKETS = ["Done", "In Progress", "Not Started", "Overdue", "Blocked"]
BUCKET_COLOURS = {"Done": "#1f9d55", "In Progress": "#2f5bea", "Not Started": "#a7b1c6",
                  "Overdue": "#e39b14", "Blocked": "#d64545"}


def _bucket(row, today):
    status = row.get("Status", "").strip().lower()
    if status in ("done", "completed", "complete", "closed"):
        return "Done"
    if status == "blocked":
        return "Blocked"
    due = row.get("Due Date", "")
    try:
        if due and date.fromisoformat(due) < today:
            return "Overdue"
    except ValueError:
        pass
    return "In Progress" if status == "in progress" else "Not Started"


def build(kb, a):
    today = date.fromisoformat(a["analysis_date"])
    rows = kb.task_rows()

    # task status breakdown (donut) and team workload (stacked bars)
    counts = {b: 0 for b in BUCKETS}
    people = {}
    for r in rows:
        b = _bucket(r, today)
        counts[b] += 1
        who = r.get("Assignee") or r.get("Owner") or "Not assigned"
        people.setdefault(who, {b: 0 for b in BUCKETS})[b] += 1
    total = len(rows)
    donut, start = [], 0.0
    for b in BUCKETS:
        if counts[b]:
            share = 100 * counts[b] / total
            donut.append(f"{BUCKET_COLOURS[b]} {start:.1f}% {start + share:.1f}%")
            start += share
    roles = {p["person"]: p["role"] for p in a["scope"]["responsibilities"]}
    workload = [{"person": p, "role": roles.get(p, ""), "total": sum(c.values()),
                 "parts": [(b, c[b], 100 * c[b] / max(1, max(sum(x.values()) for x in people.values())))
                           for b in BUCKETS if c[b]]}
                for p, c in sorted(people.items(), key=lambda kv: -sum(kv[1].values()))]

    # risk heat map (likelihood rows x impact columns)
    register = a["documents"]["risk_register"]
    matrix = [[{"ids": [r["id"] for r in register if r["likelihood"] == lk and r["impact"] == im],
                "level": ("High" if LEVELS.index(lk) + LEVELS.index(im) <= 1 else
                          "Medium" if LEVELS.index(lk) + LEVELS.index(im) <= 2 else "Low")}
               for im in LEVELS] for lk in LEVELS]

    # milestone timeline with a 'today' marker
    ms = sorted(a["scope"]["milestones"], key=lambda m: m["due_date"])
    dates = [date.fromisoformat(m["due_date"]) for m in ms]
    task_dates = []
    for r in rows:
        try:
            task_dates.append(date.fromisoformat(r.get("Due Date", "")))
        except ValueError:
            pass
    start_d = min(dates + task_dates + [today]) if (dates or task_dates) else today
    end_d = max(dates + [today]) if dates else today
    span = max(1, (end_d - start_d).days)
    timeline = [{"code": m["milestone"].split()[0], "name": m["milestone"], "due": m["due_date"],
                 "pos": 100 * (d - start_d).days / span, "days": (d - today).days,
                 "state": "Passed" if d < today else ("Due soon" if (d - today).days <= 7 else "Upcoming")}
                for m, d in zip(ms, dates)]
    today_pos = 100 * (today - start_d).days / span

    # open action items: overdue first, then High priority, then by date
    order = {"Overdue": 0, "Open": 1}
    prio = {"High": 0, "Medium": 1, "Low": 2, "-": 3}
    actions = [x for x in a["documents"]["action_items"] if x["status"] != "Done"]
    actions.sort(key=lambda x: (order.get(x["status"], 2), prio.get(x["priority"], 3), str(x["due_date"])))

    return {
        "counts": counts, "total": total, "donut": ", ".join(donut) or "#e7ebf3 0% 100%",
        "colours": BUCKET_COLOURS, "workload": workload, "matrix": matrix, "levels": LEVELS,
        "top_risks": sorted(register, key=lambda r: LEVELS.index(r["rating"]))[:5],
        "timeline": timeline, "today_pos": today_pos, "start": start_d.isoformat(), "end": end_d.isoformat(),
        "open_actions": actions, "done_actions": len(a["documents"]["action_items"]) - len(actions),
        "open_issues": [i for i in a["blockers"]["issues"] if i["status"] == "Open"],
        "pending": [d for d in a["blockers"]["pending_decisions"] if d["status"] == "Pending"],
        "decided": [d for d in a["blockers"]["pending_decisions"] if d["status"] == "Decided"],
    }


def to_markdown(kb, a, ins, history=None, changes=None):
    """One-page insights and risk summary that can be downloaded and shared."""
    h, f = a["health"], a["risks"]["forecast"]
    out = [f"# {a['project']} - Project Insights and Risk Summary", "",
           f"Analysis date: {a['analysis_date']} · {len(kb.documents)} documents · {len(kb.chunks)} knowledge-base chunks", "",
           "## Health", "",
           f"**{h['overall']}/100 - {h['label']}**", ""]
    out += [f"- {d['name']}: {d['score']}/100 ({'; '.join(d['reasons'])})" for d in h["dimensions"]]
    out += ["", "## Delivery forecast", "", f"**{f['status']}** - {f.get('tasks_done', '-')} tasks done", ""]
    out += [f"- {r}" for r in f.get("reasons", [])]
    out += ["", "## Task status", ""] + [f"- {b}: {n}" for b, n in ins["counts"].items() if n]
    out += ["", "## Scope summary", "", "Goals:"] + [f"- {g['goal']}" for g in a["scope"]["goals"]]
    out += ["", "Milestones:"] + [f"- {t['name']} - {t['due']} ({t['state']}, {t['days']} days)" for t in ins["timeline"]]
    out += ["", "Team:"] + [f"- {w['person']} ({w['role'] or 'role not stated'}): {w['total']} tasks" for w in ins["workload"]]
    out += ["", "## Top risks", "", "| ID | Risk | Rating | Owner | Mitigation |", "|---|---|---|---|---|"]
    out += [f"| {r['id']} | {r['risk']} | {r['rating']} | {r['owner']} | {r['mitigation']} |" for r in ins["top_risks"]]
    out += ["", "## Open action items", "", "| ID | Action | Owner | Due | Status | Priority |", "|---|---|---|---|---|---|"]
    out += [f"| {x['id']} | {x['action']} | {x['owner']} | {x['due_date']} | {x['status']} | {x['priority']} |"
            for x in ins["open_actions"]]
    out += ["", "## Open blockers", ""] + ([f"- {i['issue']}" for i in ins["open_issues"]] or ["- none"])
    out += ["", "## Pending decisions", ""] + ([f"- {d['decision']}" for d in ins["pending"]] or ["- none"])
    if changes and changes.get("lines"):
        out += ["", "## What changed in the latest upload", ""] + [f"- {line}" for line in changes["lines"]]
    if history:
        out += ["", "## Upload history", ""]
        out += [f"- {e['time']}: {e['action']} - added {', '.join(e['added']) or '-'}"
                f"{'; replaced ' + ', '.join(e['replaced']) if e['replaced'] else ''} -> {e['total_chunks']} chunks"
                for e in history]
    return "\n".join(out) + "\n"
