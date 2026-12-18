# Default criteria

These files are the fallback satisfaction criteria of todo-loop. The engine
loads them when `inherit_defaults` is true (the default). A project file with
the same `id` overrides a default. Do not edit these files to tune one project:
run `todo.py criterion-override <id>` and edit the copy.

The loader skips files named README.md and files that start with `_`.

Part-specific defaults match the first segment of an item's `area`:
`ui/...`, `api/...`, `cli/...`, `data/...`. If the project names its parts
differently, override the criterion and change its `scope.areas`.

| File | Phase | Scope |
|---|---|---|
| core/intent.md | work | all items |
| core/correctness.md | work | all items |
| plan/atomicity.md | plan | the whole plan |
| plan/coverage.md | plan | the whole plan |
| quality/edge-cases.md | work | category functional |
| quality/security.md | work | all items |
| quality/maintainability.md | work | all items |
| quality/performance.md | work | areas api, data |
| ux/usability.md | work | area ui |
| ux/accessibility.md | work | area ui |
| area/api.md | work | area api |
| area/cli.md | work | area cli |
| round/product.md | round | the whole product |
