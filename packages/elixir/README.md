# brasil_interface

Brazilian documents, dates, money and payment codes for Elixir: CPF, CNPJ, PIS, CNH, voter ID, Renavam, state registration (IE), currency, dates and holidays, boleto and Pix codes. The rules come from the spec in this repository. The package makes no network calls and has no runtime dependencies.

```elixir
BrasilInterface.Cpf.valid?("724.245.617-70")
#=> true

BrasilInterface.Cpf.format!("72424561770")
#=> "724.245.617-70"

BrasilInterface.Currency.convert_to_words!("1234.50")
#=> "mil duzentos e trinta e quatro reais e cinquenta centavos"
```

Each module has a bang twin (`format!/2`, `get_info!/1`) that raises on error. The other functions return `{:ok, value}` or `{:error, %BrasilInterface.Error{}}`. An error has a `kind` from the closed set in C-ERR-1 and a `function` naming the spec id (`"cpf.format"`).

`BrasilInterface.spec_version/0` returns the spec version this package implements.

Network clients for BCB SGS and IBGE are in the separate `brasil_interface_apis` package, in `apis/`.

## License

MIT. See the LICENSE file at the repository root.
