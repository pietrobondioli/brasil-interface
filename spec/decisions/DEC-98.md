## Interface format and testing

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-98 | `userAgent` is printable ASCII with at least one character that is not a space, and `baseUrl` holds only U+0021 to U+007E without `?` and `#`, with a port of 1 to 65535 when it has one, else `invalid_argument` before any request (C-NET-2) | Let each HTTP library decide; or drop the bad characters | With a line break in `userAgent`, two of the HTTP libraries tested sent a second header of the caller's choice, and the MCP tool `api_call` takes `userAgent`. The others failed in different ways. Dropping characters would hide the caller's mistake |
