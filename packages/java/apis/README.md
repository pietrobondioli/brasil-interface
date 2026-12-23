# brasil-interface-apis

Clients for public Brazilian APIs. Today: Banco Central time series (`BcbSgs`), IBGE localities and CNAE (`Ibge`), BrasilAPI (`BrasilApi`) and the CEP address search on ViaCEP (`Cep`). Needs Java 21 or newer.

```java
import br.com.brasilinterface.apis.BcbSgs;
import br.com.brasilinterface.apis.Ibge;

var states = Ibge.listStates();
var ipca = BcbSgs.getSeries(433, "2024-01-01", "2024-12-31");
```

Every function has an overload that takes a `ClientOptions`: `baseUrl`, `timeout` (a `Duration` for each request, default 10 seconds) and `userAgent`. Failures are a `BrasilInterfaceApiException` with a `getKind()` (`ApiErrorKind`) and the spec `getFunction()` id. A GET is retried twice, after 1 and 2 seconds, on network errors, timeouts and HTTP 502, 503 and 504. A 429 is not retried; its error carries `getRetryAfter()` as a `Duration` when the API gives one. Redirects are not followed. The JDK HTTP client resends a GET once on its own when the server drops a connection before any reply, so the shared case `bcbSgs.getSeries.x011` is not applicable to this package (tag `library-resend`).

The package has no runtime dependencies. Its tests run against a local replay server and never reach a live service.
