# BrasilInterface

Brazilian documents, municipalities, holidays, amounts in words, Pix codes and boletos, from one cited spec. Targets .NET 8 and .NET 10, zero runtime dependencies, nullable-annotated.

This package is private for now: it is not on NuGet until the release job exists (see `docs/ci-security.md`).

```csharp
using BrasilInterface;

Cpf.IsValid("123.456.789-09"); // true
Cpf.Format("12345678909");     // "123.456.789-09"
Currency.Format("1234.56");    // "R$ 1.234,56"
```

The classes are named after the domain: `Cpf`, `Cnpj`, `Pis`, `Cnh`, `VoterId`, `Renavam`, `Ie`, `Municipality`, `Currency`, `BrDate`, `PixCode`, `Boleto`.

## Functions

Predicates such as `IsValid` never throw because of the value: a bad value, or `null`, gives `false`. Other functions throw a `BrasilInterfaceException`, which has a `Kind` (`ErrorKind`):

```csharp
try
{
    Cpf.Format("123");
}
catch (BrasilInterfaceException e) when (e.Kind == ErrorKind.InvalidInput)
{
    // the value has the wrong shape
}
```

The kinds are `InvalidInput`, `InvalidCheckDigit`, `InvalidArgument`, `Unsupported` and `OutOfRange`. Match on the kind, not on the message.

## Test data only

The `Generate` methods (`Cpf.Generate`, `Cnpj.Generate`, `Pis.Generate`, `Cnh.Generate`, `Renavam.Generate`, `VoterId.Generate`) return values that pass `IsValid`. They are **test data only**: a generated number can belong to a real person or vehicle. Do not use them to fill real records.

## Spec version

```csharp
using BrasilInterface;

string version = Package.SpecVersion; // the spec version this package implements
```

Each member is documented in its XML comments, which ship with the package. The rules behind them live in the repository's `spec/` folder.
