---
id: usability
title: The interface is clear and pleasant
scope:
  areas: [ui]
  phases: [work]
origin: default
status: active
version: 2
source: "todo-loop defaults"
---

Look at the real screen. A feature that works but looks broken does not
satisfy the user.

## Gates

- [G1] You checked the result on a real screen (screenshot or browser automation), not only in code.
- [G2] No text is unreadable (contrast, overflow, clipping) and nothing overlaps.

## Questions

- [Q1] (should) Does each action give visible feedback (loading, success, error)?
- [Q2] (should) Do spacing, fonts and colors match the rest of the interface and the spec's design?
- [Q3] (should) Does the layout work at a narrow (mobile) width and a wide (desktop) width?
- [Q4] (could) Do interactive elements have hover and focus states?

## Evidence

- Take screenshots at 375px and 1280px width. Store them and list their paths in `verified_by`.

## Changelog

- v1: created.
- v2: scope by area (the part of the program) instead of category.
