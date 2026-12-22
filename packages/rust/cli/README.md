# brasili

Command line and MCP server for Brazilian documents, municipalities, holidays, amounts in words, Pix codes, boletos and public APIs.

Not published yet: `brasili` is not on crates.io. Until the first release, install it from the repository with `cargo install --git https://github.com/pietrobondioli/brasil-interface brasili`.

```sh
brasili cpf is-valid 529.982.247-25
brasili municipality get-code-by-name "São Paulo" SP
brasili ibge list-states --json
brasili mcp
```

`-` as the first argument reads one value per line from stdin. `brasili mcp` serves the tools over stdio. The `api_call` tool, which makes network requests, is offered only with `--allow-network`.
