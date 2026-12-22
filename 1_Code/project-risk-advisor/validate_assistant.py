"""MILESTONE 3 - Task 4: Validate the AI assistant's accuracy and relevance.

For every question in assistant_tests.json the assistant is asked the question on the matching
sample project, and three things are checked:

  ACCURACY  - the answer contains every expected fact (must_contain)
  RELEVANCE - the answer cites the document the fact comes from (must_cite)
  NO GUESSING - questions that the documents cannot answer get "I could not find this ..."

    python validate_assistant.py
"""

import json
import sys

from src.analysis import run_all
from src.assistant import NOT_FOUND, answer
from src.ingestion import load_folder
from src.rag import KnowledgeBase


def run(path="assistant_tests.json", verbose=True, details=False):
    tests = json.load(open(path))
    acc = rel = refuse = n_facts = n_refuse = 0
    table = []
    for project in tests["projects"]:
        kb = KnowledgeBase.build(load_folder(project["folder"]))
        analysis = run_all(kb)
        if verbose:
            print(f"\n{project['name']} ({project['folder']})")
        for t in project["questions"]:
            r = answer(kb, analysis, t["q"])
            text = " ".join(r["answer"]).lower()
            if t.get("not_found"):
                n_refuse += 1
                ok = r["answer"][0] == NOT_FOUND
                refuse += ok
                table.append({"project": project["name"], "question": t["q"], "type": "Out of scope", "accuracy": ok,
                              "relevance": ok, "answer": " ".join(r["answer"])})
                line = f"  {'PASS' if ok else 'FAIL'}  [no guessing]   {t['q']}"
            else:
                n_facts += 1
                a_ok = all(f.lower() in text for f in t["must_contain"])
                r_ok = t["must_cite"] is None or any(t["must_cite"] in c for c in r["cited"] + [p["source"] for p in r["sources"]])
                acc += a_ok
                rel += r_ok
                table.append({"project": project["name"], "question": t["q"], "type": "In documents", "accuracy": a_ok,
                              "relevance": r_ok, "answer": r["answer"][0]})
                line = (f"  {'PASS' if a_ok and r_ok else 'FAIL'}  accuracy {'ok' if a_ok else 'X '}  relevance "
                        f"{'ok' if r_ok else 'X '}  {t['q']}")
                if not a_ok:
                    line += f"\n        missing: {[f for f in t['must_contain'] if f.lower() not in text]}"
            if verbose:
                print(line)
    summary = {"questions": n_facts + n_refuse, "accuracy": round(100 * acc / n_facts), "relevance": round(100 * rel / n_facts),
               "no_guessing": round(100 * refuse / n_refuse) if n_refuse else 100}
    if verbose:
        print(f"\nRESULT: {n_facts + n_refuse} questions | accuracy {acc}/{n_facts} ({summary['accuracy']}%) | "
              f"relevance {rel}/{n_facts} ({summary['relevance']}%) | no guessing {refuse}/{n_refuse} ({summary['no_guessing']}%)")
    if details:
        summary["rows"] = table
        summary["correct_answers"] = acc
        summary["answerable"] = n_facts
        summary["refused"] = refuse
        summary["out_of_scope"] = n_refuse
    return summary


if __name__ == "__main__":
    s = run()
    sys.exit(0 if s["accuracy"] == s["relevance"] == s["no_guessing"] == 100 else 1)
