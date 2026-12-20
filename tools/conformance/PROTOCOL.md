# Eval protocol

Every language package ships one eval program. The shared runner (`run.py`) and the fuzzer (`fuzz.py`) talk to it; so do the Lean oracle (`oracle eval`) and the contract interpreter (`tools/contract/eval.py`). One request per line on stdin, one response per line on stdout, in order, UTF-8 JSON.

Request:

```json
{"fn": "cpf.format", "args": ["52998224725"], "options": {"obfuscate": true}}
```

Response, exactly one key besides nothing else:

| Key | When |
|---|---|
| `{"returns": <json>}` | The function returned. Records use the spec's lowerCamel field names; "no result" is `null`; Go `(T, false)` and Rust `None` become `null` |
| `{"error": {"kind": "invalid_input", "function": "cpf.format"}}` | The library raised **its own** error type (C-ERR-4). `kind` and `function` come from the error object, not from the adapter |
| `{"crash": "<text>"}` | Anything else escaped: another exception type, a panic, an unknown `fn`. Always a failure (C-ERR-6) |

Rules for the adapter (the only per-language code besides the library):

- Map `fn` to the native call through the generated registry. Convert JSON args and options with the canonical types (`string`, `bool`, `enum<...>` to the language's enum).
- Never catch broad exceptions into `error`. Only the library error type becomes `error`; everything else is `crash`.
- An option value the type system cannot represent (an unknown enum string in a typed-enum language) cannot be sent. Such cases carry the tag `bad-option-value`; a language lists it in `na_tags` (below) instead of faking it.
- Numbers as identifier args (tag `dynamic-only`, C-NORM-1) are sent only to dynamic languages.

Each package has `conformance.json`:

```json
{"eval": ["node", "dist/eval.js"], "na_tags": ["bad-option-value"]}
```

`eval` is the argv run from the package directory. `na_tags` lists case tags the language cannot express; those cases count as `n/a`, never as skips of a function. A function passes only when all its applicable cases pass.
