## Normalisation

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-11 | Strip only the domain's declared separators plus space (C-NORM-3) | Strip every non-alphanumeric (v1, brazilian-utils); or match the mask positions exactly | "Strip all" accepts `"17286809725abc"`-style garbage and hides data errors. Exact mask matching rejects common pasted forms like `172868097-25` |
