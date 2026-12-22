# AI Project Intelligence & Risk Advisor — Milestones 1 to 4

A teammate uploads the project's documents (proposal, meeting notes, progress update, task list).
The program reads them, builds a searchable knowledge base (RAG), and three agents report:
**what the project must deliver, what could go wrong, and what is stuck or pending.**
Milestone 3 adds a documentation agent (user stories, risk register, action items), a project
health score (0-100 with a breakdown) and an AI assistant that answers questions from the documents.
Milestone 4 adds the Insights & Risk Summary Dashboard and incremental upload: new meeting notes or
progress updates are added to the knowledge base, every agent runs again automatically and the tool
shows what changed. Every result shows the file and section it came from.

## Commands

```bash
# 1. one-time setup
python3 -m venv venv
source venv/bin/activate            # Windows: venv\Scripts\activate
pip install -r requirements.txt

# 2. Milestone 1 - read the documents and build the knowledge base
python main.py build sample_project

# 3. Milestone 1 - search the knowledge base
python main.py ask "Why is the database blocked?"

# 4. Milestone 2 - run the three agents (report is also saved to output/report.md)
python main.py agents

# 5. Milestone 2 - validate the agents against the expected answers
python validate.py

# 6. Milestone 3 - generated documents (saved as .md and .csv in output/)
python main.py docs

# 7. Milestone 3 - project health score
python main.py health

# 8. Milestone 3 - AI assistant (leave out the question for a chat loop; type 'exit' to stop)
python main.py chat "Are we on track?"

# 9. Milestone 3 - validate the assistant's accuracy and relevance
python validate_assistant.py

# 10. Milestone 4 - incremental upload (FestFlow: start, then add week 7 and week 8)
python main.py build sample_project_4
python main.py add sample_project_4_updates/week7     # a file or a folder; prints what changed
python main.py add sample_project_4_updates/week8
python main.py history                                # every upload
python main.py watch inbox                            # files dropped in inbox/ are added automatically

# 11. Milestone 4 - validate the incremental upload step by step (37 checks)
python validate_incremental.py

# 12. website: Insights Dashboard at http://127.0.0.1:5000  (PORT=5001 python app.py if 5000 is busy)
python app.py

# 13. unit, website and end-to-end tests (70)
python -m pytest -q
```

Shortcut: `python main.py all sample_project` runs build, agents, docs and health together.
To use your own files, put them in a folder and run `python main.py all <folder>`.
To analyse as if it were another day: `python main.py agents --date 2026-04-02`.

## Files

| File | Milestone | What it does |
|---|---|---|
| `src/ingestion.py` | M1 task 3 | Reads PDF, DOCX, CSV, TXT into one common format (sections + task rows) and detects the document type |
| `src/rag.py` | M1 task 4 + M4 task 2 | Chunking, TF-IDF embeddings, vector store (save/load), similarity search; `add_documents` for incremental upload + upload history |
| `src/scope_agent.py` | M2 task 1 | Goals, milestones with due dates, timeline, responsibilities |
| `src/risk_agent.py` | M2 task 2 | Blocked/overdue tasks, dependency gaps, risks from documents, delivery forecast |
| `src/blocker_agent.py` | M2 task 3 | Action items (owner, due date, status), pending decisions, unresolved issues |
| `validate.py` + `expected_output.json` | M2 task 4 | Compares agent output with hand-written correct answers |
| `src/doc_agent.py` | M3 task 1 | Documentation agent: user stories, risk register, structured action item list (+ .md / .csv export) |
| `src/health_score.py` | M3 task 2 | Health score 0-100 with breakdown: scope clarity, timeline risk, blocker count |
| `src/assistant.py` | M3 task 3 | Conversational assistant: RAG retrieval + answer with sources, says "not found" instead of guessing |
| `validate_assistant.py` + `assistant_tests.json` | M3 task 4 | 38 questions on three projects: accuracy, relevance, no guessing |
| `src/changes.py` | M4 task 2 | Compares results before and after an upload: health, forecast, blockers resolved/new, decisions taken, actions done/overdue, risks |
| `src/insights.py` | M4 task 1 | Data for the Insights Dashboard (task status, workload, risk heat map, milestone timeline, open actions) + downloadable summary |
| `validate_incremental.py` + `expected_incremental.json` | M4 task 2+3 | FestFlow week 6 → 7 → 8 → re-upload: 37 checks |
| `tests/test_end_to_end.py` | M4 task 3 | Uploads every sample project through the website, every page, conversation, downloads, incremental upload, command line |
| `src/analysis.py` | — | Runs all agents in order and finds the project name |
| `src/utils.py` | — | Date finding, keyword matching, helpers shared by the agents |
| `main.py` | — | Command-line entry point |
| `app.py` + `templates/` + `static/style.css` | 1–4 | Website: Insights Dashboard (home), Upload Documents (add / new project, documents, history) and a page per module |
| `sample_project/` | — | Sample project "BookBuddy" in 4 formats: `proposal.pdf`, `meeting_notes.docx`, `progress_update.txt`, `tasks.csv` |
| `sample_project_2/` | — | Second sample project "CanteenGo" (TXT, DOCX, TXT, CSV) |
| `sample_project_3/` | — | Bigger sample "HostelCare" with all 5 input types: proposal PDF, SRS DOCX, meeting notes DOCX, progress TXT, tasks CSV |
| `sample_project_4/` + `sample_project_4_updates/` | — | Long sample "FestFlow" (proposal PDF, SRS, meeting notes, progress, 24 tasks) + week 7 and week 8 update packs |
| `tests/` | — | 70 tests (M1+M2, M3, M4, website, end to end) |

