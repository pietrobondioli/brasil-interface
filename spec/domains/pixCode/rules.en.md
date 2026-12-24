# Pix BR Code (`pixCode`)

> Catalog (generated, do not edit): family `payments` · `pixCode.build` (official, read), `pixCode.getInfo` (consensus, read), `pixCode.isValid` (consensus, read)

> PT-BR is normative (C-DOC-1). This file must carry the same rule ids as `rules.pt-br.md`.

## What it is

The BR Code is the text (payload) inside a Pix payment QR Code, built on the EMV QR specification for payments in merchant-presented mode (MPM). The merchant generates the code; the payer scans and pays.

The payload is a list of fields: a 2-digit ID, a 2-digit length and a value. Templates 26 to 51 hold the arrangements (Pix is the GUI `br.gov.bcb.pix`). The last field is the CRC-16 (ID 63).

This domain reads a static code (key) and a dynamic code (URL). It builds a static code. It does not read the JSON payload behind the URL, nor the composite code (recurrence).

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `bcb-manual-brcode` | BR Code manual: QR Codes for payment initiation in the SPB, version 2.0.1 (BCB) | 1 | p. 3 (history), p. 8 to 13 (table 1 on p. 10; example on p. 12 and 13) | read | Text in `spec/evidence/bcb-manual-brcode.txt`. Does not define a character set (v2.0.0 removed only the alphanumeric rule, p. 3). Does not say the CRC is the last field. Gives the CRC polynomial and initial value, not the reflection or the final XOR. |
| `bcb-manual-iniciacao-pix` | Pix initiation standards manual, version 2.11.0 (BCB) | 1 | p. 8 to 15 (fields, GUI, URL, txid), p. 21 (API txid), p. 28 to 29 (dynamic), p. 35 (composite), p. 51 | read | Text in `spec/evidence/bcb-manual-iniciacao-pix.txt`. Gives the Pix field limits. Does not define the key format (that is `pixKey`). `dr-a15` cites v2.10.0: we use the text we read (2.11.0). |
| `dr-a15` | Research compilation A15, Pix (DICT keys and BR Code payload) | 2 | A15, last paragraph | read | Only source for "the CRC is the last field". Gives three example CRCs (CPF, alphanumeric CNPJ, EVP) without the full payload: not used as cases. |

