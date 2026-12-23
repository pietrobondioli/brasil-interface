## Interface format and testing

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-38 | Descriptor parity: `oracle describe` must equal the contract descriptors in CI (§7) | Trust the Lean author to match the JSON | Two encodings of one rule drift unless a machine compares them |
