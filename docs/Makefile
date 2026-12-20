# Docs unit: Starlight site. From the repo root: nix develop .#docs -c make ci UNIT=docs
SHELL := bash
.SHELLFLAGS := -euo pipefail -c

fmt:
	@echo ok

lint: ## astro check (types and content schema, strictest tsconfig)
	npx astro check

test:
	cd .. && python3 -E -s -m docs.test_pages

conformance: ## Build the site; starlight-links-validator fails it on any broken internal link
	npm run build

ci:
	npm ci
	$(MAKE) fmt lint test conformance

.PHONY: fmt lint test conformance ci
