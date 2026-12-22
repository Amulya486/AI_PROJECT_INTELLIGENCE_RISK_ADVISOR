AI Project Intelligence & Risk Advisor - Milestone 1, 2, 3 and 4 submission
K Amulya

FOLDERS
  1_Code/project-risk-advisor/  Source code (Python + Flask website)
  2_Reports/                    Technical_Documentation and Final_Project_Report (Word + PDF),
                                Milestone 1, 2 and 3 reports, How_to_Explain, architecture diagram
  3_Agile_Documents/            Agile template (Sprints 1-4), Defect Tracker, Unit Test Plan
  Files_to_Upload/              Files to upload on the website:
                                  1_BookBuddy, 2_CanteenGo (4 files each)
                                  3_HostelCare (5 files incl. an SRS)
                                  4_FestFlow  (Milestone 4: 1_Start, then 2_Update_Week7 and 3_Update_Week8
                                               to show the incremental upload)
  TEST_CASES.md                 Step-by-step website checks with expected output
  Final_Demo_Script.docx/.pdf   Final demonstration: what to click and what to say

HOW TO RUN (Linux / WSL / Mac; on Windows CMD use "python" and venv\Scripts\activate)

  cd 1_Code/project-risk-advisor
  python3 -m venv venv
  source venv/bin/activate
  pip install -r requirements.txt

  python app.py        -> open http://127.0.0.1:5000  (Ctrl+C stops; PORT=5001 python app.py if 5000 is busy)

  Milestone 4 demo on the website:
    1. Upload Documents -> + Add files -> the 5 files in Files_to_Upload/4_FestFlow/1_Start -> Upload & analyse
    2. Insights Dashboard shows health 40 (Critical), risks, actions, scope summary
    3. Upload Documents -> keep "Add to FestFlow" -> the 3 files in 2_Update_Week7 -> Add & update
       -> "What changed": health 40 -> 64, blocker resolved, decisions taken ...
    4. Same with 3_Update_Week8 -> health 70

COMMAND-LINE VERSION (same features)
  python main.py build sample_project                 # M1: read files, build knowledge base
  python main.py ask "Why is the database blocked?"   # M1: RAG search
  python main.py agents                               # M2: scope, risk, blocker agents
  python main.py docs                                 # M3: user stories, risk register, action items -> output/
  python main.py health                               # M3: health score with breakdown
  python main.py chat "Are we on track?"              # M3: assistant (no question = chat loop)
  python main.py all                                  # build + agents + docs + health
  python main.py build sample_project_4               # M4: FestFlow start ...
  python main.py add sample_project_4_updates/week7   # M4: ... add new documents, prints what changed
  python main.py history                              # M4: every upload
  python main.py watch inbox                          # M4: files dropped in inbox/ are added automatically

CHECKS
  python validate.py              # M2: 24/24 agent checks
  python validate_assistant.py    # M3: 38 questions, accuracy / relevance / no guessing = 100%
  python validate_incremental.py  # M4: 37/37 incremental upload checks
  python -m pytest -q             # 70 tests (unit, website, end to end)
