# brasil_interface (Ruby)

Brazilian document validators for Ruby 3.2 and newer: CPF, CNPJ, PIS, CNH, voter ID, RENAVAM, state registration (SP), boleto, Pix code, currency in words, holidays and municipalities. The gem has no runtime dependencies.

```ruby
require "brasil_interface"

BrasilInterface::Cpf.valid?("123.456.789-09")                  # true
BrasilInterface::Cpf.format("12345678909")                     # "123.456.789-09"
BrasilInterface::Cpf.format("12345678909", obfuscate: true)   # "***.456.789-**"
```

Each function takes its value as any Ruby object. A value that is not valid is `false`, or a `BrasilInterface::Error` with a `kind` from the closed set in C-ERR-1 when the function must return a value. The error also gives the spec `function` id (for example `"cpf.format"`) and the `field` on `:invalid_argument`.

Options with a closed set of values are symbols: `VoterId.valid?(value, mode: :strict)`, `Number.convert_to_words(value, gender: :feminine, fourteen: :catorze)`, `LicensePlate.generate(plate_format: :legacy)`. A string is refused with `invalid_argument` and rule `C-OPT-2`, as any other wrong option.

`generate` returns random values that pass the check digits. They are test data only, never a real person's number.

The network clients (Banco Central time series, IBGE localities and CNAE) are in the gem `brasil_interface-apis`, in `apis/` of this directory. This gem does not depend on it.

The spec is in `spec/`. Rules of each domain are in `spec/domains/<domain>/rules.pt-br.md`.

License: MIT.
