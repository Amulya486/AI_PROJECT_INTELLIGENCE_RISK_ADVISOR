"""MILESTONE 3 - Task 1: Documentation Generation Agent.

Produces three documents from the ingested project content:
  1. USER STORIES   - one per project goal (and per 'shall' requirement line):
                      "As a <role>, I want <goal>, so that <benefit>"
                      role    = the people named in the goal ("Let students ..." -> student)
                      benefit = chosen from the goal's main verb (search -> find what I need quickly)
                      acceptance criteria = related tasks from the task list + the related milestone
  2. RISK REGISTER  - every risk from the Risk agent with likelihood, impact, owner, mitigation, status
  3. ACTION ITEM LIST - every action item from the Blocker agent with priority, plus a follow-up
                      action for every open issue that nobody is assigned to yet
Each item keeps its source. The documents can be downloaded as Markdown or CSV.
"""

import csv
import io
import re
from datetime import date

from src.utils import keywords, retrieve_lines

ROLE_WORDS = {"students": "student", "student": "student", "staff": "staff member", "teachers": "teacher",
              "teacher": "teacher", "users": "user", "user": "user", "customers": "customer", "patients": "patient",
              "doctors": "doctor", "parents": "parent", "admins": "administrator", "admin": "administrator",
              "managers": "manager", "members": "team member", "librarian": "librarian", "employees": "employee",
              "wardens": "warden", "warden": "warden", "workers": "worker", "worker": "worker"}

BENEFIT_BY_VERB = {
    "search": "I can find what I need quickly", "find": "I can find what I need quickly",
    "reserve": "it is kept for me until I collect it", "book": "my place is kept for me",
    "order": "I do not have to wait in a queue", "buy": "I do not have to wait in a queue",
    "pay": "I can pay without cash", "see": "I can act on it straight away", "view": "I can act on it straight away",
    "track": "I always know the current status", "check": "I always know the current status",
    "get": "I do not miss anything important", "receive": "I do not miss anything important",
    "upload": "all my files are in one place", "share": "everyone has the same information",
    "manage": "I can keep everything organised", "update": "the information is always correct",
    "register": "I can start using the service", "login": "my data stays private", "chat": "I get help quickly",
    "raise": "my problem reaches the right person", "assign": "every job has a clear owner",
    "reopen": "a problem that comes back is not ignored", "export": "I can share it with others",
    "mark": "everyone knows the latest status", "rate": "the service keeps improving",
}

MITIGATION = {
    "Blocked task": "Escalate the blocker today and agree a workaround so dependent tasks can continue.",
    "Overdue task": "Re-plan the task with its owner, set a new date and check whether a milestone moves.",
    "Dependency gap": "Finish or unblock the prerequisite first, or change the order of the work.",
    "External dependency": "Follow up in writing with the external party, agree a date and prepare a fallback.",
    "Schedule": "Cut or postpone low-priority scope and review progress every week.",
    "Team availability": "Plan work before or after the unavailable period and move deadlines that fall inside it.",
    "Technical": "Give the problem an owner, fix it and add a test so it does not come back.",
}

LIKELIHOOD = {"Blocked task": "High", "Overdue task": "High", "Dependency gap": "High"}


GENERIC = {"scree", "phone", "mobil", "syste", "proje", "task", "app", "using", "new", "one", "user", "stude"}


def related(a, b, ignore=frozenset()):
    """True if two texts share an important word (compared on their first 5 letters,
    ignoring very common words like 'screen' or 'phone', and any words in `ignore`)."""
    ka = {w[:5] for w in keywords(a)} - GENERIC - ignore
    kb_ = {w[:5] for w in keywords(b)} - GENERIC - ignore
    return bool(ka & kb_)


def project_words(texts):
    """Words used in at least half of the goals (e.g. 'complaint' in a complaint app) say nothing
    about which task belongs to which goal, so they are ignored when matching (only for 3+ goals)."""
    if len(texts) < 3:
        return frozenset()
    sets = [{w[:5] for w in keywords(t)} for t in texts]
    return frozenset(w for w in set().union(*sets) if sum(w in x for x in sets) * 2 >= len(sets))


