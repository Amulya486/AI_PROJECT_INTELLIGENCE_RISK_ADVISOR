"""MILESTONE 3 - Task 3: Conversational Project Intelligence Assistant.

Answers questions such as "Are we on track?" or "What are our biggest risks?" using ONLY the
uploaded documents.

How it works (RAG):
  1. RETRIEVE - the question is turned into a TF-IDF vector and the 3 most similar chunks are
                found in the knowledge base. They are shown under the answer as sources.
  2. UNDERSTAND - simple keyword rules decide what kind of question it is
                (on track?, risks, blockers, action items, decisions, milestones, goals, team,
                a person's work, health score, user stories). Names and milestone codes are recognised.
  3. ANSWER   - the answer is built from the agents' results (which come from the documents)
                and, for any other question, from the best-matching lines of the retrieved chunks.
                Every fact keeps its source.
  4. NO GUESSING - if nothing relevant is found, it says so instead of inventing an answer.
"""

import re

from src.utils import keywords

NOT_FOUND = "I could not find this in the uploaded documents."
MIN_SCORE = 0.12            # below this similarity a retrieved chunk is not considered relevant

INTENTS = [  # (intent, words) - checked in this order
    ("stories", ["user stor"]),
    ("overdue", ["overdue", "missed", "late task"]),
    ("health", ["health", "score", "how healthy", "how are we doing", "overall status"]),
    ("on_track", ["on track", "on schedule", "on time", "in time", "behind", "delay", "late", "forecast",
                  "finish", "progress", "will we", "miss the deadline", "meet the deadline"]),
    ("decisions", ["decision", "decide", "undecided"]),
    ("blockers", ["block", "stuck", "issue", "impediment", "waiting", "problem"]),
    ("risks", ["risk", "danger", "threat", "could go wrong", "worry", "concern"]),
    ("actions", ["action", "to do", "todo", "next step", "assigned", "pending task", "what should"]),
    ("milestones", ["milestone", "deliverable", "deadline", "due", "when is", "when will", "timeline"]),
    ("goals", ["goal", "objective", "aim", "scope", "purpose", "what is the project"]),
    ("team", ["team", "who is", "who are", "role", "responsible", "members"]),
]


# everyday question words that never make a question "about something not in the documents"
COMMON = set("""what which who whom whose when where why how many much there their them they does doing done have
has had will would could should shall can may might must are was were been being tell show give list explain
describe know need want please project projects team teams member members people person anyone anybody someone
everyone thing things anything everything work working worked going goes going next last first current currently
right now today yesterday tomorrow week weeks month day days time times date dates plan plans planned status state
open closed pending done finish finished complete completed start started still yet already soon late early
deadline deadlines schedule track overall main biggest top most important major any some other more less
should could would talk speak help ask about our ours your yours we us me my mine get got make made take give
risk risks issue issues problem problems block blocked blocking blocker blockers stuck action actions item items
decision decisions decide decided milestone milestones deliverable deliverables goal goals objective objectives
aim aims scope purpose role roles responsible owner owners task tasks health score healthy story stories user
users forecast progress behind delay delayed delays time summary summarise summarize report doing fine good bad
happen happening happened miss missed missing step steps overdue late slip slipping need needs needed
summary update updates latest new change changes changed help
during used use uses using say says said mention mentions mentioned happens kind type types each every both
between after before since until reason reasons cause caused because exactly also only just like way ways
number count total long often different same such than then written write document documents file files""".split())

# a document name in a free question limits the search to that kind of document
DOC_WORDS = {"srs": "srs", "requirement": "srs", "requirements": "srs", "specification": "srs",
             "proposal": "proposal", "meeting": "meeting_notes", "meetings": "meeting_notes",
             "minutes": "meeting_notes", "progress": "progress_report", "csv": "task_list"}


def unknown_topic_words(question, kb):
    """Specific words in the question that appear nowhere in the uploaded documents."""
    vocab = list(kb.vectorizer.vocabulary_)
    prefixes = {v[:5] for v in vocab}

    def in_documents(w):   # same first 5 letters, or a document word that starts with it ("exam" -> "exams")
        return w[:5] in prefixes if len(w) >= 5 else any(v.startswith(w) for v in vocab)

    return [w for w in keywords(question) if w not in COMMON and w + "s" not in COMMON and not in_documents(w)
            and not w.isdigit() and len(w) > 3]


