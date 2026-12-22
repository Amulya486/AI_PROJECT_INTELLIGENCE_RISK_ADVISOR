"""AI Project Intelligence & Risk Advisor - Milestones 1 to 4 (command-line version).
The same features are in the website:  python app.py

Commands
  python main.py build sample_project          Milestone 1: read documents + build the RAG knowledge base
  python main.py ask "Why is the database blocked?"   search the knowledge base
  python main.py agents                         Milestone 2: run the 3 agents and write output/report.md
  python main.py docs                           Milestone 3: user stories, risk register, action items -> output/
  python main.py health                         Milestone 3: project health score with dimensions
  python main.py chat "Are we on track?"        Milestone 3: ask the AI assistant (no question = chat mode)
  python main.py all sample_project             build + agents + docs + health in one go
  python main.py add new_notes.docx             Milestone 4: add a file (or a folder of files) to the knowledge base
                                                and show what changed
  python main.py watch inbox                    Milestone 4: watch a folder - every new or changed file is added
                                                automatically (Ctrl+C to stop)
  python main.py history                        Milestone 4: list every upload made to the knowledge base
Add  --date 2026-04-02  to analyse as if it were that day.
"""

import argparse
import json
import os
from datetime import date

from src import blocker_agent, doc_agent, risk_agent, scope_agent
from src.analysis import run_all
from src.assistant import answer
from src.changes import compare
from src.ingestion import SUPPORTED, load_document, load_folder
from src.rag import KnowledgeBase

KB_FOLDER = "knowledge_base"
OUT_FOLDER = "output"


def build(folder):
    print(f"\n[Milestone 1] Reading documents from '{folder}' ...")
    documents = load_folder(folder)
    for d in documents:
        print(f"  {d.name:<22} {d.file_type.upper():<5} type: {d.doc_type:<16} sections: {len(d.sections)}")
    kb = KnowledgeBase.build(documents)
    kb.save(KB_FOLDER)
    print(f"\n  Chunks created : {len(kb.chunks)}")
    print(f"  Embedding size : {kb.vectors.shape[1]} numbers per chunk (TF-IDF)")
    print(f"  Saved to       : {KB_FOLDER}/")
    return kb


def ask(question, k=3):
    kb = KnowledgeBase.load(KB_FOLDER)
    print(f"\nQuestion: {question}\n")
    for chunk, score in kb.search(question, k=k):
        print(f"  [{score:.2f}] {chunk.source()}")
        for line in chunk.text.splitlines():
            print(f"         {line}")
        print()


def run_agents(today=None):
    kb = KnowledgeBase.load(KB_FOLDER)
    scope = scope_agent.run(kb)
    risks = risk_agent.run(kb, scope, today)
    blockers = blocker_agent.run(kb, today)
    result = {"scope": scope, "risks": risks, "blockers": blockers}
    os.makedirs(OUT_FOLDER, exist_ok=True)
    with open(os.path.join(OUT_FOLDER, "report.json"), "w") as f:
        json.dump(result, f, indent=2)
    report = make_report(result)
    with open(os.path.join(OUT_FOLDER, "report.md"), "w") as f:
        f.write(report)
    print(report)
    print(f"Saved: {OUT_FOLDER}/report.md and {OUT_FOLDER}/report.json")
    return result


