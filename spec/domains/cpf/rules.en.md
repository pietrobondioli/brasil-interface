# CPF (`cpf`)

> Catalog (generated, do not edit): family `check-digit-documents` · `cpf.format` (consensus, cited), `cpf.generate` (consensus, cited), `cpf.getInfo` (consensus, cited), `cpf.isValid` (consensus, cited), `cpf.parse` (consensus, cited)
>
> PT-BR is normative (C-DOC-1). This file must carry the same rule ids as `rules.pt-br.md`.

## What it is

The CPF (Cadastro de Pessoas Físicas) is the Receita Federal number for a natural person. It has 11 digits: 9 base digits and 2 check digits, shown as `000.000.000-00`. Since Lei 14.534/2023 it is the single identifier of a citizen in public databases, and the new national ID card (CIN) uses it as its number (Decreto 10.977/2022). There is no alphanumeric CPF: the 2026 alphanumeric change is for CNPJ only.

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `lei-14534-2023` | Lei 14.534/2023 | 1 | art. 1 | cited | CPF as single, permanent identifier. Scope only, no check-digit rule |
| `dr-a1` | Secondary research compilation (Dec 2026), A1 CPF/CNPJ | 2 | Section A1, CPF part | read | Algorithm (weights, remainder map), all-same rejection, 9th digit region, 4 worked examples |
| `obmep-cpf` | OBMEP clubes, "A matemática dos CPFs" | 2 | whole page | read | Didactic. Its variant (last 9 digits, weights 10..2) gives the same result because 11 × d ≡ 0 (mod 11) |
| `lei-15321-2025` | Lei 15.321/2025 (LDO 2026) | 1 | art. 163 | read | Masking of CPFs in published data. Display rule only, never a validity source |
| `lean-cpf-model` | Lean model of the CPF check digit | n/a | exhaustive count and Lean witness | read | Machine-checked: some single-digit substitutions pass (R11) |

What the sources do **not** settle: no Receita text we read states the check-digit algorithm or the remainder map (IN RFB 2.172/2024 is cited only through a secondary database, per `dr-a1`). The rule below is the consensus algorithm. The `official` label waits for the Receita text (DEC-61).

