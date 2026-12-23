## Pending decisions (the docs apply the recommendation until decided)

| # | Recommendation the docs apply | Alternative | Why |
|---|---|---|---|
| DEC-90 | `ibge.getCnae` takes the 7-digit code only and refuses `49.29-9-02`. The record keeps `observacoes` and drops `atividades` | Strip the mask first | The API takes digits; accepting masks is a normalisation choice the CNAE domain should make once |
