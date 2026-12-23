## Scope and catalog

| # | Decision | Rejected alternative | Why |
|---|---|---|---|
| DEC-2 | `bankAccount.isValid`, `certidao.isValid` and `registroProfissional.isValid` are on hold | Ship as consensus from v1 or brazilian-utils code | No source states a rule. CNAB layouts are per bank. For `certidao`, the CNJ act (Provimento 149/2023, art. 330, read) gives the CNM structure and names the check-digit algorithm (ISO 7064 MOD 97-10), but the ISO text is not read, so `certidao.isValid` stays on hold. Professional councils publish no check digit. Code from other libraries is not a source |
