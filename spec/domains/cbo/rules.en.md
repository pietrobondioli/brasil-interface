# CBO 2002 occupations (`cbo`)

> Catalog (generated, do not edit): family `tax-and-classification-tables` · `cbo.format` (pending), `cbo.get` (hold, DEC-121), `cbo.isValid` (hold, DEC-121), `cbo.parse` (official, read, no contract yet)

> This PT-BR text is the normative one (C-DOC-1). It must carry the same rule ids as `rules.pt-br.md`. This English text is a translation.

## What it is

The CBO 2002 (Classificação Brasileira de Ocupações) gives each occupation a six-digit code. The Ministério do Trabalho e Emprego (MTE) publishes the table. The archived CSV has 2,694 occupations. Every code has six digits and none repeats. The table prints no separator inside the code.

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `mte-cbo-ocupacao` | MTE, CBO 2002 occupations (CSV: CODIGO, TITULO) | 1 | CSV rows (2,694), CODIGO column | read | Fetched 2026-12-22 from the MTE downloads page. latin-1 encoded. The file gives no date or version |
| `mte-cbo` | MTE, CBO downloads page | 1 | page footer | read | Footer: content under Creative Commons Atribuição-SemDerivações 3.0 Não Adaptada (CC BY-ND 3.0). The "última atualização" dates on the page are empty |

Data: licence CC BY-ND 3.0 per the site footer. No derivatives are allowed, so the table is held (DEC-121). Version: CBO 2002, the table's own name. dataVersion: CBO 2002, with the fetch date 2026-12-22, because no publication date is stated (DEC-132).

What the sources do not settle: the display mask (no archived source prints `NNNN-NN`, DEC-122); the legal act that approves CBO 2002 (not read here); and the four-digit family table, which these rules do not use.

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `cbo.format` | format | `(value: string) -> string` | none | **pending** (DEC-122): no mask source |
| `cbo.parse` | parse | `(value: string) -> string` | none | `invalid_input` |
| `cbo.get` | lookup | `(value: string) -> record or none` | none | **hold (DEC-121)**: not shipped until the licence is decided |
| `cbo.isValid` | predicate | `(value: string) -> bool` | none | **hold (DEC-121)**: not shipped until the licence is decided |

## Normalisation

- C-NORM-1, C-NORM-2, C-NORM-4 and C-NORM-7 apply.
- Separators (C-NORM-3): none inside the code (DEC-122). Leading and trailing spaces are trimmed. A hyphen, dot or inner space is invalid.
- Canonical form: six ASCII digits, for example `010105`.
- Display mask: none yet. `format` is pending until a source gives one.

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `cbo.R1` | A CBO 2002 code has six digits. All 2,694 rows of the table have six digits, and none repeats | parse, format | `mte-cbo-ocupacao`, CODIGO column | official | read |
| `cbo.R2` | `parse` accepts the six digits only. A hyphen, a dot or an inner space is invalid (DEC-122) | parse | DEC-122 | convention | n/a |
| `cbo.R3` | A code is valid when it is one of the 2,694 codes of the table (membership). Held with the table (DEC-121) | get, isValid | `mte-cbo-ocupacao`, CODIGO column | official | read |

## Edge cases

- `""` and `"   "`: `parse` raises `invalid_input` (R1).
- `"  010105 "`: valid after trim (C-NORM-3). `parse` gives `010105`.
- `"01010"` (five digits) and `"0101050"` (seven): `parse` raises `invalid_input` (R1).
- `"0101-05"` and `"010 105"`: `parse` raises `invalid_input` (R2).
- Letters or full-width digits: `parse` raises `invalid_input`.
- `"010106"`: not a row of the table (R3). Held, so no answer is given yet.

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `010105` | parse | `010105` | R1, R2 | official | `mte-cbo-ocupacao`, first row (Oficial general da aeronáutica) |
| `01010` | parse | `invalid_input` | R1 | derived | five digits |
| `0101-05` | parse | `invalid_input` | R2 | derived | hyphen refused (DEC-122) |
| `251205` | get | held (DEC-121) | R3 | official | row `251205` is in the table (Economista) |
| `010106` | isValid | held (DEC-121) | R3 | derived | not a row of the table |

## Open points

1. **Mask.** `format` needs a source that prints `NNNN-NN` (DEC-122).
2. **Licence.** The table cannot be bundled until DEC-121 is decided. The site footer says no derivatives.
3. **Date.** The CSV has no date, and the MTE page leaves its update dates empty. The dataVersion is the fetch date until the MTE states one (DEC-132).
4. **Not read.** The MTE PDF books (Livros 1 to 3) and the act that approves CBO 2002.
