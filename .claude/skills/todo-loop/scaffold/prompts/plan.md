# Plan phase

Goal: turn the spec into an append-only list of atomic, verifiable items.
The list is a living spec: later sessions may add and supersede items, never
delete or rewrite them.

## When `next` says `plan`

1. Read the spec (`spec` in the config). If there is no spec file, write one
   from the user's request in `spec.md`, show it to the user, and set `spec`
   in the config.
2. Read the criteria that judge the plan: `todo.py criteria PLAN --full`.
   Read the project criteria too (`todo.py criteria --full`): some need their
   own items.
3. Choose areas. An area is a part of the program, interface first:
   `ui/editor`, `api/auth`, `cli/add`, `data/storage`, `core/sync`. Areas decide
   which criteria apply to an item: the defaults for UI, API and CLI match the
   first segment (`ui`, `api`, `cli`), and project criteria can target deeper
   parts (`api/auth`). Use the area names the project criteria use.
4. Write the items in a scratch file as a JSON array, then add them with
   `todo.py add --file items.json`. Do not write ids or `passes`: the engine
   sets them.
5. Run `todo.py validate`, then commit: `todo-loop: plan N items`.
6. Run `todo.py next`. It asks for a PLAN judgement.

## Item rules

- One observable behavior per item. If the description needs "and", split it.
- 2–5 steps for narrow items, 10+ steps for end-to-end flows. Each step is an
  action or a check with an expected result.
- `category`: the kind of work: `functional` (behavior), `style` (look and
  feel), `infra` (setup, tests, build) or `docs`. Do not put the
  part of the program here: that is `area`.
- `priority`: lower runs first. Use gaps (10, 20, 30) so later items fit between.
  Foundations (setup, data model, core flow) come first. Polish comes last.
- `depends_on`: only when an item cannot be verified before another one.
- `origin`: `spec` for spec items, `user` for things the user said in the conversation.
- `source`: where the item comes from. For the spec: the file, `#`, and the
  heading in lower case with every run of other characters replaced by `-`
  (`### tally <file>...` → `spec.md#tally-file`). For a user message: the date
  and a short quote.
- Cover the whole spec, including error states, empty states and
  non-functional requirements. There is no fixed item count.

## When `next` says `revise-plan`

Two cases. Read the report named in `report` for both.

- `failed_gates`: the plan failed a gate, and the judge did not propose items
  for every failed gate. Fix each one. `next` then asks for a new judgement.
- `open_gaps`: the plan passed, but should-questions failed that no proposed
  item closes (for example, missing `depends_on`). Fix what you can. When
  `todo.json` changes, `next` moves on to `confirm-plan` without a new
  judgement. If a gap needs no change, say why to the user at `confirm-plan`.
  With `loop.confirm_plan: false`, run `todo.py confirm-plan` yourself after
  you handle the gaps.

Ways to fix:

- Missing coverage: add items.
- An item is not atomic or not verifiable: add the replacement items, then
  `todo.py supersede <old> <new> [<new2> ...]`. A split lists every part:
  items that depended on the old one wait until all parts pass.
- Missing or wrong dependencies, or a bad order: fix them in place with
  `todo.py mark <id> --depends-on T-002,T-009` and `--priority N`. These are
  scheduling fields, not spec content.
- Never edit `description` or `steps` of an existing item. Never delete an item.

Then commit (`todo-loop: revise plan`) and run `todo.py next` again. After
failed gates it asks for a new PLAN judgement. When the judge's own items
cover every failed gate, `next` skips `revise-plan` and asks for the new
judgement directly.

## When `next` says `confirm-plan`

Show the user `todo.py status` and a short outline: areas, item count per
area, the first ten items, and the active criteria. Ask for approval. On
approval run `todo.py confirm-plan` and commit. On change requests, add or
supersede items and record new criteria (see evolve.md), then ask again.

## Optional: init.sh

If the project needs servers or setup, write `init.sh` that installs
dependencies, starts the services and prints how to reach them. Add it as an
item in the plan so it is judged too.
