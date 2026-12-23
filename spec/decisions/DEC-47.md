## Domain rules

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-47 | `boleto` canonical form is the 44-digit barcode. `isValid` accepts barcode or linha digitável (47/48 digits, all field DVs checked); `parse` and `format` take the barcode only | `parse` converts an LD to the barcode | An LD with a wrong field DV would parse to a valid barcode and break the C-SIG-3 round trip. Conversion can be its own op later |
