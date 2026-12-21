# brasil-interface

Brazilian documents and data (CPF, CNPJ, PIS, CNH, título de eleitor, RENAVAM and more) from one spec that cites its sources. TypeScript and Rust are here; eight more languages follow.

v2 is being rebuilt from scratch. The contract lives in [`spec/`](spec/). v1 is kept at tag `legacy-v1`.

## Develop

```sh
nix develop            # every toolchain
make help              # verbs
make pr-ready          # what CI runs, for the units you touched
```
