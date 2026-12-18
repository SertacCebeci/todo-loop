# CLAUDE.md

This repo is the source of the `todo-loop` skill: a judged todo-list loop.
A plan phase turns a spec into an atomic, append-only `todo.json`. A work phase
implements one item at a time. After each item, an independent judge applies
satisfaction criteria ("lenses") and may expand or revise the list. The loop
ends at a fixpoint: every active item passes and a product-level round adds
nothing new.

## Layout

- `.claude/skills/todo-loop/SKILL.md` — entry point of the skill.
- `.claude/skills/todo-loop/references/` — one file per phase and format.
- `.claude/skills/todo-loop/templates/` — the `todo.json` template (schema + example), config, criterion and progress templates.
- `.claude/skills/todo-loop/defaults/criteria/` — default satisfaction criteria (Markdown).
- `.claude/skills/todo-loop/scripts/todo.py` — the engine (Python 3.9+, stdlib only).
- `tests/` — unittest suite for the engine.

## Rules for working in this repo

- Communicate with the user in Turkish. Write skill files, code and commit messages in English.
- Make atomic commits: one logical change per commit, with a message that says what and why.
- Push directly to `main` (`git push origin main`). No feature branches, no PRs.
- Keep `todo.py` stdlib-only and compatible with Python 3.9 (no `match`, no `X | Y` types at runtime).
- Run the tests before each commit that touches `scripts/` or `templates/`:
  `python3 -m unittest discover -s tests -v`
- When you change a command, a file format or a default, update the matching
  `references/*.md` file and `SKILL.md` in the same commit.
- Skill text is read by agents: use short, direct sentences. One instruction per sentence.
