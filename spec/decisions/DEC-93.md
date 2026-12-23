## Interface format and testing

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-93 | The MCP tool `api_call` does not take `baseUrl`; sending it raises `invalid_argument`. The CLI keeps `--base-url` (C-NET-2) | Pass every option through; or allow a list of hosts | Whoever writes the tool call may be a model that read a hostile page. With `baseUrl` it could send requests from the user's machine to any host, private addresses included. A CLI user picks the host themselves |
