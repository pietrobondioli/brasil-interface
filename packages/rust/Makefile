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

test: ## Tests under coverage: 100% lines, regions and functions (conformance cases run in process)
	LLVM_COV=$$(command -v llvm-cov) LLVM_PROFDATA=$$(command -v llvm-profdata) cargo llvm-cov --workspace --all-targets --fail-under-lines 100 --fail-under-regions 100 --fail-under-functions 100

mutation: ## cargo-mutants (nightly); writes mutation.json {"killed", "total"} for the ratchet
	status=0; BRASIL_REPO_ROOT=$(abspath $(ROOT)) cargo mutants --workspace --no-shuffle -j 4 || status=$$?; \
	jq '{killed: (.caught + .timeout), total: (.caught + .timeout + .missed)}' mutants.out/outcomes.json > mutation.json; \
	case $$status in 0|2|3) ;; *) exit $$status ;; esac  # 2 missed, 3 timeouts: the ratchet judges the score

conformance:
	cargo build --package brasil_interface_conformance --bin eval
	cd $(ROOT) && python3 -E -s -m tools.conformance.run packages/rust
	cd $(ROOT) && python3 -E -s -m tools.conformance.run packages/rust/apis
	cd $(ROOT) && python3 -E -s -m tools.conformance.fuzz packages/rust --n 10000

ci: fmt lint test conformance

.PHONY: fmt lint test mutation conformance ci
