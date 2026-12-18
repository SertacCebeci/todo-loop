# Configure: agree on "satisfied" with the user

Goal: criteria that say what the user cares about, per part of the program.
Run this when the user asks to configure or set up criteria, when they point
to a criteria folder, or when you offer it after `init` and they accept.
The user can skip it: the defaults are a complete starting point.

## 1. Use what the user already has

If the user names a folder of criteria (theirs or their team's):

- At init: `todo.py init --criteria <folder>` (add `--no-defaults` if they
  want only theirs).
- Later: `todo.py criteria-import <folder>`.

Both copy the files into `.todo-loop/criteria/`. A file with the id of an
existing criterion replaces it. The project then owns the copies: the loop
never reads the user's folder again.

Run `todo.py validate`. Plain bullet notes work as they are: each bullet is a
should-question, `(must)` makes it a gate. Files in a subfolder apply to that
part of the program (`cli/`, `api/auth/`). See "Minimal files" in
`.todo-loop/docs/criteria-format.md`. If a note names its part only in prose ("only for the CLI
part!!"), move the project's copy into `.todo-loop/criteria/<part>/` and tell
the user.

## 2. Show the parts and their lenses

Find the parts of the program: the spec headings, or `todo.py areas` if the
plan exists. Show the user a short matrix:

```
every item: core-correctness, core-intent, maintainability, security
ui/editor     ux: usability, accessibility
api/notes     api-contract, edge-cases, performance
cli           -- only general criteria
```

## 3. Ask, part by part

Ask few questions at a time (use the question tool if there is one). For each
part that matters to the user:

- "What does done mean for <part>?" → gates.
- "What would disappoint you in <part>, even if it works?" → should-questions.
- "Is there anything the judge should always check here?" → should-questions
  plus `--evidence` (how to check).

Then once for the whole product:

- Taste: tone of text, visual style, a reference product they like.
- Budgets: speed, size, supported platforms.
- Defaults to turn off (`criterion-bump <id> --status retired --note "<why>"`).

Offer concrete suggestions taken from the spec so the user can pick instead of
write. Turn vague words into checks: "fast" → "the list renders in under
200 ms with 1 000 notes".

Word each check for the level it is judged at. Work criteria judge one item:
write "this command has `--help`", not "every command has `--help`", or early
items fail for work that later items do. Product-wide checks go in a
criterion with `phases: [round]`.

## 4. Write the criteria

One file per part, `origin: user`, `source: "configure, <date>"`:

```bash
python3 .todo-loop/todo.py criterion-new --id editor-done --origin user \
  --title "The editor feels finished" --areas ui/editor \
  --gate "Typing never lags, even in a 5 000-word note" \
  --question "Does undo work across every edit type?" \
  --evidence "Paste a 5 000-word note, type at the end, watch for lag" \
  --source "configure, 2026-12-18"
```

Record the user's words under "User requests" in the progress file.

## 5. Close

1. `todo.py areas` again. Show the matrix to the user for a final check.
2. Commit: `criteria: configure with user`.
3. `todo.py next`. If the plan exists, it returns `plan-criterion` for the
   new criteria (see evolve.md).
