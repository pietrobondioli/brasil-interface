## Domain rules

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-57 | Holidays: national list (1/1, 21/4, 1/5, 7/9, 12/10, 2/11, 15/11, 20/11, 25/12, plus Good Friday). State rows ship by provenance. ES, MS, RN, RS, RR, SE and TO raise `unsupported` when passed as `uf`, for every date (DEC-70), also in the business-day functions, until their laws are read | Ship every state from the secondary compilation | For those seven the evidence conflicts or is incomplete (several candidate laws, an unclear act, a date not recovered). A wrong holiday silently shifts business-day results |
