# Sample output

## 1. BookBuddy - python main.py all sample_project

```

[Milestone 1] Reading documents from 'sample_project' ...
  meeting_notes.docx     DOCX  type: meeting_notes    sections: 4
  progress_update.txt    TXT   type: progress_report  sections: 4
  proposal.pdf           PDF   type: proposal         sections: 5
  tasks.csv              CSV   type: task_list        sections: 1

  Chunks created : 15
  Embedding size : 99 numbers per chunk (TF-IDF)
  Saved to       : knowledge_base/

# Project Intelligence Report

## Agent 1 - Scope and Deliverables

**Goals**
- Let students search the library catalogue from their phone.  _(source: proposal.pdf > Objectives)_
- Let students reserve a book and get a pickup reminder.  _(source: proposal.pdf > Objectives)_

**Milestones**
- M1 Search API - due 2026-04-10  _(source: proposal.pdf > Milestones)_
- M2 Mobile app with reservations - due 2026-04-30  _(source: proposal.pdf > Milestones)_

**Responsibilities**
- Ravi (backend developer): T1 Search API (Done), T2 Connect library database (Blocked)
- Neha (mobile developer): T3 Login screen (Done), T4 Reservation screen (In Progress), T5 Pickup reminders (Not Started), T6 App icon and splash screen (Not Started)

**Timeline**
- 2026-04-05  T3 Login screen [task]
- 2026-04-06  T1 Search API [task]
- 2026-04-07  T6 App icon and splash screen [task]
- 2026-04-10  M1 Search API [milestone]
- 2026-04-10  T2 Connect library database [task]
- 2026-04-22  T4 Reservation screen [task]
- 2026-04-28  T5 Pickup reminders [task]
- 2026-04-30  M2 Mobile app with reservations [milestone]

## Agent 2 - Risks and Delivery Forecast

**Delivery forecast: At Risk**  (analysis date 2026-04-08, final deadline 2026-04-30, 22 days left)
- Tasks done: 2 of 6 (33%), time passed: 24%
- 1 task(s) blocked
- 1 task(s) overdue

**Risks**
- R1 [High] Blocked task: Task T2 'Connect library database' is blocked  _(sources: tasks.csv)_
- R2 [High] Overdue task: Task T6 'App icon and splash screen' is overdue (due 2026-04-07, status 'Not Started')  _(sources: tasks.csv)_
- R3 [High] External dependency: Access to the library database is still pending approval.  _(sources: progress_update.txt > Blockers, meeting_notes.docx > Discussion, proposal.pdf > Constraints)_
- R4 [Medium] Dependency gap: Task T4 'Reservation screen' depends on T2, which is blocked  _(sources: tasks.csv)_
- R5 [Medium] Team availability: Mid-semester exams run from 20 April to 25 April 2026.  _(sources: proposal.pdf > Constraints)_

## Agent 3 - Blockers and Action Items

**Action items**
- [Done] Ravi: email the librarian about database access (due 2026-04-03)  - done: "Ravi emailed the librarian about database access."
- [Done] Neha: fix the login screen bug (due 2026-04-05)  - done: "Neha fixed the login screen bug."
- [Open] Neha: start the reservation screen

**Pending decisions**
- [Pending] Decide whether pickup reminders are sent by SMS or by email.  _(source: meeting_notes.docx > Action Items)_

**Issues / blockers**
- [Open] Access to the library database is still pending approval.  _(sources: progress_update.txt > Blockers, meeting_notes.docx > Discussion, proposal.pdf > Constraints, tasks.csv)_
- [Resolved] Neha found a bug in the login screen.  _(sources: meeting_notes.docx > Discussion)_  - fixed: "Neha fixed the login screen bug."

Saved: output/report.md and output/report.json

[Milestone 3] Documentation Generation Agent - BookBuddy

USER STORIES
  US-1 [Must have] As a student, I want to search the library catalogue from my phone, so that I can find what I need quickly.
        - Task T1 'Search API' is completed - currently Done (Ravi)
        - Task T2 'Connect library database' is completed - currently Blocked (Ravi)
        - Delivered with M1 Search API by 2026-04-10
  US-2 [Should have] As a student, I want to reserve a book and get a pickup reminder, so that it is kept for me until I collect it.
        - Task T4 'Reservation screen' is completed - currently In Progress (Neha)
        - Task T5 'Pickup reminders' is completed - currently Not Started (Neha)
        - Delivered with M2 Mobile app with reservations by 2026-04-30

RISK REGISTER
  RR-1 [High] Task T2 'Connect library database' is blocked  (likelihood High, impact High, owner Ravi)
        mitigation: Escalate the blocker today and agree a workaround so dependent tasks can continue.
  RR-2 [High] Task T6 'App icon and splash screen' is overdue (due 2026-04-07, status 'Not Started')  (likelihood High, impact High, owner Neha)
        mitigation: Re-plan the task with its owner, set a new date and check whether a milestone moves.
  RR-3 [High] Access to the library database is still pending approval.  (likelihood High, impact High, owner Ravi)
        mitigation: Follow up in writing with the external party, agree a date and prepare a fallback.
  RR-4 [High] Task T4 'Reservation screen' depends on T2, which is blocked  (likelihood High, impact Medium, owner Neha)
        mitigation: Finish or unblock the prerequisite first, or change the order of the work.
  RR-5 [Medium] Mid-semester exams run from 20 April to 25 April 2026.  (likelihood Medium, impact Medium, owner Project lead)
        mitigation: Plan work before or after the unavailable period and move deadlines that fall inside it.

ACTION ITEMS
  ACT-1 [High] Open    Ravi       Follow up and resolve: Access to the library database is still pending approval  (due As soon as possible)
  ACT-2 [Medium] Open    Neha       Start the reservation screen  (due Not set)
  ACT-3 [-] Done    Ravi       Email the librarian about database access  (due 2026-04-03)
  ACT-4 [-] Done    Neha       Fix the login screen bug  (due 2026-04-05)

Saved: output/generated_documents.md, output/user_stories.csv, output/risk_register.csv, output/action_items.csv

[Milestone 3] Project Health Score - BookBuddy

  OVERALL: 71/100  (Needs attention)

  Scope clarity  [####################] 100/100  weight 30%
                 +25: 2 goals found
                 +25: 2 milestones with due dates found
                 +25: 2 team members with roles
                 +25: 6 of 6 tasks have an owner and a due date
  Timeline risk  [##########..........]  50/100  weight 40%
                 60: delivery forecast is At Risk
                 -10: 1 overdue task(s)
  Blocker count  [##############......]  70/100  weight 30%
                 -20: 1 open issue(s)
                 -10: 1 pending decision(s)
                 -0: 0 overdue action item(s)
```

