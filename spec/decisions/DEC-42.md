## Domain rules

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-42 | `renavam.isValid` accepts 9-digit input by left-padding with `00` (source-defined padding, C-NORM-7) | 11 digits only | `dr-a9` reads Portaria DENATRAN 27/2013 as defining the padding. Only domain that pads |
