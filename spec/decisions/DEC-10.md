## Normalisation

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-10 | Identifiers are strings only; numbers are invalid in dynamic languages (C-NORM-1) | Accept integers and left-pad | `int` drops leading zeros and cannot hold CNPJ letters. Padding guesses the length |
