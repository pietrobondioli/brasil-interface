# brasil-interface/apis (PHP)

Clients for two public Brazilian APIs: the Banco Central time series (`BcbSgs::getSeries`) and IBGE
localities and CNAE (`Ibge::listStates`, `listRegions`, `listMunicipalities`, `getMunicipality`, `getCnae`).
The package does not depend on `brasil-interface/core`.

```php
use BrasilInterface\Apis\BcbSgs;
use BrasilInterface\Apis\Ibge;

$points = BcbSgs::getSeries(433, '2024-01-01', '2024-03-31', timeout: 5);
$municipality = Ibge::getMunicipality('3550308');
```

Every function takes the client options by name: `baseUrl` (a final `/` is dropped), `timeout` in seconds
(default 10, `0` or less is `invalid_argument`) and `userAgent` (default `brasil-interface/<version>`).

Errors are `BrasilInterface\Apis\BrasilInterfaceApiException` with a `kind` from `ApiErrorKind`. A
`rate_limited` error carries `retryAfter` in seconds when the API gave one.

Clients never follow a redirect and retry only network errors, timeouts and 502 to 504, twice. Requests use
`ext-curl`. The spec is in `spec/domains/bcbSgs` and `spec/domains/ibge`.
