## Pending decisions (the docs apply the recommendation until decided)

| # | Recommendation the docs apply | Alternative | Why |
|---|---|---|---|
| DEC-91 | `pixCode`: `build` makes static codes only; parsing takes static and dynamic. Fields are printable ASCII (accents refused). The cap is 512 characters, not 256 (C-NORM-8; the manual's example has 270). `build` checks the key's length (1 to 77) and characters only. A name over 25 or a city over 15 characters is `invalid_argument`, never truncated. `build` takes a txid of letters and digits or `***`. One Pix template per code. A dynamic code may omit the key when it has a URL. Composite codes (IDs 80 to 99) are out | UTF-8 fields; truncation; a key format check through `pixKey` | The manuals do not name a character set; the key format belongs to `pixKey`, which has no doc yet. The manual contradicts itself on the dynamic key (§2.4.2 vs p. 15 and p. 28) |
