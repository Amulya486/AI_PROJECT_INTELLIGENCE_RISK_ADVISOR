"""AI Project Intelligence - web dashboard for Milestones 1, 2 and 3.

Run:   python app.py      then open  http://127.0.0.1:5000

Pages (left menu)                     Module / milestone
  Overview                            9  Project insights and risk summary dashboard
  Upload Documents / Knowledge Base   1+2  Ingestion and RAG pipeline            (Milestone 1)
  Scope & Deliverables                3  Scope and deliverable extraction agent  (Milestone 2)
  Risks & Forecast                    4  Risk detection and delivery forecasting (Milestone 2)
  Blockers & Actions                  5  Blocker and action item agent           (Milestone 2)
  Generated Documents                 6  Documentation generation agent          (Milestone 3)
  Project Health                      7  Project health scoring module           (Milestone 3)
  AI Assistant                        8  Conversational project assistant        (Milestone 3)
  Validation                          Milestone 2 task 4 and Milestone 3 task 4
"""

import os
import re
import tempfile
from datetime import datetime

from flask import Flask, Response, abort, redirect, render_template, request, url_for
from markupsafe import Markup, escape

from src import doc_agent, insights
from src.analysis import run_all
from src.assistant import answer
from src.changes import compare
from src.ingestion import SUPPORTED, load_folder
from src.rag import KnowledgeBase

BASE = os.path.dirname(os.path.abspath(__file__))
SAMPLES = {"bookbuddy": os.path.join(BASE, "sample_project"), "canteengo": os.path.join(BASE, "sample_project_2"),
           "hostelcare": os.path.join(BASE, "sample_project_3"), "festflow": os.path.join(BASE, "sample_project_4")}
# FestFlow weekly updates for the incremental upload demo (Milestone 4)
UPDATES = {"festflow": [os.path.join(BASE, "sample_project_4_updates", "week7"),
                        os.path.join(BASE, "sample_project_4_updates", "week8")]}

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024        # 10 MB per upload


@app.template_filter("cls")
def css_class(text):
    """'At Risk' -> 'At-Risk' so it can be used as a CSS class for the coloured badges."""
    return str(text).replace(" ", "-")


@app.template_filter("color")
def score_color(score):
    return "var(--green)" if score >= 80 else "#e39b14" if score >= 50 else "var(--red)"


@app.template_filter("md")
def simple_markdown(text):
    """Assistant answers: **bold** and _(source: ...)_ - everything else is escaped (safe)."""
    html = str(escape(text))
    html = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html)
    html = re.sub(r"_\((.+?)\)_", r'<span class="src" style="display:inline">(\1)</span>', html)
    return Markup(html)


STATE = {"kb": None, "analysis": None, "analysed_at": None, "chat": [], "changes": None, "sample": None}
# (one local user, kept in memory)

PAGES = [  # (endpoint, menu label, icon)
    ("overview", "Insights Dashboard", "▦"), ("upload_page", "Upload Documents", "⇪"),
    ("scope", "Scope & Deliverables", "◎"), ("risks", "Risks & Forecast", "⚠"), ("blockers", "Blockers & Actions", "⛔"),
    ("documents", "Generated Documents", "✎"), ("health", "Project Health", "♥"), ("assistant", "AI Assistant", "✦"),
    ("validation", "Validation", "✓"),
]


def analyse(folder=None):
    """Read the documents (if a folder is given), build a NEW knowledge base and run every agent."""
    if folder:
        STATE["kb"] = KnowledgeBase.build(load_folder(folder))
        STATE["chat"], STATE["changes"] = [], None
    STATE["analysis"] = run_all(STATE["kb"])
    STATE["analysed_at"] = datetime.now().strftime("%d %b %Y, %I:%M %p")
    if folder:
        STATE["kb"].history[-1]["health"] = STATE["analysis"]["health"]["overall"]


def next_update():
    """Index of the next weekly update of the loaded sample whose files are not in the knowledge base yet."""
    smp, kb = STATE["sample"], STATE["kb"]
    if not smp or not kb or smp["name"] not in UPDATES:
        return None
    have = {d.name for d in kb.documents}
    for i, folder in enumerate(UPDATES[smp["name"]]):
        new_files = [n for n in os.listdir(folder) if n.lower().endswith(SUPPORTED) and not n.endswith(".csv")]
        if not all(n in have for n in new_files):      # (the task list keeps the same name, so it is skipped)
            return i
    return None


def add_to_project(folder):
    """Milestone 4 - incremental upload: add the files to the CURRENT knowledge base, run every
    agent again and remember what changed (shown on the dashboard and in the upload history)."""
    before = STATE["analysis"]
    entry = STATE["kb"].add_documents(load_folder(folder))
    analyse()
    STATE["changes"] = compare(before, STATE["analysis"])
    entry["changes"] = STATE["changes"]["lines"]
    entry["health"] = STATE["analysis"]["health"]["overall"]


