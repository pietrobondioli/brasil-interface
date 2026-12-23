## Interface format and testing

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-73 | Holidays become one data table: `uf` (or `BR`) · `rule` · `validFrom` · `validUntil` · `answer` (`holiday`, `not_holiday`, `unsupported`) · `source` · `status` | Keep the state rules as prose | A new law becomes a data row, not a code edit, and every row has an answer |
