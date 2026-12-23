# brasil_interface_apis

Blocking clients for Brazilian public APIs and services: Banco Central time series (`bcb_sgs`), PTAX rates (`bcb_ptax`) and Focus expectations (`bcb_focus`), IBGE localities and CNAE (`ibge`), BrasilAPI (`brasil_api`) and addresses by CEP from ViaCEP or BrasilAPI (`cep`).

```rust
use std::time::Duration;
use brasil_interface_apis::{ClientOptions, bcb_sgs, ibge};

let states = ibge::list_states()?;
let options = ClientOptions { timeout: Some(Duration::from_secs(3)), ..ClientOptions::default() };
let ipca = bcb_sgs::get_series_with(433, "2024-01-01", "2024-03-31", options)?;
```

Failures are `ApiError` with an `ApiErrorKind`. A GET is tried again after 1 and 2 seconds on network errors, timeouts and HTTP 502, 503 and 504. On HTTP 429, `retry_after` says how long the API asked to wait.

The crate has no Cargo features: `serde` only reads the replies. The core crate, `brasil_interface`, has no dependencies at all. `SPEC_VERSION` is the spec version this crate implements.
