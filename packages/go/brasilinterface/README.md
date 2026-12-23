# brasilinterface (Go)

Brazilian document validators for Go: CPF, CNPJ, PIS, CNH, voter ID, RENAVAM, state registration (SP), boleto, Pix code, currency in words, holidays and municipalities. It has no dependencies outside the standard library, and needs Go 1.24 or newer.

```go
import "github.com/brasil-interface/brasil-interface/packages/go/brasilinterface/cpf"

ok := cpf.IsValid("123.456.789-09")          // true
s, err := cpf.Format("12345678909")          // "123.456.789-09"
hidden, _ := cpf.Format("12345678909", cpf.WithObfuscate(true)) // "***.456.789-**"
```

Each domain is its own package. Functions that take an option have their own option type, so an option cannot be passed to the wrong function.

Failures are `*brasilinterface.Error` with a `Kind`, the spec `Function` id (for example `cpf.format`), and a `Field` on `invalid_argument`. Read them with `errors.As`, or test the kind with `errors.Is(err, brasilinterface.ErrInvalidInput)`.

Generate functions return random values that pass the check digits. They are test data only, never a real person's number.

Names follow the cross-language spec, so acronyms are not Go's usual all-caps form: `pixcode.Info.Url`, `ibge.State.Uf` and `ibge.Municipality.IbgeCode`. `brasilinterface.SpecVersion` is the spec version this module implements.

The network clients (Banco Central time series, IBGE localities and CNAE) are in the module `brasilinterface-apis`, in `../brasilinterface-apis`. This module does not depend on it.

License: MIT.
