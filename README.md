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
  should/could **questions**, scoped by area (the part of the program, such as
  `ui/editor` or `api/auth`), category, tag and phase. Three layers, later wins:
  the skill's `defaults/criteria/` < shared folders you point to (`criteria_dirs`)
  < the project's `.todo-loop/criteria/`. A plain bullet list is enough for a
  file (`(must)` marks a gate), and a subfolder such as `cli/` or `api/auth/`
  scopes it to that part.
- **Configure**: the agent can interview you part by part ("what does done
  mean for the editor?") and write the criteria (`references/configure.md`).
- **Evolving**: you can add criteria at any time ("done means…", "the judge
  should ask…"). The plan then gets items for the new criterion, and items that
  passed under the old criteria are judged again. The agent adds its own
  criteria when the judge keeps finding the same gap (`todo.py gaps`).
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

Use your own criteria folder:

```
> /todo-loop build app_spec.txt, use the criteria in ~/team/criteria
```

Agree on criteria first:

```
> /todo-loop configure
```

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
  references/        config, configure, criteria-format, plan-phase, work-phase, judge-phase, evolve
  templates/         todo/{schema,example}.json, config.json, criterion.md, progress.md
  defaults/criteria/ core, plan, quality, ux, area, round
  scripts/todo.py
tests/test_todo.py
```