def make_report(r):
    s, k, b = r["scope"], r["risks"], r["blockers"]
    out = ["# Project Intelligence Report", ""]

    out += ["## Agent 1 - Scope and Deliverables", "", "**Goals**"]
    out += [f"- {g['goal']}  _(source: {g['source']})_" for g in s["goals"]] or ["- none found"]
    out += ["", "**Milestones**"]
    out += [f"- {m['milestone']} - due {m['due_date']}  _(source: {m['source']})_" for m in s["milestones"]] or ["- none found"]
    out += ["", "**Responsibilities**"]
    for p in s["responsibilities"]:
        out.append(f"- {p['person']}" + (f" ({p['role']})" if p["role"] else "") + ": " + (", ".join(p["tasks"]) or "no tasks"))
    out += ["", "**Timeline**"]
    out += [f"- {e['date']}  {e['event']} [{e['type']}]" for e in s["timeline"]]

    f = k["forecast"]
    out += ["", "## Agent 2 - Risks and Delivery Forecast", "",
            f"**Delivery forecast: {f['status']}**  (analysis date {f['analysis_date']}, "
            f"final deadline {f['final_deadline']}, {f['days_left']} days left)",
            f"- Tasks done: {f['tasks_done']} ({f['completed_percent']}%), time passed: {f['expected_percent']}%"]
    out += [f"- {reason}" for reason in f["reasons"]]
    out += ["", "**Risks**"]
    out += [f"- {x['id']} [{x['severity']}] {x['category']}: {x['risk']}  _(sources: {', '.join(x['sources'])})_"
            for x in k["risks"]] or ["- none found"]

    out += ["", "## Agent 3 - Blockers and Action Items", "", "**Action items**"]
    out += [f"- [{a['status']}] {a['owner']}: {a['action']}" + (f" (due {a['due_date']})" if a["due_date"] else "")
            + (f"  - done: \"{a['evidence_of_completion']}\"" if a["evidence_of_completion"] else "")
            for a in b["action_items"]] or ["- none found"]
    out += ["", "**Pending decisions**"]
    out += [f"- [{d['status']}] {d['decision']}  _(source: {d['source']})_" for d in b["pending_decisions"]] or ["- none found"]
    out += ["", "**Issues / blockers**"]
    out += [f"- [{i['status']}] {i['issue']}  _(sources: {', '.join(i['sources'])})_"
            + (f"  - fixed: \"{i['resolved_by']}\"" if i["resolved_by"] else "") for i in b["issues"]] or ["- none found"]
    return "\n".join(out) + "\n"


def run_docs(today=None):
    kb = KnowledgeBase.load(KB_FOLDER)
    a = run_all(kb, today)
    d = a["documents"]
    os.makedirs(OUT_FOLDER, exist_ok=True)
    files = {"generated_documents.md": doc_agent.to_markdown(a["project"], d),
             "user_stories.csv": doc_agent.to_csv(d["user_stories"]),
             "risk_register.csv": doc_agent.to_csv(d["risk_register"]),
             "action_items.csv": doc_agent.to_csv(d["action_items"])}
    for name, text in files.items():
        with open(os.path.join(OUT_FOLDER, name), "w", newline="") as f:
            f.write(text)
    print(f"\n[Milestone 3] Documentation Generation Agent - {a['project']}\n")
    print("USER STORIES")
    for s in d["user_stories"]:
        print(f"  {s['id']} [{s['priority']}] {s['story']}")
        for c in s["acceptance_criteria"]:
            print(f"        - {c}")
    print("\nRISK REGISTER")
    for r in d["risk_register"]:
        print(f"  {r['id']} [{r['rating']}] {r['risk']}  (likelihood {r['likelihood']}, impact {r['impact']}, owner {r['owner']})")
        print(f"        mitigation: {r['mitigation']}")
    print("\nACTION ITEMS")
    for x in d["action_items"]:
        print(f"  {x['id']} [{x['priority']}] {x['status']:<7} {x['owner']:<10} {x['action']}  (due {x['due_date']})")
    print(f"\nSaved: {', '.join(OUT_FOLDER + '/' + n for n in files)}")
    return a