def detect_intent(question, analysis):
    q = question.lower()
    for p in analysis["scope"]["responsibilities"]:
        if re.search(rf"\b{p['person'].lower()}\b", q):
            return "person", p
    for m in analysis["scope"]["milestones"]:
        code = m["milestone"].split()[0].lower()
        if re.search(rf"\b{re.escape(code)}\b", q) and re.fullmatch(r"[a-z]{1,2}\d+", code):
            return "milestone", m
    for intent, words in INTENTS:
        if any(w in q for w in words):
            return intent, None
    return "search", None


def _src(*sources):
    out = set()
    for group in sources:
        for s in (group if isinstance(group, list) else [group]):
            out.update(x.strip() for x in (s or "").split(", ") if x.strip())
    return sorted(out)


# ---------------------------------------------------------------- one function per question type
def a_on_track(a):
    f, h = a["risks"]["forecast"], a["health"]
    if f["final_deadline"] is None and f["tasks_done"] == "0 of 0":
        return ["I cannot tell yet: please upload a task list (CSV) with statuses and due dates."], []
    lines = [f"Not fully. The delivery forecast is **{f['status']}**." if f["status"] != "On Track"
             else "Yes. The delivery forecast is **On Track**.",
             f"{f['tasks_done']} tasks are done ({f['completed_percent']}%) and {f['expected_percent']}% of the project time "
             f"has passed (analysis date {f['analysis_date']}, final deadline {f['final_deadline']}, {f['days_left']} days left)."]
    lines += [f"- {r}" for r in f["reasons"]]
    lines.append(f"Project health score: {h['overall']}/100 ({h['label']}).")
    return lines, _src([r["sources"] for r in a["risks"]["risks"] if r["category"] in ("Blocked task", "Overdue task")][0]
                       if any(r["category"] in ("Blocked task", "Overdue task") for r in a["risks"]["risks"]) else [])


def a_risks(a):
    risks = a["risks"]["risks"]
    if not risks:
        return ["No risks were found in the documents."], []
    high = [r for r in risks if r["severity"] == "High"]
    lines = [f"There are {len(risks)} risks, {len(high)} of them High. The biggest ones:"]
    lines += [f"- **{r['category']}**: {r['risk']} _(source: {', '.join(r['sources'])})_" for r in (high or risks)[:4]]
    reg = {r["risk"]: r for r in a["documents"]["risk_register"]}
    if high and high[0]["risk"] in reg:
        lines.append(f"Suggested first step: {reg[high[0]['risk']]['mitigation']} (owner: {reg[high[0]['risk']]['owner']})")
    return lines, _src(*[r["sources"] for r in (high or risks)[:4]])


def a_blockers(a):
    issues = a["blockers"]["issues"]
    open_ = [i for i in issues if i["status"] == "Open"]
    if not issues:
        return ["No blockers or issues were found in the documents."], []
    lines = [f"{len(open_)} open blocker(s):"] + [f"- {i['issue']} _(source: {', '.join(i['sources'])})_" for i in open_]
    solved = [i for i in issues if i["status"] == "Resolved"]
    if solved:
        lines.append(f"Already resolved: " + "; ".join(f"{i['issue']} (fixed: \"{i['resolved_by']}\")" for i in solved))
    return lines, _src(*[i["sources"] for i in issues])


def a_actions(a):
    acts = a["documents"]["action_items"]
    open_ = [x for x in acts if x["status"] != "Done"]
    if not acts:
        return ["No action items were found in the documents."], []
    lines = [f"{len(open_)} open action item(s):"]
    lines += [f"- {x['id']} [{x['priority']}] {x['action']} - owner {x['owner']}, due {x['due_date']}" for x in open_]
    done = [x for x in acts if x["status"] == "Done"]
    if done:
        lines.append(f"Done: " + "; ".join(f"{x['action']} ({x['owner']})" for x in done))
    return lines, _src([x["source"] for x in acts])


