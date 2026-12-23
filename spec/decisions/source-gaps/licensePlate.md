## Source gaps (they block an `official` label)

| Gap | Affects | Next step |
|---|---|---|
| Res. CONTRAN 969/2022 Anexo I (the plate's technical specifications) is not in evidence. The format rules come from dr-a10, a Tier 2 source | `licensePlate.format`, `getFormat`, `isValid`, `parse` (R4, R5, R8) | Read Anexo I; or keep the consensus label |
| Res. CONTRAN 969/2022 Anexo II (the 0 to A ... 9 to J map) is not read. `convertToMercosul` ships as `consensus` (DEC-22) | `licensePlate.convertToMercosul` (R10) | Read Anexo II (DEC-22) |
