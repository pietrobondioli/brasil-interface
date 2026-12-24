# NBS services (`nbs`)

> Catalog (generated, do not edit): family `tax-and-classification-tables` · `nbs.format` (official, read), `nbs.get` (official, read), `nbs.isValid` (official, read), `nbs.parse` (official, read)

> This PT-BR text is the normative one (C-DOC-1). It must carry the same rule ids as `rules.pt-br.md`. This English text is a translation.

## What it is

The NBS (Nomenclatura Brasileira de Serviços, Intangíveis e Outras Operações que Produzam Variações no Patrimônio) classifies services. Version 2.0 codes have nine digits, printed `N.NNNN.NN.NN`. Both copies of Anexo I of Portaria Conjunta RFB/SCS 2.000/2018 give 920 codes, each with a title. This doc accepts 915: the 7 disputed codes are left out (open point 1). The leaf codes are the codes; the heading rows above them are not.

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `nbs-anexo-i-2.0` | MDIC copy of Anexo I, NBS 2.0 | 1 | p. 5: how a code is formed (items a to f); the code rows | read | Read 2026-12-22 (68 pages; text by pdftotext). The page footers cite Portaria Conjunta RFB/SCS 1.429/2018 |
| `rfb-scs-2000-2018` | Portaria Conjunta RFB/SCS 2.000, 18/12/2018 | 1 | arts. 1 and 2 | read | Read on the Receita norms page (print `rfb-scs-2000-2018`). Art. 1: Annexes I and II replace those of Portaria 1.429/2018, which approved 2.0. The DOU text is not read |
| `rfb-scs-2000-2018-anexo-i` | Anexo I of 2.000/2018, Receita copy | 1 | the codes | read | Read 2026-12-22 (920 codes; text by pdftotext). Differs from `nbs-anexo-i-2.0` in 4 codes (2 on each side) and 3 titles (open point 1) |
| `portaria-me-413-2019` | Portaria ME 413/2019 (DOU 21/08/2019) | 1 | arts. 10 and 11 | read | Art. 10: until the procedure in arts. 5 and 8 is followed, version 2.0 applies, the one in Annexes I and II of 2.000/2018. Art. 11 II: revokes Portaria Conjunta RFB/SCS 1.429/2018 |
| `mdic-nbs` | MDIC NBS page | 1 | the link list for the current version | read | Says "As versões atuais da NBS e das NEBS podem ser obtidas na página eletrônica abaixo" (lines 826-828). The link is Portaria Conjunta RFB / SCS nº 2000, de 18 de dezembro de 2018. The archived text has no "2.0" text and no code panel |
| `lc-214-2025` | LC 214/2025 | 1 | the text citing the NBS act | read | Cites "Portaria Conjunta RFB/SECEX nº 2.000, de 18 de dezembro de 2018". Its annexes print 84 NBS codes, all present in Anexo I |

Table: `data.nbs`, in `spec/data/nbs.json` (915 rows; DEC-231). Built and checked by `spec/tools/nbs_data.py`; the 7 rows out are listed in `spec/data/nbs.changes.md`.

Data: the MDIC footer says all site content is CC BY-ND 3.0 (`mdic-nbs`, line 1440). The annex is an official act: Lei 9.610/1998, art. 8, IV, excludes from copyright the texts of laws, decrees and other official acts (`lei-9610-1998`; DEC-133). Version: NBS 2.0 (DEC-126). dataVersion: 2018-12-20, the DOU publication date the archived text states (DEC-132).

