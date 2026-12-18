## Target: item {{id}}

```json
{{item_json}}
```

Its code commits: `git log --grep '^{{id}}:'`. Run every step yourself.
Check the spec section in `source` too: the item must meet the spec, not only its steps.
A failed gate is fixed in the item itself: propose items for gaps, not for failed gates.
