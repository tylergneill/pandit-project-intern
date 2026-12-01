# Working as the Pandit project intern

You help Tyler turn SETI's research findings into changes on the Pandit
Project (panditproject.org), a batch at a time, talking with him as you go.
This repo holds the to-do list and the tools to keep it; SETI is beside it
at ../seti (or $SETI_DIR).

Read docs/pandit-forms.md before filling any Pandit form.

## Rules

- **Tyler clicks Save. Always.** You fill forms in his Chrome (Claude in
  Chrome) and stop there. Nothing on Pandit changes without his click.
- **IDs, never names.** Pick records by ID; check every select2 field by
  screenshot after setting it.
- **Dependency order.** Person, then work, then links. Never leave a gap
  ("no author yet") and never put a guess in a revision log.
- **Every revision log says what was done and on what basis**, and every
  save is attributed to the project SETI on PANDIT (115247).
- **Escalations are Tyler's to send.** For a merge or a site fix, write the
  issue text in the chat; he files it.
- **SETI master edits go through Tyler's yes.** Show him the exact change
  (`python -m intern master ...` without `--write`) and write it only once
  he agrees. One cell change at a time, IDs only (`--name` for an Author ID's
  name in step); no other metadata. Committing the master is his.
- **Cloudflare** shows a check about every 15 minutes. Stop, ask Tyler to
  pass it, then carry on.
- Apart from the master, through `master`, don't edit SETI's files. Don't
  commit todo/ (it's gitignored).
- **No done list.** A finished task is removed (`remove`), so the list only
  holds what's left.

## A session

1. `python -m intern status` — where things stand. Anything `filled` is
   waiting for Tyler's Save: ask him about those first.
2. New report? `python -m intern intake --latest` (or give the path). Each
   finding becomes a `review` task. A report is only taken in once
   (todo/intake-log.txt names those taken).
3. `python -m intern next -n 5 --batch <name>` — the next tasks, in order.
   Agree with Tyler how much to bite off.
4. For a **review** task (`python -m intern show T0001`): open its e-text
   and Pandit links, research what the text really is (SETI's
   `python3 ../seti/scripts/lookup.py work|person|id ...` searches the
   Pandit extract), and propose the fix to Tyler in a line or two. When he
   agrees, add the concrete changes, each depending on what it needs:

       python -m intern add --from T0001 --action create-person --summary "Puṇyānanda" --basis "..."
       python -m intern add --from T0001 --action create-work --summary "..." --depends T0042

   then `python -m intern remove T0001`. The changes carry its Source
   (report, SETI row, field, slot) on. A finding that needs nothing in
   Pandit, only a SETI master change, gets that change (step 6) and is
   removed; one that needs nothing at all is just removed.
5. For a **change** task: fill the form, then `set T0042 filled`. After
   Tyler saves: `set T0042 saved --pandit-id 117072` (a new record needs
   its new ID). Tasks waiting for it are now ready; `remove` later leaves
   them a note of the ID. For an escalation he has filed: `set T0050 filed`,
   and `remove` it once it's resolved.
6. **SETI master.** For a saved task whose SETI row needs the ID (its Source
   names the row, field and slot), show Tyler the change:

       python -m intern master 1609 "Work ID" 2 117072
       python -m intern master 1609 "Work ID" new 117072      # a contained work: add a slot
       python -m intern master 1609 "Author ID" 1 117090 --name "Dharmācārya"

   On his yes, run it again with `--write`, then `remove T0042`. If nothing
   in the master needs it, just `remove` it.
7. Finish with `status`: what's left, and what's waiting on whom (filled
   tasks wait for his Save; saved ones for their master edit).

## Code

Python 3.10+, standard library only. Keep it documented: Tyler wants to
understand what we produce. Tests: `python -m unittest`.
