# Docs unit: Starlight site. From the repo root: nix develop .#docs -c make ci UNIT=docs
SHELL := bash
.SHELLFLAGS := -euo pipefail -c

data: ## Site data from spec/ (src/data/generated, not committed)
	cd .. && python3 -E -s -m tools.codegen.site_data

lint: data ## astro check (types and content schema, strictest tsconfig)
	@test -x node_modules/.bin/astro || { echo "docs lint: docs/node_modules/.bin/astro is missing. Install it from the repo root: nix develop .#docs -c npm --prefix docs ci"; exit 1; }
	./node_modules/.bin/astro check

test: data
	cd .. && python3 -E -s -m docs.test_pages

conformance: data ## Build the site; starlight-links-validator fails it on any broken internal link
	npm run build

ci:
	npm ci
	$(MAKE) lint test conformance

.PHONY: data lint test conformance ci
