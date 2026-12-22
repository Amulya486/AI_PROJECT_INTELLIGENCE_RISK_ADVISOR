"""Small helper functions shared by all modules: dates, keywords and text matching."""

import re
from datetime import date

MONTHS = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
          "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12}

STOP_WORDS = set("""a an the and or of to in on for with by is are was were be been it this that as at
from we our you they their i he she will shall can could should would may might do does did has have had
not no all any each about after before into over under up out than then so if but also by is still""".split())


def find_dates(text):
    """Return every date found in the text, in order.

    Understands: 2026-04-10, 10/04/2026 (day/month/year), 10 April 2026, April 10 2026.
    A date without a year ("20 April") takes the year from another date in the same text."""
    found = []
    for m in re.finditer(r"\b(20\d\d)-(\d{1,2})-(\d{1,2})\b", text):
        found.append((m.start(), int(m.group(1)), int(m.group(2)), int(m.group(3))))
    for m in re.finditer(r"\b(\d{1,2})/(\d{1,2})/(20\d\d)\b", text):
        found.append((m.start(), int(m.group(3)), int(m.group(2)), int(m.group(1))))
    for m in re.finditer(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]{3,9})\.?,?\s*(20\d\d)?\b", text):
        month = MONTHS.get(m.group(2)[:3].lower())
        if month:
            found.append((m.start(), int(m.group(3)) if m.group(3) else None, month, int(m.group(1))))
    for m in re.finditer(r"\b([A-Za-z]{3,9})\s+(\d{1,2})(?:st|nd|rd|th)?,?\s*(20\d\d)?\b", text):
        month = MONTHS.get(m.group(1)[:3].lower())
        if month and not any(abs(m.start() - f[0]) < 4 for f in found):
            found.append((m.start(), int(m.group(3)) if m.group(3) else None, month, int(m.group(2))))

    found.sort()
    known_years = [f[1] for f in found if f[1]]
    result = []
    for _, year, month, day in found:
        year = year or (known_years[-1] if known_years else date.today().year)
        try:
            result.append(date(year, month, day))
        except ValueError:
            pass
    return result


def keywords(text):
    """Important words of a text (lower-case, no stop words, simple plural removal)."""
    words = re.findall(r"[a-z0-9]+", text.lower())
    out = set()
    for w in words:
        if w in STOP_WORDS or len(w) < 3:
            continue
        if w.endswith("s") and len(w) > 4:
            w = w[:-1]
        out.add(w)
    return out


def similar(a, b, min_shared=2):
    """True when two texts share at least `min_shared` important words."""
    return len(keywords(a) & keywords(b)) >= min_shared


def split_lines(text):
    """Split text into clean lines and remove bullet symbols."""
    lines = []
    for line in text.splitlines():
        line = re.sub(r"^\s*([-*•]|\d+[.)])\s+", "", line).strip()
        if line:
            lines.append(line)
    return lines


# ---------------------------------------------------------------- helpers used by the agents
DONE_SECTIONS = ("completed", "done", "completed this week", "finished")
FIX_WORDS = ("fixed", "resolved", "approved", "granted", "solved", "working now", "now works", "merged")


def retrieve_lines(kb, questions, k=6):
    """Ask the knowledge base each question and return the unique lines of the retrieved chunks
    as (line, chunk) pairs. This is how every agent gets its evidence."""
    seen, out = set(), []
    for q in questions:
        for chunk, _score in kb.search(q, k=k):
            for line in split_lines(chunk.text):
                key = (chunk.doc_name, line)
                if key not in seen:
                    seen.add(key)
                    out.append((line, chunk))
    return out


def report_date(documents):
    """'Today' for the analysis = the latest 'Date:' written in the meeting notes / progress reports.
    (So results do not change depending on the day you run the program.)"""
    dates = []
    for d in documents:
        for s in d.sections:
            for line in s.text.splitlines():
                if line.lower().startswith("date:"):
                    dates += find_dates(line)
    return max(dates) if dates else date.today()


def completed_lines(documents):
    """Lines listed under 'Completed' / 'Done' sections (usually in progress updates)."""
    return [line for d in documents for s in d.sections if s.heading.lower() in DONE_SECTIONS
            for line in split_lines(s.text)]


IRREGULAR = {"wrote": "write", "written": "write", "sent": "send", "made": "make", "built": "build", "ran": "run",
             "gave": "give", "given": "give", "took": "take", "taken": "take", "began": "begin", "did": "do",
             "done": "do", "met": "meet", "got": "get", "paid": "pay", "bought": "buy", "set": "set"}


def _stems(text, variants=False):
    """Important words cut to their first 5 letters, so 'finish' / 'finished' and 'email' / 'emailed' match.
    With variants=True, past forms are also given as base forms ('wrote' -> 'write', 'showed' -> 'show')."""
    out = set()
    for w in keywords(text):
        out.add(IRREGULAR.get(w, w)[:5])
        if variants:
            if w.endswith("ed"):
                out |= {w[:-2][:5], w[:-1][:5]}
            if w.endswith("ing"):
                out |= {w[:-3][:5], (w[:-3] + "e")[:5]}
    return out


def is_done(text, documents, owner=None, people=()):
    """An action item is done if a 'Completed' line talks about the same thing:
    it contains at least 80% of the action's important words, and it does not name another team member
    (with no name in the line, at least 3 words must match)."""
    names = {p.lower() for p in people}
    want = _stems(text) - {n[:5] for n in names}
    if not want:
        return None
    for line in completed_lines(documents):
        named = {n for n in names if re.search(rf"\b{re.escape(n)}\b", line.lower())}
        if owner and named and owner.lower() not in named:
            continue
        shared = want & _stems(line, variants=True)
        need = min(2 if named else 3, len(want))
        if len(shared) >= need and len(shared) >= 0.8 * len(want):
            return line
    return None


def is_fixed(text, documents):
    """An issue is fixed if a 'Completed' line about the same thing says fixed/resolved/approved."""
    return next((c for c in completed_lines(documents)
                 if similar(text, c) and any(w in c.lower() for w in FIX_WORDS)), None)
