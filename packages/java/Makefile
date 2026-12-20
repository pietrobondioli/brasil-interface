# Unit java (io.github.pietrobondioli:brasil-interface, Java 21, Maven). From the repo root:
#   nix develop .#java -c make ci UNIT=java
.DEFAULT_GOAL := help
SHELL := bash
.SHELLFLAGS := -euo pipefail -c

ROOT := ../..
MVN := mvn -q -B

help: ## List targets
	@grep -hE '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-14s %s\n", $$1, $$2}'

fmt: ## Spotless check with google-java-format (writes nothing)
	$(MVN) spotless:check

lint: ## Compile main and test with -Xlint:all -Werror, Error Prone and NullAway
	$(MVN) test-compile

test: ## JUnit 5 unit tests
	$(MVN) test

conformance: ## Shared runner (every case), then fresh-oracle fuzz
	$(MVN) test-compile
	cd $(ROOT) && python3 -I tools/conformance/run.py packages/java
	cd $(ROOT) && python3 -I tools/conformance/fuzz.py packages/java --n 10000

ci: fmt lint test conformance ## Everything CI runs for this unit

.PHONY: help fmt lint test conformance ci