def show(template, status=200, **extra):
    """Render a page. Pages other than Upload need documents first."""
    if STATE["kb"] is None and template not in ("upload.html", "validation.html"):
        return render_template("upload.html", pages=PAGES, active="upload_page", s=STATE, next_update=None,
                               note="Upload project documents (or load a sample project) to start.", **extra), status
    active = request.endpoint
    ins = insights.build(STATE["kb"], STATE["analysis"]) if STATE["analysis"] else None
    return render_template(template, pages=PAGES, active=active, s=STATE, a=STATE["analysis"], kb=STATE["kb"],
                           ins=ins, next_update=next_update(), **extra), status


# ---------------------------------------------------------------- pages
@app.get("/")
def overview():
    return show("insights.html")


@app.get("/upload")
def upload_page():
    return show("upload.html")


@app.get("/scope")
def scope():
    return show("scope.html")


@app.get("/risks")
def risks():
    return show("risks.html")


@app.get("/blockers")
def blockers():
    return show("blockers.html")


@app.get("/documents")
def documents():
    return show("documents.html")


@app.get("/health")
def health():
    return show("health.html")


@app.route("/assistant", methods=["GET", "POST"])
def assistant():
    q = (request.form.get("q") or request.args.get("q") or "").strip()
    if q and STATE["kb"]:
        STATE["chat"].append(answer(STATE["kb"], STATE["analysis"], q))
        if request.method == "POST":
            return redirect(url_for("assistant") + "#last")
    return show("assistant.html")


@app.get("/validation")
def validation():
    return show("validation.html", m2=None, m3=None, m4=None)


@app.post("/validation/run")
def run_validation():
    import validate
    import validate_assistant
    import validate_incremental
    cwd = os.getcwd()
    os.chdir(BASE)
    try:
        m2 = validate.run(verbose=False)
        m3 = validate_assistant.run(verbose=False, details=True)
        m4 = validate_incremental.run(verbose=False)
    finally:
        os.chdir(cwd)
    return show("validation.html", m2=m2, m3=m3, m4=m4)


# ---------------------------------------------------------------- actions
@app.post("/upload")
def upload():
    files = [f for f in request.files.getlist("files") if f.filename]
    if not files:
        return show("upload.html", status=400, error="Choose at least one file.")
    adding = request.form.get("mode", "add") == "add" and STATE["kb"] is not None
    with tempfile.TemporaryDirectory() as folder:
        for f in files:
            name = os.path.basename(f.filename.replace("\\", "/"))       # never trust a path from the browser
            if not name.lower().endswith(SUPPORTED):
                return show("upload.html", status=400, error=f"{name}: unsupported file type (use PDF, DOCX, CSV or TXT)")
            f.save(os.path.join(folder, name))
        try:
            add_to_project(folder) if adding else analyse(folder)
        except Exception as e:                                          # damaged or empty file
            return show("upload.html", status=400, error=f"Could not read the files: {e}")
        if not adding:
            STATE["sample"] = None
    return redirect(url_for("overview"))


@app.post("/sample")
@app.post("/sample/<name>")
def sample(name="bookbuddy"):
    if name not in SAMPLES:
        abort(404)
    analyse(SAMPLES[name])
    STATE["sample"] = {"name": name, "next": 0}
    return redirect(url_for("overview"))


@app.post("/sample/<name>/next-update")
def sample_update(name):
    """Demo shortcut: add the next weekly update of a sample project (same as uploading its files)."""
    smp, i = STATE["sample"], next_update()
    if not smp or smp["name"] != name or i is None:
        abort(404)
    add_to_project(UPDATES[name][i])
    return redirect(url_for("overview"))


@app.post("/analyze")
def reanalyse():
    if STATE["kb"]:
        analyse()
    return redirect(request.referrer or url_for("overview"))


@app.post("/reset")
def reset():
    STATE.update(kb=None, analysis=None, analysed_at=None, chat=[], changes=None, sample=None)
    return redirect(url_for("upload_page"))


@app.post("/assistant/clear")
def clear_chat():
    STATE["chat"] = []
    return redirect(url_for("assistant"))


@app.get("/download/<name>")
def download(name):
    a = STATE["analysis"]
    if not a:
        abort(404)
    d = a["documents"]
    files = {"generated_documents.md": (doc_agent.to_markdown(a["project"], d), "text/markdown"),
             "user_stories.csv": (doc_agent.to_csv(d["user_stories"]), "text/csv"),
             "risk_register.csv": (doc_agent.to_csv(d["risk_register"]), "text/csv"),
             "action_items.csv": (doc_agent.to_csv(d["action_items"]), "text/csv"),
             "insights_summary.md": (insights.to_markdown(STATE["kb"], a, insights.build(STATE["kb"], a),
                                                          STATE["kb"].history, STATE["changes"]), "text/markdown")}
    if name not in files:
        abort(404)
    text, mime = files[name]
    return Response(text, mimetype=mime, headers={"Content-Disposition": f"attachment; filename={name}"})


@app.get("/favicon.ico")
def favicon():
    return Response(status=204)


@app.errorhandler(413)
def too_big(_):
    return show("upload.html", status=413, error="Upload is larger than 10 MB.")


if __name__ == "__main__":
    print("AI Project Intelligence is running: open http://127.0.0.1:5000  (Ctrl+C to stop)")
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5000)))
