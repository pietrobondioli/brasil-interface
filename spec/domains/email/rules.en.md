# E-mail (`email`)

> Provenance: **consensus** · Source status: **read** · Family: `contact` · Catalog: `email.isValid` · Status: ship (D9)
>
> PT-BR is normative (C-DOC-1). This file must carry the same rule ids as `rules.pt-br.md`.

## What it is

An e-mail address as a text string: a local part, one `@`, and a domain. No government issues or defines e-mail addresses, so there is no official rule. We ship the WHATWG "valid e-mail address" definition (D9), which is the syntax HTML uses for `<input type="email">`. The check is syntax only. It does not test that the domain exists or that the mailbox does.

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `whatwg-html-email` | WHATWG HTML Living Standard, "valid e-mail address" | 2 | `https://html.spec.whatwg.org/multipage/input.html#valid-e-mail-address`, fetched 2026-12-20 | read | The only source for the rules below. Not a government source. The definition is an ABNF grammar plus a regular expression. We read it through a fetch that summarises the page, so the regular expression must be checked against the page before freeze (Open point 1). The page sets no overall length limit. The 63-character label limit is cited to RFC 1034 section 3.5 in the grammar comment. |
| `ietf-rfc5322` (proposed id) | IETF RFC 5322, sections 3.2.3 and 3.4.1 | 2 | `https://www.rfc-editor.org/rfc/rfc5322` | not used | Fetched by the Phase 1 shard on 2026-05-19 (`sources-4.md` row 54). Not used by any rule: D9 picks WHATWG. Its `addr-spec` grammar is wider (quoted strings, comments, folding). Not in `sources.json`. |

What the sources do **not** settle: a total length limit (RFC 5321 gives 64 characters for the local part and 254 for the address; we did not read RFC 5321), IDN and Unicode addresses (Open point 3), and whether a dot can start, end or repeat in the local part (WHATWG says yes; RFC 5322 says no).

