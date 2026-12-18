---
id: core-correctness
title: It works, it is verified, and nothing else broke
scope:
  phases: [work]
origin: default
status: active
version: 2
source: "todo-loop defaults"
---

The item is only done when its steps pass for real and the rest of the
program still works.

## Gates

- [G1] Every step of the item passes when you run it now.
- [G2] `verified_by` names concrete evidence (a command, a test name, a screenshot path or a commit).
- [G3] The existing automated tests pass (or the project has none, and you say so).
- [G4] The change adds no errors or warnings to the console, the logs or the build output.

## Questions

- [Q1] (should) Is there an automated test that would fail if this behavior broke?
- [Q2] (should) Did one or two related, already-passing items still pass when you re-ran them?
- [Q3] (could) Is the commit limited to this item (no unrelated changes)?

## Evidence

- Run the test command from the project README, `init.sh` or `package.json`.
- Use `git log --grep '^<item-id>:'` and `git show` to see the item's code commits.

## Changelog

- v1: created.
- v2: evidence greps only code commits ('^T-012:').
