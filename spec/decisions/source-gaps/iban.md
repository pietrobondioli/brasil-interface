## Source gaps (they block an `official` label)

| Gap | Affects | Next step |
|---|---|---|
| IBAN ISO 13616 text not read. The SWIFT registry PDF returned HTTP 403 to curl, and the bypass was not tried | `iban.isValid`, `iban.getInfo` | Pietro or a reader saves the SWIFT registry or ISO 13616 text; then archive it and read it |