Wrong citations, do not re-add: Lei 12.309/2010 (LDO 2011), Lei 14.194/2021 (budget law), Lei 15.321/2025 as a validity source.

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `cpf.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |
| `cpf.format` | format | `(value: string, options?) -> string` | `obfuscate: bool = false` | `invalid_input`, `invalid_argument` (bad option only) |
| `cpf.parse` | parse | `(value: string) -> string` | none | `invalid_input` |
| `cpf.generate` | generate | `(options?) -> string` | `formatted: bool = false` | `invalid_argument` (bad option only) |
| `cpf.getInfo` | inspect | `(value: string) -> record<CpfInfo>` where `CpfInfo = { fiscalRegion: string, states: list<string> }` | none | `invalid_input`, `invalid_check_digit` |

## Normalisation

- C-NORM-1 to C-NORM-4 and C-NORM-7, C-NORM-8 apply.
- Separators (C-NORM-3): `.`, `-`, ASCII space.
- Alphabet: ASCII digits `0`-`9` at every position. No letters.
- Length: exactly 11 after normalisation. No padding: `"191"` is not `00000000191`.
- Canonical form: 11 digits, `52998224725`.
- Display mask: `000.000.000-00`.

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `cpf.R1` | After normalisation the value is exactly 11 ASCII digits | all | `dr-a1` (length); C-NORM-1..8 | consensus | cited |
| `cpf.R2` | Separators are `.`, `-` and space, at any position, any number of times. Any other character makes the value invalid | all | C-NORM-3 | convention | n/a |
| `cpf.R3` | DV1 (position 10): weights 10,9,8,7,6,5,4,3,2 on positions 1-9; s1 = Σ; r1 = s1 mod 11; DV1 = 0 if r1 ∈ {0,1}, else 11 − r1 | isValid, generate, getInfo | `dr-a1` | consensus | cited |
| `cpf.R4` | DV2 (position 11): weights 11,10,9,8,7,6,5,4,3,2 on positions 1-10 (DV1 included); s2 = Σ; r2 = s2 mod 11; DV2 = 0 if r2 ∈ {0,1}, else 11 − r2 | isValid, generate, getInfo | `dr-a1` | consensus | cited |
| `cpf.R5` | A value whose 11 digits are all the same (`00000000000` to `99999999999`) is invalid, even though it passes R3 and R4 | isValid, generate, getInfo | `dr-a1` ("devem ser rejeitadas por inexistirem na base da RFB") | consensus | cited |
| `cpf.R6` | Position 9 is the fiscal region that issued the CPF. It is information only and never makes a CPF invalid. `fiscalRegion` is the digit itself (`0` is the 10th region). `states` lists the UFs of the region only where a source confirms them; digits 5 to 8 give `states: []` (DEC-76) | getInfo | `dr-a1` | consensus | cited |
| `cpf.R7` | `format` returns `ddd.ddd.ddd-dd` from a value that satisfies R1 and R2. It does not check R3-R5 (C-SIG-2) | format | C-SIG-2, `dr-a1` (mask) | consensus | cited |
| `cpf.R8` | `format` with `obfuscate: true` replaces positions 1-3 and 10-11 with `*`: `***.ddd.ddd-**` | format | `lei-15321-2025` art. 163 | official | read |
| `cpf.R9` | `parse` returns the canonical form of a value that satisfies R1 and R2. It does not check R3-R5 | parse | C-SIG-2, C-NORM-6 | convention | n/a |
| `cpf.R10` | `generate` returns a value that satisfies R1, R3, R4 and R5, canonical unless `formatted: true`. The 9 base digits are uniform random. Test data only: a generated CPF can belong to a real person | generate | C-SIG-5 | convention | n/a |
| `cpf.R11` | Known limit: R3 + R4 do not detect every single-digit substitution. A change at position 1 or 6 can leave both check digits valid. All other positions are always caught. Docs, CLI `explain` and the Lean model state this; no proof claims otherwise | docs, Lean | `lean-cpf-model` (exhaustive count, Lean witness) | model | read |

The remainder map for R3 and R4, written in full (no default map is assumed):

| r = s mod 11 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| DV | 0 | 0 | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2 | 1 |

R6 region table (position 9):

| Digit | UFs | Status |
|---|---|---|
| 1 | DF, GO, MS, MT, TO | cited (`dr-a1`) |
| 2 | AC, AM, AP, PA, RO, RR | cited |
| 3 | CE, MA, PI | cited |
| 4 | AL, PB, PE, RN | cited |
| 5 | none returned (`states: []`) | not confirmed: `dr-a1` says only "além das regiões 5–8". Lead, not returned: BA, SE |
| 6 | none returned | not confirmed (as above). Lead: MG |
| 7 | none returned | not confirmed (as above). Lead: ES, RJ |
| 8 | none returned | not confirmed (as above). Lead: SP |
| 9 | PR, SC | cited |
| 0 | RS | cited |

Receita warns against refusing a registration from the 9th digit alone (`dr-a1`), so R6 never feeds `isValid`.

Worked example (`529.982.247-25`):

- R3: 5·10 + 2·9 + 9·8 + 9·7 + 8·6 + 2·5 + 2·4 + 4·3 + 7·2 = 295. r1 = 295 mod 11 = 9. DV1 = 11 − 9 = 2.
- R4: 5·11 + 2·10 + 9·9 + 9·8 + 8·7 + 2·6 + 2·5 + 4·4 + 7·3 + 2·2 = 347. r2 = 347 mod 11 = 6. DV2 = 11 − 6 = 5.
- Check digits `25` match: valid. Position 9 is `7`: region 7, whose UFs no source confirms, so `getInfo` returns `{ fiscalRegion: "7", states: [] }`.

Worked example on the r < 2 branch (`123.456.789-09`, from `dr-a1`): s1 = 210, r1 = 1, DV1 = 0; s2 = 255, r2 = 2, DV2 = 9.

## Edge cases

- `""` and `"   "`: `isValid` false; `format`, `parse` raise `invalid_input` (R1). Convention.
- `"529.982.247-25"`, `"52998224725"`, `" 529.982.247-25 "`, `"529 982 247 25"`, `"529.982247-25"`: all normalise to `52998224725`, valid (R2). Convention.
- `"529/982/247-25"`: `/` is not a CPF separator, so invalid (R2). Convention (DEC-11).
- `"529.982.247-2a"` or any letter: invalid (R1). Lower-case or upper-case makes no difference.
- `"５２９９８２２４７２５"` (fullwidth digits) or Arabic-Indic digits: invalid (C-NORM-4).
- `"5299822472"` (10 digits) or `"529982247250"` (12 digits): invalid (R1). No padding, no truncation.
- `"191"`: invalid. `"00000000191"`: valid (R3, R4). Leading zeros matter (C-NORM-1).
- A number `52998224725` passed to a dynamic-language API: `isValid` false, others `invalid_input` (C-NORM-1, DEC-10).
- `"11111111111"`: passes R3 and R4 (r1 = r2 = 10, so both DVs are 1) and is invalid only by R5. `"00000000000"`: passes R3 and R4 (sums 0), invalid only by R5. Every all-same value passes R3 and R4, which is why R5 exists.
- `"52998224726"`: wrong DV2, invalid (R4). `getInfo` raises `invalid_check_digit`.
- `"12345678900"`: wrong DVs (expected `09`). `format` still returns `123.456.789-00` (R7, shape only); `isValid` false.
- A value longer than 256 characters: `isValid` false without further work (C-NORM-8).
- `format("52998224725", { obfuscate: true })` = `***.982.247-**` (R8).
- `"00000000604"` and `"10000000604"` are both valid (R11, position 1). `"95917961700"` and `"95917061700"` are both valid (R11, position 6).

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `111.444.777-35` | isValid | true | R1-R5 | secondary | `dr-a1` worked example (s1 = 162, s2 = 204) |
| `280.012.389-38` | isValid | true | R1-R5 | secondary | `dr-a1` (s1 = 162, s2 = 201) |
| `145.382.206-20` | isValid | true | R4 (r2 = 0) | secondary | `dr-a1` (s1 = 185, s2 = 220) |
| `123.456.789-09` | isValid | true | R3 (r1 = 1) | secondary | `dr-a1` (s1 = 210, s2 = 255) |
| `529.982.247-25` | isValid | true | R1-R5 | derived | computed above |
| `00000000191` | isValid | true | R1, R3 (r1 = 2), R4 (r2 = 10) | derived | s1 = 2, s2 = 21 |
| `52998224726` | isValid | false | R4 | derived | DV2 must be 5 |
| `12345678900` | isValid | false | R3 | derived | DVs must be 09 |
| `11111111111` | isValid | false | R5 | secondary | `dr-a1` (all-same rule) |
| `00000000000` | isValid | false | R5 | secondary | `dr-a1` |
| `5299822472` | isValid | false | R1 | convention | C-NORM-7 |
| `529/982/247-25` | isValid | false | R2 | convention | C-NORM-3 |
| `52998224725` | format | `529.982.247-25` | R7 | derived | mask |
| `12345678900` | format | `123.456.789-00` | R7 | convention | C-SIG-2 |
| `52998224725` + `obfuscate` | format | `***.982.247-**` | R8 | official | `lei-15321-2025` art. 163 |
| `529.982.247-25` | parse | `52998224725` | R9 | convention | C-NORM-6 |
| `529982247` | parse | error `invalid_input` | R1 | convention | C-NORM-7 |
| n/a | generate | 11 digits, `isValid` true, not all-same | R10 | model | property (oracle) |
| `{formatted: true}` | generate | matches `^\d{3}\.\d{3}\.\d{3}-\d{2}$` and `isValid` true | R10 | model | property |
| `529.982.247-25` | getInfo | `{ fiscalRegion: "7", states: [] }` | R6 | convention | DEC-76 |
| `12345678577` | getInfo | `{ fiscalRegion: "5", states: [] }` | R6 | convention | DEC-76 |
| `12345678909` | getInfo | `{ fiscalRegion: "9", states: ["PR", "SC"] }` | R6 | derived | `dr-a1` |
| `12345678062` | getInfo | `{ fiscalRegion: "0", states: ["RS"] }` | R6 | derived | `dr-a1` |
| `11111111111` | getInfo | error `invalid_input` (all-same is a shape error) | R5 | convention | C-SIG-6 |
| `00000000191` | getInfo | `{ fiscalRegion: "1", states: ["DF", "GO", "MS", "MT", "TO"] }` | R6 | derived | `dr-a1` |
| `52998224726` | getInfo | error `invalid_check_digit` | C-SIG-6 | convention | n/a |
| `00000000604` / `10000000604` | isValid | true / true | R11 | model | `lean-cpf-model` witness |

Round-trip properties (conformance and Lean, C-SIG-3): for every `x` with `parse(x)` ok, `parse(format(x)) == parse(x)` and `isValid(format(x)) == isValid(x)`; `isValid(generate()) == true` for every draw.

## Open points

1. **Receita text.** Open: does a Receita text state the check-digit algorithm and remainder map (DEC-61)? Until then the function is `consensus`. It blocks only the `official` label, not shipping.
2. **R5 by rule or by convention.** Settled as a consensus rule (DEC-19), because `dr-a1` states it. The Lean model encodes R5 as a separate predicate, and the oracle applies it.
3. **R6 digits 5-8** are not in our sources. Settled: `getInfo` returns `states: []` for them (DEC-76). A Receita source for the mapping would fill those rows as a minor spec change.
4. **R11** is a documented limit, per the Lean model. No proof may claim universal single-substitution detection.
5. **`obfuscate`** follows an annual budget law (LDO). If a later LDO changes the pattern, R8 changes as a minor spec version (C-VER-2).
