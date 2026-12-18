# Configuration

todo-loop reads `.todo-loop/config.json` in the project root. Every key is
optional: missing keys take the defaults below. `todo.py init` writes a full
copy of `templates/config.json`.

## Resolution order

1. `.todo-loop/config.json` in the project (`--root`, default: current folder).
2. The built-in defaults in `todo.py` (same values as `templates/config.json`).

## Criteria layers

Criteria load in three layers. A later layer replaces an earlier criterion
with the same id:

1. `defaults_dir` (the skill's defaults), unless `inherit_defaults` is false.
2. Each folder in `criteria_dirs`, in order.
3. `criteria_dir` (the project's own folder).

`todo.py init --criteria <dir>` adds a shared folder (repeatable).
`todo.py init --no-defaults` turns the defaults off. `todo.py criteria`
lists every criterion with the file it came from.

In any path, `${skill}` means the skill folder. Relative paths start at the
project root.

## Keys

| Key | Default | Meaning |
|---|---|---|
| `spec` | `app_spec.txt` | The spec that the plan phase reads. `init --spec` sets it. |
| `todo_file` | `todo.json` | The todo list. |
| `progress_file` | `todo-progress.md` | Session notes for the next agent. |
| `template` | `${skill}/templates/todo` | Folder with `schema.json` (or a path to a schema file). Defines the todo.json format. |
| `criteria_dir` | `.todo-loop/criteria` | The project's own criteria. Loaded last, so it wins by id. New criteria are written here. |
| `criteria_dirs` | `[]` | Shared criteria folders (a team folder, a folder the user points to). Loaded after the defaults and before `criteria_dir`, in list order. |
| `inherit_defaults` | `true` | Also load `defaults_dir` (loaded first, so everything else overrides it). |
| `defaults_dir` | `${skill}/defaults/criteria` | Default criteria. Point it to a shared team folder to change the defaults for many projects. |
| `disable` | `[]` | Criterion ids to ignore. |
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
(for example `estimate` or `owner`), copy `templates/todo/` and add properties.
Rules:

- Keep every engine field: `id, category, area, description, steps, passes,
  priority, depends_on, tags, origin, source, rationale, superseded_by,
  blocked, verified_by, judged`. The engine refuses a template without them.
- `x-mutable` lists the fields that may change after an item is added. Every
  other field is immutable. The default list holds the status fields and the
  scheduling fields (`priority`, `depends_on`); description and steps never change.
- `default` values fill fields that `todo.py add` does not receive.

## Shared criteria for a team

Put the team's criteria in a shared folder (for example a git submodule) and
add it to `criteria_dirs`. To replace the skill's defaults completely, point
`defaults_dir` to it instead. Keep project-only criteria in `criteria_dir`.
