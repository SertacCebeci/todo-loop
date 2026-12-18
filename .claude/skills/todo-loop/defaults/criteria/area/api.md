---
id: api-contract
title: The API contract is clear and consistent
scope:
  areas: [api]
  phases: [work]
origin: default
status: active
version: 2
source: "todo-loop defaults"
---

## Gates

- [G1] The endpoint returns the documented status code and body shape for the success case.

## Questions

- [Q1] (should) Do error responses use the correct status codes and one consistent error body shape?
- [Q2] (should) Is the endpoint consistent with the others (naming, pagination, date format)?
- [Q3] (could) Is the endpoint documented where the other endpoints are documented?

## Evidence

- Call the endpoint with curl for one success case and two error cases. Record the commands.

## Changelog

- v1: created.
- v2: scope by area (the part of the program) instead of category.