## 2. Milestone 4 - FestFlow incremental upload

```
$ python main.py build sample_project_4

[Milestone 1] Reading documents from 'sample_project_4' ...
  festflow_meeting_notes.docx DOCX  type: meeting_notes    sections: 9
  festflow_progress_week6.txt TXT   type: progress_report  sections: 7
  festflow_proposal.pdf  PDF   type: proposal         sections: 12
  festflow_srs.docx      DOCX  type: srs              sections: 8
  festflow_tasks.csv     CSV   type: task_list        sections: 1

  Chunks created : 45
  Embedding size : 366 numbers per chunk (TF-IDF)
  Saved to       : knowledge_base/

$ python main.py add sample_project_4_updates/week7

[Milestone 4] Knowledge base updated - FestFlow
  Added    : festflow_meeting_week7.docx, festflow_progress_week7.txt
  Replaced : festflow_tasks.csv
  Chunks   : +18 new, -6 old  ->  57 in total (7 documents)

  What changed:
   - Health score 40 -> 64 (+24, Needs attention)
   - Forecast Likely Delayed -> At Risk
   - Tasks done 7 of 24 -> 11 of 25
   - Analysis date 2027-01-15 -> 2027-01-22 (latest document date)
   - Blocker resolved: Approval for hosting on the college cloud server is still pending from the IT department, so the cloud server setup cannot start. -> The IT department approved hosting on the college cloud server.
   - New blocker: The payment gateway account for paid workshops is still pending with the accounts office, so paid workshop registration cannot open.
   - Decision taken: Not yet decided whether sponsor logos appear on the e-pass or only inside the app. -> Sponsor logos appear only inside the app and not on the e-pass.
   - Decision taken: Decide by 2027-01-20 whether paid workshops are registered in FestFlow or by the accounts office. -> Paid workshops are registered in FestFlow and paid through the college payment gateway.
   - New pending decision: Decide whether results are published on the app home screen or on a separate results page.
   - Action done: send the payment gateway form to the accounts office (Rahul)
   - Action done: start the e-pass screen (Ananya)
   - Action done: finish API testing (Sameer)
   - Action done: finish the event registration screen (Ananya)
   - Action done: finish the e-pass QR code service (Rahul)
   - Action done: finish the coordinator portal designs (Meera)
   - New action: set up the cloud server (Rahul)
   - New action: show the event editor to the cultural secretary (Vikram)
   - New action: start the volunteer assignment page (Vikram)
   - New risk [High]: Task F6 'Cloud server setup' is overdue (due 2027-01-20, status 'In Progress')
   - New risk [High]: Task F25 'Paid workshop registration' is blocked
   - New risk [High]: The payment gateway account for paid workshops is still pending with the accounts office, so paid workshop registration cannot open.
   - Risk cleared: Task F4 'E-pass QR code service' is overdue (due 2027-01-14, status 'In Progress')
   - Risk cleared: Task F6 'Cloud server setup' is blocked
   - Risk cleared: Task F21 'API testing' is overdue (due 2027-01-13, status 'In Progress')
   - Risk cleared: Approval for hosting on the college cloud server is still pending from the IT department, so the cloud server setup cannot start.
   - Risk cleared: Task F23 'Load testing with 2000 users' depends on F6, which is blocked

$ python main.py add sample_project_4_updates/week8

[Milestone 4] Knowledge base updated - FestFlow
  Added    : festflow_meeting_week8.docx, festflow_progress_week8.txt
  Replaced : festflow_tasks.csv
  Chunks   : +17 new, -7 old  ->  67 in total (9 documents)

  What changed:
   - Health score 64 -> 70 (+6, Needs attention)
   - Tasks done 11 of 25 -> 15 of 25
   - Analysis date 2027-01-22 -> 2027-01-29 (latest document date)
   - Blocker resolved: The payment gateway account for paid workshops is still pending with the accounts office, so paid workshop registration cannot open. -> The accounts office approved the payment gateway account for paid workshops.
   - New blocker: Sponsor logo files from three sponsors are still pending, so the sponsor screen cannot be finished.
   - Decision taken: Decide whether results are published on the app home screen or on a separate results page. -> Results are published on a separate results page in the app.
   - Decision taken: Decide with Prof. Iyer how volunteers sign in on the scanner app. -> Volunteers sign in on the scanner app with their college email.
   - Action done: finish the e-pass screen (Ananya)
   - Action done: finish the coordinator login and event editor (Vikram)
   - Action done: set up the cloud server (Rahul)
   - Action done: show the event editor to the cultural secretary (Vikram)
   - New action: prepare the load test with 2000 virtual users (Sameer)
   - New action: start the QR scanner for volunteers (Ananya)
   - New action: run the first load test (Sameer)
   - Action now overdue: start the volunteer assignment page (Vikram, due 2027-01-28)
   - New risk [High]: Internal exams from 1 to 6 February may delay work in the week before M2.
   - New risk [High]: The sponsorship team is still waiting for logo files from three sponsors.
   - Risk cleared: Task F6 'Cloud server setup' is overdue (due 2027-01-20, status 'In Progress')
   - Risk cleared: Task F25 'Paid workshop registration' is blocked
   - Risk cleared: The payment gateway account for paid workshops is still pending with the accounts office, so paid workshop registration cannot open.

$ python main.py history

[Milestone 4] Upload history
  1. 14 Dec 2026, 07:54 PM  Project created: +festflow_meeting_notes.docx, festflow_progress_week6.txt, festflow_proposal.pdf, festflow_srs.docx, festflow_tasks.csv  ->  5 documents, 45 chunks
  2. 14 Dec 2026, 07:54 PM  Documents added: +festflow_meeting_week7.docx, festflow_progress_week7.txt  replaced festflow_tasks.csv  ->  7 documents, 57 chunks
  3. 14 Dec 2026, 07:54 PM  Documents added: +festflow_meeting_week8.docx, festflow_progress_week8.txt  replaced festflow_tasks.csv  ->  9 documents, 67 chunks

$ python main.py chat "Which decisions are still pending?"

Assistant:
  Decisions already made:
  - Use React Native for the student app so one code base works on Android and iPhone. (source: festflow_meeting_notes.docx > Decisions)
  - Every participant gets one e-pass with a QR code for all events. (source: festflow_meeting_notes.docx > Decisions)
  - Sponsor logos appear only inside the app and not on the e-pass. (source: festflow_meeting_week7.docx > Decisions)
  - Paid workshops are registered in FestFlow and paid through the college payment gateway. (source: festflow_meeting_week7.docx > Decisions)
  - Results are published on a separate results page in the app. (source: festflow_meeting_week8.docx > Decisions)
  - Volunteers sign in on the scanner app with their college email. (source: festflow_meeting_week8.docx > Decisions)
  No decisions are still pending.
  Retrieved passages: festflow_progress_week6.txt > Blockers (0.25); festflow_progress_week8.txt > Blockers (0.24); festflow_progress_week7.txt > Blockers (0.23)
```
