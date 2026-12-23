## Names

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-28 | Java returns `Optional<T>` for "no result" and never `null` | Nullable returns with `@Nullable` | Works with NullAway; one rule for all Java APIs |
