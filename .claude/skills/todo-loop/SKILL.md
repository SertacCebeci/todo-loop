---
name: todo-loop
description: Spec- or PRD-driven development with a judged todo-list loop. Scaffolds a self-contained loop into a project (.todo-loop/ with its own engine, prompts, todo.json template and satisfaction criteria), then drives it - a plan phase turns the spec into an append-only todo.json of atomic items, a work phase builds one item at a time, and an independent judge checks each item against the project's criteria ("lenses") and expands or revises the list until a fixpoint. Use when the user wants to build a project from a spec or PRD over many sessions, to set up or continue a todo-loop project (.todo-loop/ exists), to change what "done" means or what the judge asks, or to run the loop.
---

# todo-loop

A judged todo-list loop for spec- or PRD-driven development. This skill does
two things:

1. **Scaffold.** Copy a complete, self-contained loop into a project:
   `.todo-loop/` with the engine, the phase prompts, the judge brief, the
   `todo.json` template and the satisfaction criteria. The project owns every
   file and can change all of them.
2. **Drive.** In a project that has `.todo-loop/`, follow the project's own
   `.todo-loop/LOOP.md`.

After the scaffold step, the project depends on nothing in this skill. Never
point a project at files in this skill folder. Never read this skill's
`scaffold/` to run a project's loop: the project's copy is the only source.

`$SKILL` below means the folder of this file.

## Scaffold a new project

1. Find the spec or PRD. Ask the user for it if it is not clear.
2. Run, with `--spec` naming the spec file:

   ```bash
   python3 $SKILL/scaffold/todo.py --root <project> init --spec <spec file>
   ```

   With no spec yet, leave out `--spec`: `init` writes the spec template to
   `spec.md`. Fill it in with the user (or from what they told you) before
   planning, and commit it with the scaffold.

   - `--criteria <dir>` (repeatable): copy the user's criteria into the
     project. A file with the id of a default replaces it.
   - `--no-defaults`: copy no default criteria.
   - `--no-claude-md`: do not add the short todo-loop section to `CLAUDE.md`.
     Without this flag, `init` adds it, so any agent that opens the project
     finds the loop.
3. Commit: `todo-loop: init`.
4. If the user is present, offer once to agree on criteria per part of the
   program (`.todo-loop/prompts/configure.md`). The defaults work if the user
   declines. In an unattended run, skip this step.
5. Continue with "Drive an existing project".

## Drive an existing project

Read `.todo-loop/LOOP.md` in the project and follow it. It holds the loop
table, the rules and the command list. The engine is
`python3 .todo-loop/todo.py <command>`, run from the project root.

Short form: run `todo.py next`, do what the action says (the matching prompt
is in `.todo-loop/prompts/`), commit, repeat.

## Update a project's loop

Only when the user asks for a newer engine or newer prompts:

```bash
python3 .todo-loop/todo.py upgrade --from $SKILL/scaffold --dry-run
python3 .todo-loop/todo.py upgrade --from $SKILL/scaffold
```

`upgrade` replaces `todo.py`, `LOOP.md`, `prompts/`, `docs/` and `templates/`.
It never touches the project's criteria, config or data. Show the user
`git diff`, because it overwrites project edits to the prompts. Commit:
`todo-loop: upgrade`.

## What is in the scaffold

| Path in `.todo-loop/` | Purpose |
|---|---|
| `LOOP.md` | How to run the loop in this project. |
| `todo.py` | The engine (Python 3.9+, stdlib only). |
| `config.json` | File names, limits, batch sizes. |
| `prompts/plan.md`, `work.md`, `judge.md` | The phase prompts: initializer, coding session, judging. |
| `prompts/configure.md`, `evolve.md` | Agree on criteria with the user; change them during the work. |
| `prompts/brief/*.md` | The judge brief, filled by `todo.py prompt`. |
| `templates/todo/` | The `todo.json` item format (schema and example). |
| `templates/spec.md`, `criterion.md`, `progress.md` | Starting points for the spec, new criteria and the session log. |
| `criteria/` | The default lenses; the project's own from the start. |
| `docs/` | The config keys and the criterion format. |
