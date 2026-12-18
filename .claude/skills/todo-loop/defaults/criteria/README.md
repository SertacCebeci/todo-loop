# Default criteria

These files are the fallback satisfaction criteria of todo-loop. The engine
loads them when `inherit_defaults` is true (the default). A project file with
the same `id` overrides a default. Do not edit these files to tune one project:
run `todo.py criterion-override <id>` and edit the copy.

The loader skips files named README.md and files that start with `_`.

| File | Phase | Scope |
|---|---|---|
| core/intent.md | work, round | all items |
| core/correctness.md | work | all items |
| plan/atomicity.md | plan | the whole plan |
| plan/coverage.md | plan | the whole plan |
| quality/edge-cases.md | work | functional, api, cli, data |
| quality/security.md | work | all items |
| quality/maintainability.md | work | all items |
| quality/performance.md | work | api, data, perf |
| ux/usability.md | work | ui, style |
| ux/accessibility.md | work | ui, style |
| area/api.md | work | api |
| area/cli.md | work | cli |
| round/product.md | round | the whole product |
