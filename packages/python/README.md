# brasil-interface

Brazilian documents, municipalities, holidays, amounts in words, Pix codes and boletos, from one cited spec. Python 3.12 or newer, zero runtime dependencies, typed (`py.typed`).

This package is private for now: it is not on PyPI until the release job exists (see `docs/ci-security.md`).

```python
from brasil_interface import cpf, currency

cpf.is_valid("123.456.789-09")  # True
cpf.format("12345678909")  # "123.456.789-09"
currency.format("1234.56")  # "R$ 1.234,56"
```

Each domain is a module: `cpf`, `cnpj`, `pis`, `cnh`, `voter_id`, `renavam`, `ie`, `municipality`, `currency`, `date`, `pix_code`, `boleto`. Import the ones you use, as above.

## Functions

Predicates such as `is_valid` never raise because of the value: a bad value gives `False`. Other functions raise `BrasilInterfaceError`, which has a `kind` (`ErrorKind`):

```python
from brasil_interface import BrasilInterfaceError, ErrorKind, cpf

try:
    cpf.format("123")
except BrasilInterfaceError as error:
    if error.kind is ErrorKind.INVALID_INPUT:
        ...  # the value has the wrong shape
```

The kinds are `invalid_input`, `invalid_check_digit`, `invalid_argument`, `unsupported` and `out_of_range`. Match on `kind`, not on the message.

## Test data only

`generate` functions (`cpf.generate`, `cnpj.generate`, `pis.generate`, `cnh.generate`, `renavam.generate`, `voter_id.generate`) return values that pass `is_valid`. They are **test data only**: a generated number can belong to a real person or vehicle. Do not use them to fill real records.

## Spec version

```python
from brasil_interface import SPEC_VERSION  # the spec version this package implements
```

Each function is documented in its docstring. The rules behind them live in the repository's `spec/` folder.