The CRCs printed in the manuals (BR Code p. 12-13; Pix p. 13-14, p. 28-29 and p. 35) were checked with a separate calculation: all match. No cited source has a known citation error.

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `pixCode.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |
| `pixCode.getInfo` | inspect | `(value: string) -> record<PixCodeInfo>`, with `PixCodeInfo = { pixKey: optional<string>, url: optional<string>, description: optional<string>, amount: optional<decimal>, txid: string, merchantName: string, merchantCity: string }` | none | `invalid_input`, `invalid_check_digit` |
| `pixCode.build` | build | `(fields: record<PixCodeInput>) -> string`, with `PixCodeInput = { pixKey: string, merchantName: string, merchantCity: string, amount: optional<decimal>, txid: optional<string>, description: optional<string> }` | none (open point 3) | `invalid_argument` |

## Normalisation

- C-NORM-1 applies: the value is a string. C-NORM-2 applies: trim the ends.
- Separators: none. C-NORM-3 does not apply, because the payload is a sequence of tagged fields, not an identifier, and C-NORM-3 covers identifiers only. Case: nothing is folded (C-NORM-5 does not apply); the payload is read as given. The only comparison that ignores case is the GUI (R11).
- Cap: 512 characters (R1). This is more than the 256 of C-NORM-8, because the manual example has 270 (open point 2).
- Alphabet: printable ASCII (R2). Nothing is converted: the fields are text.
- Canonical form: the payload itself, after trimming. `build` returns that form.

## Rules

| Rule | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `pixCode.R1` | The value is a string. After trimming spaces at the ends (C-NORM-2) it has at most 512 characters. A value that is not a string: `isValid` gives `false`; `getInfo` raises `invalid_input`. The cap of 512 replaces the 256 of C-NORM-8, because the manual example has 270 characters (open point 2). | isValid, getInfo | `bcb-manual-brcode`, p. 13, 270-character example | convention | n/a |
| `pixCode.R2` | After trimming, every character is printable ASCII (U+0020 to U+007E). An accent or any other character makes the value invalid. The manuals do not define the character set (open point 1). | isValid, getInfo, build | manuals silent (open point 1) | convention | n/a |
| `pixCode.R3` | A field is a 2-digit ID (`00` to `99`), a 2-digit length and a value of exactly that many characters. Fields follow each other with no gap. A length that runs past the end, or an ID or length that is not digits, makes the value invalid. | isValid, getInfo, build | `bcb-manual-brcode`, p. 8 (TLV form), p. 9 (length counts characters) | official | read |
| `pixCode.R4` | Templates 26 to 51 (arrangements) and 62 (additional data) are made of fields in the R3 layout. | isValid, getInfo, build | `bcb-manual-brcode`, p. 9 (templates 26-51), p. 10 (template 62) | official | read |
| `pixCode.R5` | Each ID appears once at the root level. A repeated root ID makes the value invalid. | isValid, getInfo, build | `bcb-manual-brcode`, p. 9 (no duplicate root IDs) | official | read |
| `pixCode.R6` | Field 00 (payload format) has the value `01`. | isValid, getInfo, build | `bcb-manual-brcode`, p. 10, table row 00 | official | read |
| `pixCode.R7` | Root fields 00, 52, 53, 58, 59, 60, 62 and 63 are present, and template 62 has field 05. | isValid, getInfo | `bcb-manual-brcode`, p. 10, table (M marks), row 05 inside 62 | official | read |
| `pixCode.R8` | Field 63 is the last field. The payload ends with `6304` followed by 4 characters. Any text after it makes the value invalid. | isValid, getInfo | `dr-a15`, A15, last paragraph (the CRC ends the payload) | consensus | read |
| `pixCode.R9` | Field 63 has length `04`. Its value is the CRC-16/CCITT-FALSE (polynomial `0x1021`, initial value `0xFFFF`, no reflection, final XOR `0x0000`) of the whole payload up to and including `6304`, as 4 hex digits. | isValid, getInfo, build | `bcb-manual-brcode`, p. 10, row 63 and note 10; p. 12-13 (example CRC AD38); `bcb-manual-iniciacao-pix`, p. 13-14 (CRC 1D3D), p. 28-29 (CRC 64E4) | official | read |
| `pixCode.R10` | The 4 CRC digits are upper case (`AD38`). A lower-case CRC (`ad38`) makes the value invalid with `invalid_input`, because it is a shape error. | isValid, getInfo | manual examples (upper case) | convention | n/a |
| `pixCode.R11` | Every template 26 to 51 has field 00 (GUI). There must be a Pix template: the one whose GUI is `br.gov.bcb.pix`, ignoring case. Without it the value is invalid. | isValid, getInfo, build | `bcb-manual-brcode`, p. 9 (at least one template; GUI is enough); `bcb-manual-iniciacao-pix`, p. 8 (GUI br.gov.bcb.pix, note 10: case insensitive) | official | read |
| `pixCode.R12` | Only one Pix template is allowed. Two Pix templates make the value invalid. The manual does not say so (open point 8). | isValid, getInfo | manuals silent (open point 8) | convention | n/a |
| `pixCode.R13` | The Pix template has a key (01), a URL (25), or both. With neither, the value is invalid. | isValid, getInfo | `bcb-manual-iniciacao-pix`, p. 11 (static: key M), p. 15 (dynamic: URL M) | official | read |
| `pixCode.R14` | The key (01) has 1 to 77 characters. Its format is left to `pixKey` (no doc yet). | isValid, getInfo, build | `bcb-manual-iniciacao-pix`, p. 11 (row 01, 01..77; note 22) | official | read |
| `pixCode.R15` | The description (02) has 1 to 72 characters. | isValid, getInfo, build | `bcb-manual-iniciacao-pix`, p. 11 (row 02, 01..72; note 24 on p. 11) | official | read |
| `pixCode.R16` | The Pix template is at most 99 characters: 18 for the GUI, plus 4 + key length, plus 4 + description length. With key and description, their lengths add up to at most 73. With only a key, the key is at most 77. | isValid, getInfo, build | `bcb-manual-iniciacao-pix`, p. 11 (notes 22 and 24), p. 12 (arithmetic) | official | read |
| `pixCode.R17` | The URL (25) has 1 to 77 characters and has no protocol prefix: no `scheme://` at the start, whatever the scheme (`https://`, `ftp://`), in upper or lower case. | isValid, getInfo | `bcb-manual-iniciacao-pix`, p. 10 (no protocol prefix; 77 characters), p. 15 (row 25) | official | read |
| `pixCode.R18` | The txid (62-05) has 1 to 25 characters. Template 62 is at most 29 characters and always has field 05. | isValid, getInfo, build | `bcb-manual-brcode`, p. 10 (05 Reference Label 01..25; 62 05..29); `bcb-manual-iniciacao-pix`, p. 12 (25 characters) | official | read |
| `pixCode.R19` | `***` as the txid means there is no transaction id. Whoever generates the code uses `***` when it has no txid. | getInfo, build | `bcb-manual-iniciacao-pix`, p. 12, note 25 (EMV 4.8.1.2) | official | read |
| `pixCode.R20` | When building, the txid is `***` or has 1 to 25 letters (A to Z, a to z) and digits (0 to 9). No other character. | build | `bcb-manual-iniciacao-pix`, p. 12 (allowed characters for the txid) | official | read |
| `pixCode.R21` | The amount (54) is optional. When present it has 1 to 13 characters, a dot as decimal separator and no thousands separator. | isValid, getInfo, build | `bcb-manual-brcode`, p. 10, row 54 (examples "0", "1.00", "123.99") | official | read |
| `pixCode.R22` | The amount has at most 2 decimal places, no sign, and no leading zero except `0`. The manual examples have up to 2 places. It applies to reading and building. The whole part has at most 10 digits. | isValid, getInfo, build | manual examples (up to 2 places); `bcb-manual-iniciacao-pix`, p. 20 (pattern `\d{1,10}\.\d{2}`) | convention | n/a |
| `pixCode.R23` | Fixed fields: 52 has 4 digits (`0000` when not given); 53 is `986` (real); 58 is `BR`. | isValid, getInfo, build | `bcb-manual-brcode`, p. 10 (rows 52, 53, 58) | official | read |
| `pixCode.R24` | The merchant name (59) has 1 to 25 characters. | isValid, getInfo, build | `bcb-manual-brcode`, p. 10 (row 59) | official | read |
| `pixCode.R25` | The merchant city (60) has 1 to 15 characters. | isValid, getInfo, build | `bcb-manual-brcode`, p. 10 (row 60) | official | read |
| `pixCode.R26` | The postal code (61) is optional and has 1 to 99 characters. `getInfo` does not return it. | isValid, getInfo | `bcb-manual-brcode`, p. 10 (row 61) | official | read |
| `pixCode.R27` | Field 01 (point of initiation) is optional and has 2 characters. `12` means the code is for one payment only. `getInfo` does not return this field. | isValid, getInfo | `bcb-manual-brcode`, p. 10 (row 01) | official | read |
| `pixCode.R28` | In a dynamic code (with a URL) the payer ignores the amount (54) and the txid (62-05), even when they are filled. `getInfo` returns both as they are in the payload. | getInfo | `bcb-manual-iniciacao-pix`, p. 15 (value and txid not to be filled in a dynamic code) | official | read |
| `pixCode.R29` | Fields that `pixCode` does not read (02 to 25 for cards, 27 to 51 for other arrangements, 26-03, 64 to 79 and 80 to 99) are not checked. Only the R3 layout and the R5 uniqueness apply to them. | isValid, getInfo | `bcb-manual-brcode`, p. 8-9 (IDs 02-25 for cards and other arrangements) | convention | n/a |
| `pixCode.R30` | `isValid` gives `false` on any failure. `getInfo` checks the shape first, which is everything except the CRC (R9), and raises `invalid_input` if it fails. It raises `invalid_check_digit` only when the shape is right and the CRC fails (C-SIG-6). | isValid, getInfo | C-SIG-1, C-SIG-6 | convention | n/a |
| `pixCode.R31` | Build makes a static code: field 00 `01`; field 26 with GUI `br.gov.bcb.pix`, the key (01) and the description (02) when given; 52 `0000`; 53 `986`; 54 when there is an amount; 58 `BR`; 59 name; 60 city; 62 with field 05 (txid); and 63 with the CRC. It does not write 01: a static code can be paid more than once. | build | `bcb-manual-iniciacao-pix`, p. 11 (static table), p. 13-14 (example) | official | read |
| `pixCode.R32` | Build writes the fields in ascending ID order, with 63 last, and writes the GUI in lower case, as in the manual examples. | build | manual examples (order and GUI) | convention | n/a |
| `pixCode.R33` | Build checks the key only for length and characters: 1 to 77, printable ASCII and no spaces. The format (CPF, CNPJ, phone, e-mail, random key) is left to `pixKey` (no doc yet). | build | `bcb-manual-iniciacao-pix`, p. 9, section 2.5.1 (DICT key formats, no spaces) | convention | n/a |
| `pixCode.R34` | Build refuses with `invalid_argument` any field of the wrong type, any required field (key, name, city) that is missing or `null`, any field outside its rule, and any field `PixCodeInput` does not have (`ammount`). When more than one field is bad, the error names the first in the order `PixCodeInput` declares them (`pixKey`, `merchantName`, `merchantCity`, `amount`, `txid`, `description`) and its rule, whatever order the keys come in (DEC-366). It does not truncate, trim or change a value. | build | C-ERR-1 | convention | n/a |
| `pixCode.R35` | Inside a template, a repeated ID makes the value invalid. The manual does not say so (convention). | isValid, getInfo | manuals silent | convention | n/a |

