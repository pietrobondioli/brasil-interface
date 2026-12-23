## Pending decisions (the docs apply the recommendation until decided)

| # | Recommendation the docs apply | Alternative | Why |
|---|---|---|---|
| DEC-87 | `currency.convertToWords`: integer part below 10^12 (largest 999.999.999.999,99), otherwise `out_of_range`. Negative input and more than two decimals are `invalid_input` (no rounding). Zero is "zero reais" | Add trilhão; round to the centavo; reject zero | No source sets a limit; Lei 9.069 allows dropping sub-centavo fractions only in specific markets. A cheque or contract can say zero |
