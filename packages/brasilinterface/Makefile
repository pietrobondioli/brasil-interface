# Unit go (github.com/pietrobondioli/brasil-interface/packages/brasilinterface). From the repo root:
#   nix develop .#go -c make ci UNIT=go
.DEFAULT_GOAL := help
SHELL := bash
.SHELLFLAGS := -euo pipefail -c

ROOT := $(abspath ../..)

help: ## List targets
	@grep -hE '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-14s %s\n", $$1, $$2}'

generate: ## Regenerate the eval registry and pins (tools/codegen/langs/go.py)
	python3 -I $(ROOT)/tools/codegen/main.py

fmt: ## gofumpt check: fails and lists the files when any is unformatted (writes nothing)
	@out="$$(gofumpt -l .)"; if [ -n "$$out" ]; then echo "$$out"; exit 1; fi

lint: ## go vet, then golangci-lint (default linters, gosec, revive)
	go vet ./...
	golangci-lint run ./...

test: ## Native unit tests with the race detector
	go test -race ./...

conformance: ## Shared runner (every case), then fresh-oracle fuzz
	python3 -I $(ROOT)/tools/conformance/run.py $(CURDIR)
	python3 -I $(ROOT)/tools/conformance/fuzz.py $(CURDIR) --n 10000

ci: fmt lint test conformance ## Everything CI runs for this unit

.PHONY: help generate fmt lint test conformance ci