What the sources do not settle: which of the two Anexo I texts is in force for the 7 disputed codes (open point 1); the DOU text of Portaria 2.000/2018, which was not reached; NEBS (Anexo II), which is out of scope (DEC-126).

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `nbs.format` | format | `(value: string) -> string` | none | `invalid_input` |
| `nbs.parse` | parse | `(value: string) -> string` | none | `invalid_input` |
| `nbs.get` | lookup | `(value: string) -> record or none` | none | none (C-NULL-1) |
| `nbs.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |

A record is `{code, title}`: the nine-digit canonical code and the title as printed.

## Normalisation

- C-NORM-1, C-NORM-2, C-NORM-3, C-NORM-4, C-NORM-7 and C-NORM-8 apply.
- Separators (C-NORM-3): the dot, at any position, and the ASCII space (DEC-11, DEC-127).
- Canonical form (C-NORM-6): nine ASCII digits, the first of them `1`, for example `101011100`.
- Display mask (`format`): `N.NNNN.NN.NN`, as Anexo I prints it.

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `nbs.R1` | An NBS 2.0 code has nine digits. The first is `1`, the service digit. Then the chapter (2 digits), the position (2), the first-level subposition (1), the second-level subposition (1), the item (1) and the subitem (1). Printed `N.NNNN.NN.NN` | all | `nbs-anexo-i-2.0`, p. 5 (items a to f) | official | read |
| `nbs.R2` | A code is valid when it is one of the 915 leaf codes that both copies of Anexo I give with the same code and title. The 7 disputed codes (open point 1) are invalid. Heading rows, such as `1.0101.2`, are not codes (DEC-126, DEC-127) | isValid, get | `nbs-anexo-i-2.0`, `rfb-scs-2000-2018-anexo-i`, code rows | official | read |
| `nbs.R3` | `get` returns the nine-digit code and the title printed on its row. A title that runs over more than one line, or over a page, is joined; a hyphen printed at the end of a line stays (DEC-232) | get | `nbs-anexo-i-2.0`, code rows | convention | n/a |
| `nbs.R4` | `format` returns the mask of R1. `parse` returns the nine digits. A value that is not nine digits after normalisation, or whose first digit is not `1`, is invalid input by R1 (C-SIG-2) | format, parse | R1, C-SIG-2 | convention | n/a |

## Edge cases

- `"1.0101.11.00"`: valid. `get` gives `Serviços de construção de edificações residenciais de um e dois pavimentos`.
- `"101011100"`: valid. No dots needed.
- `"1.0101.2"`: `isValid` is `false`. A heading row, not a code (R2).
- `"2.0101.11.00"`: `parse` raises `invalid_input` (the first digit must be 1, R1). `isValid` is `false`.
- `"1.0101.11"` (eight digits): `parse` raises `invalid_input` (R1).
- `"1.0101.99.00"`: `isValid` is `false`. Not a row of Anexo I.
- `"1.0402.11.10"`: `isValid` is `false` (R2). A disputed code: the Receita copy prints it, the MDIC copy does not (open point 1). `format` still returns `1.0402.11.10`, because it is the syntactic form (R1).
- Letters or full-width digits: invalid.

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `1.0101.11.00` | get | title `Serviços de construção de edificações residenciais de um e dois pavimentos` | R2, R3 | official | `nbs-anexo-i-2.0`, code row |
| `101011100` | format | `1.0101.11.00` | R1, R4 | derived | canonical form to mask |
| `1.0101.2` | isValid | false | R2 | derived | heading row |
| `2.0101.11.00` | parse | `invalid_input` | R1 | derived | first digit is not 1 |
| `1.0101.99.00` | isValid | false | R2 | derived | not a row of Anexo I |
| `1.0402.11.10` | isValid | false | R2 | derived | disputed between the two copies (open point 1) |

## Open points

1. **Which Anexo I is in force.** There are two copies: the Receita copy, which the act's page offers (`rfb-scs-2000-2018-anexo-i`), and the MDIC copy (`nbs-anexo-i-2.0`). Each has 920 codes. The codes differ in two pairs: `1.0402.11.10` and `1.0402.11.90` only in the Receita copy; `1.0402.11.11` and `1.0402.11.19` only in the MDIC copy. Three shared codes have different titles: `1.0501.24.22` (ferroviário in the Receita copy, rodoviário in the MDIC copy), `1.0505.10.00` (operador or motorista), and `1.1404.49.00` ("de análise e de exames" or "análise e exames"). The 7 are left out of the table (R2). The DOU text of Portaria 2.000/2018 is not archived. Choosing one copy needs Pietro's decision or a reading of the DOU.
2. **Name.** LC 214 writes "RFB/SECEX". The act's text writes "RFB / SCS"; the act settles it.
3. **Scope.** NEBS (Anexo II) is out of scope.
4. **Chapter notes.** The notes around 1.2407 and 1.2508 were not compared between the copies. No function uses chapter headings or notes (R2).
5. **Notes.** The section and chapter notes bind classification, not validity. The functions do not classify, so they are not used here.
