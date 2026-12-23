## Names

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-8 | Go options are functional options (`cpf.IsValid(v, cpf.WithMode(cpf.ModeStrict))`) | An `Options` struct | `cpf.IsValid(v)` stays the common call, and adding an option never changes a signature |
