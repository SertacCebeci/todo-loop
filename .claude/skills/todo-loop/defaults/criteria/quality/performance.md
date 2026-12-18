---
id: performance
title: Fast enough for the expected use
scope:
  categories: [api, data, perf]
  phases: [work]
origin: default
status: active
version: 1
source: "todo-loop defaults"
---

Slow paths become user complaints. Measure only when the item touches data or
request handling.

## Questions

- [Q1] (should) Does the item avoid work that grows badly with data size (N+1 queries, nested scans, full reloads)?
- [Q2] (could) Is the response time acceptable with a realistic amount of data? Write the measurement.

## Evidence

- Time the main step with realistic data, or read the query and loop structure in the diff.