def decisions_made(kb):
    """Lines written under a 'Decisions' heading in any document (not the ones still to be decided)."""
    from src.blocker_agent import DECISION_WORDS
    return [(line.strip("- ").strip(), f"{d.name} > {s.heading}") for d in kb.documents for s in d.sections
            if s.heading.lower() in ("decisions", "decision", "decisions made") for line in s.text.splitlines()
            if line.strip() and not any(w in line.lower() for w in DECISION_WORDS)]


def a_decisions(a, kb):
    all_d, made = a["blockers"]["pending_decisions"], decisions_made(kb)
    d = [x for x in all_d if x["status"] == "Pending"]
    for x in all_d:                                          # decided later -> show with the decisions made
        if x["status"] == "Decided" and x["decided_by"] not in [t for t, _ in made]:
            made.append((x["decided_by"], x["source"]))
    if not d and not made:
        return ["No decisions were found in the documents."], []
    lines = []
    if made:
        lines += ["Decisions already made:"] + [f"- {t} _(source: {src})_" for t, src in made]
    if d:
        lines += [f"{len(d)} decision(s) still pending:"] + [f"- {x['decision']} _(source: {x['source']})_" for x in d]
    else:
        lines += ["No decisions are still pending."]
    return lines, _src([x["source"] for x in d], [src for _, src in made])


def a_milestones(a, only=None):
    ms = [only] if only else a["scope"]["milestones"]
    if not ms:
        return ["No milestones with dates were found in the documents."], []
    fc = a["risks"]["forecast"]
    lines = [f"- **{m['milestone']}** is due on {m['due_date']} _(source: {m['source']})_" for m in ms]
    if not only:
        lines.insert(0, f"The project has {len(ms)} milestone(s):")
    lines.append(f"Current delivery forecast: {fc['status']}.")
    return lines, _src([m["source"] for m in ms])


def a_goals(a):
    g = a["scope"]["goals"]
    if not g:
        return ["No project goals were found in the documents."], []
    return ([f"{a['project']} has {len(g)} goal(s):"] + [f"- {x['goal']}" for x in g], _src([x["source"] for x in g]))


def a_team(a):
    people = a["scope"]["responsibilities"]
    if not people:
        return ["No team members were found in the documents."], []
    lines = ["The team:"]
    for p in people:
        open_tasks = [t for t in p["tasks"] if "(Done)" not in t]
        lines.append(f"- **{p['person']}**{' - ' + p['role'] if p['role'] else ''}: {len(p['tasks'])} task(s), "
                     f"{len(open_tasks)} not done")
    return lines, _src([p["source"] for p in people])


def a_person(a, p):
    acts = [x for x in a["documents"]["action_items"] if x["owner"] == p["person"]]
    lines = [f"**{p['person']}**" + (f" is the {p['role']}." if p["role"] else ".")]
    if p["tasks"]:
        lines.append("Tasks: " + "; ".join(p["tasks"]))
    if acts:
        lines.append("Action items: " + "; ".join(f"{x['action']} ({x['status']})" for x in acts))
    risks = [r for r in a["documents"]["risk_register"] if r["owner"] == p["person"]]
    if risks:
        lines.append("Owns risks: " + "; ".join(f"{r['id']} {r['risk']}" for r in risks))
    return lines, _src(p["source"], [x["source"] for x in acts])


def a_health(a):
    h = a["health"]
    lines = [f"Overall health score: **{h['overall']}/100 ({h['label']})**."]
    lines += [f"- {d['name']}: {d['score']}/100 - " + "; ".join(d["reasons"]) for d in h["dimensions"]]
    return lines, []


def a_overdue(a):
    tasks = [r for r in a["risks"]["risks"] if r["category"] == "Overdue task"]
    acts = [x for x in a["documents"]["action_items"] if x["status"] == "Overdue"]
    if not tasks and not acts:
        return [f"Nothing is overdue on {a['analysis_date']}."], []
    lines = [f"Overdue on {a['analysis_date']}:"] + [f"- {r['risk']}" for r in tasks] + [
        f"- Action item: {x['action']} ({x['owner']}, due {x['due_date']})" for x in acts]
    return lines, _src(*[r["sources"] for r in tasks], [x["source"] for x in acts])


