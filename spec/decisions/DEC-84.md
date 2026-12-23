## Pending decisions (the docs apply the recommendation until decided)

| # | Recommendation the docs apply | Alternative | Why |
|---|---|---|---|
| DEC-84 | `ie`: only SP is written; the other 26 UFs raise `unsupported` for every value (DEC-70). SP `000000000000` is valid (the printed rule accepts it). The leading zero of the rural base is not enforced | Ship the other UFs from `dr-partb` now; reject all-zero as for PIS (DEC-62) | Each UF needs its own reading; no SP text bars all-zero or requires the zero |
