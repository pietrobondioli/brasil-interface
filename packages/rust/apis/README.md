# brasil_interface_apis

Blocking clients for official Brazilian public APIs. Today: IBGE localidades (states, regions, municipalities).

```rust
let states = brasil_interface_apis::ibge::Client::default().list_states()?;
```

Failures are `ApiError` with an `ErrorKind`. Retries apply to GET on network errors and HTTP 502, 503 and 504.
