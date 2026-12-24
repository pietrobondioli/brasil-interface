# brasili

Command line and MCP server for Brazilian documents, municipalities, holidays, amounts in words, Pix codes, boletos and public APIs.

Install: https://brasil-interface.com.br/en/cli/ (install scripts, Homebrew, npm, WinGet, .deb, .rpm, Cargo, Nix). Until the first release (`rust-cli-v1.0.0`), only `cargo install --git https://github.com/brasil-interface/brasil-interface brasili` and `nix run github:brasil-interface/brasil-interface#brasili` work.

```sh
brasili cpf is-valid 172.868.097-25
brasili municipality get-code-by-name "São Paulo" SP
brasili ibge list-states --json
brasili explain cnpj 12.ABC.345/01DE-35
brasili mcp
```

`--json` prints `{"returns": ...}`, or on a failure `{"error": {"kind", "function", "message", "rule"}}`. `rule` is the spec rule id that failed (`cpf.R3`). A request the CLI refuses before the library runs gets `C-OPT-1` (an undeclared key), `C-OPT-2` (an option of the wrong value or type) or `C-NORM-1` (an argument that is not text). A bad record field is `pixCode.R34`.

`brasili explain <domain> <value> [uf]` shows how the check digits are calculated: the characters, their values and weights, the sum, the remainder, any exception and the digit expected, each step with its spec rule id. `ie` and `rg` also take the state (`brasili explain ie 110.042.490.114 SP`). `vin` is explained in `strict` mode, and the output says so: `isValid` is permissive by default. `--json` gives the same facts. It exits 0 for a valid value, 1 for a wrong check digit (still with every step) or a value of the wrong form, and 2 for a domain with no check digit, with the list of those that have one. MCP clients call it as the op `explain` of the tool `inspect`.

`-` as the first argument reads one value per line from stdin. With `--column <name>`, it reads a CSV with a header line instead and uses that column; `--separator ';'` sets another separator (default `,`).

`brasili data list` names the bundled data tables. `brasili data export <table> --format csv|json` prints one table with its provenance: CSV on stdout and the provenance on stderr, or one JSON object. `data export` covers the 18 tables that have a file in `spec/data` (the names `data list` prints). A closed pipe, as in `| head`, ends the command quietly with exit 0.

`brasili mcp` serves the tools over stdio. The `api_call` tool, which makes network requests, is offered only with `--allow-network`.
