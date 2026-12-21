# brasilinterface-apis

Clients for public Brazilian APIs. Today: Banco Central time series (`bcbsgs`) and IBGE localities and CNAE (`ibge`). Needs Go 1.24 or newer.

```go
states, err := ibge.ListStates(ctx)
ipca, err := bcbsgs.GetSeries(ctx, 433, "2024-01-01", "2024-12-31")
```

Every function takes `context.Context` first and then the options `apis.WithBaseUrl`, `apis.WithTimeout` (for each request, default 10 seconds) and `apis.WithUserAgent`. Failures are an `*apis.Error` with a `Kind` and the spec `Function` id; read them with `errors.As`, or test the kind with `errors.Is(err, apis.ErrNotFound)`. A GET is retried twice, after 1 and 2 seconds, on network errors, timeouts and HTTP 502, 503 and 504. A 429 is not retried; its error carries `RetryAfter` when the API gives one. Redirects are not followed.

The package has no dependencies outside the standard library. Its tests run against a local replay server and never reach a live service.
