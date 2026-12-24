# brasili

Command line and MCP server for Brazilian documents, municipalities, holidays, amounts in words, Pix codes, boletos and public APIs.

```sh
npm install -g @brasil-interface/brasili
brasili cpf is-valid 724.245.617-70
npx @brasil-interface/brasili mcp
```

npm installs the binary for your system from one of the `@brasil-interface/brasili-<os>-<cpu>` packages; nothing is downloaded by an install script. Builds: Linux x64 and arm64, macOS arm64 and x64, Windows x64. Docs: https://brasil-interface.com.br/cli/
