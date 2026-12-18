---
name: todo-loop
description: Judged todo-list loop for long, multi-session builds. Turns a spec into an append-only todo.json of atomic, verifiable items, implements them one at a time, and has an independent judge check each item against configurable satisfaction criteria (Markdown "lenses") that can expand or revise the list until a fixpoint. Use when the user asks to plan and build a project from a spec over many sessions, to continue a todo-loop project (todo.json and .todo-loop/ exist), to add or change completion criteria or judge questions, or to run the loop.
---

# todo-loop

A loop of four phases around one file, `todo.json`:

1. **Plan**: the spec becomes atomic items. A judge checks the plan.
2. **Work**: one item is built and self-verified.
3. **Judge**: a fresh subagent checks the item against the criteria that
   apply to it. A failed gate reopens the item. A gap adds new items.
4. **Round**: when all items pass, a judge checks the whole product. New items
   start another cycle. A round that adds nothing ends the loop.

Criteria are Markdown files: the user's definition of "satisfied". Three
layers, later wins by id: this skill's `defaults/criteria/`, folders the user
points to (`criteria_dirs`), and the project's `.todo-loop/criteria/`. A plain
bullet list is a valid file; a subfolder name (`cli/`, `api/auth/`) scopes it
to that part of the program. The user can add criteria at any time. The agent
can add its own.

`$SKILL` below means the folder of this file (the base directory shown when
the skill loads). The engine is
`python3 $SKILL/scripts/todo.py` (Python 3.9+, no dependencies). All commands
take `--root <project>` before the command name; the default is the current folder.

## Start

- No `.todo-loop/` in the project: run `todo.py init --spec <spec file>`, then
  commit `todo-loop: init`. If the user names a folder of criteria, add
  `--criteria <dir>`; add `--no-defaults` if they want only their own.
  Offer once to agree on criteria per part of the program
  (`references/configure.md`). The defaults work if the user declines.
- Otherwise: do the bearings step in `references/work-phase.md`.

## The loop

Run `todo.py next`. It prints one JSON action. Do what the action says, commit,
and run `next` again.

| action | What to do | Read |
|---|---|---|
| `plan` | Write items from the spec with `todo.py add`. | references/plan-phase.md |
| `judge` | Run a fresh judge subagent per target, then `record-judgement`. | references/judge-phase.md |
| `revise-plan` | Fix the failed plan gates: add items, supersede bad ones. | references/plan-phase.md |
| `confirm-plan` | Show the plan to the user and ask for approval. Then `confirm-plan`. | references/plan-phase.md |
| `plan-criterion` | A user or agent criterion is new or changed. Add items for work it needs, then `criterion-planned`. | references/evolve.md |
| `work` | Build the target item, self-verify, `mark --passes true --evidence …`. | references/work-phase.md |
| `blocked` | Stop. Tell the user which items are blocked and why. | — |
| `escalate` | Stop. Tell the user what keeps failing and ask how to go on. | — |
| `limit` | Stop. Report: `max_rounds` reached. Ask whether to continue. | — |
| `done` | Report: all items pass and the last round added nothing. | — |

End a session after `loop.items_per_session` work items or when the context is
getting full. Follow "End the session cleanly" in `references/work-phase.md`.

To run unattended across sessions, set `loop.confirm_plan` to `false` (or
confirm once), then use `/loop /todo-loop continue`. Every stop action
(`blocked`, `escalate`, `limit`, `done`) ends the loop and reports to the user.

## When the user wants to configure

"Configure", "set up the criteria", "use my criteria in <folder>", "what will
the judge check?": follow `references/configure.md`. `todo.py areas` shows
which criteria apply to each part of the program.

## When the user states what matters

"This is important to me", "done means…", "the judge should ask…": turn it
into a criterion now, before you continue. See `references/evolve.md`.

After each judgement, run `todo.py gaps --uncovered`. A question that fails on
two or more items, with no open item working on it, means a criterion is
missing or too weak.

## Rules that never change

- **Append-only.** Never delete, reorder or rewrite items. Only the fields in
  the template's `x-mutable` list change (`passes`, `priority`, `depends_on`,
  `blocked`, `verified_by`, `superseded_by`, `judged`). To change an item, add a new one
  and run `todo.py supersede <old> <new>`.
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

Run `todo.py install-hook` once per project to enforce the append-only rules
in a git pre-commit hook.

## Commands

| Command | Purpose |
|---|---|
| `init [--spec F] [--criteria DIR]… [--no-defaults]` | Create `.todo-loop/`, `todo.json`, `todo-progress.md`. |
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
| `criterion-new`, `criterion-override`, `criterion-bump` | Create, copy a default, version a criterion. |
| `validate` | Check `todo.json` and all criteria. |
| `check-append-only [--base REF \| --staged]`, `install-hook` | Enforce append-only via git. |

## Files

- In this skill: `templates/todo/schema.json` (the todo.json format),
  `templates/config.json`, `templates/criterion.md`, `defaults/criteria/`.
- In the project: `todo.json`, `todo-progress.md`, `.todo-loop/config.json`,
  `.todo-loop/criteria/`, `.todo-loop/judgements/`, `.todo-loop/state.json`.

Agree on criteria with the user: `references/configure.md`.
Configuration keys and custom templates: `references/config.md`.
Criterion file format: `references/criteria-format.md`.
