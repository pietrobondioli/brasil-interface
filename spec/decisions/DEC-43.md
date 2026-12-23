## Domain rules

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-43 | CNH and voter ID have no display mask, so `cnh.format` and `voterId.format` are on hold and `generate` has no `formatted` option for them | Invent `000000000-00` style masks; or define `format` as returning the canonical form | No source states a mask. A `format` that returns the canonical form would be a second `parse` |
