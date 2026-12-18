# Evolving criteria

Criteria are part of the living spec. The user can add them at any time. The
agent can add its own when the judge keeps finding the same kind of gap.

## The user tells you what matters

Triggers: "this is important to me", "always check…", "done means…", "the
judge should ask…", "for the API part…".

0. Write the user's words under "User requests" in the progress file.
1. Decide the type:
   - A condition the user calls required, or "done means…" → a **gate**.
   - "Check…", "ask…", "I care about…" → a **should-question**.
   - If you cannot tell, ask once. With no answer, use a should-question.
2. Decide the scope: which areas, categories or phases. Ask if the user named
   no part of the program and the rule clearly does not fit all parts.
3. Look for overlap first: `todo.py criteria --full`.
   - A `user` criterion with the same scope exists: add the line to it (or
     move a question to Gates), then
     `todo.py criterion-bump <id> --note "<what the user said>"`.
   - A `default` criterion asks something similar: do not override it.
     Create a separate user criterion with the same scope that states the
     user's stricter rule. Both apply; the default stays editable by nobody,
     the user's rule stays the user's. Override a default only when the user
     wants to change or remove its own lines.

   Otherwise create one:

   ```bash
   python3 .todo-loop/todo.py criterion-new --id search-speed \
     --title "Search feels instant" --origin user --areas search \
     --gate "Results appear within 200 ms for 10 000 notes" \
     --could "Are matches highlighted?" \
     --evidence "Seed 10 000 notes, then time a search" \
     --source "user, 2026-12-18: 'search must feel instant'"
   ```

4. Commit alone: `criteria(search-speed): add user criterion`.
5. Add a line to "Criteria changes" in the progress file.
6. Run `next`. It returns `plan-criterion` (see below). After that, passing
   items in scope are stale and get judged again.

## When `next` says `plan-criterion`

A user or agent criterion is new or has changed since the plan last took it
into account. The engine notices this for criteria made with `criterion-new`
and for files the user wrote or edited by hand.

1. `todo.py criteria --full` and read the listed criteria.
2. Ask: does a criterion need work that no item covers? Example: "every
   command has `--help`" needs one item per command that lacks it. A rule that
   only changes how existing work is judged needs no item.
3. Look for conflicts: read the active items in the criterion's scope
   (`todo.py list` and `show`). An item whose description or steps contradict
   the new rule (for example, steps expect an `error` key and the user now
   wants `message`) must be replaced: add a corrected item, then
   `todo.py supersede <old> <new>`. Passing items that break the rule will
   also fail their next judgement, because they are now stale.
4. Add the items (`origin: user` for user criteria, `agent` for yours;
   `source`: the criterion file).
5. `todo.py criterion-planned <id>` (or `--all`), then commit.

Default criteria are the project's own files: edit one in
`.todo-loop/criteria/`, then `criterion-bump <id> --note "<why>"`. To turn one
off: `criterion-bump <id> --status retired --note "<why>"`. If the user's new
rule overlaps a default, prefer a separate `user` criterion next to it: the
default keeps its meaning and the user's rule stays visible as theirs.

## You add or change criteria yourself

Do it only when one of these is true:

- The judge reported the same kind of gap on two or more items. Check with
  `todo.py gaps --uncovered` after each judgement: it lists every question
  answered `no` on two or more targets that no open item is working on.
  A gap that an open item covers is already handled; it becomes a criterion
  candidate only if it comes back on new items after that item is done.
- The judge sent a `criteria_proposals` entry that fits the user's goals.
- You found a part of the program that no criterion covers, and the spec or
  the user shows what good looks like there.

Rules:

- `origin: agent`. With `evolve.agent_criteria: propose`, also set
  `status: proposed` and ask the user before you activate it.
- At most `evolve.max_new_criteria_per_round` new criteria between rounds.
- Never weaken a criterion to make an item pass. Never lower a gate to a
  question. Never edit `user` criteria unless the user asked.
- Never delete a criterion file. Retire it:
  `todo.py criterion-bump <id> --status retired --note "<why>"`.
- Every edit bumps the version and adds a changelog line.
- Commit each criteria change alone, then note it in the progress file.

## Conflicts

If two criteria ask for opposite things, the `user` one wins. If both are
`user` criteria, ask the user and record the answer in one of the files.
