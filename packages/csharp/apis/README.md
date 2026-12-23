# BrasilInterface.Apis

Clients for public Brazilian APIs. Today: Banco Central time series (`BcbSgs`), IBGE localities and CNAE (`Ibge`), BrasilAPI (`BrasilApi`) and the CEP address search on ViaCEP (`Cep`).

```csharp
using BrasilInterface.Apis;

var states = await Ibge.ListStatesAsync();
var ipca = await BcbSgs.GetSeriesAsync(433, "2024-01-01", "2024-12-31");
```

Every function has an overload that takes a `ClientOptions`: `BaseUrl` (a `Uri`), `Timeout` (a `TimeSpan` for each request, default 10 seconds) and `UserAgent`. Each also takes a `CancellationToken` as its last argument. A cancelled call throws `OperationCanceledException`, not a `BrasilInterfaceApiException`. Failures are a `BrasilInterfaceApiException` with a `Kind` (`ApiErrorKind`) and the spec `Function` id. A GET is retried twice, after 1 and 2 seconds, on network errors, timeouts and HTTP 502, 503 and 504. A 429 is not retried; its error carries `RetryAfter` when the API gives one. Redirects are not followed.

`Municipality` is a class in `BrasilInterface` and a record in `BrasilInterface.Apis`. In a file that imports both, name one with an alias: `using IbgeMunicipality = BrasilInterface.Apis.Municipality;`.

The package has no runtime dependencies. Its tests run against a local replay server and never reach a live service.
