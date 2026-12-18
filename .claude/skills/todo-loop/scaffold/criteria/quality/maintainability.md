---
id: maintainability
title: The next agent can understand and change the code
scope:
  phases: [work]
origin: default
status: active
version: 1
source: "todo-loop defaults"
---

Every session starts with no memory. Code that a fresh agent cannot read
slows down every later item.

## Questions

- [Q1] (should) Does the new code follow the structure and naming of the code around it?
- [Q2] (should) Is there no dead code, debug output or commented-out block left behind?
- [Q3] (could) Is duplicated logic shared instead of copied?
- [Q4] (could) Are non-obvious decisions explained in a short comment or in the progress file?

## Evidence

- Read the diff of the item's commits.