def run_health(today=None):
    a = run_all(KnowledgeBase.load(KB_FOLDER), today)
    h = a["health"]
    print(f"\n[Milestone 3] Project Health Score - {a['project']}\n")
    print(f"  OVERALL: {h['overall']}/100  ({h['label']})\n")
    for d in h["dimensions"]:
        bar = "#" * (d["score"] // 5) + "." * (20 - d["score"] // 5)
        print(f"  {d['name']:<14} [{bar}] {d['score']:>3}/100  weight {d['weight']}")
        for r in d["reasons"]:
            print(f"                 {r}")
    return h


def chat(question=None, today=None):
    kb = KnowledgeBase.load(KB_FOLDER)
    a = run_all(kb, today)

    def show(q):
        r = answer(kb, a, q)
        print("\nAssistant:")
        for line in r["answer"]:
            print("  " + line.replace("**", "").replace("_(", "(").replace(")_", ")"))
        if r["sources"]:
            print("  Retrieved passages: " + "; ".join(f"{p['source']} ({p['score']})" for p in r["sources"]))

    if question:
        show(question)
        return
    print(f"AI Project Assistant - {a['project']}. Ask about the project (empty line to quit).")
    print("Try: Are we on track? | What are our biggest risks? | What is Neha working on?")
    while True:
        try:
            q = input("\nYou: ").strip()
        except EOFError:
            break
        if not q:
            break
        show(q)


# ---------------------------------------------------------------- Milestone 4: incremental upload
def _load_paths(path):
    if os.path.isdir(path):
        return load_folder(path)
    return [load_document(path)]


def add(path, today=None):
    """Add new documents to the saved knowledge base, run every agent again and print the changes."""
    kb = KnowledgeBase.load(KB_FOLDER)
    before = run_all(kb, today)
    entry = kb.add_documents(_load_paths(path))
    kb.save(KB_FOLDER)
    after = run_all(kb, today)
    print(f"\n[Milestone 4] Knowledge base updated - {after['project']}")
    print(f"  Added    : {', '.join(entry['added']) or '-'}")
    print(f"  Replaced : {', '.join(entry['replaced']) or '-'}")
    print(f"  Chunks   : +{entry['new_chunks']} new, -{entry['removed_chunks']} old  ->  {entry['total_chunks']} in total"
          f" ({entry['total_documents']} documents)")
    print("\n  What changed:")
    for line in compare(before, after)["lines"]:
        print(f"   - {line}")
    return after


def watch(folder, every=3, rounds=None):
    """Check a folder every few seconds; new or changed files are added automatically."""
    import time
    seen = {}
    print(f"[Milestone 4] Watching '{folder}' - drop meeting notes or progress updates in it (Ctrl+C to stop)")
    n = 0
    while rounds is None or n < rounds:
        n += 1
        for name in sorted(os.listdir(folder)):
            path = os.path.join(folder, name)
            if not name.lower().endswith(SUPPORTED):
                continue
            stamp = os.path.getmtime(path)
            if seen.get(name) != stamp:
                seen[name] = stamp
                if os.path.exists(os.path.join(KB_FOLDER, "chunks.json")):
                    add(path)
                else:
                    build(folder)
                    break
        if rounds is None or n < rounds:
            time.sleep(every)


def history():
    kb = KnowledgeBase.load(KB_FOLDER)
    print("\n[Milestone 4] Upload history")
    for i, h in enumerate(kb.history, 1):
        print(f"  {i}. {h['time']}  {h['action']}: +{', '.join(h['added']) or '-'}"
              f"{'  replaced ' + ', '.join(h['replaced']) if h['replaced'] else ''}"
              f"  ->  {h['total_documents']} documents, {h['total_chunks']} chunks")


def main():
    try:
        _main()
    except (ValueError, FileNotFoundError) as e:
        raise SystemExit(f"Error: {e}")


def _main():
    p = argparse.ArgumentParser(description="AI Project Intelligence & Risk Advisor")
    p.add_argument("command", choices=["build", "ask", "agents", "docs", "health", "chat", "all",
                                        "add", "watch", "history"])
    p.add_argument("value", nargs="?", help="folder (build/all/watch), file or folder (add) or question (ask/chat)")
    p.add_argument("--date", help="analysis date YYYY-MM-DD (default: latest 'Date:' in the documents)")
    a = p.parse_args()
    today = date.fromisoformat(a.date) if a.date else None

    if a.command == "build":
        build(a.value or "sample_project")
    elif a.command == "ask":
        ask(a.value or "What are the risks?")
    elif a.command == "agents":
        run_agents(today)
    elif a.command == "docs":
        run_docs(today)
    elif a.command == "health":
        run_health(today)
    elif a.command == "chat":
        chat(a.value, today)
    elif a.command == "add":
        if not a.value:
            raise ValueError("Give a file or folder to add, e.g.  python main.py add new_meeting_notes.docx")
        add(a.value, today)
    elif a.command == "watch":
        os.makedirs(a.value or "inbox", exist_ok=True)
        try:
            watch(a.value or "inbox")
        except KeyboardInterrupt:
            print("\nStopped watching.")
    elif a.command == "history":
        history()
    else:
        build(a.value or "sample_project")
        print()
        run_agents(today)
        run_docs(today)
        run_health(today)


if __name__ == "__main__":
    main()
