"""MILESTONE 4 - Task 2 + 3: validate the incremental document upload end to end.

FestFlow is uploaded the way a team would use the tool over three weeks:
  1. build the knowledge base from the start documents (week 6),
  2. ADD the week 7 meeting notes + progress update + updated task list,
  3. ADD the week 8 documents,
  4. add the week 8 documents again (nothing may be duplicated).
After every step all agents run again and the results are compared with expected_incremental.json:
documents in the knowledge base, added / replaced files, health score, forecast, tasks done,
blockers resolved and new, decisions taken, actions done, pending decisions.

    python validate_incremental.py
"""

import contextlib
import io
import json
import os

from src.analysis import run_all
from src.changes import compare
from src.ingestion import load_folder
from src.rag import KnowledgeBase

BASE = os.path.dirname(os.path.abspath(__file__))


def run(verbose=True, path="expected_incremental.json"):
    with open(os.path.join(BASE, path)) as f:
        exp = json.load(f)
    rows, kb, before = [], None, None

    def check(step, name, ok, detail=""):
        rows.append({"step": step, "check": name, "passed": bool(ok), "detail": "" if ok else str(detail)})
        if verbose:
            print(f"  {'PASS' if ok else 'FAIL'}  [{step}] {name}" + ("" if ok else f"  -> {detail}"))

    for st in exp["steps"]:
        docs = load_folder(os.path.join(BASE, st["folder"]))
        if kb is None:
            kb = KnowledgeBase.build(docs)
            entry = kb.history[-1]
        else:
            entry = kb.add_documents(docs)
        a = run_all(kb)
        ch = compare(before, a) if before else {}
        n = st["name"]
        if verbose:
            print(f"\n{n}")
        check(n, f"{st['documents']} documents in the knowledge base", len(kb.documents) == st["documents"], len(kb.documents))
        check(n, "chunk ids are 0..n-1 (no duplicates)", [c.chunk_id for c in kb.chunks] == list(range(len(kb.chunks))))
        if "added" in st:
            check(n, f"added {st['added'] or 'nothing'}", sorted(entry["added"]) == sorted(st["added"]), entry["added"])
            check(n, f"replaced {st['replaced']}", sorted(entry["replaced"]) == sorted(st["replaced"]), entry["replaced"])
        h = a["health"]
        check(n, f"health {st['health']} ({st['label']})", (h["overall"], h["label"]) == (st["health"], st["label"]),
              f"{h['overall']} {h['label']}")
        f = a["risks"]["forecast"]
        check(n, f"forecast {st['forecast']}, {st['tasks_done']} tasks done",
              (f["status"], f["tasks_done"]) == (st["forecast"], st["tasks_done"]), f"{f['status']}, {f['tasks_done']}")
        pend = [d for d in a["blockers"]["pending_decisions"] if d["status"] == "Pending"]
        check(n, f"{st['pending_decisions']} pending decision(s)", len(pend) == st["pending_decisions"], len(pend))
        opened = [i["issue"] for i in a["blockers"]["issues"] if i["status"] == "Open"]
        for t in st.get("open_issue_contains", []):
            check(n, f"open blocker about '{t}'", any(t in i for i in opened), opened)
        for key, label, items in [("resolved_contains", "blocker resolved", [i["issue"] for i in ch.get("resolved_issues", [])]),
                                  ("new_issue_contains", "new blocker", [i["issue"] for i in ch.get("new_issues", [])]),
                                  ("decided_contains", "decision taken", [d["decided_by"] for d in ch.get("decided", [])]),
                                  ("done_action_contains", "action done", [x["action"] for x in ch.get("done_actions", [])])]:
            for t in st.get(key, []):
                check(n, f"{label}: '{t}'", any(t.lower() in x.lower() for x in items), items)
        before = a

    passed = sum(r["passed"] for r in rows)
    summary = {"passed": passed, "total": len(rows), "rows": rows, "ok": passed == len(rows)}
    if verbose:
        print(f"\nRESULT: {passed}/{len(rows)} incremental upload checks passed ({100 * passed // len(rows)}%)")
    return summary


if __name__ == "__main__":
    run()
