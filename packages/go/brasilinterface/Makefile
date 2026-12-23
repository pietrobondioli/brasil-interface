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

# DIFF_BASE=<ref> (a branch run): mutate only the changes since that ref (gremlins --diff), and write no score.
# Exit 20 is a diff whose Go files are all in the other module.
# A mutant can make a loop grow its result without end (windows in bcbsgs): the test run is capped, so the runner is not
# (gremlins counts a capped run as errored, a survivor).
TEST_MEMORY := 2G
# SHARD=0/2 runs core and SHARD=1/2 the apis module, each in its own job (mutation.yml): gremlins's disk and memory grow
# with every mutant. Empty runs both and sums them.
ifneq ($(SHARD),)
ifeq ($(filter 0/2 1/2,$(SHARD)),)
$(error SHARD must be 0/2 (core) or 1/2 (apis), not "$(SHARD)")
endif
endif
RUN_CORE := $(if $(filter 1/2,$(SHARD)),,1)
RUN_APIS := $(if $(filter 0/2,$(SHARD)),,1)

mutation: ## gremlins mutation score, run once, over the coverage of every package's tests, core and apis: writes mutation.json as {killed, total} summed over both; exits 0 when mutants survive
	mkdir -p coverage
	$(if $(RUN_CORE),$(MAKE) core-mutation)
	$(if $(RUN_APIS),$(MAKE) -C ../brasilinterface-apis mutation)
	@[ -n "$(DIFF_BASE)" ] || case "$(SHARD)" in \
	  0/2) cp coverage/core.json mutation.json ;; \
	  1/2) cp ../brasilinterface-apis/mutation.json mutation.json ;; \
	  *) jq -s '{killed: map(.killed) | add, total: map(.total) | add}' coverage/core.json ../brasilinterface-apis/mutation.json > mutation.json ;; esac
	@[ -n "$(DIFF_BASE)" ] || cat mutation.json

core-mutation:
	go tool -modfile=gremlins.mod gremlins unleash --silent --cross-package --coverpkg ./... --test-memory-limit $(TEST_MEMORY) -o coverage/gremlins.json $(if $(DIFF_BASE),--diff "$(DIFF_BASE)" || [ $$? = 20 ])
	[ -n "$(DIFF_BASE)" ] || jq '{killed: (.mutants_killed + .mutants_timed_out + .mutants_run_timed_out), total: (.mutants_total - .mutants_not_viable)}' coverage/gremlins.json > coverage/core.json

conformance: ## Shared runner (every case), then fresh-oracle fuzz
	cd $(ROOT) && python3 -E -s -m tools.conformance.run $(CURDIR)
	cd $(ROOT) && python3 -E -s -m tools.conformance.fuzz $(CURDIR) --n 10000

apis: ## The apis module's own ci (packages/go/brasilinterface-apis)
	$(MAKE) -C ../brasilinterface-apis ci

pack: ## The module as git archives it, without the eval runners; fail if the CBO table ships without its notice (scripts/pack_check.py)
	tmp=$$(mktemp -d); trap 'rm -rf "$$tmp"' EXIT; git -C $(ROOT) archive --format=tar -o "$$tmp/module.tar" HEAD -- packages/go/brasilinterface ':(exclude)packages/go/brasilinterface/internal/eval' ':(exclude)packages/go/brasilinterface/cmd/eval' && python3 -I $(ROOT)/scripts/pack_check.py "$$tmp/module.tar"

ci: fmt lint test conformance apis pack ## Everything CI runs for this unit

.PHONY: help generate fmt lint test mutation conformance apis pack ci
