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
| `{"error": {"kind": "invalid_input", "function": "cpf.format", "message": "...", "rule": null, "field": null}}` | The library raised **its own** error type (C-ERR-4). All five are read from the public fields of the error object, never made up by the adapter. The runner compares `kind`, `function` and `rule` with the case (DEC-338), never `message`. `field` is `null` when the error does not say; an `invalid_argument` always names its `field`. A `rate_limited` error also has `retryAfter`, in seconds, when the reply gave one |
| `{"refused": "<text>"}` | The adapter cannot send the request, so the library did not answer it: an argument that the language cannot hold ("not representable: ..."), or more arguments than the function takes. The program goes on with the next line. A failure when a case applies to the language |
| `{"crash": "<text>"}` | Anything else escaped: another exception type, a panic, an unknown `fn`. Always a failure (C-ERR-6) |

Rules for the adapter (the only per-language code besides the library):

- Map `fn` to the native call through the generated registry. Convert JSON args and options with the canonical types (`string`, `bool`, `enum<...>` to the language's enum).
- Check the options before reading the value (C-SIG-12). A null option value, or `"options": null`, means not given (C-OPT-2).
- Split the input at the newline (U+000A) only: U+2028 can be part of a value, and U+000D can stand between two values (the runner puts one in every request). A number with a whole value is that whole number (`2.0` is 2), held at the ends of the int range (DEC-336).
- An argument that is not text, where the language takes only text, is `refused`, unless an option or another argument is wrong: that error comes first (C-SIG-12). An integer argument that is not a whole number breaks the argument's own rule.
- More positional arguments than the function takes are `refused`, in every language.
- Never catch broad exceptions into `error`. Only the library error type becomes `error`; everything else is `crash`.
- An option value the type system cannot represent (an unknown enum string in a typed-enum language) cannot be sent. Such cases carry the tag `bad-option-value`; a language lists it in `na_tags` (below) instead of faking it.
- A case whose answer is about a text argument that is not text (tag `dynamic-only`, C-NORM-1) is sent only to dynamic languages.
- The tag `library-resend` marks a case that counts the connections of one call. Java lists it: `java.net.http` sends a GET once more on its own when the server closes the connection without a reply, and has no switch for it. Its own unit tests count our retries.

- An `apis` adapter gets `timeout` in seconds and converts it to the language's own type (C-NET-2).

Each package has `conformance.json`:

```json
{"eval": ["node", "dist/eval.js"], "package": "core", "na_tags": ["bad-option-value"]}
```

`package` is `core` (the default) or `apis`. The runner sends each package its own domains.

`eval` is the argv run from the package directory. `"oracle": true` marks a program that is not a library (Lean): its errors have only `kind` and `function`. `na_tags` lists case tags the language cannot express; those cases count as `n/a`, never as skips of a function. A function passes only when all its applicable cases pass.

## Network cases

A case with a `fixture` replays recorded exchanges, and nothing here ever calls a live service. The runner starts `tools/replay/server.py`, sets the option `baseUrl` to `<server>/<case id>/<domain>/<fixture>` (with a final `/` when the case's own `baseUrl` has one), calls the function, then reads `<server>/_check/<case id>/<domain>/<fixture>`: an empty body means the client made exactly the recorded requests. A package's own tests can do the same by running the server as a script.

`tools/replay/cases/<domain>.json` has the cases no recording can show: 429 with each `Retry-After` form, dropped connections, timeouts, and bodies of the wrong shape. They run next to the spec cases, in every language.
