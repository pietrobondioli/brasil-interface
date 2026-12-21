# Unit go (github.com/pietrobondioli/brasil-interface/packages/go/brasilinterface). From the repo root:
#   nix develop .#go -c make ci UNIT=go
.DEFAULT_GOAL := help
SHELL := bash
.SHELLFLAGS := -euo pipefail -c

ROOT := $(abspath ../../..)

help: ## List targets
	@grep -hE '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-14s %s\n", $$1, $$2}'

generate: ## Regenerate the eval registry and pins (tools/codegen/langs/go.py)
	cd $(ROOT) && python3 -E -s -m tools.codegen.main

fmt: ## gofumpt check: fails and lists the files when any is unformatted (writes nothing)
	@out="$$(gofumpt -l .)"; if [ -n "$$out" ]; then echo "$$out"; exit 1; fi

lint: ## go vet, then golangci-lint (.golangci.yml: standard set plus revive, gocritic, gosec, wrapcheck, testpackage and more)
	go vet ./...
	golangci-lint run ./...

test: ## Native unit tests with the race detector; fails below 100% statement coverage of every package, generated code included
	mkdir -p coverage
	go test -race -count=1 -coverpkg=./... -coverprofile=coverage/go.out ./...
	@total=$$(go tool cover -func=coverage/go.out | awk '/^total:/ {print $$NF}' | tr -d '%'); \
	awk -v t="$$total" 'BEGIN { exit (t + 0 >= 100.0) ? 0 : 1 }' || { echo "statement coverage $$total% is below 100.0%"; exit 1; }

mutation: ## gremlins mutation score, run once, over the coverage of every package's tests: writes mutation.json as {killed, total}; exits 0 when mutants survive
	mkdir -p coverage
	go run github.com/go-gremlins/gremlins/cmd/gremlins@v0.9.2 unleash --silent --cross-package --coverpkg ./... -o coverage/gremlins.json
	jq '{killed: (.mutants_killed + .mutants_timed_out + .mutants_run_timed_out), total: (.mutants_total - .mutants_not_viable)}' coverage/gremlins.json > mutation.json
	@cat mutation.json

conformance: ## Shared runner (every case), then fresh-oracle fuzz
	cd $(ROOT) && python3 -E -s -m tools.conformance.run $(CURDIR)
	cd $(ROOT) && python3 -E -s -m tools.conformance.fuzz $(CURDIR) --n 10000

apis: ## The apis module's own ci (packages/go/brasilinterface-apis)
	$(MAKE) -C ../brasilinterface-apis ci

ci: fmt lint test conformance apis ## Everything CI runs for this unit

.PHONY: help generate fmt lint test mutation conformance apis ci
