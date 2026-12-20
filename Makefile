# Root task runner. Every unit (packages/<lang>, verify, docs) has the same verbs:
# fmt, lint, test, conformance, ci. Run a unit in its Nix shell:
#   nix develop .#ts -c make ci UNIT=ts
.DEFAULT_GOAL := help
SHELL := bash
.SHELLFLAGS := -euo pipefail -c

BASE ?= origin/main
UNIT ?=
UNIT_DIR = $(if $(filter lean,$(UNIT)),verify,$(if $(filter docs,$(UNIT)),docs,$(if $(filter go,$(UNIT)),packages/brasilinterface,packages/$(UNIT))))

help: ## List targets
	@grep -hE '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-18s %s\n", $$1, $$2}'

spec: ## Spec checks (catalog, docs, descriptor format)
	python3 -I spec/tools/catalog.py --check
	python3 -I spec/tools/descriptor.py

scripts-test: ## Unit tests for scripts/ and tools/
	python3 -I -m unittest discover -s scripts
	@for d in tools/*/; do if ls $$d/test_*.py >/dev/null 2>&1; then python3 -I -m unittest discover -s $$d -p 'test_*.py'; fi; done

contracts: ## Contract interpreter over every draft contract case (gaps = facts the contract JSON lacks)
	python3 -I tools/contract/check.py

generate: ## Regenerate every generated file from spec/ (and spec-draft/)
	python3 -I spec-draft/build_contracts.py >/dev/null
	python3 -I tools/codegen/main.py

check-generated: generate ## Fail if generated files are out of date
	@git diff --exit-code --stat -- . || { echo "Generated files are stale: run 'make generate' and commit."; exit 1; }
	@test -z "$$(git ls-files --others --exclude-standard)" || { git ls-files --others --exclude-standard; echo "Untracked generated files: commit them."; exit 1; }

ci: ## Run one unit's CI: make ci UNIT=ts
	@test -n "$(UNIT)" || { echo "UNIT is required"; exit 2; }
	$(MAKE) -C $(UNIT_DIR) ci

differential: ## Fresh vectors: TS and Rust against the Lean oracle on all six domains (needs the default shell)
	$(MAKE) -C verify test
	$(MAKE) -C packages/ts build
	cd packages/rust && cargo build -q -p brasil_interface_conformance
	for p in packages/ts packages/rust; do python3 -I tools/conformance/fuzz.py $$p --oracle "verify/.lake/build/bin/oracle eval" --domains cpf,cnpj,pis,cnh,voterId,renavam --n 10000; done

plan: ## Show which units a change touches (vs BASE)
	@python3 -I scripts/ci_plan.py $(BASE)

pr-ready: spec scripts-test check-generated ## Pre-push gate: spec, generated drift, every touched unit in its Nix shell
	@python3 -I scripts/ci_plan.py $(BASE) | python3 -I -c 'import json,sys; [print(u["unit"]) for u in json.load(sys.stdin)["units"]]' | \
	while read -r u; do echo "== $$u"; nix develop .#$$u -c $(MAKE) ci UNIT=$$u; done

setup-hooks: ## Use .githooks (gitleaks on staged files)
	git config core.hooksPath .githooks

doctor: ## Show tool versions in the default shell
	@nix develop -c bash -c 'for t in node cargo lean python3 java php dotnet go ruby dart elixir; do printf "%-8s " $$t; $$t --version 2>&1 | head -1; done'

.PHONY: help spec contracts differential scripts-test generate check-generated ci plan pr-ready setup-hooks doctor
