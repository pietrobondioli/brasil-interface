# @brasil-interface/apis

Clients for public Brazilian APIs. Today: Banco Central time series (`bcbSgs`) IBGE localities and CNAE (`ibge`), BrasilAPI (`brasilApi`) and the CEP address search on ViaCEP (`cep`).

```ts
import { bcbSgs, ibge } from "@brasil-interface/apis";

const states = await ibge.listStates();
const ipca = await bcbSgs.getSeries(433, "2024-01-01", "2024-12-31");
```

Every function takes the options `baseUrl`, `timeout` (milliseconds for each request, default 10 000) and `userAgent`. Failures are a `BrasilInterfaceApiError` with a `kind`. A GET is retried twice, after 1 and 2 seconds, on network errors, timeouts and HTTP 502, 503 and 504.
