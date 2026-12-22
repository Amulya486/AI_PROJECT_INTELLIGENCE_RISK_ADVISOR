"""Runs the whole multi-agent pipeline once and returns every result in one dictionary.

    Scope agent  ->  Risk agent  ->  Blocker agent  ->  Documentation agent  ->  Health score

Used by the website (app.py), the command line (main.py) and the validation scripts.
"""

import re

from src import blocker_agent, doc_agent, health_score, risk_agent, scope_agent
from src.utils import report_date


def project_name(kb):
    """Project name = text before ' - ' in the first line of the proposal (e.g. 'BookBuddy - Project Proposal')."""
    docs = sorted(kb.documents, key=lambda d: d.doc_type != "proposal")
    for d in docs:
        for s in d.sections:
            first = (s.text.splitlines() or [""])[0] if s.heading == "General" else s.heading
            m = re.match(r"^\s*([A-Z][\w ]{1,40}?)\s*[-–:]\s*(project|proposal|weekly|progress|meeting)", first, re.I)
            if m:
                return m.group(1).strip()
    return "Uploaded project"


def run_all(kb, today=None):
    today = today or report_date(kb.documents)
    scope = scope_agent.run(kb)
    risks = risk_agent.run(kb, scope, today)
    blockers = blocker_agent.run(kb, today)
    documents = doc_agent.run(kb, scope, risks, blockers, today)
    health = health_score.run(kb, scope, risks, blockers)
    return {"project": project_name(kb), "analysis_date": today.isoformat(), "scope": scope, "risks": risks,
            "blockers": blockers, "documents": documents, "health": health}