def a_stories(a):
    s = a["documents"]["user_stories"]
    if not s:
        return ["No user stories could be generated (no goals found)."], []
    return [f"- {x['id']}: {x['story']}" for x in s], _src([x["source"] for x in s])


def a_search(question, hits, kb=None):
    """Any other question: return the lines of the retrieved chunks that share the most words with it.
    A document name in the question ('What does the SRS say about photos?') limits the search to it."""
    words = [w for w in keywords(question) if w not in COMMON]
    types = {DOC_WORDS[w] for w in words if w in DOC_WORDS}
    words = [w for w in words if w not in DOC_WORDS] or list(keywords(question))
    qk = {w[:5] for w in words}
    if kb is not None:
        # a question that names a section ('What are the non-functional requirements?') gets that section
        asked = {w[:5] for w in keywords(question) if w not in COMMON}
        for chunk in kb.chunks:
            if asked and asked <= {w[:5] for w in keywords(chunk.section)}:
                same = [c for c in kb.chunks if c.doc_name == chunk.doc_name and c.section == chunk.section]
                lines = [l.strip("- ") for c in same for l in c.text.splitlines() if l.strip()][:8]
                src = chunk.source()
                return [f"{chunk.section} ({chunk.doc_name}):"] + [f"- {l}" for l in lines] + [f"_(source: {src})_"], [src]
        hits = kb.search(question + " " + " ".join(words), k=8)
        if types:
            hits = [(c, sc) for c, sc in hits if c.doc_type in types] or hits
    scored = []
    for chunk, score in hits:
        if score < (0.01 if types else MIN_SCORE):
            continue
        for line in chunk.text.splitlines():
            overlap = len(qk & {w[:5] for w in keywords(line)})
            if overlap:
                scored.append((overlap, score, line.strip("- "), chunk.source()))
    if not scored:
        return [NOT_FOUND], []
    scored.sort(key=lambda x: (-x[0], -x[1]))
    best = scored[:3]
    return ["From the documents:"] + [f"- {line} _(source: {src})_" for _, _, line, src in best], _src([b[3] for b in best])


def answer(kb, analysis, question):
    """Return {'question', 'answer' (list of lines), 'intent', 'sources' (retrieved passages)}."""
    question = question.strip()
    # search with the question + its singular word forms ("payments" also finds "payment")
    hits = kb.search(question + " " + " ".join(keywords(question)), k=3)
    passages = [{"source": c.source(), "text": c.text, "score": round(s, 2)} for c, s in hits if s >= MIN_SCORE]
    intent, item = detect_intent(question, analysis)
    missing = unknown_topic_words(question, kb)
    if missing and intent not in ("person", "milestone"):
        return {"question": question, "intent": "not_in_documents", "cited": [], "sources": [],
                "answer": [NOT_FOUND, f"The uploaded documents do not mention: {', '.join(sorted(missing))}."]}
    handlers = {"on_track": a_on_track, "risks": a_risks, "blockers": a_blockers, "actions": a_actions,
                "milestones": a_milestones, "goals": a_goals, "team": a_team,
                "health": a_health, "stories": a_stories, "overdue": a_overdue}
    if intent == "person":
        lines, cited = a_person(analysis, item)
    elif intent == "milestone":
        lines, cited = a_milestones(analysis, item)
    elif intent == "decisions":
        lines, cited = a_decisions(analysis, kb)
    elif intent in handlers:
        lines, cited = handlers[intent](analysis)
    else:
        lines, cited = a_search(question, hits, kb)
        if lines == [NOT_FOUND]:
            missing = unknown_topic_words(question, kb)
            if missing:
                lines = [NOT_FOUND, f"The uploaded documents do not mention: {', '.join(sorted(missing))}."]
    if lines == [NOT_FOUND]:
        passages = []
    return {"question": question, "intent": intent, "answer": lines, "cited": cited, "sources": passages}
