## Interface format and testing

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-75 | Every source in `sources.json` has an entry in `spec/evidence/index.json`: its URL, fetch date, sha256 of the fetched bytes and a copy (the original file as fetched, byte for byte, next to its extracted text; text only for secondary compilations and internal reports), or `missing` with the reason it could not be fetched, or `elsewhere` with a repository path for code (the Lean models live in `proofs/`; evidence holds no code). `catalog.py` fails on a source with no entry | Vendor only living or unstable sources; or keep URL and locator only | A reader can check every `read` or `cited` claim without the network, and a moved or changed page is caught by its hash |
