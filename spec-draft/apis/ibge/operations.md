# IBGE localidades: operations (proposal)

Status: **proposal** for the missing `spec/apis/ibge/` (design §5.5). Nothing here is normative until the spec has it. The Rust client in `packages/rust/apis` follows this note.

Catalog ids (`spec/catalog/catalog.json`, DEC-52): `ibge.listStates`, `ibge.listRegions`, `ibge.listMunicipalities`, `ibge.getMunicipality`. `ibge.getCnae` is not in this slice.

## Operations and URLs

Base: `https://servicodados.ibge.gov.br/api/v1/localidades`. All calls are GET, keyless.

| Op | Arguments | URL suffix | Result |
|---|---|---|---|
| `ibge.listStates` | none | `/estados` | `State[]` (27) |
| `ibge.listRegions` | none | `/regioes` | `Region[]` (5) |
| `ibge.listMunicipalities` | `uf` | `/estados/{UF}/municipios` | `Municipality[]` (empty list allowed) |
| `ibge.getMunicipality` | `code` | `/municipios/{code}` | `Municipality` or none |

Argument rules (proposed):

- `uf`: trimmed, then two ASCII letters, case-insensitive (C-NORM-9). Must be one of the 27 siglas, else `invalid_argument` (field `uf`). No request is sent.
- `code`: trimmed, exactly 7 ASCII digits, else `invalid_argument` (field `code`). No request is sent. This check is needed for correctness, see finding 2.

## Record shapes (proposal)

JSON names are lowerCamel (C-NAME-5). The IBGE source field is in brackets.

```
Region       { id: int, code: string, name: string }                 [id, sigla, nome]
State        { id: int, code: string, name: string, region: Region } [id, sigla, nome, regiao]
Municipality { id: string (7 digits), name: string, uf: string }     [id, nome, microrregiao.mesorregiao.UF.sigla]
```

Notes:

- `Region.code` is the sigla: `N`, `NE`, `SE`, `S`, `CO`.
- `State.code` is the UF sigla: `SP`.
- `Municipality.id` is a string because the spec says identifiers are strings (C-NORM-1). The IBGE id is an integer with 7 digits.
- `Municipality.uf` comes from the nested `UF` object of the response, so `listMunicipalities` and `getMunicipality` give the same record.

## Behaviour (what the live API does, and the mapping)

Checked against the live API when the fixtures were recorded (2026-12-20).

| Case | Live response | Mapping |
|---|---|---|
| Known code, `municipios/3550308` | 200, object | `Municipality` |
| Well-formed unknown code, `municipios/9999999` | 200, `[]` | none (C-NULL-1) |
| Malformed code, `municipios/abc` | 200, `[]` | not sent: `invalid_argument` |
| Unknown path, `estados/SP/foo` | 404, empty body, no content-type | `not_found` |
| Server error | 5xx | `upstream` (502, 503, 504 are retried twice, backoff 250 ms then 500 ms) |
| Rate limit | 429 with `Retry-After` | `rate_limited`, `retry_after` from the header (seconds) |
| Body that does not match the shape | any | `upstream` |
| UF not one of the 27 (`estados/XX/municipios`) | 200, `[]` | not sent: `invalid_argument` |

Unknown UFs also return 200 `[]` from the live API. Without the local UF check an unknown UF would look like a valid state with no cities.

## Fixtures

Directory: `spec-draft/apis/ibge/fixtures/`. Recorder: `tools/replay/record.py`. Replay server: `tools/replay/server.py`.

Each fixture has `path`, `status`, `headers`, `body` and `source`.

- `source: "recorded"` (5 files): real responses from the live API. Bodies are stored as parsed JSON, so whitespace differs from the wire format. The content is the same.
- `source: "synthetic"` (4 files): the live API does not give these statuses on these paths. They are written by hand. The 404 copies the live shape for an unknown path. Files: `municipios_1100015_404`, `estados_MG_municipios_500`, `estados_AM_municipios_503`, `estados_PA_municipios_429`.

## Findings for the spec

1. **Missing contract.** `spec/apis/ibge/` does not exist, and the spec gives no record shape or argument rule for these ops. The shapes above are the proposal.
2. **Network ops and malformed keys.** C-NULL-1 and the lookup row of the conventions table say a malformed key is `invalid_input`, but they only cover `lookup` ops. The client raises `invalid_argument` for a malformed code. The spec should say what a network op raises for a malformed argument.
3. **Missing error kind (C-ERR-2).** C-NORM-9 says an unknown UF is `invalid_argument`, but the C-ERR-2 kind set for `apis` has no `invalid_argument`. Proposed change: add `invalid_argument` to the C-ERR-2 list.
4. **"No result" is not a 404 for IBGE.** The live API answers an unknown code with 200 `[]`. The contract for `getMunicipality` must say that `[]` maps to none, and that a malformed code must be rejected before the request, because the API gives the same `[]`.
5. **Rust error shape.** C-ERR-4 says Rust is an `enum Error` with one variant per kind. The `apis` client uses a struct `ApiError { kind, function, message, field, retry_after }`, because the brief asks for a `kind` field. The core helper and the CLI should use the same shape. The spec should pick one.
6. **Retry-After.** C-NET-3 says "honour Retry-After" but does not say which forms count. The client reads only the seconds form and leaves `retry_after` empty for an HTTP date.
7. **UF list.** The spec has no table of the 27 UF siglas. The client hard-codes them. Proposed: a UF table in the spec, so the list has one source.
