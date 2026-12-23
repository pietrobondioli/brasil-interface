## Interface format and testing

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-35 | Check digits are described by a generic `weighted-sum` descriptor with an explicit `map` and **no default**; lint fails on any unmapped reachable value (§4.1) | Weights plus an implicit "10, 11 → 0" | A default map caused a real bug in v1 (RO IE). The six examples in `interface/examples/` (CPF, CNPJ alphanumeric, voter ID with modes, RO IE, RENAVAM, boleto DAC) cover every remainder map in the sources; `spec/tools/descriptor.py` lints them and runs their cases |
