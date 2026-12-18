---
id: core-intent
title: The result is what the user asked for
scope:
  phases: [work]
origin: default
status: active
version: 2
source: "todo-loop defaults"
---

A feature can pass its steps and still miss the point. This lens checks the
result against the user's intent, not only against the written steps.

## Gates

- [G1] The behavior in the item description exists and you observed it yourself (not only read the code).
- [G2] The result does not contradict the spec or an explicit user instruction.

## Questions

- [Q1] (should) Would the user recognize this as what they asked for, without an explanation?
- [Q2] (should) Is the default behavior the one the user is most likely to want?
- [Q3] (should) If the spec is silent on a detail, did the implementation pick the least surprising option?
- [Q4] (could) Is there a small addition that would clearly raise the user's satisfaction with this item?

## Evidence

- Read the item, the spec section in `source`, and "User requests" in the progress file.
- Run the item's steps. Compare the observed output with the description word by word.

## Changelog

- v1: created.
- v2: work phase only; round/product.md judges the whole product.
