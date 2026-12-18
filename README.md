# todo-loop

A Claude Code skill for long, multi-session builds: a **judged todo list lens loop**.

```
spec ──plan──▶ todo.json ──work──▶ item done ──judge (criteria)──▶ satisfied / gap → new items / fail → rework
                  ▲                                                        │
                  └────────────── round: judge the whole product ◀─────────┘   until a round adds nothing
```

- **Template**: `todo.json` follows a schema (`templates/todo/schema.json`), an
  extended `feature_list.json`: `category`, `description`, `steps`, `passes`,
  plus `id`, `area`, `priority`, `origin`, `judged`, … You can swap in your own template.
- **Append-only living spec**: items are never deleted or rewritten. Revisions
  add a new item and supersede the old one.
- **Criteria (lenses)**: Markdown files with must-pass **gates** and
  should/could **questions**, scoped by category, area (part of the program),
  tag and phase. The project's `.todo-loop/criteria/` overrides the skill's
  `defaults/criteria/`.
- **Evolving**: you can add criteria at any time ("done means…", "the judge
  should ask…"). The agent adds its own when the judge keeps finding the same gap.
- **Independent judge**: a fresh subagent gets a generated brief and writes a
  JSON verdict. The engine checks it, updates the item and appends new items.

## Install

Use it in this repo as is, or link it for all projects:

```bash
ln -s "$PWD/.claude/skills/todo-loop" ~/.claude/skills/todo-loop
```

## Use

In a project with a spec:

```
> /todo-loop build the app in app_spec.txt
```

The agent runs `todo.py init`, plans, and then loops on `todo.py next`.

Add a criterion any time:

```
> for the api part, done means every endpoint has an integration test
```

## Engine

`.claude/skills/todo-loop/scripts/todo.py` — Python 3.9+, stdlib only.
See `SKILL.md` for the command list.

```bash
python3 -m unittest discover -s tests -v
```

## Layout

```
.claude/skills/todo-loop/
  SKILL.md
  references/        config, criteria-format, plan-phase, work-phase, judge-phase, evolve
  templates/         todo/{schema,example}.json, config.json, criterion.md, progress.md
  defaults/criteria/ core, plan, quality, ux, area, round
  scripts/todo.py
tests/test_todo.py
```
