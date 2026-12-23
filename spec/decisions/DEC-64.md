## Interface format and testing

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-64 | Conformance runs against an independent oracle that generates fresh cases in CI, with permanent canaries (a lookup-table implementation, a hashed lookup, an edge-case bug) and the CNJ annex example `0000100-15.2008.4.03.0000` as a must-fail case (§7) | Committed vectors only | An implementation that memorises the committed vectors passes them. Only fresh cases catch it |
