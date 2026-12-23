# Unit go (github.com/brasil-interface/brasil-interface/packages/go/brasilinterface). From the repo root:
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
	@# Counts statements, because the percentage `go tool cover` prints is rounded. A block repeats once per package.
	@awk 'NR > 1 { size[$$1] = $$2; if ($$3 > 0) hit[$$1] = 1 } \
	END { for (b in size) { all += size[b]; if (b in hit) seen += size[b] }; \
	printf "statement coverage %d/%d\n", seen, all; exit (all == 0 || seen != all) }' coverage/go.out

mutation: ## gremlins mutation score, run once: writes mutation.json as {killed, total}; exits 0 when mutants survive
	mkdir -p coverage
	go tool -modfile=../brasilinterface/gremlins.mod gremlins unleash --silent --cross-package --test-memory-limit 2G -o coverage/gremlins.json $(if $(DIFF_BASE),--diff "$(DIFF_BASE)" || [ $$? = 20 ])
	[ -n "$(DIFF_BASE)" ] || jq '{killed: (.mutants_killed + .mutants_timed_out + .mutants_run_timed_out), total: (.mutants_total - .mutants_not_viable)}' coverage/gremlins.json > mutation.json
	@[ -n "$(DIFF_BASE)" ] || cat mutation.json

conformance: ## Shared runner (every case). The fuzz is of core: the network functions have no oracle
	cd $(ROOT) && python3 -E -s -m tools.conformance.run $(CURDIR)

ci: fmt lint test conformance ## Everything CI runs for this unit

.PHONY: help generate fmt lint test mutation conformance ci
