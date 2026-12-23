# brasili

Command line and MCP server for Brazilian documents, municipalities, holidays, amounts in words, Pix codes, boletos and public APIs.

Install: https://brasil-interface.com.br/en/cli/ (install scripts, Homebrew, npm, WinGet, .deb, .rpm, Cargo, Nix). Until the first release (`rust-cli-v1.0.0`), only `cargo install --git https://github.com/brasil-interface/brasil-interface brasili` and `nix run github:brasil-interface/brasil-interface#brasili` work.

```sh
brasili cpf is-valid 529.982.247-25
brasili municipality get-code-by-name "São Paulo" SP
brasili ibge list-states --json
brasili explain cnpj 12.ABC.345/01DE-35
brasili mcp
```

`brasili explain <domain> <value>` shows how the check digits are calculated: the characters, their values and weights, the sum, the remainder, any exception and the digit expected, each step with its spec rule id. `ie` and `rg` also take the state (`brasili explain ie 110.042.490.114 SP`). `vin` is explained in `strict` mode, and the output says so: `isValid` is permissive by default. `--json` gives the same facts. It exits 0 for a valid value, 1 for a wrong check digit (still with every step) or a value of the wrong form, and 2 for a domain with no check digit, with the list of those that have one. MCP clients call it as the op `explain` of the tool `inspect`.

`-` as the first argument reads one value per line from stdin. `brasili mcp` serves the tools over stdio. The `api_call` tool, which makes network requests, is offered only with `--allow-network`.