## How it works

```
 proposal.pdf  meeting_notes.docx  progress_update.txt  tasks.csv
        \              |                   |              /
         ----------  INGESTION (read + find sections)  ---
                               |
                  RAG: chunks -> TF-IDF vectors -> vector store
                               |
        +----------------------+----------------------+
        |                      |                      |
   Scope agent            Risk agent            Blocker agent
   goals, milestones,     risks, dependency     action items, decisions,
   timeline, roles        gaps, forecast        open / resolved issues
        +----------------------+----------------------+
                               |
        +----------------------+----------------------+
        |                      |                      |
  Documentation agent    Health score          AI assistant (RAG Q&A)
  user stories, risk     scope 30% + timeline  question -> intent + top chunks
  register, actions      40% + blockers 30%    -> answer with sources
        +----------------------+----------------------+
                               |
           Website dashboard  /  output/*.md, *.csv  (every item with its source)
```

**Health score (Milestone 3):**
- Scope clarity: +25 goals found, +25 milestones with dates, +25 team roles, +25 × share of tasks with owner and due date
- Timeline risk: On Track 100 / At Risk 60 / Likely Delayed 30, −10 per overdue task, −10 if work done % is behind time passed %
- Blocker count: 100 − 20 per open issue − 10 per pending decision − 15 per overdue action
- Overall = 0.3 × scope + 0.4 × timeline + 0.3 × blockers → 80+ Healthy, 50–79 Needs attention, below 50 Critical

**Assistant (Milestone 3):** it finds the question type (on track, risks, blockers, actions, decisions,
milestones, goals, team, a person's name...), retrieves the top chunks from the knowledge base and builds
the answer from the agents' results and those chunks, always with the source. If the question uses words
that are not in any document (e.g. "cricket"), it answers *"I could not find this in the uploaded documents."*

**Every agent works the same way:**
1. **Ask** the knowledge base a few questions (RAG search), e.g. the Risk agent asks
   *"pending approval waiting dependency blocked"*. It gets the most relevant chunks.
2. **Apply simple rules** to each line, e.g. a line in a *Milestones* section with a date is a milestone,
   a line containing *pending* or *approval* is an external-dependency risk.
3. **Keep the source** (file > section) of everything it reports.

**Status from later documents:** an action item from the meeting notes becomes *Done* when the
progress update's *Completed* section mentions the same thing. An issue becomes *Resolved* when that
line says it was *fixed* / *resolved* / *approved*.

**Analysis date:** overdue checks use the latest `Date:` written in the documents (8 April 2026 for the
sample), so the results are the same whenever you run it. Change it with `--date`.

## Writing your own documents so the agents understand them

Use simple headings that end with `:` (or Word headings), for example:

- Proposal: `Objectives:`, `Milestones:` (e.g. `M1 Search API by 10 April 2026`), `Team:` (e.g. `Ravi - backend developer`), `Constraints:`
- Meeting notes: `Date: 2026-04-01`, `Action Items:` (e.g. `Ravi: email the librarian by 2026-04-03`), `Decisions:`
- Progress update: `Date:`, `Completed:`, `Blockers:`, `Next Steps:`
- Task list CSV columns: `Task ID, Task, Assignee, Status, Due Date, Depends On`
