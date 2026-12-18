# todo-loop in this project

This project is built with a judged todo-list loop. Everything the loop uses
is in this folder. Nothing outside the project is needed: an agent with
Python 3.9+ can run the loop from these files alone.

The loop has four phases around one file, `todo.json` (see `config.json` for
the actual file names):

1. **Plan**: the spec becomes atomic items. A judge checks the plan.
2. **Work**: one item is built and self-verified.
3. **Judge**: a fresh agent checks the item against the criteria that
   apply to it. A failed gate reopens the item. A gap adds new items.
4. **Round**: when all items pass, a judge checks the whole product. New items
   start another cycle. A round that adds nothing ends the loop.

## The engine

Run `python3 .todo-loop/todo.py <command>` from the project root. In this
file and in `prompts/`, `todo.py` means that command. The engine finds its
project on its own; `--root <dir>` points it at another project.

## The loop

Run `todo.py next`. It prints one JSON action. Do what the action says,
commit, and run `next` again.

| action | What to do | Read |
|---|---|---|
| `plan` | Write items from the spec with `todo.py add`. | prompts/plan.md |
| `judge` | Run a fresh judge agent per target, then `record-judgement`. | prompts/judge.md |
| `revise-plan` | Fix the failed plan gates or open plan gaps: add items, supersede bad ones, fix order. | prompts/plan.md |
| `confirm-plan` | Show the plan to the user and ask for approval. Then `confirm-plan`. | prompts/plan.md |
| `plan-criterion` | A criterion is new or changed. Add items for the work it needs, then `criterion-planned`. | prompts/evolve.md |
| `work` | Build the target item, self-verify, `mark --passes true --evidence …`. | prompts/work.md |
| `blocked` | Stop. Tell the user which items are blocked and why. | — |
| `escalate` | Stop. Tell the user what keeps failing and ask how to go on. | — |
| `limit` | Stop. Report: `max_rounds` reached. Ask whether to continue. | — |
| `done` | Report: all items pass and the last round added nothing. | — |

End a session after `loop.items_per_session` work items or when the context
is getting full. Follow "End the session cleanly" in `prompts/work.md`.

To run unattended across sessions, set `loop.confirm_plan` to `false` (or
confirm once) and start each session with: "Read .todo-loop/LOOP.md and
continue the loop."

## Criteria

Criteria are Markdown files in `criteria/`: this project's definition of
"satisfied". They started as defaults and belong to the project now: edit,
add, retire. Format: `docs/criteria-format.md`. A plain bullet list is a
valid file; a subfolder name (`cli/`, `api/auth/`) scopes a file without a
`scope` to that part of the program.

- To agree on criteria with the user, part by part: `prompts/configure.md`.
- When the user says what matters ("done means…", "the judge should ask…"),
  turn it into a criterion before you continue: `prompts/evolve.md`.
- After each judgement, run `todo.py gaps --uncovered`. A question that fails
  on two or more items, with no open item working on it, means a criterion is
  missing or too weak.

## What can be changed in this project

| File | What it controls |
|---|---|
| `config.json` | File names, limits, batch sizes. See `docs/config.md`. |
| `criteria/` | What the judge checks. |
| `prompts/*.md` | How each phase is done. |
| `prompts/brief/*.md` | The judge brief. `todo.py prompt <target>` fills its `{{slots}}`. |
| `templates/todo/schema.json` | The item format. Extra fields are allowed. |
| `templates/*.md` | New criteria, the progress file, the spec. |

`todo.py upgrade --from <scaffold>` replaces `todo.py`, `LOOP.md`, `prompts/`,
`docs/` and `templates/` with a newer copy. It never touches `criteria/`,
`config.json` or project data. Review the result with `git diff`.

## Rules that never change

- **Append-only.** Never delete, reorder or rewrite items. Only the fields in
  the template's `x-mutable` list change (`passes`, `priority`, `depends_on`,
  `blocked`, `verified_by`, `superseded_by`, `judged`). To change an item, add
  a new one and run `todo.py supersede <old> <new>`.
- **Use the engine for every change to `todo.json`.** Do not edit it by hand.
- **Only the judge makes a pass final.** Self-verification is not enough.
- **The judge is independent.** Give it the brief from `todo.py prompt`, not
  your opinion of the work.
- **Never weaken a criterion to pass an item.** Never delete a criterion; retire it.
- **Commit atomically.** Code per item (`T-012: …`), judgements
  (`todo-loop: judge T-012 (…)`) and criteria (`criteria(<id>): …`) in
  separate commits.
- **Leave the project clean.** Every session ends with committed work and an
  updated progress file.

Run `todo.py install-hook` once to enforce the append-only rules in a git
pre-commit hook.

## Commands

| Command | Purpose |
|---|---|
| `next` | The next action (JSON). |
| `status [--json]` | Counts, areas, criteria, plan and rounds. |
| `list [ready\|failing\|awaiting\|stale\|blocked\|…]` | List items. |
| `show <id>` | One item. |
| `add --file F \| --json J` | Append items; ids, defaults and `passes: false` are set for you. |
| `mark <id> [--passes B] [--evidence E]… [--block R \| --unblock] [--priority N] [--depends-on IDS]` | Change mutable fields. |
| `supersede <old> <new>…` | Replace an item; several new ids for a split. |
| `criteria [<target>] [--full]` | All criteria, or the ones for an item, `PLAN` or `ROUND`. |
| `prompt <target>` | The judge brief. |
| `record-judgement <target> [--file F] [--dry-run]` | Apply a verdict. |
| `confirm-plan` | Record the user's approval of the plan. |
| `gaps [--min N] [--uncovered]` | Questions answered `no` on N+ targets (default 2), with the items that cover them. |
| `areas` | Each part of the program with the criteria that apply to it. |
| `criterion-planned <id>… \| --all` | Record that the plan covers new or changed criteria. |
| `criterion-new`, `criterion-bump` | Create a criterion; version one after an edit. |
| `criteria-import <dir>` | Copy a folder of criteria into `criteria/`. |
| `validate` | Check `todo.json` and all criteria. |
| `check-append-only [--base REF \| --staged]`, `install-hook` | Enforce append-only via git. |
| `upgrade --from <scaffold> [--dry-run]` | Take a newer engine, prompts, docs and templates. |

## Files in the project

- Here: `config.json`, `state.json`, `criteria/`, `judgements/` (one report
  per judgement, `index.jsonl`, `inbox/`), `prompts/`, `templates/`, `docs/`.
- In the project root: the spec, `todo.json`, `todo-progress.md`.
