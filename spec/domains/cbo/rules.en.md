# CBO 2002 occupations (`cbo`)

> Catalog (generated, do not edit): family `tax-and-classification-tables` · `cbo.format` (official, read), `cbo.get` (official, read), `cbo.isValid` (official, read), `cbo.parse` (official, read)

> This PT-BR text is the normative one (C-DOC-1). It must carry the same rule ids as `rules.pt-br.md`. This English text is a translation.

## What it is

CBO 2002 (Classificação Brasileira de Ocupações) gives each occupation a six-digit code. The Ministry of Labour and Employment (MTE) publishes the table, printed `NNNN-NN` (`6125-10`). The archived CSV has 2,694 occupations. Every code has six digits and none repeats.

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `mte-cbo-lista` | MTE, CBO 2002 title report (PDF, 428 pages, dated 22/06/2023) | 1 | the `CBO 2002` column | read | Read 2026-12-22. Prints the codes as `NNNN-NN` and the date "Data: 22/06/2023" (dataVersion). Has the same 2,694 codes as the CSV |
| `mte-cbo-ocupacao` | MTE, CBO 2002 occupations (CSV: CODIGO, TITULO) | 1 | CSV rows (2,694), column CODIGO | read | Fetched 2026-12-22 from the MTE downloads page. Latin-1 encoding. The file gives no date or version. Its code set equals that of `mte-cbo-lista` |
| `mte-cbo` | MTE, CBO downloads page | 1 | page footer | read | Footer: "Todo o conteúdo deste site está publicado sob a licença Creative Commons Atribuição-SemDerivações 3.0 Não Adaptada" (CC BY-ND 3.0). The page's "last updated" dates are empty |
| `cc-by-nd-3.0` | Creative Commons Attribution-NoDerivs 3.0 Unported, legal code | 1 | sections 1, 3, 4 | read | Read 2026-12-22. Analysis below |
| `lei-9610-1998` | Lei 9.610/1998, art. 8 | 1 | items IV and V | read | Read 2026-12-22 on the Planalto page. Analysis below |

Data: the full table, unchanged and with credit, in `spec/data/cbo.json` (DEC-121). Licence: CC BY-ND 3.0 per the site footer (analysis below). Credit and notice in `spec/data/cbo.NOTICE.md` and NOTICE. Version: CBO 2002, the table's own name. dataVersion: 2023-06-22, the date printed as "Data: 22/06/2023" on the first page of `mte-cbo-lista`, because the CSV has no date (DEC-132).

What the sources do not settle: the act that approves CBO 2002, not read; whether the licence reaches beyond our reading (DEC-121); and MTE books 2 and 3, which these rules do not use.

## Licence (analysis for DEC-121)

This is a reading of the text, not a legal opinion. The decision to ship the table is Pietro's (2026-12-22, DEC-121).

1. **What the footer says.** "Todo o conteúdo deste site está publicado sob a licença Creative Commons Atribuição-SemDerivações 3.0 Não Adaptada" ("All content of this site is published under the Creative Commons Attribution-NoDerivatives 3.0 licence"). The CSV is on a page of that site (`cbo2002-ocupacao.csv`, in the downloads list). On its face the footer covers the CSV. The page does not name the file, and the CSV carries no licence notice of its own (its header is `CODIGO;TITULO`).
2. **Copy and distribute with credit, unchanged.** On our reading, allowed. Section 3 grants the right to reproduce and distribute the work. Section 4 requires: a copy of the licence or its URI "with every copy of the Work You Distribute"; keeping intact "all notices that refer to this License"; and section 4(b) requires the name of the original author or of the named "Attribution Parties", "if supplied", and the title, "if supplied". The URI is required "to the extent reasonably practicable", and only "if any" that the licensor specifies, unless it does not refer to the copyright notice or licensing information. The credit may be given "in any reasonable manner". Section 4(b) also forbids implying sponsorship or endorsement by the MTE.
3. **Change only the format (CSV to another format, same content).** Section 3, last paragraph: "The above rights include the right to make such modifications as are technically necessary to exercise the rights in other media and formats." A format conversion that changes no row of content appears to fit that sentence. This is not certain: section 1 defines an Adaptation as a work based on the Work that includes "any other form in which the Work may be recast, transformed, or adapted including in any form recognizably derived from the original". Changing the order, the columns or the schema, or adding fields, is probably an adaptation, and we do not read section 3 as granting that right.
4. **Whole table inside a software package.** Section 1 does not treat as an Adaptation a "Collection", in which "the Work is included in its entirety in unmodified form along with one or more other contributions". A package with code and data may fit, but the text does not say so; this is the weakest reading.
5. **Alternative basis, not yet read.** Lei 9.610/1998, art. 8, IV, excludes from protection "os textos de ... leis, decretos, regulamentos, decisões judiciais e demais atos oficiais" (texts of laws, decrees, regulations, court decisions and other official acts). Art. 8, V, excludes "informações de uso comum tais como calendários, agendas, cadastros ou legendas" (common-use information such as calendars, agendas, registers or legends). Whether the table falls under IV (official act) or V (common-use information) depends on the act that approves CBO 2002, which is not read. This is not decided here, and it needs Pietro's view.

