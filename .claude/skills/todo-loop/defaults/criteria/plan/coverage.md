---
id: plan-coverage
title: The plan covers the whole spec
scope:
  phases: [plan]
origin: default
status: active
version: 2
source: "todo-loop defaults"
---

Nothing in the spec may be lost between the spec and the list.

## Gates

- [G1] Every section of the spec maps to at least one item (check the `source` fields).
- [G2] Every explicit user requirement in the spec or the conversation has an item.

## Questions

- [Q1] (should) Are error states and empty states planned, not only the happy path?
- [Q2] (should) Are non-functional requirements in the spec (performance, accessibility, security, style) planned as items?
- [Q3] (should) Is there an item for setup and run instructions (README or init.sh) if the project needs them?
- [Q4] (should) Does every user or agent criterion (`todo.py criteria`, origin user or agent) that needs dedicated work have items for it?

## Evidence

- List the spec headings. For each heading, find items whose `source` points to it.
- Propose one item per uncovered requirement.

## Changelog

- v1: created.
- v2: Q4 covers criteria from every folder (not only .todo-loop/criteria) and is a should.