## Edge cases

- `""` and `"   "`: `isValid` gives `false`; `getInfo` raises `invalid_input` (R1). Convention.
- Payload with spaces at the ends: accepted, because trimming removes them (C-NORM-2).
- An accent in any field (`São Paulo`): invalid (R2). The manuals do not say whether it is allowed; open point 1.
- Name of 25 characters: valid. Of 26: invalid when read (R24). When built, `invalid_argument`, not truncated (R34).
- Key of 77 characters: fits only without a description (R16). A key of 78 does not fit a 99-character template; on build, `invalid_argument`.
- Description of 64 characters with a key of 9: fits, the sum is 73 (R16). With 65: does not fit, `invalid_argument`.
- `***` as the txid: valid, and means no txid (R19). Empty txid: invalid (R18). A txid of 26 characters: invalid (R18).
- Amount `0`: valid (manual example). `0.00`: valid (up to 2 places). `1,00`, `01.00` and `123.456`: invalid (R21, R22).
- No field 54: `amount` is `null`, which is not zero.
- GUI `BR.GOV.BCB.PIX`: valid (R11), as in the 270-character manual example.
- URL with `https://`: invalid (R17). A URL with no prefix, of 77 characters: valid (R17).
- Lower-case CRC (`1d3d`): `invalid_input`, because it is a shape error (R10). Not `invalid_check_digit`.
- Payload with a missing field and a wrong CRC: `invalid_input`, because the shape is checked before the CRC (R30).
- A card-only code (field 04) with no Pix template: invalid (R11). Two Pix templates: invalid (R12).
- Payload of 512 characters with fields 80 to 83 (not read): valid. At 513: invalid (R1).
- Composite code (recurrence, with the recurrence URL in a template 80 to 99): out of scope. A recurrence-only composite has no key and no URL in template 26, so it is refused (R13).

