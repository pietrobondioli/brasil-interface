## Domain rules

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-48 | `date.isHoliday` state rows backed only by `dr-partc` ship as `consensus` and answer `true`. Rows where a text we read contradicts it (PE 06/03, CE 25/03, AM 08/12) are held, which holds their UF as a whole (DEC-70) | `unsupported` for every row not backed by a read text | Holding every such row would take BA, CE, MG, PA, PE and more off the table with no conflict to justify it. A known conflict is the only reason to refuse |
