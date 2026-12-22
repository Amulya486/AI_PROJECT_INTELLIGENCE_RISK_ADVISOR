"""MILESTONE 2 - Task 1: Scope and Deliverable Extraction Agent.

Finds the project GOALS, MILESTONES (with due dates), TIMELINE and RESPONSIBILITIES.

How it works:
  1. Asks the knowledge base 4 questions (RAG search) to get the relevant chunks.
  2. Applies simple rules to each line of those chunks:
       goal           -> line in an 'Objectives' / 'Goals' section
       milestone      -> line in a 'Milestones' / 'Deliverables' section that contains a date
       responsibility -> 'Name - role' line in a 'Team' section, plus the tasks assigned to that
                         person in the task list CSV
  3. Builds a timeline by sorting all milestone and task due dates.
Every item keeps its source (file > section).
"""

import re

from src.utils import find_dates, retrieve_lines

QUESTIONS = ["project objectives goals aims",
             "milestones deliverables deadlines due dates",
             "team members roles responsibilities",
             "project timeline schedule"]

GOAL_SECTIONS = ("objectives", "objective", "goals", "goal", "aims", "project goals")
MILESTONE_SECTIONS = ("milestones", "deliverables", "timeline", "schedule", "deliverables and milestones")
TEAM_SECTIONS = ("team", "team members", "roles", "roles and responsibilities")


def run(kb):
    lines = retrieve_lines(kb, QUESTIONS)
    goals, milestones, people = [], [], {}

    for line, chunk in lines:
        section = chunk.section.lower()

        if section in GOAL_SECTIONS:
            goals.append({"goal": line, "source": chunk.source()})

        elif section in MILESTONE_SECTIONS and find_dates(line):
            due = find_dates(line)[0]
            name = re.split(r"\s+(?:by|on|due|before)\s+", line)[0].strip(" .")
            milestones.append({"milestone": name, "due_date": due.isoformat(), "source": chunk.source()})

        elif section in TEAM_SECTIONS:
            m = re.match(r"^([A-Z][a-z]+)\s*(?:-|:|\()\s*([^)]+)\)?$", line)
            if m:
                people[m.group(1)] = {"person": m.group(1), "role": m.group(2).strip(" ."),
                                      "tasks": [], "source": chunk.source()}

    # responsibilities from the task list
    for row in kb.task_rows():
        name = row.get("Assignee") or row.get("Owner") or ""
        if name:
            person = people.setdefault(name, {"person": name, "role": "", "tasks": [], "source": "task list"})
            person["tasks"].append(f"{row.get('Task ID', '')} {row.get('Task', '')} ({row.get('Status', '')})".strip())

    # timeline = milestones + task deadlines, sorted by date
    timeline = [{"date": m["due_date"], "event": m["milestone"], "type": "milestone"} for m in milestones]
    for row in kb.task_rows():
        dates = find_dates(row.get("Due Date", ""))
        if dates:
            timeline.append({"date": dates[0].isoformat(), "event": f"{row.get('Task ID')} {row.get('Task')}",
                             "type": "task"})
    timeline.sort(key=lambda e: e["date"])

    return {"goals": goals, "milestones": sorted(milestones, key=lambda m: m["due_date"]),
            "responsibilities": list(people.values()), "timeline": timeline}
