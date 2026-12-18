---
id: cli-contract
title: The command line behaves like a good CLI
scope:
  areas: [cli]
  phases: [work]
origin: default
status: active
version: 2
source: "todo-loop defaults"
---

## Gates

- [G1] The command exits with code 0 on success and a non-zero code on failure.

## Questions

- [Q1] (should) Do errors go to stderr and normal output to stdout?
- [Q2] (should) Does `--help` describe the new command or option?
- [Q3] (could) Is the output easy to read for a person and easy to parse for a script?

## Evidence

- Run the command, then `echo $?`. Run it with bad arguments and check stderr.

## Changelog

- v1: created.
- v2: scope by area (the part of the program) instead of category.
