# Judge phase

Goal: an independent check of satisfaction. The judge is a fresh subagent. It
sees the code, the evidence and the criteria, not your reasoning. This keeps
it from confirming your own conclusion.

## When `next` says `judge`

`next` gives `target` (`PLAN`, `ROUND`) or `targets` (item ids).

For each target:

1. Make the brief: `python3 .todo-loop/todo.py prompt <target>`. Keep it out
   of the project: pass the text straight to the judge, or write it to a
   temporary file outside the project.
2. Start a fresh subagent (Agent tool, general-purpose) with the brief as its
   prompt. Add only facts it cannot discover: how to start the app, test
   credentials, where screenshots go. Do not add your opinion of the work.
   Several item targets can run in parallel.
3. The judge writes its verdict to `.todo-loop/judgements/inbox/<target>.json`.
4. Apply it: `python3 .todo-loop/todo.py record-judgement <target>`.
   The engine checks that every gate has an answer, computes the verdict,
   updates the item, appends proposed items (up to `judge.max_new_items`),
   writes the report to `.todo-loop/judgements/<target>.<n>.md` (findings
   first), and appends one line to `.todo-loop/judgements/index.jsonl`.
5. If the engine rejects the verdict (missing gate, unknown question), send
   the error to the same judge and ask for a fixed file.
6. Commit: `todo-loop: judge T-012 (gap, +2 items)`.
7. Run `todo.py gaps --uncovered`. A question that fails on two or more items,
   with no open item working on it, is a candidate for a new or sharper
   criterion (see evolve.md).

## Verdicts

| Verdict | Rule | Effect on an item |
|---|---|---|
| `fail` | a gate is `no` | `passes: false`; the item returns to work |
| `gap` | all gates pass, a should-question is `no` and no open item works on it | `passes: true`; proposed items join the queue |
| `satisfied` | all gates pass, every should-question is `yes`, `n/a`, or covered | `passes: true` |
| `blocked` | the judge set `blocked` | `passes: false`, `blocked: <reason>` |

A `no` is **covered** when its evidence names an open item other than the
target (for example "usage errors are English; T-004 covers it"). A covered
`no` does not make a `gap`: the work is already queued. The report lists it as
`gap (covered by T-004)`, and `gaps` still counts it. An item that already
passes does not cover anything: a `no` that names it is a gap. Coverage applies
to items only, not to `PLAN` or `ROUND`.

For `PLAN`, `fail` leads to `revise-plan`. For `ROUND`, proposed items start
a new cycle of work. A round that adds nothing and passes its gates ends the
loop.

## Disputes

If you are sure the judge is wrong (it misread the spec, it tested the wrong
build), do not overrule it. Write the reason in the progress file and run a
second judge with the same brief plus the disputed point stated as a
question. The second verdict is final.

## What the brief contains

The item (empty fields left out), its code commits, the spec reference,
earlier judgements of the same item with their failed questions, and every
applicable criterion with numbered gates and questions. Plain-note criteria
get their numbers here too, so answers always use G1/Q1 ids.

## Criteria proposals

The verdict may hold `criteria_proposals`. The engine prints them and keeps
them in the report. Handle them with evolve.md. A proposal is not a
criterion until you write the file.

## Rounds

`ROUND` judges the whole product with the `round` criteria. Give the judge a
clean start (fresh clone or a reset database) if the criteria ask for it. Each
round with new items is followed by work on them and then another round. The
loop ends when a round adds nothing (`done`), or at `loop.max_rounds`
(`limit`). Report both to the user.
