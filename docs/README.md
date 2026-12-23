# brasil-interface docs

Starlight site. PT-BR is the root locale, EN is under `/en/`. The function pages are generated from `spec/` by `tools/codegen/langs/docs.py`. Do not edit them by hand. The JSON data in `src/data/generated` is not committed; `make -C docs data` writes it, and the `lint`, `test` and `conformance` targets run that first.

Run the dev server:

```sh
nix develop .#docs -c bash -c 'make -C docs data && cd docs && npm ci && npm run dev'
```

Regenerate the pages after a spec change, from the repo root:

```sh
nix develop .#docs -c python3 -E -s -m tools.codegen.main
```

Build the static site into `docs/dist`:

```sh
nix develop .#docs -c make -C docs ci
```