# ---------------------------------------------------------------- 1. user stories
def _story_from_sentence(text):
    words = re.sub(r"[.!]$", "", text.strip()).split()
    if words and words[0].lower() in ("let", "allow", "enable", "help"):
        words = words[1:]
    if words and words[0].lower() == "the":
        words = words[1:]
    # the role is every word before the first known verb ("canteen staff see ..." -> role "canteen staff")
    for i, w in enumerate(words):
        if w.lower() in BENEFIT_BY_VERB and i > 0:
            who = " ".join(words[:i]).lower()
            role = ROLE_WORDS.get(who.split()[-1], who)
            if who.split()[-1] in ROLE_WORDS and len(who.split()) > 1:
                role = " ".join(who.split()[:-1] + [ROLE_WORDS[who.split()[-1]]])
            want = " ".join(words[i:])
            benefit = BENEFIT_BY_VERB[w.lower()]
            break
    else:
        role = "user"
        if words and words[0].lower() in ROLE_WORDS:       # 'users send ...' -> role user, want 'send ...'
            role, words = ROLE_WORDS[words[0].lower()], words[1:]
        want, benefit = " ".join(words)[:1].lower() + " ".join(words)[1:], "the project goal is met"
    want = re.sub(r"\btheir\b", "my", re.sub(r"\bthey\b", "I", re.sub(r"\bthem\b", "me", want)))
    article = "an" if role[:1].lower() in "aeio" else "a"
    return f"As {article} {role}, I want to {want}, so that {benefit}."


def requirement_to_goal(line):
    """SRS line -> goal sentence:  'FR-2: The system shall let students raise ...' -> 'Let students raise ...'
    and 'Wardens should be able to assign ...' -> 'Let wardens assign ...'."""
    text = re.sub(r"^(FR|NFR|R)[- ]?\d+[:.)]?\s*", "", line.strip(), flags=re.I)
    text = re.sub(r"^(the )?(system|app|application) (shall|should|must) (let|allow|enable) ", "Let ", text, flags=re.I)
    text = re.sub(r"^(the )?(system|app|application) (shall|should|must) ", "Let users ", text, flags=re.I)
    text = re.sub(r"^(.+?) (should|shall) be able to ", r"Let \1 ", text, flags=re.I)
    return re.sub(r"^Let (\w+(?: \w+)?) to ", r"Let \1 ", text)


def user_stories(kb, scope):
    sources = [(g["goal"], g["source"]) for g in scope["goals"]]
    for line, chunk in retrieve_lines(kb, ["the system shall requirement", "users should be able to"]):
        if re.search(r"\b(shall|should be able to)\b", line, re.I) and chunk.doc_type != "task_list":
            goal = requirement_to_goal(line)
            # skip a requirement that repeats a goal we already have (60% of its words are in that goal)
            words = keywords(goal)
            if words and not any(len(words & keywords(g)) >= 0.6 * len(words) for g, _ in sources):
                sources.append((goal, chunk.source()))
    milestones = scope["milestones"]
    ignore = project_words([g["goal"] for g in scope["goals"]])
    stories = []
    for i, (text, src) in enumerate(sources, 1):
        tasks = [r for r in kb.task_rows() if related(text, r.get("Task", ""), ignore)]
        ms = next((m for m in milestones if related(text, m["milestone"], ignore)), None)
        due = [r.get("Due Date", "") for r in tasks if r.get("Due Date")]
        if not ms and due:   # no milestone named like the story: the first milestone after its last task
            ms = next((m for m in sorted(milestones, key=lambda m: m["due_date"]) if m["due_date"] >= max(due)), None)
        criteria = [f"Task {r.get('Task ID')} '{r.get('Task')}' is completed - currently {r.get('Status')} ({r.get('Assignee', '?')})"
                    for r in tasks]
        if ms:
            criteria.append(f"Delivered with {ms['milestone']} by {ms['due_date']}")
        priority = "Must have" if ms and milestones and ms is milestones[0] else ("Should have" if ms else "Could have")
        done = bool(tasks) and all(r.get("Status", "").lower() == "done" for r in tasks)
        stories.append({"id": f"US-{i}", "story": _story_from_sentence(text), "acceptance_criteria": criteria
                        or ["Agreed with the team when the work is planned"], "priority": priority,
                        "status": "Done" if done else "In progress" if any(r.get("Status", "").lower() != "not started" for r in tasks) else "To do",
                        "source": src})
    return stories


