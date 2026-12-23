## Names

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-27 | Elixir returns `{:ok, v} \| {:error, e}` plus a raising `name!` twin; predicates return booleans | Only `{:error, reason}` | The standard Elixir pair (`File.read`/`File.read!`) |
