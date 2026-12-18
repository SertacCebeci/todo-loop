# Work phase

Goal: finish one item perfectly, prove it, and leave the code base clean.

## 1. Get your bearings (start of every session)

```bash
pwd && ls -la
python3 $SKILL/scripts/todo.py status
cat todo-progress.md          # notes from earlier sessions
git log --oneline -20
```

If `init.sh` exists, run it.

## 2. Regression check

Before new work, re-run the steps of one or two passing items that are core
to the product. If one fails, run `todo.py mark <id> --passes false`, write
the problem in the progress file, and fix it first.

## 3. Implement the item from `next`

`next` returns `{"action": "work", "target": "T-012"}`.

1. `todo.py show T-012` and `todo.py criteria T-012 --full`. The criteria are
   the judge's checklist: build to satisfy them, not only the steps.
2. Write the code.
3. Run every step yourself, the way a user would. For UI, use the browser
   tools and take screenshots. For APIs, call them. For CLIs, run them.
4. Run the project's tests.
5. Commit the code. Put the item id in the message: `T-012: add note search`.

## 4. Self-verify and hand over to the judge

```bash
python3 $SKILL/scripts/todo.py mark T-012 --passes true \
  --evidence "npm test -- search" --evidence "screenshots/T-012-search.png"
```

`--evidence` is required. Commit `todo.json` with the message
`todo-loop: self-verified T-012` (bookkeeping commits never start with the item
id: `git log --grep '^T-012:'` must find only code commits). Then run `next`:
it asks for the judge (see judge-phase.md). The engine refuses a judgement for
an item that is not self-verified. Never skip the judge. Only the judge's
verdict makes the pass final.

## 5. After the judgement

- `satisfied`: done. Pick the next action.
- `gap`: the item passes. The judge added items for the gaps. They are now in
  the queue.
- `fail`: the item is open again. Read the report, fix the failed gates, and
  repeat steps 3–4.
- `blocked`: the judge could not check (for example, the server did not
  start). Fix the cause, then `todo.py mark <id> --unblock`.

## 6. End the session cleanly

After `loop.items_per_session` items, or when the context is getting full:

1. Commit all working code.
2. Update `todo-progress.md`: what you did, judged verdicts, issues found,
   criteria changes, the next action, and `X/Y active items passing`.
3. Make sure `git status` is clean and the app still runs.

## Rules

- You may change only these item fields: `passes`, `priority`, `depends_on`,
  `blocked`, `verified_by`, `superseded_by`, `judged` — and only through `todo.py`.
- Never edit `description`, `steps` or other immutable fields. To change
  scope, add a new item and supersede the old one.
- Never remove or reorder items.
- If you see a missing behavior that has no item, add an item. Do not build
  it silently.
