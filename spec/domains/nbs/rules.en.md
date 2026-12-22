# NBS services (`nbs`)

> Catalog (generated, do not edit): family `tax-and-classification-tables` · `nbs.format` (official, read, no contract yet), `nbs.get` (official, read, no contract yet), `nbs.isValid` (official, read, no contract yet), `nbs.parse` (official, read, no contract yet)

> This PT-BR text is the normative one (C-DOC-1). It must carry the same rule ids as `rules.pt-br.md`. This English text is a translation.

## What it is

The NBS (Nomenclatura Brasileira de Serviços, Intangíveis e Outras Operações que Produzam Variações no Patrimônio) classifies services. Version 2.0 codes have nine digits, printed `N.NNNN.NN.NN`. Anexo I of Portaria Conjunta RFB/SCS 2.000/2018 gives 920 codes, each with a title. The leaf codes are the codes; the heading rows above them are not.

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `nbs-anexo-i-2.0` | MDIC copy of Anexo I, NBS 2.0 | 1 | p. 5: how a code is formed (items a to f); the code rows | read | Read 2026-12-22 (68 pages; text by pdftotext). The page footers cite Portaria Conjunta RFB/SCS 1.429/2018 |
| `rfb-scs-2000-2018` | Portaria Conjunta RFB/SCS 2.000, 18/12/2018 | 1 | the whole act | cited | Not read: the Receita norms site answered HTTP 403. The annex copy is `nbs-anexo-i-2.0` |
| `mdic-nbs` | MDIC NBS page | 1 | the "Versão 2.0" text; the footer | read | Names 2.0 as the current version. The code panel is a Power BI report, not read |
| `lc-214-2025` | LC 214/2025 | 1 | the text citing the NBS act | read | Cites "Portaria Conjunta RFB/SECEX nº 2.000, de 18 de dezembro de 2018". Its annexes print 84 NBS codes, all present in Anexo I |

Data: the MDIC footer gives CC BY-ND 3.0 for the site. The annex is a legal act and no licence is claimed for it (DEC-133). Version: NBS 2.0 (DEC-126). dataVersion: 2018-12-18, the date of the act (DEC-132). The publication date was not read.

What the sources do not settle: the DOU text of Portaria 2.000/2018, and whether the annex copy is the text it put in force (the footers cite 1.429); the act's name (LC 214 writes SECEX, MDIC writes SCS); NEBS (Anexo II), which is out of scope (DEC-126).

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `nbs.format` | format | `(value: string) -> string` | none | `invalid_input` |
| `nbs.parse` | parse | `(value: string) -> string` | none | `invalid_input` |
| `nbs.get` | lookup | `(value: string) -> record or none` | none | none (C-NULL-1) |
| `nbs.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |

A record is `{code, title}`: the nine-digit canonical code and the title as printed.

## Normalisation

- C-NORM-1, C-NORM-2, C-NORM-4 and C-NORM-7 apply.
- Separators (C-NORM-3): the dot, at any position, and the ASCII space (DEC-11, DEC-127).
- Canonical form (C-NORM-6): nine ASCII digits, the first of them `1`, for example `101011100`.
- Display mask (`format`): `N.NNNN.NN.NN`, as Anexo I prints it.

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `nbs.R1` | An NBS 2.0 code has nine digits. The first is `1`, the service digit. Then the chapter (2 digits), the position (2), the first-level subposition (1), the second-level subposition (1), the item (1) and the subitem (1). Printed `N.NNNN.NN.NN` | all | `nbs-anexo-i-2.0`, p. 5 (items a to f) | official | read |
| `nbs.R2` | A code is valid when it is one of the 920 leaf codes of Anexo I. Heading rows, such as `1.0101.2`, are not codes (DEC-127) | isValid, get | `nbs-anexo-i-2.0`, code rows | official | read |
| `nbs.R3` | `get` returns the code and the title printed on its row. A title that runs over more than one line is joined | get | `nbs-anexo-i-2.0`, code rows | convention | n/a |
| `nbs.R4` | `format` returns the mask of R1. `parse` returns the nine digits. A value that is not nine digits after normalisation, or whose first digit is not `1`, is invalid input | format, parse | R1, C-SIG-2 | convention | n/a |

## Edge cases

- `"1.0101.11.00"`: valid. `get` gives `Serviços de construção de edificações residenciais de um e dois pavimentos`.
- `"101011100"`: valid. No dots needed.
- `"1.0101.2"`: `isValid` is `false`. A heading row, not a code (R2).
- `"2.0101.11.00"`: `parse` raises `invalid_input` (the first digit must be 1, R4). `isValid` is `false`.
- `"1.0101.11"` (eight digits): `parse` raises `invalid_input` (R4).
- `"1.0101.99.00"`: `isValid` is `false`. Not a row of Anexo I.
- Letters or full-width digits: invalid.

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `1.0101.11.00` | get | title `Serviços de construção de edificações residenciais de um e dois pavimentos` | R2, R3 | official | `nbs-anexo-i-2.0`, code row |
| `101011100` | format | `1.0101.11.00` | R1, R4 | derived | canonical form to mask |
| `1.0101.2` | isValid | false | R2 | derived | heading row |
| `2.0101.11.00` | parse | `invalid_input` | R4 | derived | first digit is not 1 |
| `1.0101.99.00` | isValid | false | R2 | derived | not a row of Anexo I |

## Open points

1. **Act.** The DOU text of Portaria 2.000/2018 is not read. The annex footers cite 1.429. Confirm that Anexo I is the text 2.000 put in force, and try the browser step for the Receita site (DEC-126).
2. **Name.** LC 214 writes "RFB/SECEX" and MDIC writes "RFB / SCS". The act's own text settles it.
3. **Scope.** NEBS (Anexo II) and the Power BI panel are out of scope.
4. **Notes.** The section and chapter notes bind classification, not validity. The functions do not classify, so they are not used here.
