---
id: security
title: No obvious security mistakes
scope:
  phases: [work]
origin: default
status: active
version: 1
source: "todo-loop defaults"
---

Basic hygiene, checked on every item. This is not a full security review.

## Gates

- [G1] The change commits no secrets (keys, tokens, passwords, private URLs).

## Questions

- [Q1] (should) Is user input validated or escaped before it reaches a shell, a query, HTML or a file path?
- [Q2] (should) Do error messages avoid leaking internal details (stack traces, paths, secrets) to end users?
- [Q3] (could) Are new dependencies well known and pinned?

## Evidence

- Run `git show` on the item's commits and search for key-like strings and string-built queries or commands.
