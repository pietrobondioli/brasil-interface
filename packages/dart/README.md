# brasil_interface (Dart)

Brazilian document validators for Dart 3.14 and newer: CPF, CNPJ, PIS, CNH, voter ID, RENAVAM, state registration (SP), boleto, Pix code, currency in words, holidays and municipalities. The package has no runtime dependencies.

```dart
import 'package:brasil_interface/cpf.dart' as cpf;

cpf.isValid('123.456.789-09'); // true
cpf.format('12345678909'); // '123.456.789-09'
cpf.format('12345678909', obfuscate: true); // '***.456.789-**'
```

Each domain is its own library, and the top-level functions have the same names in every domain. Import them with a prefix, as above. Failures are a `BrasilInterfaceException` with a `kind` from `ErrorKind`, the spec `function` id (for example `cpf.format`), and a `field` on `invalidArgument`.

`generate` returns random values that pass the check digits. They are test data only, never a real person's number.

Value classes such as `CpfInfo` and `PixCodeInfo` compare by value and print their fields.

The network clients (Banco Central time series, IBGE localities and CNAE) are in the package `brasil_interface_apis`, in `apis/` of this directory. This package does not depend on it.

`package:brasil_interface/version.dart` exports `specVersion`, the spec version this package implements. The spec is in `spec/`.

License: MIT.
