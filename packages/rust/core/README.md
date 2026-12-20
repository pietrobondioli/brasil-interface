# brasil_interface

Check digits, masks and test data for Brazilian documents: CPF, CNPJ, PIS, CNH, voter ID and RENAVAM. Zero runtime dependencies.

```rust
use brasil_interface::cpf;
assert!(cpf::is_valid("529.982.247-25"));
```

Rules come from the shared spec in `spec/`. Errors carry the spec kind (`Error::kind`).
