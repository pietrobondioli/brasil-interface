## Errors

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-29 | `apis` errors use a sibling type, so catching offline errors never swallows network errors | One error type for both packages | Packages version independently; mixing kinds would couple them |
