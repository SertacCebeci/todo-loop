---
id: plan-coverage
title: The plan covers the whole spec
scope:
  phases: [plan]
origin: default
status: active
version: 4
source: "todo-loop defaults"
---

Nothing in the spec may be lost between the spec and the list.

## Gates

- [G1] Every section of the spec that states requirements maps to at least one item (check the `source` fields). Sections without requirements (overview, users, out of scope) need none.
- [G2] Every explicit user requirement in the spec or the conversation has an item.

## Questions

- [Q1] (should) Are error states and empty states planned, not only the happy path?
- [Q2] (should) Are non-functional requirements in the spec (performance, accessibility, security, style) planned as items?
- [Q3] (should) Is there an item for setup and run instructions (README or init.sh) if the project needs them?
- [Q4] (should) Does every user or agent criterion (`todo.py criteria`, origin user or agent) that needs dedicated work have items for it?
- [Q5] (should) When the spec states a cross-cutting rule once (locale or case rules, encoding, exit codes, output streams), do the items of every command that the rule affects check it?

## Evidence

- List the spec headings that state requirements. For each, find items whose `source` points to it.
- Propose one item per uncovered requirement.

## Changelog

- v1: created.
- v2: Q4 covers criteria from every folder (not only .todo-loop/criteria) and is a should.
- v3: Q5 (cross-cutting rules checked on every affected command), from a plan judge on examples/kelime-defteri.
- v4: G1 counts only sections that state requirements (the spec template has overview and out-of-scope sections).
