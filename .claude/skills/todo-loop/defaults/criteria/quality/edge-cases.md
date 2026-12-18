---
id: edge-cases
title: Edge cases and error states behave well
scope:
  categories: [functional]
  phases: [work]
origin: default
status: active
version: 2
source: "todo-loop defaults"
---

Users find the edges first. Bad input must give a clear result, never a crash
or silent data loss.

## Gates

- [G1] Invalid input for this behavior does not crash the program and does not corrupt data.

## Questions

- [Q1] (should) Do empty, missing and malformed inputs give a clear message?
- [Q2] (should) Do boundary values (zero, one, very large, very long, unicode) behave correctly?
- [Q3] (should) If an external dependency fails (network, file, database), does the user get a clear error?
- [Q4] (could) Is a repeated or concurrent action (double submit, two processes) safe?

## Evidence

- Try at least three bad inputs for the item. Record the command and the result.

## Changelog

- v1: created.
- v2: scope by category functional only; areas decide the part of the program.
