# Docs unit: Starlight site. From the repo root: nix develop .#docs -c make ci UNIT=docs
SHELL := bash
.SHELLFLAGS := -euo pipefail -c

fmt:
	@echo ok

lint:
	@echo ok

test:
	python3 -I test_pages.py

conformance:
	npm run build

ci:
	npm ci
	$(MAKE) fmt lint test conformance

.PHONY: fmt lint test conformance ci
