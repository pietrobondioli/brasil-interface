# brasil-interface docs

Starlight site. PT-BR is the root locale, EN is under `/en/`. The function pages are generated from `spec/` by `tools/codegen/langs/docs.py`. Do not edit them by hand.

Run the dev server:

```sh
nix develop .#docs -c bash -c 'cd docs && npm ci && npm run dev'
```

Regenerate the pages after a spec change, from the repo root:

```sh
nix develop .#docs -c python3 -E -s -m tools.codegen.main
```

Build the static site into `docs/dist`:

```sh
nix develop .#docs -c make -C docs ci
```
