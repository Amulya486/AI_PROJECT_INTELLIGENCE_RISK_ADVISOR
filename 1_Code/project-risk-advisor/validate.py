"""MILESTONE 2 - Task 4: Validate the agents on the sample project (PDF, DOCX, TXT and CSV files).

Builds the knowledge base from sample_project/, runs the three agents and compares every result
with the correct answers in expected_output.json. Prints PASS / FAIL for each check and a score.

    python validate.py
"""

import json
import sys

from src import blocker_agent, risk_agent, scope_agent
from src.ingestion import load_folder
from src.rag import KnowledgeBase

results = []
rows = []          # (group, check, passed) - used by the website's Validation page
VERBOSE = {"on": True}


def check(group, name, passed, detail=""):
    passed = bool(passed)
    results.append(passed)
    rows.append({"group": group, "check": name, "passed": passed, "detail": "" if passed else str(detail)})
    if VERBOSE["on"]:
        print(f"  {'PASS' if passed else 'FAIL'}  [{group}] {name}" + (f"  -> {detail}" if not passed and detail else ""))


def run(folder="sample_project", verbose=True):
    results.clear()
    rows.clear()
    VERBOSE["on"] = verbose
    if not verbose:
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()):
            ok = _run(folder)
        return {"passed": sum(results), "total": len(results), "rows": list(rows), "ok": ok}
    return _run(folder)


def _run(folder="sample_project"):
    exp = json.load(open("expected_output.json"))
    docs = load_folder(folder)
    kb = KnowledgeBase.build(docs)

    print("\nMilestone 1 - ingestion and RAG")
    by_name = {d.name: d for d in docs}
    for name, e in exp["documents"].items():
        d = by_name.get(name)
        check("Ingestion", f"{name} read as {e['file_type'].upper()}, type {e['doc_type']}",
              d is not None and d.file_type == e["file_type"] and d.doc_type == e["doc_type"],
              f"got {d.file_type if d else 'missing'} / {d.doc_type if d else '-'}")
    check("RAG", f"{len(kb.chunks)} chunks created and embedded", len(kb.chunks) > 0 and kb.vectors.shape[0] == len(kb.chunks))
    top = kb.search(exp["search"]["question"], k=1)
    check("RAG", f"search '{exp['search']['question']}' finds the right passage",
          bool(top) and exp["search"]["top_result_contains"] in top[0][0].text, top[0][0].text if top else "no result")

    print("\nMilestone 2 - Agent 1: Scope and Deliverables")
    scope = scope_agent.run(kb)
    for g in exp["scope"]["goals"]:
        check("Scope", f"goal '{g}' found", any(g in x["goal"] for x in scope["goals"]))
    for m, due in exp["scope"]["milestones"].items():
        hit = next((x for x in scope["milestones"] if x["milestone"] == m), None)
        check("Scope", f"milestone '{m}' due {due}", hit is not None and hit["due_date"] == due,
              hit["due_date"] if hit else "not found")
    for person, role in exp["scope"]["roles"].items():
        hit = next((x for x in scope["responsibilities"] if x["person"] == person), None)
        check("Scope", f"{person} = {role}, with tasks", hit is not None and hit["role"] == role and hit["tasks"])

    print("\nMilestone 2 - Agent 2: Risks and Forecast")
    risks = risk_agent.run(kb, scope)
    for text in exp["risks"]["must_find"]:
        check("Risk", f"risk found: '{text}'", any(text in r["risk"] for r in risks["risks"]))
    check("Risk", f"delivery forecast = {exp['risks']['forecast_status']}",
          risks["forecast"]["status"] == exp["risks"]["forecast_status"], risks["forecast"]["status"])

    print("\nMilestone 2 - Agent 3: Blockers and Action Items")
    blk = blocker_agent.run(kb)
    for a in exp["blockers"]["action_items"]:
        hit = next((x for x in blk["action_items"] if a["contains"] in x["action"]), None)
        check("Blocker", f"action '{a['contains']}' -> {a['owner']}, {a['status']}",
              hit is not None and hit["owner"] == a["owner"] and hit["status"] == a["status"],
              f"{hit['owner']}, {hit['status']}" if hit else "not found")
    for d in exp["blockers"]["pending_decisions"]:
        check("Blocker", f"pending decision '{d}'", any(d in x["decision"] for x in blk["pending_decisions"]))
    for i in exp["blockers"]["issues"]:
        hit = next((x for x in blk["issues"] if i["contains"] in x["issue"]), None)
        check("Blocker", f"issue '{i['contains']}' -> {i['status']}", hit is not None and hit["status"] == i["status"],
              hit["status"] if hit else "not found")

    passed = sum(results)
    print(f"\nRESULT: {passed}/{len(results)} checks passed ({100 * passed // len(results)}%)")
    return passed == len(results)


if __name__ == "__main__":
    sys.exit(0 if run() else 1)
