# CFOP (`cfop`)

> Catalog (generated, do not edit): family `tax-and-classification-tables` · `cfop.format` (official, read), `cfop.get` (official, read), `cfop.isValid` (official, read), `cfop.parse` (official, read)

> The PT-BR text is normative (C-DOC-1). This text must carry the same rule ids as `rules.pt-br.md`.

## What it is

The CFOP (Código Fiscal de Operações e Prestações, the fiscal code for operations and services) has 4 digits, written as `X.XXX`. It states the nature of an operation or service in invoices and books. The first digit is the group: 1, 2 and 3 are inbound (within the State, from other States and from abroad); 5, 6 and 7 are outbound (to the State, to other States and abroad). The list has no group 4, 8 or 9. The table is Annex II of the Convênio s/nº of 15/12/1970, consolidated by CONFAZ.

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `confaz-cfop-1-6-24` | CFOP, Annex II of the Convênio s/nº of 15/12/1970, consolidated page `cfop_cvsn_1-6.24` | 1 | Annex II (group headings `X.000` and codes); amendment notes: Ajuste SINIEF 03/24 (effective 01.06.24) and Ajuste SINIEF 39/25 (effective 01.02.26) | read | Read from the archived text: 695 distinct codes in 696 rows (`7.667` appears with two wordings). The page has no date. It keeps the history; the last wording of each code counts |
| `confaz-cvsn-1970` | Convênio s/nº of 15/12/1970 (consolidated), art. 5 | 1 | art. 5 | read | Art. 5 says the CFOP is read with the Normas Explicativas. The CFOP table is not in the archived text: it has only the heading and the history of Annex II |

