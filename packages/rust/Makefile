# Rust unit: packages/rust (core, conformance, apis, cli). Run from the repo root:
#   nix develop .#rust -c make ci UNIT=rust
SHELL := bash
.SHELLFLAGS := -euo pipefail -c
ROOT := ../..
EVAL := target/debug/eval

fmt:
	cargo fmt --all --check

lint:
	cargo clippy --workspace --all-targets -- -D warnings
	RUSTDOCFLAGS="-D warnings" cargo doc --no-deps --workspace

# The coverage run writes its data once; the gate reads that data (report, no second test run). When the gate fails, the
# regions the run missed are listed by file and line from the same data, so the log names them, not only the count.
COV_ENV = LLVM_COV=$$(command -v llvm-cov) LLVM_PROFDATA=$$(command -v llvm-profdata)
# A region is [line, column, end line, end column, count, file, expanded file, kind]; kind 0 is a code region, the others
# (expansions, gaps, skipped code) are not missed code.
MISSED_REGIONS = $(COV_ENV) cargo llvm-cov report --json --output-path target/llvm-cov-missed.json && jq -r '.data[].functions[] as $$f | $$f.regions[] | select(.[4] == 0 and .[7] == 0) | "\($$f.filenames[.[5]]):\(.[0])"' target/llvm-cov-missed.json | sort -u | sed 's/^/missed region: /'

test: ## Tests under coverage: 100% lines, regions and functions (conformance cases run in process)
	$(COV_ENV) cargo llvm-cov --workspace --all-targets --no-report
	$(COV_ENV) cargo llvm-cov report --fail-under-lines 100 --fail-under-regions 100 --fail-under-functions 100 || { $(MISSED_REGIONS); exit 1; }
	cargo test --doc --workspace

# The spec cases are in conformance/, so its tests run on every mutant. Those of the network cases take seconds (real
# retry waits), so only the mutants of apis/ run them.
MUTANTS := cargo mutants --no-shuffle -j 4 --test-package brasil_interface_conformance
# Each test binary runs through bin/memory-limit (ulimit -v, 2 GiB): cargo's runner for the host target. A mutant that
# runs out of memory aborts, and cargo-mutants counts that as caught. The unmutated baseline runs through it too.
HOST := $(shell rustc -vV | sed -n 's/^host: //p')
RUNNER_VAR := CARGO_TARGET_$(subst -,_,$(shell echo $(HOST) | tr a-z A-Z))_RUNNER
# DIFF_BASE=<ref> (a branch run): mutate only the lines changed since that ref, and write no score.
IN_DIFF := $(if $(DIFF_BASE),--in-diff target/mutants.diff)
# SHARD=k/n (k counts from 0; the workflow runs one job per shard): mutate only shard k of n of every invocation below.
# cargo-mutants lists the mutants file by file; round-robin deals them out one by one, so one file's mutants spread over all shards (the default slice keeps them together).
SHARD_ARG := $(if $(SHARD),--shard $(SHARD) --sharding round-robin)

mutation: ## cargo-mutants over core, apis and cli (nightly); writes mutation.json {"killed", "total"} summed over all three (of SHARD) for the ratchet
	export BRASIL_REPO_ROOT=$(abspath $(ROOT)) $(RUNNER_VAR)=$(abspath bin/memory-limit); \
	ok() { "$$@" || case $$? in 2|3) ;; *) return 1 ;; esac; }; \
	if [ -n "$(DIFF_BASE)" ]; then mkdir -p target && git diff --relative "$(DIFF_BASE)...HEAD" > target/mutants.diff; fi; \
	ok $(MUTANTS) $(IN_DIFF) $(SHARD_ARG) -o core -p brasil_interface -p brasil_interface_conformance --test-package brasil_interface -- -- --skip every_network_case_passes; \
	ok $(MUTANTS) $(IN_DIFF) $(SHARD_ARG) -o apis -p brasil_interface_apis --test-package brasil_interface_apis; \
	ok cargo mutants --no-shuffle -j 4 $(IN_DIFF) $(SHARD_ARG) -o cli -p brasili --test-package brasili; \
	[ -n "$(DIFF_BASE)" ] || jq -s '{killed: (map(.caught + .timeout) | add), total: (map(.caught + .timeout + .missed) | add)}' {core,apis,cli}/mutants.out/outcomes.json > mutation.json
	# 2 is a missed mutant and 3 a timeout: the ratchet judges the score

conformance:
	cargo build --package brasil_interface_conformance --bin eval
	cd $(ROOT) && python3 -E -s -m tools.conformance.run packages/rust
	cd $(ROOT) && python3 -E -s -m tools.conformance.run packages/rust/apis
	cd $(ROOT) && python3 -E -s -m tools.conformance.fuzz packages/rust --n 10000

pack: ## Package the core crate as cargo does; fail if the CBO table ships without its notice (scripts/pack_check.py)
	tmp=$$(mktemp -d); trap 'rm -rf "$$tmp"' EXIT; cargo package -p brasil_interface --no-verify --allow-dirty --target-dir "$$tmp" && python3 -I $(ROOT)/scripts/pack_check.py "$$tmp"/package/*.crate

ci: fmt lint test conformance pack

.PHONY: fmt lint test mutation conformance pack ci