## Examples

Each row is a case in `contract.json`, with the same id. The example payloads are built and checked by a script (see sources).

| Case | Input | Function | Result | Rules | Source kind | Source |
|---|---|---|---|---|---|---|
| `pixCode.isValid.0001` | Static example from the manual | `isValid` | `true` | R3, R4, R5, R6, R7, R8, R9, R11, R13, R14, R18, R19, R23, R24, R25 | official | `bcb-manual-iniciacao-pix`, p. 13-14, 2.6.3 (static example) |
| `pixCode.isValid.0002` | Dynamic example from the manual (URL, no key, point of initiation 12) | `isValid` | `true` | R3, R8, R9, R11, R17, R19, R27, R28 | official | `bcb-manual-iniciacao-pix`, p. 28-29, 2.7.2 (dynamic example) |
| `pixCode.isValid.0003` | 270-character example with Pix, card and another arrangement; txid with a hyphen | `isValid` | `true` | R1, R4, R18, R21, R26, R29 | official | `bcb-manual-brcode`, p. 12-13, 2.2 (270-character example) |
| `pixCode.isValid.0004` | Wrong CRC (last digit changed) | `isValid` | `false` | R9 | derived | `pixCode.R9` |
| `pixCode.isValid.0005` | Length of field 59 says 14 but the value has 13 (CRC recomputed) | `isValid` | `false` | R3 | derived | `pixCode.R3` |
| `pixCode.isValid.0006` | Field 59 (name) missing (CRC recomputed) | `isValid` | `false` | R7 | derived | `pixCode.R7` |
| `pixCode.isValid.0007` | Payload cut in the middle | `isValid` | `false` | R3 | derived | `pixCode.R3` |
| `pixCode.isValid.0008` | Character after the CRC | `isValid` | `false` | R8 | derived | `pixCode.R8` |
| `pixCode.isValid.0009` | Unknown GUI in the only template | `isValid` | `false` | R11 | derived | `pixCode.R11` |
| `pixCode.isValid.0010` | GUI in upper case (comparison ignores case) | `isValid` | `true` | R11 | derived | `pixCode.R11` |
| `pixCode.isValid.0011` | URL with an https:// prefix | `isValid` | `false` | R17 | derived | `pixCode.R17` |
| `pixCode.isValid.0012` | URL of 77 characters (the most that fits the template) | `isValid` | `true` | R17, R16 | derived | `pixCode.R17` |
| `pixCode.isValid.0013` | Key of 77 characters (maximum) | `isValid` | `true` | R14, R16 | derived | `pixCode.R14` |
| `pixCode.isValid.0014` | Key of 9 and description of 64 (sum 73, the maximum) | `isValid` | `true` | R15, R16 | derived | `pixCode.R16` |
| `pixCode.isValid.0015` | Empty string | `isValid` | `false` | R1, R7 | convention | `pixCode.R1` |
| `pixCode.isValid.0016` | Only spaces | `isValid` | `false` | R1 | convention | `pixCode.R1` |
| `pixCode.isValid.0017` | Spaces at the ends are trimmed before reading | `isValid` | `true` | R1 | convention | `C-NORM-2` |
| `pixCode.isValid.0018` | 513 characters: over the cap (cap runs first) | `isValid` | `false` | R1 | convention | `pixCode.R1` |
| `pixCode.isValid.0019` | 512 characters, with fields 80 to 83 that pixCode does not read | `isValid` | `true` | R1, R29 | convention | `pixCode.R1` |
| `pixCode.isValid.0020` | Null value (not a string) | `isValid` | `false` | R1 | convention | `C-NORM-1` |
| `pixCode.isValid.0021` | CRC in lower case | `isValid` | `false` | R10 | derived | `pixCode.R10` |
| `pixCode.isValid.0022` | Field 59 repeated | `isValid` | `false` | R5 | derived | `pixCode.R5` |
| `pixCode.isValid.0023` | Payload version 02 | `isValid` | `false` | R6 | derived | `pixCode.R6` |
| `pixCode.isValid.0024` | Currency 840 instead of 986 | `isValid` | `false` | R23 | derived | `pixCode.R23` |
| `pixCode.isValid.0025` | Amount with a comma | `isValid` | `false` | R21 | derived | `pixCode.R21` |
| `pixCode.isValid.0026` | Amount with 3 decimal places | `isValid` | `false` | R22 | convention | `pixCode.R22` |
| `pixCode.isValid.0027` | Amount 0 (manual example) | `isValid` | `true` | R21 | derived | `pixCode.R21` |
| `pixCode.isValid.0028` | Amount 123.99 | `isValid` | `true` | R21, R22 | derived | `pixCode.R21` |
| `pixCode.isValid.0029` | Two Pix templates (26 and 27) | `isValid` | `false` | R12 | derived | `pixCode.R12` |
| `pixCode.isValid.0030` | Card only (04), no Pix template | `isValid` | `false` | R11 | derived | `pixCode.R11` |
| `pixCode.isValid.0031` | Pix template with only a description, no key or URL | `isValid` | `false` | R13 | derived | `pixCode.R13` |
| `pixCode.isValid.0032` | With postal code (61) | `isValid` | `true` | R26 | derived | `pixCode.R26` |
| `pixCode.isValid.0033` | Empty txid | `isValid` | `false` | R18 | derived | `pixCode.R18` |
| `pixCode.isValid.0034` | txid of 26 characters (62 is over 29) | `isValid` | `false` | R18 | derived | `pixCode.R18` |
| `pixCode.isValid.0035` | Field 62 without 05 | `isValid` | `false` | R7 | derived | `pixCode.R7` |
| `pixCode.isValid.0036` | Dynamic with amount and txid filled (payer ignores them) | `isValid` | `true` | R28 | derived | `pixCode.R28` |
| `pixCode.isValid.0037` | Field 01 repeated inside template 26 | `isValid` | `false` | R35 | convention | `pixCode.R35` |
| `pixCode.isValid.0038` | URL with an FTP:// prefix (another scheme, upper case) | `isValid` | `false` | R17 | derived | `pixCode.R17` |
| `pixCode.getInfo.0001` | Reads the manual static example | `getInfo` | `{pixKey="123e4567-e12b-12d1-a456-426655440000", txid="***", merchantName="Fulano de Tal", merchantCity="BRASILIA"}` | R3, R9, R11, R14, R19, R24, R25 | official | `bcb-manual-iniciacao-pix`, p. 13-14, 2.6.3 (static example) |
| `pixCode.getInfo.0002` | Reads the manual dynamic example: no key, with URL | `getInfo` | `{url="pix.example.com/8b3da2f39a4140d1a91abd93113bd441", txid="***", merchantName="Fulano de Tal", merchantCity="BRASILIA"}` | R13, R17, R19, R27, R28 | official | `bcb-manual-iniciacao-pix`, p. 28-29, 2.7.2 (dynamic example) |
| `pixCode.getInfo.0003` | Reads the 270-character example (amount 123.45, txid with a hyphen) | `getInfo` | `{pixKey="123e4567-e12b-12d1-a456-426655440000", amount="123.45", txid="RP12345678-2019", merchantName="NOME DO RECEBEDOR", merchantCity="BRASILIA"}` | R18, R21, R24, R25, R29 | official | `bcb-manual-brcode`, p. 12-13, 2.2 (270-character example) |
| `pixCode.getInfo.0004` | Static with description (02) | `getInfo` | `{pixKey="123e4567-e12b-12d1-a456-426655440000", description="Mensalidade", txid="***", merchantName="Fulano de Tal", merchantCity="BRASILIA"}` | R15 | derived | `pixCode.R15` |
| `pixCode.getInfo.0005` | With postal code: not returned | `getInfo` | `{pixKey="123e4567-e12b-12d1-a456-426655440000", txid="***", merchantName="Fulano de Tal", merchantCity="BRASILIA"}` | R26 | derived | `pixCode.R26` |
| `pixCode.getInfo.0006` | Amount "0" returned as text | `getInfo` | `{pixKey="123e4567-e12b-12d1-a456-426655440000", amount="0", txid="***", merchantName="Fulano de Tal", merchantCity="BRASILIA"}` | R21 | derived | `pixCode.R21` |
| `pixCode.getInfo.0007` | Wrong CRC: invalid_check_digit | `getInfo` | `invalid_check_digit` | R9, R30 | derived | `pixCode.R9` |
| `pixCode.getInfo.0008` | Wrong length on 59 (CRC is right) | `getInfo` | `invalid_input` | R3 | derived | `pixCode.R3` |
| `pixCode.getInfo.0009` | Field 59 missing | `getInfo` | `invalid_input` | R7 | derived | `pixCode.R7` |
| `pixCode.getInfo.0010` | CRC set to zero: invalid_check_digit | `getInfo` | `invalid_check_digit` | R9 | derived | `pixCode.R9` |
| `pixCode.getInfo.0011` | Wrong shape and wrong CRC: invalid_input (shape first) | `getInfo` | `invalid_input` | R30 | derived | `pixCode.R30` |
| `pixCode.getInfo.0012` | Unknown GUI | `getInfo` | `invalid_input` | R11 | derived | `pixCode.R11` |
| `pixCode.getInfo.0013` | Card only, no Pix | `getInfo` | `invalid_input` | R11 | derived | `pixCode.R11` |
| `pixCode.getInfo.0014` | Null value | `getInfo` | `invalid_input` | R1 | convention | `C-NORM-1` |
| `pixCode.getInfo.0015` | Lower-case CRC is a shape error | `getInfo` | `invalid_input` | R10 | derived | `pixCode.R10` |
| `pixCode.getInfo.0016` | Accent in the name (CRC recomputed over UTF-8) | `getInfo` | `invalid_input` | R2 | convention | `pixCode.R2` |
| `pixCode.getInfo.0017` | Amount 10.00 | `getInfo` | `{pixKey="123e4567-e12b-12d1-a456-426655440000", amount="10.00", txid="***", merchantName="Fulano de Tal", merchantCity="BRASILIA"}` | R21 | derived | `pixCode.R21` |
| `pixCode.getInfo.0018` | Dynamic: amount and txid are returned as they are in the payload | `getInfo` | `{url="pix.example.com/8b3da2f39a4140d1a91abd93113bd441", amount="10.00", txid="ABC", merchantName="Fulano de Tal", merchantCity="BRASILIA"}` | R28 | derived | `pixCode.R28` |
| `pixCode.getInfo.0019` | Key of 77 characters | `getInfo` | `{pixKey="aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", txid="***", merchantName="Fulano de Tal", merchantCity="BRASILIA"}` | R14 | derived | `pixCode.R14` |
| `pixCode.getInfo.0020` | Repeated ID 26 | `getInfo` | `invalid_input` | R5 | derived | `pixCode.R5` |
| `pixCode.build.0001` | Builds the manual static example, byte for byte | `build` | `00020126580014br.gov.bcb.pix0136123e4567-e12b-12d1-a456-4266554400005204000053039865802BR5913Fulano de Tal6008BRASILIA62070503***63041D3D` | R31, R19, R14, R24, R25, R23, R3, R9, R11 | official | `bcb-manual-iniciacao-pix`, p. 13-14, 2.6.3 (static example) |
| `pixCode.build.0002` | With amount 123.45 | `build` | payload of 147 characters, CRC `A5A2` | R21, R31 | derived | `pixCode.R31` |
| `pixCode.build.0003` | With txid RP123 | `build` | payload of 139 characters, CRC `0988` | R20 | derived | `pixCode.R20` |
| `pixCode.build.0004` | With description (02) | `build` | payload of 152 characters, CRC `EBE8` | R15, R31 | derived | `pixCode.R31` |
| `pixCode.build.0005` | All optional fields, ID order | `build` | payload of 162 characters, CRC `643B` | R32, R31 | derived | `pixCode.R32` |
| `pixCode.build.0006` | Key of 9 and description of 64 (sum 73, the maximum) | `build` | payload of 178 characters, CRC `701C` | R16, R33 | derived | `pixCode.R16` |
| `pixCode.build.0007` | Name of 25 characters (maximum) | `build` | payload of 149 characters, CRC `1AB3` | R24 | derived | `pixCode.R24` |
| `pixCode.build.0008` | City of 15 characters (maximum) | `build` | payload of 144 characters, CRC `5231` | R25 | derived | `pixCode.R25` |
| `pixCode.build.0009` | Amount 0 (manual example) | `build` | payload of 142 characters, CRC `9169` | R21 | derived | `pixCode.R21` |
| `pixCode.build.0010` | Key of 77 characters (maximum) | `build` | payload of 178 characters, CRC `3FE8` | R14, R33 | derived | `pixCode.R14` |
| `pixCode.build.0011` | Name with an accent: refused | `build` | `invalid_argument` | R2, R34 | convention | `pixCode.R2` |
| `pixCode.build.0012` | Name of 26 characters: refused, not truncated | `build` | `invalid_argument` | R24, R34 | convention | `pixCode.R24` |
| `pixCode.build.0013` | Empty name | `build` | `invalid_argument` | R24 | convention | `pixCode.R24` |
| `pixCode.build.0014` | City of 16 characters | `build` | `invalid_argument` | R25 | convention | `pixCode.R25` |
| `pixCode.build.0015` | txid with a hyphen: refused on build | `build` | `invalid_argument` | R20 | convention | `pixCode.R20` |
| `pixCode.build.0016` | txid of 26 characters | `build` | `invalid_argument` | R18, R20 | convention | `pixCode.R20` |
| `pixCode.build.0017` | Empty txid (not null, which becomes ***) | `build` | `invalid_argument` | R20 | convention | `pixCode.R20` |
| `pixCode.build.0018` | Amount with a comma | `build` | `invalid_argument` | R21 | convention | `pixCode.R21` |
| `pixCode.build.0019` | Negative amount | `build` | `invalid_argument` | R21 | convention | `pixCode.R21` |
| `pixCode.build.0020` | Amount with 3 decimal places | `build` | `invalid_argument` | R22 | convention | `pixCode.R22` |
| `pixCode.build.0021` | Amount with a leading zero | `build` | `invalid_argument` | R22 | convention | `pixCode.R22` |
| `pixCode.build.0022` | Amount with 13 digits and no point | `build` | `invalid_argument` | R21 | convention | `pixCode.R21` |
| `pixCode.build.0023` | Empty key | `build` | `invalid_argument` | R33 | convention | `pixCode.R33` |
| `pixCode.build.0024` | Key of 78 characters | `build` | `invalid_argument` | R33, R14 | convention | `pixCode.R33` |
| `pixCode.build.0025` | Key with a space | `build` | `invalid_argument` | R33 | convention | `pixCode.R33` |
| `pixCode.build.0026` | Description of 73 characters | `build` | `invalid_argument` | R15 | convention | `pixCode.R15` |
| `pixCode.build.0027` | Key 9 + description 65: 100 characters in the template, over 99 | `build` | `invalid_argument` | R16 | convention | `pixCode.R16` |
| `pixCode.build.0028` | Numeric key: wrong type | `build` | `invalid_argument` | R34 | convention | `C-NORM-1` |
| `pixCode.build.0029` | Field `ammount`, which `PixCodeInput` does not have | `build` | `invalid_argument` | R34 | convention | `C-OPT-1` |
| `pixCode.getInfo.0021` | Round trip 1: getInfo(build(x)) returns x | `getInfo` | `{pixKey="123e4567-e12b-12d1-a456-426655440000", txid="***", merchantName="Fulano de Tal", merchantCity="BRASILIA"}` | R31, R32 | derived | `pixCode.R31` |
| `pixCode.getInfo.0022` | Round trip 2: getInfo(build(x)) returns x | `getInfo` | `{pixKey="123e4567-e12b-12d1-a456-426655440000", description="Pagamento", amount="10.00", txid="ABC123", merchantName="NOME DO RECEBEDOR", merchantCity="BRASILIA"}` | R31, R32 | derived | `pixCode.R31` |
| `pixCode.getInfo.0023` | Round trip 3: getInfo(build(x)) returns x | `getInfo` | `{pixKey="123456789", description="iiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiii", amount="0", txid="***", merchantName="Fulano de Tal", merchantCity="BRASILIA"}` | R31, R32 | derived | `pixCode.R31` |

