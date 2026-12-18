# Configuration

todo-loop reads `.todo-loop/config.json` in the project root. Every key is
optional: missing keys take the defaults below. `todo.py init` copies the
scaffold's `config.json` here.

## Resolution order

1. `.todo-loop/config.json` in the project.
2. The built-in defaults in `todo.py` (same values as the `config.json` that
   `init` copied).

Relative paths start at the project root. Every path should stay inside the
project: the loop must not depend on files outside it.

## Keys

| Key | Default | Meaning |
|---|---|---|
| `spec` | `spec.md` | The spec or PRD that the plan phase reads. `init --spec` sets it; `init` writes `templates/spec.md` there if the file does not exist. |
| `todo_file` | `todo.json` | The todo list. |
| `progress_file` | `todo-progress.md` | Session notes for the next agent. |
| `template` | `.todo-loop/templates/todo` | Folder with `schema.json` (or a path to a schema file). Defines the todo.json format. |
| `criteria_dir` | `.todo-loop/criteria` | The project's criteria. The only folder the judge's criteria are read from; new criteria are written here. |
| `judge.batch_size` | `1` | Items that wait for the judge before `next` asks for a judgement. 1 = judge after every item. |
| `judge.max_new_items` | `3` | Items one item-judgement may add. The rest go to the report as overflow. |
| `evolve.agent_criteria` | `auto` | `auto`: the agent may create and edit its own criteria. `propose`: the agent writes them with `status: proposed` and asks the user. |
| `evolve.max_new_criteria_per_round` | `2` | Limit on new agent criteria between two rounds. |
| `loop.confirm_plan` | `true` | Ask the user to approve the plan before work starts. |
| `loop.items_per_session` | `3` | Work items per session before you end it cleanly. `0` = no limit: end when the context is getting full. |
| `loop.max_rounds` | `5` | Product-level rounds before `next` says `limit`. |
| `loop.max_total_items` | `500` | Hard limit on the length of todo.json. |
| `loop.max_plan_judgements` | `3` | Failed plan judgements before `next` says `escalate`. |

## Custom templates

A template is a folder with `schema.json` (JSON Schema subset). To add fields
(for example `estimate` or `owner`), edit `.todo-loop/templates/todo/schema.json`.
Rules:

- Keep every engine field: `id, category, area, description, steps, passes,
  priority, depends_on, tags, origin, source, rationale, superseded_by,
  blocked, verified_by, judged`. The engine refuses a template without them.
- `x-mutable` lists the fields that may change after an item is added. Every
  other field is immutable. The default list holds the status fields and the
  scheduling fields (`priority`, `depends_on`); description and steps never change.
- `default` values fill fields that `todo.py add` does not receive.

## Criteria from elsewhere

The judge reads criteria only from `criteria_dir`. To use criteria that live
somewhere else (the user's folder, a team folder), copy them in:
`todo.py criteria-import <dir>` (or `init --criteria <dir>`). A file with the
id of an existing criterion replaces it. The copies belong to the project from
then on. Copy again to take later changes; `git diff` shows what changed.
