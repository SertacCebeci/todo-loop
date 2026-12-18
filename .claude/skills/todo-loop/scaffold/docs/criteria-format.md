# Criteria format

A criterion is one Markdown file. It says what "satisfied" means for a part of
the work. The judge answers its gates and questions.

## File

```markdown
---
id: search-speed            # unique, kebab-case; the same id in the project overrides a default
title: Search feels instant
scope:
  categories: [functional]  # kind of work: item.category must be one of these (empty = any)
  areas: [ui/search]        # part of the program: item.area equals or starts with one, by segment (empty = any)
  tags: []                  # item.tags must share one of these (empty = any)
  phases: [work]            # plan | work | round (empty = [work])
origin: user                # default | user | agent
status: active              # active | proposed | retired
version: 1                  # +1 on every content change
source: "user, 2026-12-18: 'search must feel instant'"
---

Why this matters (one or two sentences).

## Gates

- [G1] Results appear within 200 ms for 10 000 notes.

## Questions

- [Q1] (should) Does the list update while the user types?
- [Q2] (could) Are matches highlighted?

## Evidence

- Seed 10 000 notes with `scripts/seed.py`, then time a search.

## Changelog

- v1 (2026-12-18): created by user.
```

## Minimal files

Frontmatter and headings are optional. These rules fill the gaps:

- **Plain notes.** A file with no `## Gates` or `## Questions` heading is a
  plain note. Every top-level bullet (`- ...`) is a should-question. A bullet
  marked `(must)` (at the start or the end) is a gate, and one marked `(could)`
  is a could-question. Other text and nested bullets are context for the judge.
- **Scope from folders.** Without a `scope` in the frontmatter, a file in a
  subfolder applies to that area: `my-criteria/cli/rules.md` applies to items
  in `cli` and `cli/...`; `my-criteria/api/auth/x.md` to `api/auth`. A file at
  the top of the folder applies to every item. (Not for the defaults folder.)
- **Other defaults.** The id comes from the file name, the title from the
  first `# ` heading. origin is `user` (`default` in the defaults folder),
  status `active`, version 1, phases `[work]`.
- **Ids.** Entries without `[G1]`/`[Q1]` are numbered in order. Write explicit
  ids if you expect to reorder lines: judgements refer to them.
- **Broken files** are skipped with a warning on every command. `todo.py
  validate` lists all of them.

## Semantics

- **Gate**: a must. One `no` fails the target. A failed item goes back to work.
  A failed plan must be revised. Gate ids start with `G`.
- **Question**: `(should)` by default. A `no` is a gap: the judge proposes a new
  item that closes it. `(could)` answers are only recorded. Question ids start with `Q`.
- **Scope** keys combine with AND. Values inside a key combine with OR.
  `phases` decides when the criterion is used:
  - `plan`: judges the whole todo list after planning.
  - `work`: judges one item after it is done.
  - `round`: judges the whole product when all items pass.
- **Areas** are hierarchical: `api` matches items in `api`, `api/auth` and
  `api/auth/login`, but not `apis`. Use areas to give different parts of a
  program different criteria.
- **Status**: only `active` criteria are used. `proposed` waits for the user.
  `retired` replaces deletion.
- **Revision**: the engine records the version plus a hash of scope, gates and
  questions with every judgement. Any change to them makes the items judged
  before the change stale, so they are judged again. Bump `version` with
  `criterion-bump` anyway: it adds the changelog line and `check-append-only`
  requires it for files that declare a version.

## Where criteria come from

| origin | Who writes it | Who may change it |
|---|---|---|
| `default` | copied in by `init` | the project: edit it like any criterion, with a version bump and a changelog line |
| `user` | the user, or the agent on the user's words | only the user (the agent edits it only on the user's request) |
| `agent` | the agent, from judge findings | the agent, with a changelog line and a version bump |

## Writing good criteria

- Write each gate and question so that it has a yes/no answer.
- Prefer observable checks ("the page loads in under 1 s") to opinions ("fast").
- Put the check method under `## Evidence`. The judge follows it.
- Keep 3–10 entries per file. Split a larger file by area.
- Scope narrowly. A criterion for the API should not run on CSS items.
