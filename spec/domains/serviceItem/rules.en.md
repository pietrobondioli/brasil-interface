# Service list items (`serviceItem`)

> Catalog (generated, do not edit): family `tax-and-classification-tables` · `serviceItem.get` (official, read), `serviceItem.isValid` (official, read)

> This PT-BR text is the normative one (C-DOC-1). It must carry the same rule ids as `rules.pt-br.md`. This English text is a translation.

## What it is

The service item (item da lista de serviços) is the code of a service in the list annexed to LC 116/2003, on which the municipal tax ISS is charged. The list has 40 items and 205 distinct subitems (213 rows; 8 subitems appear twice, DEC-130). Five of them are vetoed and have no wording: they are left out, so 200 codes are valid (DEC-230). Each subitem is written `N.NN`, for example `1.01` (Análise e desenvolvimento de sistemas).

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `lc-116-2003` | Lei Complementar 116/2003, lista anexa (Planalto consolidated text) | 1 | the list: subitems `N.NN`, items 1 to 40 | read | Read 2026-12-20. Eight subitems are printed twice, with the 2003 wording and the LC 157/2016 wording (1.03, 1.04, 7.16, 11.02, 13.05, 14.05, 16.01, 25.02). The 205 distinct codes make 213 rows. The later wording is in force (DEC-130). The text says it does not replace the DOU text |
| `lc-214-2025` | LC 214/2025 | 1 | art. 508 (amends LC 116); the whole text searched for list references | read | No reference to a list item or subitem (DEC-131) |

Table: `data.serviceItem`, in `spec/data/serviceItem.json` (200 rows; DEC-231). Built and checked by `spec/tools/service_item_data.py`; the 13 rows out (8 earlier wordings, 5 vetoed) are listed in `spec/data/serviceItem.changes.md`.

Data: a legal act; no licence is claimed for it (DEC-133). Version: LC 116/2003 with the LC 157/2016 wording, as Planalto consolidates it. dataVersion: 2003-08-01, the DOU publication date the archived text states ("publicado no DOU de 1º.8.2003", DEC-132).

What the sources do not settle: the DOU text (the Planalto page is not the DOU); any later law that changes the list after the 2026-12-20 snapshot.

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `serviceItem.get` | lookup | `(value: string) -> record or none` | none | none (C-NULL-1) |
| `serviceItem.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |

A record is `{code, description}`: the subitem code and its wording in force.

## Normalisation

- C-NORM-1, C-NORM-2, C-NORM-3 and C-NORM-8 apply.
- Separators (C-NORM-3): the ASCII space at any position (DEC-11). The dot is part of the code.
- Canonical form: the printed form `N.NN`. The item has no leading zero (1 to 40), then a dot, then a two-digit subitem (DEC-130).
- Display mask: none. There is no `format`.

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `serviceItem.R1` | A subitem code is `N.NN`: the item from 1 to 40 with no leading zero, a dot, and a two-digit subitem | get, isValid | `lc-116-2003`, lista anexa | official | read |
| `serviceItem.R2` | A code is valid when it is one of the 200 subitems with a wording printed in the lista anexa. The 5 vetoed ones are not codes (DEC-230, DEC-131) | isValid | `lc-116-2003`, lista anexa; `lc-214-2025` | official | read |
| `serviceItem.R3` | `get` returns the subitem with its wording in force: the LC 157/2016 wording where the text prints both (DEC-130, DEC-232) | get | `lc-116-2003`, lista anexa (items 1.03, 1.04 and others) | official | read |

## Edge cases

- `"1.01"`: valid.
- `"01.01"`: `isValid` is `false` (leading zero, DEC-130). `get` gives none.
- `"1.1"`: `isValid` is `false`.
- `"41.01"`: `isValid` is `false`. There is no item 41.
- `"3.01"`: `isValid` is `false`. A vetoed subitem, with no wording (DEC-230).
- `"40.01"`: valid, `Obras de arte sob encomenda.`
- `"1.03"`: valid. `get` returns the LC 157/2016 wording: `Processamento, armazenamento ou hospedagem de dados, textos, imagens, vídeos, páginas eletrônicas, aplicativos e sistemas de informação, entre outros formatos, e congêneres.`
- `" 1.02 "`: valid after trim.
- `"1. 02"`: valid, as `"1.02"` (C-NORM-3).

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `1.01` | get | `Análise e desenvolvimento de sistemas.` | R1, R3 | official | `lc-116-2003`, lista anexa |
| `1.03` | get | the LC 157/2016 wording (see the edge case above) | R3 | official | `lc-116-2003`, lista anexa |
| `01.01` | isValid | false | R1 | derived | leading zero |
| `41.01` | isValid | false | R2 | derived | item 41 does not exist |

## Open points

1. **DOU text.** The Planalto consolidation was not compared with the DOU text of LC 116/2003 (see Source gaps).
2. **Later laws.** A later law may change the list. The snapshot date is 2026-12-20.
3. **Notes.** The rules read the codes and wording. The notes that place some services (for example the ISS place of supply) are not read.