Source status conflict: the catalog says `sourceStatus: read` for `email.isValid`. `sources.json` says `report` for `whatwg-html-email`. We now have a read (2026-12-20). `sources.json` should be updated (not done here).

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `email.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |

## Normalisation

- C-NORM-2 (trim) applies first (R1).
- C-NORM-3 does not apply: there is no separator set. Spaces and other characters make the value invalid.
- Case: the source defines no case rule. The regular expression accepts both cases (C-NORM-5, R7). No lower-casing.
- Length: no padding. C-NORM-8 cap of 256 characters (R2).
- Canonical form: none. The function returns true or false only. No `format` or `parse` exists for this domain.

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `email.R1` | The value is trimmed (C-NORM-2) before any other check. WHATWG's own input-field cleaning also strips leading and trailing ASCII whitespace, but that is not part of the validity definition | isValid | C-NORM-2 | convention | n/a |
| `email.R2` | A raw value longer than 256 characters is `false`, without further work | isValid | C-NORM-8 | convention | n/a |
| `email.R3` | The value is valid when it matches the WHATWG `email` production: one `@`, a local part of one or more characters from `atext` or `.`, and a domain of one or more labels joined by `.`. Regular expression as in the source: `^[a-zA-Z0-9.!#$%&'*+/=?^_`{\|}~-]+@[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)*$` | isValid | `whatwg-html-email`, "valid e-mail address" | consensus | read |
| `email.R4` | Each domain label is 1 to 63 characters: ASCII letters, digits and hyphens, not starting or ending with a hyphen | isValid | `whatwg-html-email` (grammar; 63 from RFC 1034 section 3.5 as cited there) | consensus | read |
| `email.R5` | A domain may be a single label (`a@b`, `user@localhost`) or all digits (`user@192.168.0.1`). There is no check of the top-level domain | isValid | `whatwg-html-email` (no TLD rule) | consensus | read |
| `email.R6` | Dots are allowed anywhere in the local part: first, last or repeated (`.a@example.com`, `a..b@example.com`). This follows the WHATWG grammar `1*( atext / "." )`. RFC 5322 forbids it (Open point 2) | isValid | `whatwg-html-email` (grammar) | consensus | read |
| `email.R7` | Letter case is not significant. Nothing is lower-cased, and `USER@EXAMPLE.COM` is valid | isValid | `whatwg-html-email` (regular expression accepts both cases); C-NORM-5 (source has no case rule) | convention | n/a |
| `email.R8` | Only ASCII characters are accepted. Non-ASCII letters in the local part or the domain make the value invalid. Punycode labels (`xn--...`) pass, as ASCII. The WHATWG prose says the character set is Unicode, but its regular expression is ASCII only. We follow the expression (Open point 3) | isValid | `whatwg-html-email` (regular expression) | consensus | read |
| `email.R9` | No quoted local parts, no bracketed IP literals, no spaces, no second `@`. The grammar and expression enforce this | isValid | `whatwg-html-email` | consensus | read |
| `email.R10` | `email.isValid` takes no options and has no `mode` | isValid | D9 (no government rule); D18 lists no e-mail mode | convention | n/a |
| `email.R11` | A non-string or empty value is `false` | isValid | C-SIG-1 | convention | n/a |
| `email.R12` | The check is syntax only. It does not query DNS, MX records or mailboxes | isValid | D9 | convention | n/a |

Algorithm (R1-R9, in order): trim (R1); if longer than 256 characters, false (R2); if the value does not contain exactly one `@`, false (R9); check the local part against the `atext` and dot set (R3, R6); check each domain label (R4, R5, R8); true if every check passes; otherwise false.

## Edge cases

- `""` and `"   "`: `false` (R11, R1). Convention.
- `"pietro@example.com"`: `true`. Ordinary address.
- `"a@b"`: `true`. One-label domain (R5). Surprising for users, but it is what the definition says.
- `"user@192.168.0.1"`: `true` (R5). The expression does not separate IP addresses from names.
- `"user@localhost"`: `true` (R5).
- `".a@example.com"`, `"a.@example.com"`, `"a..b@example.com"`: `true` (R6). RFC 5322 would reject them.
- `"user@-example.com"`, `"user@example-.com"`: `false` (R4).
- `"user@exa_mple.com"`: `false` (underscore is not in a label, R3).
- `"user name@example.com"`, `"user@ex ample.com"`: `false` (R9).
- `"\"a b\"@example.com"`: `false`, because quoted local parts are not allowed (R9).
- `"user@@example.com"`, `"a@b@c"`: `false` (R9).
- `"user@example.com."`: `false`. The trailing dot leaves an empty label.
- `"usuário@exemplo.com.br"`: `false` (R8). `"user@exemplo.com.br"`: `true`.
- `"USER@EXAMPLE.COM"`: `true` (R7).
- `"user@"` + 63 `a` + `".com"`: `true`. The same with 64 `a`: `false` (R4).
- 100 `a` in the local part: `true`. WHATWG sets no local-part limit. RFC 5321's 64 is not applied (Open point 4).
- `"user@example.com "` (trailing space): `true` after the trim (R1). Without the trim it is `false`.
- A value longer than 256 characters: `false` (R2).

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `pietro@example.com` | isValid | true | R3 | derived | computed from R3 |
| `a@b` | isValid | true | R3, R5 | derived | computed from R3, R5 |
| `a..b@example.com` | isValid | true | R6 | derived | computed from R6 |
| `.a@example.com` | isValid | true | R6 | derived | computed from R6 |
| `user@192.168.0.1` | isValid | true | R5 | derived | computed from R5 |
| `USER@EXAMPLE.COM` | isValid | true | R7 | derived | computed from R7 |
| `user@exemplo.com.br` | isValid | true | R3 | derived | computed from R3 |
| `user@-example.com` | isValid | false | R4 | derived | label starts with a hyphen |
| `user@example-.com` | isValid | false | R4 | derived | label ends with a hyphen |
| `user@exa_mple.com` | isValid | false | R3 | derived | underscore not allowed |
| `user name@example.com` | isValid | false | R9 | derived | space |
| `"a b"@example.com` | isValid | false | R9 | derived | quoted local part |
| `user@@example.com` | isValid | false | R9 | derived | two `@` |
| `usuário@exemplo.com.br` | isValid | false | R8 | derived | non-ASCII letter |
| `user@` + 63 `a` + `.com` | isValid | true | R4 | derived | label of 63 characters |
| `user@` + 64 `a` + `.com` | isValid | false | R4 | derived | label of 64 characters |
| `user@example.com ` (trailing space) | isValid | true | R1 | convention | trim before the check (C-NORM-2) |
| `""` | isValid | false | R11 | convention | C-SIG-1 |
| 257 characters | isValid | false | R2 | convention | C-NORM-8 |

All derived results were checked with a Python run of the R3 expression on 33 values (none mismatched). The script is `/tmp/p2build/email_check.py` (outside the repo).

## Open points

1. **Regular expression to re-check.** The R3 expression came from a fetch that summarises the page. Before freeze, compare it character by character with the page in the WHATWG spec. Also update `sources.json` (`whatwg-html-email` status `read`, date 2026-12-20). Pietro: confirm WHATWG as the product rule (D9).
2. **Dots in the local part (R6).** WHATWG allows `.a`, `a.` and `a..b`. RFC 5322 does not. Pietro: keep WHATWG (as D9 says), or reject leading, trailing and repeated dots. Keeping it means `isValid` says yes to some addresses that mail servers refuse.
3. **Unicode and IDN (R8).** WHATWG's prose says the character set is Unicode, but its expression is ASCII. Current behaviour: ASCII only. Options: keep it; accept IDN domains as `xn--` punycode (already true); accept non-ASCII local parts (SMTPUTF8). None of these is sourced beyond the expression. Pietro: decide.
4. **Length limits.** Not applied: RFC 5321's 64 (local part) and 254 (address). We did not read RFC 5321. The only limits are the 63-character label (R4) and the 256-character cap (R2, C-NORM-8). Pietro: keep, or add 64 and 254 with an RFC 5321 read.
5. **Trim (R1).** Convention under C-NORM-2. Confirm.
6. **Contrast with the Pix e-mail key (not this function).** The Phase 1 deep research (`deep-research.txt` line 468, Tier 2, citing br-validators) gives the Pix e-mail key as lower case with a maximum of 77 characters. That is the `pixKey` domain. `email.isValid` does not apply it: it does not lower-case, and it has no 77-character cap. The `pixKey` doc must decide.
7. **IETF RFC 5322.** Not used, and not in `sources.json`. Proposed id `ietf-rfc5322` (sources-4 row 54), recorded as "not used".
