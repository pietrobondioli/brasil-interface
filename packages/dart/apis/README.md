# brasil_interface_apis (Dart)

Network clients for four public APIs. It is a separate package: it does not import `brasil_interface`.

- `bcb_sgs.dart`: `getSeries`, a value series of the Central Bank (SGS) between two ISO dates, in windows of at most ten years.
- `ibge.dart`: `listStates`, `listRegions`, `listMunicipalities`, `getMunicipality`, `getCnae`.
- `brasil_api.dart`: `cnpj`, `banks`, `ddd`, `holidays`, `fipe`, `isbn`, `ncm`, `pixParticipants`, `registroBrAvailability`, `rates`, `cptec` (BrasilAPI, no key).
- `cep.dart`: `getAddressInfo` (ViaCEP by default, or `provider: Provider.brasilApi`) and `getInfoByAddress` (ViaCEP search by UF, city and street).

```dart
import 'package:brasil_interface_apis/bcb_sgs.dart' as bcb_sgs;

final points = await bcb_sgs.getSeries(433, '2024-01-01', '2024-03-31');
```

## Options

Every function takes the named options `baseUrl`, `timeout` (a `Duration`, default 10 s, covers the whole request, body included, for each try) and `userAgent` (default `brasil-interface/0.1.0`). A zero or negative timeout raises `invalid_argument`. One final `/` on `baseUrl` is dropped.

## Errors

Every error is a `BrasilInterfaceApiException` with a `kind` (`ErrorKind`): `invalidArgument` and `invalidInput` are checked before any request; `network`, `timeout`, `notFound`, `rateLimited` (with `retryAfter`, a `Duration`), `upstream` are network errors. Clients never follow a redirect, and retry only on connection failures, timeouts, 502, 503 and 504, after 1 s and 2 s.

## Tests

`dart test` runs the unit tests and every network case of `spec/cases` and `tools/replay/cases` against the replay server. No test calls a live service.
