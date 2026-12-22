"""MILESTONE 4 - Task 2 (part 2): what changed after an incremental upload.

After new documents are added, every agent runs again. This module compares the results
before and after the upload so the team sees straight away what the new documents changed:

  - health score and delivery forecast (before -> after)
  - tasks done, analysis date
  - new risks and risks that disappeared
  - blockers that were resolved and new blockers
  - action items that were completed, new action items, action items that became overdue
  - decisions that were taken and new pending decisions
"""


def _keyed(items, key):
    return {i[key]: i for i in items}


def compare(old, new):
    """old, new = results of analysis.run_all(). Returns a dict of changes + 'lines' (plain English)."""
    if not old:
        return {"lines": [], "count": 0}
    ch = {}
    oh, nh = old["health"], new["health"]
    ch["health"] = {"before": oh["overall"], "after": nh["overall"], "label_before": oh["label"],
                    "label_after": nh["label"], "delta": nh["overall"] - oh["overall"]}
    of, nf = old["risks"]["forecast"], new["risks"]["forecast"]
    ch["forecast"] = {"before": of["status"], "after": nf["status"]}
    ch["tasks_done"] = {"before": of.get("tasks_done"), "after": nf.get("tasks_done")}
    ch["analysis_date"] = {"before": old["analysis_date"], "after": new["analysis_date"]}

    orisk, nrisk = _keyed(old["risks"]["risks"], "risk"), _keyed(new["risks"]["risks"], "risk")
    ch["new_risks"] = [r for k, r in nrisk.items() if k not in orisk]
    ch["removed_risks"] = [r for k, r in orisk.items() if k not in nrisk]

    oi, ni = _keyed(old["blockers"]["issues"], "issue"), _keyed(new["blockers"]["issues"], "issue")
    ch["resolved_issues"] = [i for k, i in ni.items() if i["status"] == "Resolved" and oi.get(k, {}).get("status") != "Resolved"]
    ch["new_issues"] = [i for k, i in ni.items() if k not in oi and i["status"] == "Open"]

    oa, na = _keyed(old["blockers"]["action_items"], "action"), _keyed(new["blockers"]["action_items"], "action")
    ch["done_actions"] = [a for k, a in na.items() if a["status"] == "Done" and oa.get(k, {}).get("status") != "Done"]
    ch["new_actions"] = [a for k, a in na.items() if k not in oa and a["status"] != "Done"]
    ch["overdue_actions"] = [a for k, a in na.items() if a["status"] == "Overdue" and k in oa and oa[k]["status"] != "Overdue"]

    od, nd = _keyed(old["blockers"]["pending_decisions"], "decision"), _keyed(new["blockers"]["pending_decisions"], "decision")
    ch["decided"] = [d for k, d in nd.items() if d["status"] == "Decided" and od.get(k, {}).get("status") != "Decided"]
    ch["new_decisions"] = [d for k, d in nd.items() if k not in od and d["status"] == "Pending"]

    lines = []
    h = ch["health"]
    if h["delta"]:
        lines.append(f"Health score {h['before']} -> {h['after']} ({'+' if h['delta'] > 0 else ''}{h['delta']}, "
                     f"{h['label_after']})")
    else:
        lines.append(f"Health score unchanged at {h['after']} ({h['label_after']})")
    if ch["forecast"]["before"] != ch["forecast"]["after"]:
        lines.append(f"Forecast {ch['forecast']['before']} -> {ch['forecast']['after']}")
    if ch["tasks_done"]["before"] != ch["tasks_done"]["after"]:
        lines.append(f"Tasks done {ch['tasks_done']['before']} -> {ch['tasks_done']['after']}")
    if ch["analysis_date"]["before"] != ch["analysis_date"]["after"]:
        lines.append(f"Analysis date {ch['analysis_date']['before']} -> {ch['analysis_date']['after']} (latest document date)")
    lines += [f"Blocker resolved: {i['issue']} -> {i['resolved_by']}" for i in ch["resolved_issues"]]
    lines += [f"New blocker: {i['issue']}" for i in ch["new_issues"]]
    lines += [f"Decision taken: {d['decision']} -> {d['decided_by']}" for d in ch["decided"]]
    lines += [f"New pending decision: {d['decision']}" for d in ch["new_decisions"]]
    lines += [f"Action done: {a['action']} ({a['owner']})" for a in ch["done_actions"]]
    lines += [f"New action: {a['action']} ({a['owner']})" for a in ch["new_actions"]]
    lines += [f"Action now overdue: {a['action']} ({a['owner']}, due {a['due_date']})" for a in ch["overdue_actions"]]
    lines += [f"New risk [{r['severity']}]: {r['risk']}" for r in ch["new_risks"]]
    lines += [f"Risk cleared: {r['risk']}" for r in ch["removed_risks"]]
    ch["lines"] = lines
    ch["count"] = len(lines)
    return ch
