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

test:
	cargo test --workspace

conformance:
	cargo build --package brasil_interface_conformance --bin eval
	cd $(ROOT) && python3 -I tools/conformance/run.py packages/rust
	cd $(ROOT) && python3 -I tools/conformance/fuzz.py packages/rust --n 10000

ci: fmt lint test conformance

.PHONY: fmt lint test conformance ci
