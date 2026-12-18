---
id: plan-atomicity
title: Every item is atomic and verifiable
scope:
  phases: [plan]
origin: default
status: active
version: 3
source: "todo-loop defaults"
---

The list is a living spec. Each item must be small enough to finish and
verify in one session, and clear enough that a fresh agent can do it.

## Gates

- [G1] Each item describes one observable behavior (no "and" that joins two features).
- [G2] Each item has steps that a person or agent can run and check, with an expected result.
- [G3] No two active items describe the same behavior.

## Questions

- [Q1] (should) Can each item be finished in one session by an agent with no memory of earlier sessions?
- [Q2] (should) Do fundamental items (setup, data model, core flow) have a lower priority number than polish items?
- [Q3] (should) Are `depends_on` links present where an item cannot be verified before another item?
- [Q4] (could) Does each item have an `area` that matches the program structure?
- [Q5] (should) Do each item's steps use only commands and code that the item itself or its `depends_on` items build?

## Evidence

- Run `todo.py status` and read `todo.json`. Check every item; in a plan of more than 30 items, check at least 15 across all areas.

## Changelog

- v1: created.
- v2: Q5 (steps use only what the item or its dependencies build), from a plan judge on examples/kelime-defteri.
- v3: evidence fits small plans (check every item up to 30).
