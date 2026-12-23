## Interface format and testing

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-96 | `apis` clients never follow a redirect; any 3xx raises `upstream` (C-NET-6) | Follow redirects; or only to the same host | A redirect could lead to a private address or from HTTPS to plain HTTP. The IBGE and BCB services answer directly |
