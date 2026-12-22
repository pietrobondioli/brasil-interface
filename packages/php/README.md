# brasil-interface/core (PHP)

Brazilian document validators for PHP 8.4: CPF, CNPJ, PIS, CNH, voter ID, RENAVAM, state registration (SP), boleto, Pix code, currency in words, holidays and municipalities. The only runtime requirement is `ext-mbstring`.

```php
use BrasilInterface\Cpf;

Cpf::isValid('123.456.789-09');  // true
Cpf::format('12345678909');      // '123.456.789-09'
Cpf::format('12345678909', obfuscate: true); // '***.456.789-**'
```

Every function takes the value as `string`, so another type raises `\TypeError` before the function runs (C-NORM-1). A value that is not valid is `false`, or an exception with kind `invalid_input` when the function must return a value. Failures are `BrasilInterface\BrasilInterfaceException` with a `kind` from `ErrorKind`, the spec `function` id (for example `cpf.format`), the `rule` id that failed (for example `cpf.R3`), and a `field` on `invalid_argument`.

`generate()` returns random values that pass the check digits. They are test data only, never a real person's number.

The network clients (Banco Central time series, IBGE localities and CNAE) are in the separate package `brasil-interface/apis`, in `apis/` of this directory. This package does not depend on it.

`BrasilInterface\Version::SPEC_VERSION` is the spec version this package implements. The spec is in `spec/`, rules in `spec/domains/<domain>/rules.pt-br.md`.

License: MIT.
