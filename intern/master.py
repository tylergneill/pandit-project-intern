"""Write a new Pandit ID into the SETI master, one cell at a time.

Once Tyler has saved a new or changed record in Pandit, the SETI row the
finding came from usually needs its ID: an open slot ('...') filled, a
wrong ID replaced, or a further slot added for a contained work. The intern
shows Tyler the exact change first (`python -m intern master ...` without
--write), and writes it only on his yes (`--write`).

The master is read and written with SETI's own Master class
(seti/scripts/common.py), which refuses to write a file it can't reproduce
byte for byte, so no other cell is touched. SETI's slot rules apply:

- an ID cell holds one or more slots, separated by commas or newlines, and
  the separators are kept;
- Author Name lists the authors' names in the same order as Author ID's
  slots, so a change to an Author ID slot can name the author in step
  (--name);
- no slot gets an ID that another slot of the same cell already holds.

Committing the master, and dating it with `make master-date`, stay with
Tyler in the SETI repo.
"""

import importlib.util
from pathlib import Path

FIELDS = ("Work ID", "Author ID")
NEW = "new"     # SLOT value: add a further slot instead of changing one
OPEN = "..."    # SETI: no Pandit ID identified yet
NO_AUTHOR = "—"  # SETI: the text has no author


def load_seti(seti_dir):
    """SETI's scripts/common.py, imported from the SETI checkout."""
    path = Path(seti_dir, "scripts", "common.py")
    if not path.exists():
        raise SystemExit(f"no SETI checkout at {seti_dir} (looked for {path})")
    spec = importlib.util.spec_from_file_location("seti_common", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Change:
    """One planned change to one row of the master: which cells, from what, to what."""

    def __init__(self, master, r):
        self.master, self.r = master, r
        self.cells = []  # (column, old, new)

    def describe(self):
        m, r = self.master, self.r
        lines = [f"SETI row {m.sheet_row(r)} (line {m.line(r)}): {m.get(r, 'Text Name')} [{m.get(r, 'Collection')}]"]
        for column, old, new in self.cells:
            lines.append(f"  {column}: {old!r} -> {new!r}")
        return "\n".join(lines)

    def write(self):
        for column, _, new in self.cells:
            self.master.set(self.r, column, new)
        self.master.save()


def plan(seti, master, row, field, slot, new_id, name=None):
    """The change that puts `new_id` into slot `slot` (1-based, or 'new') of
    `field` on spreadsheet row `row`. Raises ValueError on anything that
    doesn't fit the row as it stands."""
    if field not in FIELDS:
        raise ValueError(f"field must be one of {FIELDS}, not {field!r}")
    if not str(new_id).isdigit():
        raise ValueError(f"a Pandit ID is a number, not {new_id!r}")
    r = int(row) - 2  # the header is row 1
    if not 0 <= r < len(master.rows):
        raise ValueError(f"the master has no row {row}")
    if name is not None and field != "Author ID":
        raise ValueError("--name only goes with Author ID (Author Name keeps the authors' names in step)")

    change = Change(master, r)
    cell = master.get(r, field)
    parts, seps = seti.split_cell(cell)
    held = [p.strip() for p in parts]

    if slot == NEW:
        if new_id in held:
            raise ValueError(f"{field} on row {row} already holds {new_id}")
        replaces_empty = held in ([""], [NO_AUTHOR])
        position = 0 if replaces_empty else len(held)
        change.cells.append((field, cell, seti._append_slot(cell, new_id)))
    else:
        position = int(slot) - 1
        if not 0 <= position < len(held):
            raise ValueError(f"{field} on row {row} has {len(held)} slot(s), so no slot {slot}: {cell!r}")
        if new_id in held[:position] + held[position + 1:]:
            raise ValueError(f"another slot of {field} on row {row} already holds {new_id}: {cell!r}")
        old = held[position]
        parts[position] = parts[position].replace(old, new_id) if old else new_id
        change.cells.append((field, cell, seti.join_cell(parts, seps)))

    if name is not None:
        names_cell = master.get(r, "Author Name")
        if slot == NEW:
            change.cells.append(("Author Name", names_cell, seti._append_slot(names_cell, name)))
        else:
            names, name_seps = seti.split_cell(names_cell)
            if position >= len(names):
                raise ValueError(f"Author Name on row {row} has no name in place {slot}: {names_cell!r}")
            old = names[position].strip()
            names[position] = names[position].replace(old, name) if old else name
            change.cells.append(("Author Name", names_cell, seti.join_cell(names, name_seps)))
    return change
