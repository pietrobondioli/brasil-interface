# CNAE subclasses (`cnae`)

> Catalog (generated, do not edit): family `tax-and-classification-tables` · `cnae.format` (pending), `cnae.get` (official, read, no contract yet), `cnae.isValid` (official, read, no contract yet), `cnae.parse` (official, read, no contract yet)

> This PT-BR text is the normative one (C-DOC-1). It must carry the same rule ids as `rules.pt-br.md`. This English text is a translation.

## What it is

CNAE (Classificação Nacional de Atividades Econômicas) classifies the economic activity of a company. Its finest level is the subclass, a seven-digit code such as `4929902`, printed `NN.NN-N-NN` in IBGE documents. The IBGE API gives 1,332 subclasses in the archive, and every id has seven digits.

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `ibge-cnae-api` | IBGE, CNAE subclasses (API v2, `cnae/subclasses`) | 1 | fields `id` and `descricao` of each record | read | Read 2026-12-20. The response gives no version and no licence |

Data: licence not stated in the response (DEC-133). Version: not stated by the response. The catalog note says CNAE 2.3, which the archive does not confirm. dataVersion: the fetch date 2026-12-20 (DEC-132).

What the sources do not settle: the CNAE version (the IBGE manual is not read); the subclass display mask (no archived source prints it, DEC-123).

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `cnae.format` | format | `(value: string) -> string` | none | **pending** (DEC-123): no mask source |
| `cnae.parse` | parse | `(value: string) -> string` | none | `invalid_input` |
| `cnae.get` | lookup | `(value: string) -> record or none` | none | none (C-NULL-1) |
| `cnae.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |

A record is `{code, description}`: the seven-digit code and the `descricao` text as served.

## Normalisation

- C-NORM-1, C-NORM-2, C-NORM-4 and C-NORM-7 apply.
- Separators (C-NORM-3): none inside the code (DEC-123). Leading and trailing spaces are trimmed. A masked form is invalid.
- Canonical form: seven ASCII digits, for example `4929902`.
- Display mask: none yet. `format` is pending until a source gives one.

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `cnae.R1` | A subclass code has seven digits. All 1,332 records have a seven-digit id, and no id repeats | parse, get, isValid | `ibge-cnae-api`, field `id` | official | read |
| `cnae.R2` | A code is valid when it is one of the 1,332 subclass ids the API returns on 2026-12-20 (DEC-124) | get, isValid | `ibge-cnae-api`, field `id` | official | read |
| `cnae.R3` | `parse` keeps the seven digits. A masked form is refused (DEC-123) | parse | DEC-123 | convention | n/a |
| `cnae.R4` | `get` returns the id and the `descricao` text as served, without changing case or accents | get | `ibge-cnae-api`, field `descricao` | convention | n/a |

## Edge cases

- `""`: `parse` raises `invalid_input`. `isValid` is `false`.
- `"4929902"`: valid. `get` returns the record with its description (R2).
- `" 4929902 "`: valid after trim.
- `"49.29-9-02"`: `parse` raises `invalid_input` (R3). `isValid` is `false`.
- `"492990"` (six digits): `parse` raises `invalid_input` (R1).
- `"0000000"`: `isValid` is `false` and `get` gives none. It is not a row.
- Full-width digits: invalid (C-NORM-4).

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `4929902` | get | record with `descricao` `TRANSPORTE RODOVIÁRIO COLETIVO DE PASSAGEIROS, SOB REGIME DE FRETAMENTO, INTERMUNICIPAL, INTERESTADUAL E INTERNACIONAL` | R2, R4 | official | `ibge-cnae-api`, id `4929902` |
| `1610204` | get | `descricao` `SERRARIAS SEM DESDOBRAMENTO DE MADEIRA EM BRUTO - RESSERRAGEM` | R2, R4 | official | `ibge-cnae-api`, id `1610204` |
| `4929903` | isValid | true | R2 | official | `ibge-cnae-api`, id `4929903` |
| `49.29-9-02` | parse | `invalid_input` | R3 | derived | masked form refused (DEC-123) |
| `0000000` | isValid | false | R2 | derived | not a row |

## Open points

1. **Version.** The response states none. Confirm the version from the IBGE manual before writing "CNAE 2.3" anywhere (DEC-124 and Source gaps).
2. **Mask.** `format` needs a source that prints `NN.NN-N-NN` (DEC-123).
3. **Label.** The rules are labelled `official` on a judgement that the IBGE service is the issuing body's text (DEC-124). Pietro may want `consensus`.
4. **Licence.** The response states none (DEC-133).
