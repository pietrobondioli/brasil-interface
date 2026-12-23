## Domain rules

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-45 | `municipality.getCodeByName` matches names ignoring case, accents and extra spaces, requires the UF, returns the 7-digit code as a string or none | Exact match | No source defines matching. Exact match fails on `Sao Paulo` vs `São Paulo` |
