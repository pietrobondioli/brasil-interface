# Behaviour doc template

Copy this into `spec/domains/<domain>/rules.pt-br.md` and `rules.en.md`. Keep the section order and headings (translated in the PT-BR file: see the right column). Both files carry the same rule ids, examples and tables (C-DOC-3). PT-BR is normative (C-DOC-1).

| EN heading | PT-BR heading |
|---|---|
| What it is | O que é |
| Sources | Fontes |
| Functions | Funções |
| Normalisation | Normalização |
| Rules | Regras |
| Edge cases | Casos de borda |
| Examples | Exemplos |
| Open points | Pontos em aberto |

---

```markdown
# <Domain title> (`<domain>`)

> Provenance: **official | consensus | none** · Source status: **read | report | unconfirmed** · Family: `<family>` · Catalog: `<domain>.<op>`, … · Status: ship | hold (D<n>)

## What it is

Two to four sentences: what the identifier or table is, who issues it, length and layout.

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `<source-id from catalog/sources.json>` | Act, number, date | 1 or 2 | Art. / page / question | read / report / unconfirmed | Dead link, wrong citation, version conflict… |

Name every source the rules below cite, and say what each one does **not** settle. List wrong citations found in Phase 1 so nobody re-adds them.

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `<domain>.isValid` | predicate | `(value: string, options?) -> bool` | `mode` (if D18) | none (returns false) |

## Normalisation

Which C-NORM rules apply and the domain's own data: separator set (C-NORM-3), alphabet per position, case (C-NORM-5), length(s), canonical form, display mask.

## Rules

One row per rule. A rule is one testable statement. Algorithms are written as numbered steps with the exact weights, modulus and the **full remainder map** (no "default" mapping; summary contract impact 3).

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `<domain>.R1` | Canonical form is 11 ASCII digits | all | `C-NORM-6` | convention | n/a |
| `<domain>.R2` | DV1 = … weights [..], r = s mod 11, map {r<2 → 0, else 11 − r} | isValid, generate | `src-id`, p. 4 | consensus | report |

Then, for each algorithmic rule, a short worked example with the intermediate sums.

## Edge cases

Bullet list. Each bullet: input, result, which rule decides it, and whether that is rule or convention. Always cover: empty string, whitespace only, masked, partially masked, wrong separators, letters, lower-case letters, Unicode digits, too short, too long, all-same digits, every special remainder branch, leading zeros.

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `529.982.247-25` | isValid | true | R1-R4 | derived | computed from R2, R3 |

Case source kinds: official, secondary, derived, model, convention (C-PROV-3). Never label a derived vector as official. Never use a vector a source shows to be wrong (for example the CNJ annex examples).

## Open points

What is unverified, what blocks an `official` label, which D-decision applies, and what Pietro must decide.
```
