# CLAUDE.md

This repo is the source of the `todo-loop` skill: a judged todo-list loop.
A plan phase turns a spec into an atomic, append-only `todo.json`. A work phase
implements one item at a time. After each item, an independent judge applies
satisfaction criteria ("lenses") and may expand or revise the list. The loop
ends at a fixpoint: every active item passes and a product-level round adds
nothing new.

## Layout

- `.claude/skills/todo-loop/SKILL.md` — entry point: scaffold a project, or drive one through its own `.todo-loop/LOOP.md`.
- `.claude/skills/todo-loop/scaffold/` — exactly what `init` copies into a project's `.todo-loop/`:
  `todo.py` (the engine), `LOOP.md`, `config.json`, `prompts/` (phases and the judge brief),
  `templates/` (todo.json format, spec, criterion, progress), `criteria/` (default lenses), `docs/`.
- `tests/` — unittest suite for the engine.
- `examples/` — projects built with the loop. Each is self-contained: it has its own
  `.todo-loop/` copy and never refers to files in the skill folder.

## Rules for working in this repo

- Communicate with the user in Turkish. Write skill files, code and commit messages in English.
- Make atomic commits: one logical change per commit, with a message that says what and why.
- Push directly to `main` (`git push origin main`). No feature branches, no PRs.
- Keep `todo.py` stdlib-only and compatible with Python 3.9 (no `match`, no `X | Y` types at runtime).
- Run the tests before each commit that touches `scaffold/todo.py` or `scaffold/templates/`:
  `python3 -m unittest discover -s tests -v`
- When you change a command, a file format or a default, update the matching
  `scaffold/LOOP.md`, `scaffold/prompts/*.md` or `scaffold/docs/*.md` (and `SKILL.md`
  if scaffolding changes) in the same commit.
- Nothing in `scaffold/` may refer to the skill folder: a project must run from its
  own copy. A test checks this.
- Changes to the scaffold do not reach existing projects by themselves. To update an
  example, run its `todo.py upgrade --from .claude/skills/todo-loop/scaffold` and
  commit that separately.
- Skill text is read by agents: use short, direct sentences. One instruction per sentence.
