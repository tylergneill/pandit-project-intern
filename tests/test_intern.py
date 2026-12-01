"""Tests for the to-do list, intake and reconcile. Run: python -m unittest

They use small made-up files in a temporary directory, never todo/todo.csv.
"""

import csv
import tempfile
import unittest
from pathlib import Path

import os

from intern import intake, master
from intern.todo import TodoError, TodoList

NOTES_HEADER = ["Row", "Line", "Collection", "Text Name", "Author Name", "Field", "Slot", "Current",
                "Suggested ID", "Suggested Name", "Confidence", "Status", "Basis",
                "Text Link", "Text Links", "Suggested Link", "Current Name", "Current Link", "Related Links"]


def write_csv(path, header, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=header, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.todo = TodoList(self.dir / "todo.csv")


class TestTodo(Base):
    def test_dependency_order(self):
        """A part-of link isn't offered until both the part's work and its author are saved."""
        person = self.todo.add(Action="create-person", Summary="Utpala")
        work = self.todo.add(Action="create-work", Summary="Ajaḍapramātṛsiddhi", **{"Depends On": person["ID"]})
        link = self.todo.add(Action="link-part-of", Summary="part of 88958", **{"Depends On": work["ID"]})
        self.assertEqual([r["ID"] for r in self.todo.ready()], [person["ID"]])
        self.todo.set_status(person["ID"], "saved", pandit_id="117080")
        self.assertEqual([r["ID"] for r in self.todo.ready()], [work["ID"]])
        with self.assertRaises(TodoError):
            self.todo.set_status(link["ID"], "saved")  # its work isn't saved yet

    def test_rank_and_filled_first(self):
        review = self.todo.add(Action="review", Summary="a finding")
        work = self.todo.add(Action="create-work", Summary="w")
        person = self.todo.add(Action="create-person", Summary="p")
        self.assertEqual([r["ID"] for r in self.todo.ready()], [person["ID"], work["ID"], review["ID"]])
        self.todo.set_status(review["ID"], "filled")
        self.assertEqual(self.todo.ready()[0]["ID"], review["ID"])

    def test_create_needs_new_id(self):
        t = self.todo.add(Action="create-work", Summary="w")
        with self.assertRaises(TodoError):
            self.todo.set_status(t["ID"], "saved")

    def test_merge_is_escalated(self):
        self.assertEqual(self.todo.add(Action="merge", Summary="86415 into 87154")["Route"], "escalate")
        with self.assertRaises(TodoError):
            self.todo.add(Action="merge", Summary="x", Route="mine")

    def test_cycle_rejected(self):
        a = self.todo.add(Action="edit", Summary="a")
        b = self.todo.add(Action="edit", Summary="b", **{"Depends On": a["ID"]})
        a["Depends On"] = b["ID"]
        with self.assertRaises(TodoError):
            self.todo.check()

    def test_round_trip(self):
        self.todo.add(Action="add-alias", Summary="Īśvarasiddhi (Utpala)", Target="117069")
        self.todo.save()
        again = TodoList(self.todo.path)
        self.assertEqual(again.rows, self.todo.rows)


class TestIntake(Base):
    def notes(self):
        path = self.dir / "2026-11-19-2039-research-notes.csv"
        write_csv(path, NOTES_HEADER, [
            {"Row": "40", "Collection": "Muktabodha", "Text Name": "Carcāstava", "Author Name": "",
             "Field": "Work ID", "Slot": "1", "Current": "...", "Status": "not found in Pandit",
             "Basis": "searched", "Text Links": "main       https://example.org/a\nextract    https://example.org/b"},
            {"Row": "41", "Collection": "Muktabodha", "Text Name": "Īśvarasiddhi", "Author Name": "Utpala",
             "Field": "Work ID", "Slot": "1", "Current": "...", "Suggested ID": "88958",
             "Suggested Name": "Siddhitrayī", "Confidence": "0.60", "Status": "below threshold", "Basis": "part",
             "Text Link": "https://example.org/c"},
        ])
        return path

    def test_intake_is_repeatable(self):
        path = self.notes()
        rows = intake.read_notes(path)
        self.assertEqual(len(intake.intake(self.todo, rows, "r1")), 2)
        self.assertEqual(len(intake.intake(self.todo, rows, "r1")), 0)
        first = self.todo.rows[0]
        self.assertEqual(first["Action"], "review")
        self.assertEqual(first["SETI Rows"], "40")
        self.assertEqual(first["Target"], "")
        self.assertIn("main https://example.org/a | extract https://example.org/b", first["Links"])
        self.assertEqual(self.todo.rows[1]["Target"], "88958")
        self.assertIn("https://example.org/c", self.todo.rows[1]["Links"])

    def test_not_a_report(self):
        bad = self.dir / "x.csv"
        write_csv(bad, ["a"], [{"a": "1"}])
        with self.assertRaises(ValueError):
            intake.read_notes(bad)


class TestRemove(Base):
    def test_remove_passes_the_id_on(self):
        """Removing a saved person frees the work that waited for it, and tells it the new ID."""
        person = self.todo.add(Action="create-person", Summary="Dharmācārya")
        work = self.todo.add(Action="create-work", Summary="Carcāstava", **{"Depends On": person["ID"]})
        self.todo.set_status(person["ID"], "saved", pandit_id="117090")
        self.todo.remove(person["ID"])
        self.assertEqual([r["ID"] for r in self.todo.rows], [work["ID"]])
        self.assertEqual(work["Depends On"], "")
        self.assertIn("uses 117090 (create-person: Dharmācārya)", work["Notes"])

    def test_old_finished_rows_dropped_on_read(self):
        kept = self.todo.add(Action="edit", Summary="kept")
        gone = self.todo.add(Action="edit", Summary="gone")
        gone["Status"] = "done"  # as an older list would have it
        with open(self.todo.path, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(kept), lineterminator="\n")
            w.writeheader()
            w.writerows(self.todo.rows)
        self.assertEqual([r["ID"] for r in TodoList(self.todo.path).rows], [kept["ID"]])


SETI = Path(os.environ.get("SETI_DIR") or Path(__file__).resolve().parent.parent.parent / "seti")
MASTER_HEADER = ["Collection", "Text Name", "Alternative Text Names", "Author Name", "Alternative Author Names",
                 "File Size (kb)", "Link 1 (main)", "Link 2 (underlying)", "Link 3 (extract)", "Work ID", "Author ID"]


@unittest.skipUnless((SETI / "scripts" / "common.py").exists(), "needs a SETI checkout beside this repo, or SETI_DIR")
class TestMaster(Base):
    def setUp(self):
        super().setUp()
        self.seti = master.load_seti(SETI)
        self.path = self.dir / "seti-master.csv"
        write_csv(self.path, MASTER_HEADER, [
            {"Collection": "Muktabodha", "Text Name": "Laghustava", "Author Name": "—",
             "Work ID": "...", "Author ID": "—"},
            {"Collection": "Muktabodha", "Text Name": "Īśvarasiddhi", "Author Name": "Utpala",
             "Work ID": "117069", "Author ID": "85292"},
        ])
        self.master = self.seti.Master(self.path)

    def test_fill_slot_with_name(self):
        change = master.plan(self.seti, self.master, 2, "Author ID", "1", "117090", name="Dharmācārya")
        self.assertEqual(change.cells, [("Author ID", "—", "117090"), ("Author Name", "—", "Dharmācārya")])
        change.write()
        again = self.seti.Master(self.path)
        self.assertEqual(again.get(0, "Author ID"), "117090")
        self.assertEqual(again.get(1, "Work ID"), "117069")  # untouched

    def test_new_slot(self):
        change = master.plan(self.seti, self.master, 3, "Work ID", "new", "88958")
        self.assertEqual(change.cells, [("Work ID", "117069", "117069, 88958")])

    def test_refusals(self):
        with self.assertRaises(ValueError):
            master.plan(self.seti, self.master, 3, "Work ID", "new", "117069")  # already there
        with self.assertRaises(ValueError):
            master.plan(self.seti, self.master, 3, "Work ID", "2", "1")  # no slot 2
        with self.assertRaises(ValueError):
            master.plan(self.seti, self.master, 9, "Work ID", "1", "1")  # no such row
        with self.assertRaises(ValueError):
            master.plan(self.seti, self.master, 2, "Work ID", "1", "1", name="x")  # name only with Author ID


if __name__ == "__main__":
    unittest.main()
