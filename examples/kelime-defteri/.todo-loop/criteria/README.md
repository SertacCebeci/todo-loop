# Criteria

The satisfaction criteria of this project: what the judge checks. One
Markdown file per criterion. They started as the todo-loop defaults
(`origin: default`) and belong to this project now. Edit, add and retire them
here; the loop reads no other folder. Format: `../docs/criteria-format.md`.

The loader skips files named README.md and files that start with `_`.

A file without a `scope` in a subfolder applies to that part of the program:
`cli/`, `api/auth/`. The defaults below set their scope in the frontmatter, so
their folders are only for order. Part-specific defaults match the first
segment of an item's `area`: `ui/...`, `api/...`, `cli/...`, `data/...`. If
this project names its parts differently, change their `scope.areas`.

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
