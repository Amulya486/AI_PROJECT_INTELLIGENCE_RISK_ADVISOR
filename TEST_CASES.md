# Website test cases with expected output (Milestones 1 to 4)

Start the website: `python app.py`, then open http://127.0.0.1:5000

Files to upload are in **Files_to_Upload/**:
- `1_BookBuddy/` - library app: proposal.pdf, meeting_notes.docx, progress_update.txt, tasks.csv
- `2_CanteenGo/` - canteen app: canteen_proposal.txt, canteen_meeting.docx, canteen_progress.txt, canteen_tasks.csv
- `3_HostelCare/` - hostel complaint app, longer documents with **all 5 input types**: hostelcare_proposal.pdf, hostelcare_srs.docx, hostelcare_meeting_notes.docx, hostelcare_progress_update.txt, hostelcare_tasks.csv
- `4_FestFlow/` - college fest app for **Milestone 4 incremental upload**: `1_Start` (proposal PDF, SRS, meeting notes, progress update week 6, 24 tasks), `2_Update_Week7` and `3_Update_Week8` (new meeting notes + new progress update + updated task list each)

## A. Upload (Milestone 1 - ingestion)

| # | Do this | Expected output |
|---|---|---|
| 1 | Open the website | Upload Documents page, "Nothing loaded yet" |
| 2 | Click **+ Add files**, pick all 4 files from `1_BookBuddy` | The 4 file names are listed, each with Remove |
| 3 | Click Remove on one file, add it again | List shows 3, then 4 |
| 4 | Click **Upload & analyse** | Insights Dashboard, title **BookBuddy ● Active**, "4 source document(s)" |
| 5 | Click Upload & analyse with no file | Red error "Choose at least one file." |
| 6 | Upload an image (choose "All files" in the picker) | Red error: unsupported file type |

## B. BookBuddy - check every page

| # | Page (left menu) | Expected output |
|---|---|---|
| 7 | Insights Dashboard | Health **71/100 Needs attention**, forecast **At Risk** (22 days to 2026-04-30), 5 risks (4 rated High), blockers · decisions **1 · 1**; task donut 2/6 done (1 in progress, 1 not started, 1 overdue, 1 blocked); heat map; timeline M1 Due soon (2 days), M2 Upcoming (22 days); Ravi 3 and Neha 3 tasks; 2 open actions |
| 8 | Upload Documents (Knowledge Base tab was removed in Milestone 4) | "Documents in the knowledge base": 4 documents, 15 chunks; types proposal, meeting_notes, progress_report, task_list; history: 1 row "Project created" |
| 9 | Ask the assistant "Why is the database blocked?" | Answer from progress_update.txt > Blockers (the RAG search is shown under 'Retrieved passages') |
| 10 | Scope & Deliverables | 2 goals; M1 Search API 2026-04-10, M2 Mobile app 2026-04-30; Ravi (backend), Neha (mobile) |
| 11 | Risks & Forecast | At Risk; T2 blocked, T6 overdue, database approval pending, T4 depends on T2, exams |
| 12 | Blockers & Actions | Database issue **Open**, login bug **Resolved**; 1 pending decision (SMS or email); email librarian Done, fix login bug Done, start reservation screen Open |
| 13 | Generated Documents > User stories | US-1 "As a student, I want to search the library catalogue..." (Must have), US-2 reserve a book (Should have), with acceptance criteria |
| 14 | Generated Documents > Risk register | RR-1 to RR-5 with likelihood, impact, rating, owner (Ravi / Neha / Project lead), mitigation |
| 15 | Generated Documents > Action items | ACT-1 to ACT-4: ACT-1 follow up database approval (Ravi, High), ACT-2 start reservation screen (Neha, Medium), ACT-3/ACT-4 Done with proof |
| 16 | Click each ⬇ CSV / All documents button | Files download: user_stories.csv, risk_register.csv, action_items.csv, generated_documents.md |
| 17 | Project Health | Gauge 71; Scope clarity 100, Timeline risk 50, Blocker count 70, each with reasons |

## C. AI Assistant (Milestone 3 - conversational Q&A)

| # | Ask | Expected answer |
|---|---|---|
| 18 | Are we on track? | "Not fully. The delivery forecast is **At Risk**." 2 of 6 tasks done, 1 blocked, 1 overdue, health 71 |
| 19 | What are our biggest risks? | 5 risks, 3 High; first: Task T2 'Connect library database' is blocked |
| 20 | What is blocking us? | Library database approval pending; login bug already resolved |
| 21 | Which decisions are still pending? | Made: Use Firebase for login. Pending: SMS or email reminders |
| 22 | What is Neha working on? | Neha is the mobile developer; tasks T3-T6; her action items and risks |
| 23 | When is M2 due? | M2 Mobile app with reservations is due on 2026-04-30 |
| 24 | Type a question in the top search bar and press Enter | Opens AI Assistant with the answer |
| 25 | Who won the cricket match yesterday? | "I could not find this in the uploaded documents." (no guessing) |
| 26 | Open "Retrieved passages" under an answer | The document passages the answer came from, with scores |
| 27 | Clear chat | Chat is empty |

Every answer shows its source, e.g. _(source: proposal.pdf > Milestones)_.

## D. Second project - CanteenGo

| # | Do this | Expected output |
|---|---|---|
| 28 | Upload Documents > Clear project, upload the 4 files from `2_CanteenGo` | Title **CanteenGo**, 4 documents, 13 chunks |
| 29 | Insights Dashboard | Health 71/100, At Risk, 2 of 5 tasks, 18 days left, 4 risks (all high) |
| 30 | Generated Documents | US-1 order food from phone, US-2 canteen staff order screen; RR-1 to RR-4; ACT-1 Asha follow up payment gateway |
| 31 | Ask "What is blocking us?" | Payment gateway approval is still pending |
| 32 | Ask "What is Asha working on?" | Backend developer; C2 Order API Done, C3 Payment gateway Blocked, C5 Not Started |
| 33 | Ask "How many goals does the library app have?" | "I could not find this..." - documents do not mention: library |

## E. Third project - HostelCare (any combination of inputs, incl. an SRS)

| # | Do this | Expected output |
|---|---|---|
| 36 | Clear project, upload the 5 files from `3_HostelCare` (or click Load HostelCare) | Title **HostelCare**, 5 documents |
| 37 | Upload Documents > Documents in the knowledge base | 43 chunks; types proposal, **srs**, meeting_notes, progress_report, task_list |
| 38 | Insights Dashboard | Health **30/100 Critical**, forecast **Likely Delayed** (37% done, 62% of time passed), 8 risks (5 high), 2 open blockers, 3 pending decisions, 7 of 19 tasks |
| 39 | Scope & Deliverables | 4 goals, M1 2026-10-05 to M4 2026-11-25; Arjun backend + team lead, Priya mobile, Kiran web, Sneha tester |
| 40 | Generated Documents > User stories | **10** stories: 4 from goals + 6 from SRS requirements, e.g. "As a maintenance worker, I want to mark a complaint as In Progress or Resolved..."; reopen and rate stories are "Could have" (no task planned yet) |
| 41 | Generated Documents > Risk register / Action items | RR-1 to RR-8 (H5 SMS service blocked, H9 and H16 overdue, SMS gateway approval, Diwali + exams); ACT-1 to ACT-11, 5 Done with proof, 2 Overdue |
| 42 | Ask "What are the non-functional requirements?" | The 5 lines of that SRS section (2 seconds, hashes, 24 hours, one minute, 2 MB) |
| 43 | Ask "What does the SRS say about photos?" | Photos must be smaller than 2 MB after compression (source: hostelcare_srs.docx) |
| 44 | Ask "Which decisions are still pending?" | Made: Use Flutter, six categories, in-app first. Pending: delete vs close, weekly summary, server space vs compress photos |
| 45 | Ask "What technology is used for the backend?" | Python Flask REST API with a PostgreSQL database |

## F. Milestone 4 - Insights Dashboard and incremental upload (FestFlow)

| # | Do this | Expected output |
|---|---|---|
| 46 | Clear project, upload the 5 files from `4_FestFlow/1_Start` (or click Load FestFlow) | Insights Dashboard: **FestFlow**, health **40/100 Critical**, **Likely Delayed**, blockers · decisions **1 · 3** |
| 47 | Look at the dashboard sections | Task status 7/24 done (3 in progress, 11 not started, 2 overdue, 1 blocked); risk heat map with RR ids; timeline M1 (due today) to M4; workload Rahul, Ananya, Vikram, Sameer, Meera; open actions with ACT-1 Overdue first; open blocker "college cloud server ... pending"; 3 pending decisions |
| 48 | Click **⬇ Download summary** | insights_summary.md: health, forecast, task status, scope, top risks, open actions, blockers, decisions, history |
| 49 | Upload Documents: "Add to FestFlow" is selected. Add the 3 files from `4_FestFlow/2_Update_Week7`, click **Add & update** | Dashboard shows **What changed**: Health score 40 -> 64; Forecast Likely Delayed -> At Risk; Tasks done 7 of 24 -> 11 of 25; **Blocker resolved** (college cloud server -> "The IT department approved hosting..."); **New blocker** payment gateway; 2 **Decisions taken** (sponsor logos, paid workshops); 6 actions done |
| 50 | Upload Documents | 7 documents, 57 chunks; history row 2: added festflow_meeting_week7.docx, festflow_progress_week7.txt; replaced festflow_tasks.csv; +18 / -6 chunks; health 64 |
| 51 | Add the 3 files from `4_FestFlow/3_Update_Week8` | What changed: Health 64 -> 70; Blocker resolved payment gateway; New blocker sponsor logo files; 2 decisions taken (results page, volunteer sign-in); action now overdue: start the volunteer assignment page; blockers · decisions **1 · 0** |
| 52 | Add the week 8 files again | 9 documents still (files replaced, nothing duplicated); health stays 70 |
| 53 | Blockers & Actions > Decisions | 4 decisions **Decided**, each with "Decided: <line from the later meeting>" |
| 54 | Ask "Which decisions are still pending?" | Decisions already made (6) ... "No decisions are still pending." |
| 55 | Ask "What is blocking us?" | 1 open blocker: sponsor logo files; already resolved: cloud hosting approval |
| 56 | Load FestFlow, then click **＋ Add next weekly update** twice | Same results as 49 and 51; then "All weekly updates of FestFlow are added." |
| 57 | Upload Documents: choose **Start a new project**, upload `1_BookBuddy` | BookBuddy only (4 documents), history has 1 row |

## G. Validation page (Milestones 2, 3 and 4)

| # | Do this | Expected output |
|---|---|---|
| 34 | Validation > Run validation | Agent checks **24/24**; incremental upload **37/37**; assistant accuracy **100%** (32/32), relevance **100%** (32/32), no guessing **100%** (6/6); every row PASS |
| 35 | Run Analysis (top bar) | Same numbers, "Last analysed" time updates |

## Automated (terminal)

```
python -m pytest -q            # 70 passed
python validate.py             # RESULT: 24/24 checks passed (100%)
python validate_assistant.py   # 38 questions | accuracy 32/32 | relevance 32/32 | no guessing 6/6
python validate_incremental.py # RESULT: 37/37 incremental upload checks passed
```
