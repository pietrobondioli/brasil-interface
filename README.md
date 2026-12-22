![brasil-interface cover: Brazilian documents and data, the same in 10 languages. A grid of cream diamonds on green.](docs/public/brand/cover.png)

# brasil-interface

Brazilian documents and data (CPF, CNPJ, PIS, CNH, título de eleitor, RENAVAM and more) in 10 languages, from one spec that cites its sources.

v2 is being rebuilt from scratch. The contract lives in [`spec/`](spec/). v1 is kept at tag `legacy-v1`.

## Develop

```sh
nix develop            # every toolchain
make help              # verbs
make pr-ready          # what CI runs, for the units you touched
```
