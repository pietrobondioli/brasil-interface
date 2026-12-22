# brasil_interface-apis

Network clients for Brazilian public APIs, in Ruby. The gem stands alone: it does not load the core
`brasil_interface` gem and needs no runtime dependency beyond the standard library.

- `BrasilInterface::BcbSgs.get_series(code, start_date, end_date, **options)`: points of a Central Bank
  time series (SGS), split into windows of at most ten years.
- `BrasilInterface::Ibge`: `list_states`, `list_regions`, `list_municipalities(uf)`,
  `get_municipality(code)`, `get_cnae(code)`.
- `BrasilInterface::BrasilApi`: `cnpj(cnpj)`, `banks`, `ddd(ddd)`, `holidays(year)`, `fipe`, `isbn(isbn)`,
  `ncm(code)`, `pix_participants`, `registro_br_availability(domain)`, `rates`, `cptec(city_id)`.
- `BrasilInterface::Cep`: `get_address_info(cep, provider: "viaCep")` (or `"brasilApi"`) and
  `get_info_by_address(uf, city, street)`, which searches ViaCEP.
- Every error is `BrasilInterface::ApiError`, with `kind`, `function` and, for `rate_limited`,
  `retry_after` in seconds. Kinds follow the spec (`invalid_argument`, `invalid_input`, `not_found`,
  `rate_limited`, `timeout`, `network`, `upstream`).

Options: `base_url:`, `timeout:` (seconds, the whole request), `user_agent:`. Requests use `net/http`,
never follow redirects, and retry network errors, timeouts, 502, 503 and 504 twice (after 1 s and 2 s).

Tests: `bundle exec rake test` from `packages/ruby` runs the unit tests and the shared conformance cases.
Nothing calls a live service; the tests replay recorded cases.