What the sources **do not** settle: the update date of the page, and whether anything changed after Ajuste SINIEF 39/25. The archived page is the source of the table, not the rule that created it.

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `cfop.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |
| `cfop.format` | format | `(value: string) -> string` | none | `invalid_input` |
| `cfop.parse` | parse | `(value: string) -> string` | none | `invalid_input` |
| `cfop.get` | lookup | `(value: string) -> Cfop \| none` | none | none (returns `none`) |

## Normalisation

- C-NORM-1, C-NORM-2, C-NORM-4 and C-NORM-7 apply. C-NORM-5 does not (digits only).
- Separators (C-NORM-3): the dot `.` and the ASCII space, at any position.
- Alphabet: 4 ASCII digits.
- Canonical form: `5102`. Display mask: `5.102`.

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `cfop.R1` | After normalisation, the value has 4 ASCII digits | all | `confaz-cfop-1-6-24` (Annex II, codes `X.XXX`); C-NORM-7 | official | read |
| `cfop.R2` | The separators are the dot and the ASCII space, at any position. Any other character makes the value invalid | all | C-NORM-3 | convention | n/a |
| `cfop.R3` | A value is valid when, after R1 and R2, it is one of the 619 codes of the table, that is a row whose note reads "Classificam-se neste código". The 76 group rows (for example `1.100` and `5.900`, whose note reads "Classificam-se neste grupo") are not codes (DEC-112) | isValid, get | `confaz-cfop-1-6-24` (Annex II, the note under each row) | official | read |
| `cfop.R4` | `get` returns the code's record: `code` in the `X.XXX` form, `description` (the wording in force), `direction` (`inbound` or `outbound`, from the first digit: 1, 2 and 3 come in; 5, 6 and 7 go out) and `destination` (`state`, `otherStates` or `abroad`, from the first digit: 1 and 5 within the State; 2 and 6 other States; 3 and 7 abroad). It returns `none` when R3 does not hold (C-NULL-1) | get | `confaz-cfop-1-6-24` (group headings `1.000`, `2.000`, `3.000`, `5.000`, `6.000`, `7.000`) | official | read |
| `cfop.R5` | When a code has two wordings, the one in force counts. Today this applies to `7.667`: the wording of Ajuste SINIEF 39/25, effective 01.02.26, is "Saída de combustíveis ou lubrificantes a consumidor ou usuário final" | get | `confaz-cfop-1-6-24` (amendment note of `7.667`) | official | read |
| `cfop.R6` | `format` returns `X.XXX` from a value that satisfies R1 and R2. It does not check R3 (C-SIG-2) | format | `confaz-cfop-1-6-24` (display form); C-SIG-2 | official | read |
| `cfop.R7` | `parse` returns the canonical form (4 digits) of a value that satisfies R1 and R2. It does not check R3 (C-SIG-2) | parse | C-NORM-6, C-SIG-2 | convention | n/a |

## Edge cases

- `""` and `"   "`: `isValid` false; `format` and `parse` give `invalid_input` (R1); `get` gives `none`. Convention.
- `"5.102"`, `"5102"` and `" 5 102 "`: valid. All three give the canonical form `5102` (R2).
- `"1.100"`: invalid (R3). It is a group row: "Classificam-se neste grupo as operações para industrialização...". DEC-112.
- `"5.900"`: invalid (R3). Also a group row.
- `"5.949"`: valid. It is a code ("Outra saída de mercadoria ou prestação de serviço não especificada"), even though its note says "neste grupo".
- `"1.255"`: valid (R3). Its code note is on the same line as the title.
- `"4.102"`: invalid. The list has no group 4 (R3).
- `"9.102"`: `parse` gives `9102` (R7), because the form is 4 digits. `isValid` is false, because the table has no group 9 (R3).
- `"5.99"` (3 digits) and `"5.9999"` (5 digits): invalid (R1).
- `"５.１０２"` (full-width digits): invalid (C-NORM-4).
- `"7.667"`: valid. `get` returns the Ajuste SINIEF 39/25 wording (R5).
- A value of more than 256 characters: `isValid` false without further work (C-NORM-8).

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `5.102` | isValid | true | R1 to R3 | official | `confaz-cfop-1-6-24` (code, "Venda de mercadoria adquirida ou recebida de terceiros...") |
| `1.101` | isValid | true | R3 | official | `confaz-cfop-1-6-24` ("Compra para industrialização ou produção rural.") |
| `5.949` | isValid | true | R3 | official | `confaz-cfop-1-6-24` (code, note says "this group") |
| `1.255` | isValid | true | R3 | official | `confaz-cfop-1-6-24` (code, note on the same line) |
| `1.100` | isValid | false | R3 | official | `confaz-cfop-1-6-24` (group) |
| `5.900` | isValid | false | R3 | official | `confaz-cfop-1-6-24` (group) |
| `7.667` | get | "Saída de combustíveis ou lubrificantes a consumidor ou usuário final.", outbound to abroad | R4, R5 | official | `confaz-cfop-1-6-24` (39/25 wording) |
| `5102` | isValid | true | R2, R3 | derived | canonical form of `5.102` |
| `5102` | format | `5.102` | R6 | official | `confaz-cfop-1-6-24` (display form) |
| `4.102` | isValid | false | R1, R3 | derived | no group 4 |
| `5.99` | isValid | false | R1 | derived | 3 digits |
| `9.102` | parse | `9102` | R7 | derived | parse checks only the 4-digit form. The table does not apply (open point 2) |

Round-trip properties (C-SIG-3): for every `x` where `parse(x)` succeeds, `parse(format(x)) == parse(x)` and `isValid(format(x)) == isValid(x)`.

## Open points

1. **Groups** (DEC-112). The table has 76 group rows, such as `1.000`, `1.100` and `5.900`, which the note itself calls groups. The recommendation is that `isValid` and `get` treat them as not valid. The alternative is to accept all 695 rows. The decision changes the result for 76 values.
2. **First digit and form** (R7). `parse` checks only the form (4 digits), not the group. So `9102` becomes `9.102` in `format` without error, and `isValid` refuses it. If the decision is to refuse it already in `parse`, the rule changes to `invalid_input`.
3. **Date of the table.** The page has no date. Amendments after 39/25 have not been checked. Next step: see whether a 2026 amendment came after 01.02.26.
4. **Changes outside the page.** The descriptions count as shown in the archived page. If a rule changed a description and the page does not show it, that change does not count.
