# todo-loop progress

Spec: spec.md
Todo file: todo.json

## User requests

<!-- What the user said about goals, taste and priorities, with the date.
     The judge reads this section for the intent lens. -->

## Criteria changes

<!-- One line per change: date, criterion id@version, origin, what changed, why. -->

## Sessions

<!-- Add a new section at the top of this list for each session:

### Session N — YYYY-MM-DD
- Done: T-012 (judged: satisfied), T-013 (judged: gap, +2 items)
- Issues found and fixed:
- Criteria changes:
- Next: T-014
- Status: 13/40 active items passing, round 0
-->

### Session 1 — 2026-12-18
- Plan confirmed by the user (43 items after 2 plan judgements).
- Done: T-001 (judged: satisfied), T-002 (judged: gap, +1 item T-046), T-046 (judged: gap, no new items; the `no` is the English usage errors that T-004 covers).
- Decision: the spec wants an executable `kelime` file and `python3 -m kelime`. A folder and a file cannot share the name, so the code is in the `kelimedefteri/` package, `kelime.py` is the entry module and `kelime` is a symlink to it.
- Interim: commands without a handler print `<komut>: bu komut henüz hazır değil.` and exit 1. Each command item registers its handler in `HANDLERS` (kelimedefteri/cli.py).
- Note for T-038: the --help footer names ~/.kelime-defteri.json as text; use the storage module's path constant when it exists.
- Criteria changes: none.
- Next: T-003 (`python3 -m kelime`), then T-004, T-005, T-038.
- Status: 3/44 active items passing, round 0
