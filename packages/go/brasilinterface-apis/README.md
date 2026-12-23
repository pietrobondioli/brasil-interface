# brasilinterface-apis

Clients for public Brazilian APIs. Today: Banco Central time series (`bcbsgs`), IBGE localities and CNAE (`ibge`), BrasilAPI (`brasilapi`) and addresses by CEP from ViaCEP or BrasilAPI (`cep`). Needs Go 1.24 or newer.

```go
import (
	apis "github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis/bcbsgs"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis/brasilapi"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis/cep"
	"github.com/brasil-interface/brasil-interface/packages/go/brasilinterface-apis/ibge"
)

states, err := ibge.ListStates(ctx)
ipca, err := bcbsgs.GetSeries(ctx, 433, "2024-01-01", "2024-12-31")
ddd, err := brasilapi.Ddd(ctx, "11")
addr, err := cep.GetAddressInfo(ctx, "01310-100", cep.WithProvider("brasilApi"))
```

The root package is `brasilinterfaceapis`; the examples import it as `apis`. Every function takes `context.Context` first, then its arguments, then the options `apis.WithBaseUrl`, `apis.WithTimeout` (for each request, default 10 seconds) and `apis.WithUserAgent`. Failures are an `*apis.Error` with a `Kind` and the spec `Function` id; read them with `errors.As`, or test the kind with `errors.Is(err, apis.ErrNotFound)`. A GET is retried twice, after 1 and 2 seconds, on network errors, timeouts and HTTP 502, 503 and 504. A 429 is not retried; its error carries `RetryAfter` when the API gives one. Redirects are not followed.

The package has no dependencies outside the standard library. `brasilinterfaceapis.SpecVersion` is the spec version this module implements. Its tests run against a local replay server and `httptest` servers, and never reach a live service.
