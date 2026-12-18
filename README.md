# todo-loop

A Claude Code skill for spec- or PRD-driven development: a **judged todo list
lens loop**. The skill is a scaffold. It copies a complete, self-contained loop
into your project, and the project owns it from then on.

```
spec/PRD ──plan──▶ todo.json ──work──▶ item done ──judge (criteria)──▶ satisfied / gap → new items / fail → rework
                       ▲                                                        │
                       └────────────── round: judge the whole product ◀─────────┘   until a round adds nothing
```

## What a project gets

`init` writes `.todo-loop/` into the project:

```
.todo-loop/
  LOOP.md            how to run the loop here (any agent can follow it)
  todo.py            the engine (Python 3.9+, stdlib only)
  config.json        file names, limits
  prompts/           plan (initializer), work (coding session), judge, configure, evolve
  prompts/brief/     the judge brief, with {{slots}} the engine fills
  templates/         todo/ (the todo.json item format), spec.md (PRD), criterion.md, progress.md
  criteria/          the satisfaction criteria ("lenses")
  docs/              config keys, criterion format
```

It also creates `todo.json`, `todo-progress.md`, `spec.md` (from the PRD
template, if you have no spec yet) and a short section in `CLAUDE.md` that
points agents to `LOOP.md`.

There is **no link back to the skill**. No path, no layer, no inheritance:
the judge reads only the project's `criteria/`, the engine reads only the
project's templates and prompts. Every file can be changed per project:

- **Template**: `templates/todo/schema.json`, an extended `feature_list.json`
  (`category`, `description`, `steps`, `passes`, plus `id`, `area`,
  `priority`, `origin`, `judged`, …). Add fields as you like.
- **Lenses**: Markdown files with must-pass **gates** and should/could
  **questions**, scoped by area (`ui/editor`, `api/auth`), category, tag and
  phase. A plain bullet list is a valid file; a subfolder (`cli/`) scopes it.
  The defaults are copies: edit, retire or replace them.
- **Prompts**: the plan, work and judge prompts are the project's own.
- **Append-only living spec**: items are never deleted or rewritten. Revisions
  add a new item and supersede the old one.
- **Evolving**: you add criteria at any time ("done means…"). The plan gets
  items for the new or changed criterion, and passed items are judged again.
  The agent adds its own criteria when the judge keeps finding the same gap.
- **Independent judge**: a fresh subagent gets the brief and writes a JSON
  verdict. The engine checks it, updates the item and appends new items.

## Install

```bash
ln -s "$PWD/.claude/skills/todo-loop" ~/.claude/skills/todo-loop
```

## Use

```
> /todo-loop build the app in docs/prd.md
> /todo-loop set up a project here; I have no spec yet
> /todo-loop build spec.md, use my criteria in ~/team/criteria   (copied in, not linked)
> /todo-loop configure
> for the api part, done means every endpoint has an integration test
```

Without the skill, any agent can continue a project: "Read
.todo-loop/LOOP.md and continue the loop."

To give a project a newer engine and prompts later:
`python3 .todo-loop/todo.py upgrade --from <this repo>/.claude/skills/todo-loop/scaffold`.
It never touches the project's criteria, config or data.

## Develop

```bash
python3 -m unittest discover -s tests -v
```

```
.claude/skills/todo-loop/
  SKILL.md       scaffold a project, or drive one through its own LOOP.md
  scaffold/      exactly what init copies to <project>/.todo-loop/
tests/test_todo.py
examples/        projects built with the loop; each is self-contained
```
