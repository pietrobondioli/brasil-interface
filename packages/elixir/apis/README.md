# brasil_interface_apis

Network clients for the Brazilian public APIs, for Elixir. Core rules live in the `brasil_interface` package, which this package does not depend on.

- `BrasilInterface.BcbSgs`: time series of the Banco Central do Brasil SGS (`get_series/4`, `get_series!/4`, `selic/3`, `selic!/3`).
- `BrasilInterface.BcbPtax`: the PTAX closing rate of a currency on a day (`get_rate/3`, `get_rate!/3`).
- `BrasilInterface.BcbFocus`: the annual Focus expectations of one indicator (`get_expectations/2`, `get_expectations!/2`).
- `BrasilInterface.Ibge`: states, regions, municipalities and CNAE subclasses from IBGE.
- `BrasilInterface.BrasilApi`: CNPJ, banks, DDD, holidays, FIPE brands, ISBN, NCM, Pix participants, `.br` availability, rates and CPTEC forecasts from BrasilAPI.
- `BrasilInterface.Cep`: addresses by CEP (`get_address_info/2`, with `provider: :viaCep` or `:brasilApi`) and the ViaCEP search by UF, city and street.

Each function takes its options as a keyword list: `base_url`, `timeout` (milliseconds, default 10 000), `user_agent`. Unknown options are `invalid_argument`.

Functions return `{:ok, value}` or `{:error, %BrasilInterface.Apis.Error{}}`. The `!` twins raise the error. Errors carry a `kind`: `network`, `timeout`, `not_found`, `rate_limited` (with `retry_after` in seconds), `upstream`, `invalid_argument` or `invalid_input`.

Requests use [Mint](https://hex.pm/packages/mint) over HTTP/1.1, one connection per request, with TLS peer verification against the OS trust store. Each try runs in a short-lived process that the call ends at its deadline; no pool or app starts. They never follow redirects, and retry at most twice (1 s, then 2 s) on network errors, timeouts, 502, 503 and 504.

```sh
nix develop .#elixir -c make -C packages/elixir/apis ci
```
