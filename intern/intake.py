"""Read SETI research-notes reports into review tasks.

`make research-apply` in SETI writes reports/<stamp>-research-notes.csv: one
row per ID slot the research agents left unsettled. Its columns are SETI's
REPORT_COLUMNS (scripts/common.py): Row, Line, Collection, Text Name,
Author Name, Field, Slot, Current, Suggested ID, Suggested Name, Confidence,
Status, Basis, Text Link, Suggested Link, Current Name, Current Link,
Related Links. (Reports before December 2026 have Text Links, every e-text
link with a label, in place of Text Link; both are read.) Status is usually "not found in Pandit" or "below threshold".

Each such row becomes one review task. Nothing here decides what the fix is:
that's worked out with Tyler while reviewing (some findings need no Pandit
change at all, only a SETI-side decision he makes himself).

Intake is safe to repeat. Finished tasks leave the list, so the list alone
can't tell which findings were already taken in; instead each report taken
in is named in todo/intake-log.txt, and intake won't take the same report
twice. Within a run, a finding already in the list (same report, row, field
and slot) is skipped too.
"""

import csv
from pathlib import Path

NEEDED = ["Row", "Collection", "Text Name", "Field", "Slot", "Status", "Basis"]


def read_notes(path):
    """The rows of a research-notes CSV, as dicts. Raises ValueError if it isn't one."""
    with open(path, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        missing = [c for c in NEEDED if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"{path} doesn't look like a SETI research-notes report; missing {missing}")
        return list(reader)


def latest_notes(seti_dir):
    """The newest reports/*-research-notes.csv in a SETI checkout, or None.

    Report names start with a YYYY-MM-DD-HHMM stamp, so the last one in
    name order is the newest.
    """
    found = sorted(Path(seti_dir, "reports").glob("*-research-notes.csv"))
    return found[-1] if found else None


def taken_in(log_path, report_name):
    """The line of the intake log that names this report, or None."""
    log = Path(log_path)
    if not log.exists():
        return None
    for line in log.read_text(encoding="utf-8").splitlines():
        if line.split("\t")[0] == report_name:
            return line
    return None


def log_intake(log_path, report_name, date, count):
    """Name a report in the intake log, with the day and how many tasks it gave."""
    log = Path(log_path)
    log.parent.mkdir(parents=True, exist_ok=True)
    with open(log, "a", encoding="utf-8") as f:
        f.write(f"{report_name}\t{date}\t{count} review tasks\n")


def source_of(label, note):
    """The key that identifies a finding: report, SETI row, field and slot."""
    return f"{label} row {note['Row']} {note['Field']} {note['Slot']}"


def summary_of(note):
    """One line saying what the finding is, e.g.
    "Work ID 1 for 'Carcāstava' (Muktabodha), by —: not found in Pandit"."""
    author = note.get("Author Name") or "no author"
    text = f"{note['Field']} {note['Slot']} for '{note['Text Name']}' ({note['Collection']}), by {author}: {note['Status']}"
    if note.get("Suggested ID"):
        text += f"; agent suggested {note['Suggested ID']} {note.get('Suggested Name', '')} at {note.get('Confidence', '?')}"
    return text.strip()


def links_of(note):
    """Every link in the note worth opening, one string, ' | ' separated.

    Text Link is the row's main e-text link, bare, so a spreadsheet makes it
    clickable. Older reports had Text Links instead: every e-text link, one
    per line with a label in front ('main  https://...'). Related Links is
    one per line with a label ('author 85292 Utpala  https://...'). Each
    line is kept whole so a label stays with its link.
    """
    parts = []
    for col in ("Text Link", "Text Links", "Suggested Link", "Current Link", "Related Links"):
        for line in (note.get(col) or "").splitlines():
            line = " ".join(line.split())
            if line:
                parts.append(line)
    return " | ".join(parts)


def intake(todo, notes, label):
    """Add a review task to `todo` for each new finding in `notes`. Returns the tasks added."""
    known = todo.sources()
    added = []
    for note in notes:
        source = source_of(label, note)
        if source in known:
            continue
        added.append(todo.add(
            Action="review",
            Target=(note.get("Suggested ID") or note.get("Current", "")).strip().strip("."),
            Summary=summary_of(note),
            Basis=note.get("Basis", ""),
            Source=source,
            **{"SETI Rows": note["Row"]},
            Links=links_of(note),
        ))
        known.add(source)
    return added
