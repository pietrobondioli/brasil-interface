# @brasil-interface/core

Brazilian documents, municipalities, holidays, amounts in words, Pix codes and boletos, from one cited spec. ESM only, Node 20 or later, zero runtime dependencies.

This package is private for now: it is not on npm until the release job exists (see `docs/ci-security.md`).

```ts
import { cpf, currency, pixCode } from "@brasil-interface/core";

cpf.isValid("123.456.789-09"); // true
cpf.format("12345678909"); // "123.456.789-09"
currency.format("1234.56"); // "R$ 1.234,56"
```

Each domain is a namespace (`cpf`, `cnpj`, `pis`, `cnh`, `voterId`, `renavam`, `ie`, `municipality`, `currency`, `date`, `pixCode`, `boleto`). You can also import one domain by its subpath, for example `@brasil-interface/core/cpf`.

## Functions

Predicates such as `isValid` never throw because of the value: a bad value gives `false`. Other functions throw a `BrasilInterfaceError` with a `kind`:

```ts
import { BrasilInterfaceError, cpf } from "@brasil-interface/core";

try {
  cpf.format("123");
} catch (error) {
  if (error instanceof BrasilInterfaceError && error.kind === "invalid_input") {
    // the value has the wrong shape
  }
}
```

The kinds are `invalid_input`, `invalid_check_digit`, `invalid_argument`, `unsupported` and `out_of_range`. Match on `kind`, not on the message.

## Test data only

`generate()` functions (`cpf.generate`, `cnpj.generate`, `pis.generate`, `cnh.generate`, `renavam.generate`, `voterId.generate`) return values that pass `isValid`. They are **test data only**: a generated number can belong to a real person or vehicle. Do not use them to fill real records.

## Spec version

`SPEC_VERSION` names the spec version this package implements:

```ts
import { SPEC_VERSION } from "@brasil-interface/core";
```

Each function is documented in its JSDoc. The rules behind them live in the repository's `spec/` folder.
