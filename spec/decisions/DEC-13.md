## Normalisation

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-13 | ASCII letters `a`-`z` are upper-cased as one global normalisation step in every domain whose canonical form uses upper-case letters (CNPJ, plate, VIN, passport, RG `X`, and the rest). Outputs are upper case (C-NORM-5) | Reject lower case as invalid | People type plates and CNPJs in lower case, and no source gives letter case any meaning. One global step keeps every domain the same and the model simple |
