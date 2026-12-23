## Pending decisions (the docs apply the recommendation until decided)

| # | Recommendation the docs apply | Alternative | Why |
|---|---|---|---|
| DEC-85 | `boleto`: `parse` stays barcode only (DEC-47). `getInfo` reads the due date from the factor: with `asOf`, the date with that factor nearest `asOf` within 4500 days (`invalid_argument` if that date is outside years 0001 to 9999); without it, the cycle that starts at 1000 on 2025-02-22. Situação 2 (bank 988) raises `unsupported` in `getInfo` until its ISPB output is decided. Segments 0 and 8 are still accepted by `isValid` (recommendation: reject them). Arrecadação amounts read two decimals, unconfirmed | `parse` converts an LD; require `asOf` | The factor repeats every 9000 days, so a date needs a reference. The arrecadação layout defines segments 1 to 7 and 9 only |
