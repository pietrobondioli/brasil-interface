# brasili

Command line and MCP server for Brazilian documents, municipalities, holidays, amounts in words, Pix codes, boletos and public APIs.

Install: https://brasil-interface.com.br/en/cli/ (install scripts, Homebrew, npm, WinGet, .deb, .rpm, Cargo, Nix). Until the first release (`rust-cli-v1.0.0`), only `cargo install --git https://github.com/brasil-interface/brasil-interface brasili` and `nix run github:brasil-interface/brasil-interface#brasili` work.

```sh
brasili cpf is-valid 529.982.247-25
brasili municipality get-code-by-name "São Paulo" SP
brasili ibge list-states --json
brasili mcp
```

`-` as the first argument reads one value per line from stdin. With `--column <name>`, it reads a CSV with a header line instead and uses that column; `--separator ';'` sets another separator (default `,`).

`brasili data list` names the bundled data tables. `brasili data export <table> --format csv|json` prints one table with its provenance: CSV on stdout and the provenance on stderr, or one JSON object.

`brasili mcp` serves the tools over stdio. The `api_call` tool, which makes network requests, is offered only with `--allow-network`.
