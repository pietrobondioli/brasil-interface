# brasil-interface

Brazilian documents, municipalities, holidays, amounts in words, Pix codes and boletos, from one cited spec. Java 21 or newer, zero runtime dependencies. Its nullness annotations come from JSpecify and are compile-time only.

This package is private for now: it is not on Maven Central until the release job exists (see `docs/ci-security.md`).

```java
import br.com.brasilinterface.Cpf;
import br.com.brasilinterface.BrCurrency;

Cpf.isValid("123.456.789-09"); // true
Cpf.format("12345678909"); // "123.456.789-09"
BrCurrency.format("1234.56"); // "R$ 1.234,56"
```

The classes are named after the domain: `Cpf`, `Cnpj`, `Pis`, `Cnh`, `VoterId`, `Renavam`, `Ie`, `Municipality`, `BrCurrency`, `BrDate`, `PixCode`, `Boleto`, `State`, `Passport`. The package is `br.com.brasilinterface`. Its JAR has the automatic module name `br.com.brasilinterface`.

## Functions

Predicates such as `isValid` never throw because of the value: a bad value, or `null`, gives `false`. Other functions throw a `BrasilInterfaceException`, which has a `getKind()` (`ErrorKind`):

```java
try {
  Cpf.format("123");
} catch (BrasilInterfaceException e) {
  if (e.getKind() == ErrorKind.INVALID_INPUT) {
    // the value has the wrong shape
  }
}
```

The kinds are `INVALID_INPUT`, `INVALID_CHECK_DIGIT`, `INVALID_ARGUMENT`, `UNSUPPORTED` and `OUT_OF_RANGE`. Match on the kind, not on the message.

## Test data only

The `generate` methods (`Cpf.generate`, `Cnpj.generate`, `Pis.generate`, `Cnh.generate`, `Renavam.generate`, `VoterId.generate`, `Passport.generate`) return values that pass `isValid`. They are **test data only**: a generated number can belong to a real person or vehicle. Do not use them to fill real records.

## Spec version

```java
import br.com.brasilinterface.BrasilInterface;

BrasilInterface.SPEC_VERSION; // the spec version this package implements
```

Each method is documented in its Javadoc. The rules behind them live in the repository's `spec/` folder.