Conclusion, on our reading: a complete, unchanged copy with credit and the notice is allowed by the licence. A format conversion with no change of content is probably allowed by section 3. Any other change falls outside the licence, on our reading of sections 1 and 3. `cbo.get` and `cbo.isValid` ship the full table, unchanged, with credit (DEC-121).

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `cbo.format` | format | `(value: string) -> string` | none | `invalid_input` |
| `cbo.parse` | parse | `(value: string) -> string` | none | `invalid_input` |
| `cbo.get` | lookup | `(value: string) -> record or none` | none | none (C-NULL-1) |
| `cbo.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |

A record is `{code, title}`: the six-digit code and the title as printed.

## Normalisation

- C-NORM-1, C-NORM-2, C-NORM-3, C-NORM-4 and C-NORM-7 apply.
- Separators (C-NORM-3): the hyphen only in the printed form `NNNN-NN` (DEC-122). A space is a separator at any position (DEC-11). A dot, or any other symbol, is invalid.
- Canonical form: six ASCII digits, for example `010105`.
- Display mask (`format`): `NNNN-NN`, as the MTE prints it, for example `0101-05`.

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `cbo.R1` | A CBO 2002 code has six digits. All 2,694 rows of the table have six digits, and none repeats | parse, format | `mte-cbo-ocupacao`, column CODIGO; `mte-cbo-lista` | official | read |
| `cbo.R2` | `parse` accepts the six digits or the printed form `NNNN-NN`, and returns the six digits. A hyphen outside the printed place, a dot, or any other symbol, is invalid (DEC-122). Spaces are separators at any position (C-NORM-3) | parse | `mte-cbo-lista`, column `CBO 2002` | official | read |
| `cbo.R3` | A code is valid when it is one of the 2,694 codes of the table (membership). `get` returns the record of that code; otherwise `none` | get, isValid | `mte-cbo-ocupacao`, column CODIGO | official | read |
| `cbo.R4` | `format` returns `NNNN-NN` for six digits. It does not check the table (C-SIG-2) | format | `mte-cbo-lista`, column `CBO 2002` (example `6125-10`) | official | read |
| `cbo.R5` | `get` and `isValid` read the value as `parse` does (R1 and R2). A value that `parse` refuses gives `none` from `get` and `false` from `isValid`, with no error (C-NULL-1, C-SIG-1) | get, isValid | C-NULL-1, C-SIG-1 | convention | n/a |
| `cbo.R6` | When more than one rule fails, the first in this order gives the rule: cap and type of the value (C-NORM-8, R1); a symbol, that is a character that is neither a letter nor a digit and not a separator (R2); a letter, a digit outside ASCII, or a wrong length (R1) | parse, format, get, isValid | C-NORM-8, C-SIG-12 | convention | n/a |

## Edge cases

- `""` and `"   "`: `parse` raises `invalid_input` (R1).
- `"  010105 "`: valid once the spaces are removed (C-NORM-3). `parse` returns `010105`.
- `"0101-05"`: `parse` returns `010105` (R2).
- `"01010"` (five digits) and `"0101050"` (seven): `parse` and `format` raise `invalid_input` (R1).
- `"010 105"`: `parse` returns `010105` (C-NORM-3).
- Letters or full-width digits: `parse` raises `invalid_input`.
- `"010106"`: not a row of the table (R3). `isValid` gives `false`, and `get` gives `none`.

## Examples

| Input | Function | Result | Rules | Source type of the case | Source |
|---|---|---|---|---|---|
| `010105` | parse | `010105` | R1, R2 | official | `mte-cbo-ocupacao`, first row (Oficial general da aeronáutica) |
| `010105` | format | `0101-05` | R4 | official | `mte-cbo-lista`, printed form |
| `0101-05` | parse | `010105` | R2 | official | `mte-cbo-lista`, printed form |
| `01010` | parse | `invalid_input` | R1 | derived | five digits |
| `010 105` | parse | `010105` | R2, C-NORM-3 | derived | space is a separator |
| `251205` | get | `{code: 251205, title: Economista}` | R3 | official | `mte-cbo-ocupacao`, row 251205 |
| `010106` | isValid | `false` | R3 | derived | not a row of the table |

Distribution: every package that bundles `spec/data/cbo.json` must ship `spec/data/cbo.NOTICE.md` and the NOTICE credit line with it (CC BY-ND 3.0, section 4(a) and 4(b)). Done condition of the task that builds the CBO packages: ship the credit file with the table and check that it is there. No package bundles the table yet.

## Open points

1. **Licence.** Decided by Pietro on 2026-12-22: the full table ships unchanged, with credit (DEC-121). The reading is ours, not settled law. Whether Lei 9.610, art. 8, IV or V applies depends on the act that approves CBO 2002, which is not read.
2. **Date.** The CSV has no date. dataVersion is 2023-06-22, the date printed on the report of the list (`mte-cbo-lista`, first page). The MTE page's update dates are empty (DEC-132).
3. **Not read.** MTE books 2 and 3 in PDF, and the act that approves CBO 2002.