# ---------------------------------------------------------------- 2. risk register
def _owner_for(text, kb, scope):
    m = re.search(r"Task (\w+)\b", text)
    rows = kb.task_rows()
    if m:
        row = next((r for r in rows if r.get("Task ID") == m.group(1)), None)
        if row and row.get("Assignee"):
            return row["Assignee"]
    for p in scope["responsibilities"]:
        if re.search(rf"\b{re.escape(p['person'])}\b", text):
            return p["person"]
    row = next((r for r in rows if related(text, r.get("Task", "")) and r.get("Assignee")), None)
    return row["Assignee"] if row else "Project lead"


def risk_register(kb, scope, risks):
    register = []
    for i, r in enumerate(risks["risks"], 1):
        likelihood = LIKELIHOOD.get(r["category"], "High" if re.search(r"\bstill\b|pending", r["risk"], re.I) else "Medium")
        impact = r["severity"]
        points = {"High": 3, "Medium": 2, "Low": 1}
        product = points[likelihood] * points[impact]          # likelihood x impact
        rating = "High" if product >= 6 else "Medium" if product >= 3 else "Low"
        register.append({"id": f"RR-{i}", "risk": r["risk"], "category": r["category"], "likelihood": likelihood,
                         "impact": impact, "rating": rating, "owner": _owner_for(r["risk"], kb, scope),
                         "mitigation": MITIGATION.get(r["category"], "Review with the team and agree an owner."),
                         "status": "Open", "source": ", ".join(r["sources"])})
    return register


# ---------------------------------------------------------------- 3. action item list
def action_items(kb, scope, blockers, today):
    out = []
    for a in blockers["action_items"]:
        due = date.fromisoformat(a["due_date"]) if a["due_date"] else None
        if a["status"] == "Done":
            priority = "-"
        elif a["status"] == "Overdue" or (due and (due - today).days <= 7):
            priority = "High"
        else:
            priority = "Medium"
        out.append({"action": a["action"][:1].upper() + a["action"][1:], "owner": a["owner"],
                    "due_date": a["due_date"] or "Not set", "status": a["status"], "priority": priority,
                    "source": a["source"], "proof": a["evidence_of_completion"] or ""})
    for issue in blockers["issues"]:
        if issue["status"] != "Open" or any(related(issue["issue"], a["action"]) and a["status"] != "Done" for a in out):
            continue
        out.append({"action": f"Follow up and resolve: {issue['issue'].rstrip('.')}",
                    "owner": _owner_for(issue["issue"], kb, scope), "due_date": "As soon as possible",
                    "status": "Open", "priority": "High", "source": ", ".join(issue["sources"]),
                    "proof": "Generated for an open issue with no assigned action"})
    order = {"High": 0, "Medium": 1, "-": 2}
    out.sort(key=lambda x: order[x["priority"]])
    return [{"id": f"ACT-{i}", **a} for i, a in enumerate(out, 1)]


# ---------------------------------------------------------------- export
def to_markdown(project, docs):
    md = [f"# {project} - Generated Project Documents", "", "## 1. User stories", ""]
    for s in docs["user_stories"]:
        md += [f"**{s['id']}** ({s['priority']}, {s['status']}): {s['story']}", "", "Acceptance criteria:"]
        md += [f"- {c}" for c in s["acceptance_criteria"]] + [f"_Source: {s['source']}_", ""]
    md += ["## 2. Risk register", "", "| ID | Risk | Category | Likelihood | Impact | Rating | Owner | Mitigation | Status |",
           "|---|---|---|---|---|---|---|---|---|"]
    md += [f"| {r['id']} | {r['risk']} | {r['category']} | {r['likelihood']} | {r['impact']} | {r['rating']} | "
           f"{r['owner']} | {r['mitigation']} | {r['status']} |" for r in docs["risk_register"]]
    md += ["", "## 3. Action items", "", "| ID | Action | Owner | Due | Status | Priority |", "|---|---|---|---|---|---|"]
    md += [f"| {a['id']} | {a['action']} | {a['owner']} | {a['due_date']} | {a['status']} | {a['priority']} |"
           for a in docs["action_items"]]
    return "\n".join(md) + "\n"


def to_csv(rows):
    if not rows:
        return ""
    buf = io.StringIO()
    flat = [{k: ("; ".join(v) if isinstance(v, list) else v) for k, v in r.items()} for r in rows]
    w = csv.DictWriter(buf, fieldnames=list(flat[0].keys()))
    w.writeheader()
    w.writerows(flat)
    return buf.getvalue()


def run(kb, scope, risks, blockers, today):
    return {"user_stories": user_stories(kb, scope), "risk_register": risk_register(kb, scope, risks),
            "action_items": action_items(kb, scope, blockers, today)}