## Open points

1. **Character set (R2).** The manuals do not say which characters a field accepts. v2.0.0 removed only the alphanumeric rule. Choice for this version: printable ASCII, because the manual example is ASCII and every reader accepts it. Alternative: UTF-8, with lengths counted in characters and the CRC over the UTF-8 bytes. Decision: DEC-91.
2. **Cap of 512 (R1).** C-NORM-8 says 256. The manual example has 270 characters (p. 13). Proposal: 512 for this domain. Decision: DEC-91.
3. **Static build only.** Recommended. The static code is the shop case (no amount, no txid, reusable). The dynamic code needs a URL and a charge created through the API, which is not in this domain. Decision: DEC-91.
4. **Key in `build` (R33).** `build` checks only length and characters. The format (CPF, CNPJ, phone, e-mail, random key) belongs to `pixKey`, which has no doc yet. Decision: DEC-91.
5. **txid (R18, R20).** `build` accepts only letters and digits, as the manual says (p. 12). Reading accepts any ASCII character from 1 to 25, because the 270-character example (p. 12) has a hyphen in `RP12345678-2019`. v2.11.0 also says 26 to 35 characters for the txid of an API charge (p. 21 and p. 51); we do not apply that here, because it is an API rule. Decision: DEC-91.
6. **Dynamic code without a key (R13).** Page 7 (2.4.2) says a dynamic code must carry a DICT key. The table (p. 15) and the example (p. 28) carry no key. We follow the table and the example: the key is optional when there is a URL.
7. **Composite (IDs 80 to 99) out of scope.** A composite code carries recurrence. The CRCs of the composite examples (p. 35) check out, but `getInfo` does not read the recurrence template.
8. **One Pix template only (R12).** The manual does not say. Recommended: one, for clarity to the payer.
9. **Pix Saque fields (26-03, fss, p. 11) and postal code (61).** Not read as fields; the postal code is only checked for length.
10. **CRC reflection and final XOR (R9).** The manual gives the polynomial and initial value (p. 10, note 10). The reflection and the final XOR come from the CRC name and the printed examples (all match). `dr-a15` also states them, but it is Tier 2.

