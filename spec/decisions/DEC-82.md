## Interface format and testing

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-82 | A `network` function states its `request` (method, URL, query) and `response` mapping in the contract. Its cases name a recorded fixture (`domains/<d>/fixtures/<name>.json`, a list of request and reply pairs); the runner serves the replies in order and fails on any request not in the list. An empty list means the call must raise before any request. CI makes no live calls | Live calls in CI; hand-written mock replies only | Upstreams change and rate-limit. A recording pins what the client must send and how it reads the reply; synthetic replies are named `-synthetic` |
