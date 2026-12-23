## Source gaps (they block an `official` label)

| Gap | Affects | Next step |
|---|---|---|
| E-mail format: the manual says the DICT API specification has the e-mail regular expression, and that spec is not read. R3 checks only `@`, the length and the non-empty parts. The case rule is not decided either | `pixKey.isValid`, `pixKey.getInfo` (R3, R9) | Read the DICT API specification, or accept R3 as it is (`spec/domains/pixKey/rules.pt-br.md`, open point 1) |
| Random key: the source gives a lower-case regular expression without checking the version nibble. Open whether keys are stored lower case, and whether version and variant bits must be checked | `pixKey.isValid`, `pixKey.getInfo` (R6) | Decide the case, and check the RFC 4122 bits against the DICT text (open point 2) |
| Mobile: `dr-a15` gives a `9` after the DDD. The manual says E.164, and the DDD list follows `areaCode` | `pixKey.isValid`, `pixKey.getInfo` (R1, R2) | Confirm the `9` rule with the DICT API text (open point 3) |
| Registration and holder are not checked. The DICT rule for key validity is on partial hold (DEC-60), so a valid key here is not known to be registered | `pixKey.isValid`, `pixKey.getInfo` (R7) | Resolve DEC-60 (open point 4) |
| Not a source gap: DEC-65 chooses the strict DDD reading (the 67 codes of the Anatel table). The permissive reading `[1-9]{2}` is not used | `pixKey` (R2) | None. Recorded as open point 5 |
| `getInfo` field names: `type` and its values are this library's names. The sources give the types only in words | `pixKey.getInfo` | None. The names are the library's own (open point 6) |
