## Signatures and kinds

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-71 | Dates are ISO strings `YYYY-MM-DD` in every language, checked by the library. A date that does not exist is a bad value (C-SIG-10) | Native date types per language | Same behaviour and the same cases in all 10 languages; native types differ (TS, Go, Dart and PHP dates carry a time, Rust's std has none). Native overloads can come later as a minor change |
