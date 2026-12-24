# brasil_interface

Brazilian documents (CPF, CNPJ, PIS, CNH, voter ID, RENAVAM, state registration), IBGE municipality codes, holidays, amounts in words, Pix codes and boletos. Zero runtime dependencies. The public API clients are in `brasil_interface_apis`.

```rust
use brasil_interface::cpf;
assert!(cpf::is_valid("172.868.097-25"));
```

Rules come from the shared spec in `spec/`. Errors carry the spec kind (`Error::kind`).
