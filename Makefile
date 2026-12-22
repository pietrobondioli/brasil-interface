# Root task runner. Every unit (packages/<lang>, packages/go/brasilinterface, proofs, docs, tools)
# has `ci`, and those of fmt, lint, test and conformance that check something there. Run a unit in its Nix shell:
#   nix develop .#ts -c make ci UNIT=ts
# Repo-wide checks (what the CI `repo` job runs): nix develop .#repo -c make repo-check
.DEFAULT_GOAL := help
SHELL := bash
.SHELLFLAGS := -euo pipefail -c

BASE ?= origin/main
UNIT ?=
UNIT_DIR = $(shell python3 -I scripts/ci_plan.py --dir $(UNIT))
PY_DIRS = scripts spec/tools

help: ## List targets
	@grep -hE '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-18s %s\n", $$1, $$2}'

spec: ## Spec checks (catalog, docs, descriptor format, JSON schemas)
	python3 -I spec/tools/catalog.py --check
	python3 -I spec/tools/descriptor.py
	python3 -I spec/tools/schemas.py
	python3 -I spec/tools/cbo_data.py --check

scripts-test: ## Tests for scripts/ (tools/ is its own unit)
	cd scripts && python3 -m pytest -q -p no:cacheprovider

contracts: ## Contract interpreter over every contract case (gaps = facts the contract JSON lacks)
	python3 -E -s -m tools.contract.check

py-lint: ## Format check, ruff ALL and pyright strict on the repo's own Python (scripts/, spec/tools/)
	ruff format --check $(PY_DIRS)
	ruff check $(PY_DIRS)
	pyright $(PY_DIRS)

arch: ## Architecture rules: no runtime deps or network in core, no adapter imports, 500-line files
	python3 -I scripts/arch_check.py

commit-lint: ## Conventional Commits on every commit since BASE
	python3 -I scripts/commit_lint.py $(BASE)

secrets: ## gitleaks over the commits since BASE, and over the saved originals (binary to git, so the commit scan skips them)
	gitleaks git --log-opts="$(BASE)..HEAD" --no-banner --redact
	gitleaks dir spec/evidence --config .gitleaks.toml --no-banner --redact

workflows: ## actionlint and zizmor (offline) on every workflow
	actionlint
	zizmor --offline --persona=pedantic .github/workflows

deps-audit: ## OSV-Scanner over every lockfile in the tree
	osv-scanner scan source --recursive --allow-no-lockfiles .

repo-check: spec contracts py-lint scripts-test arch commit-lint secrets workflows deps-audit check-generated ## Everything the CI repo job runs

generate: ## Regenerate every generated file from spec/
	python3 -E -s -m tools.codegen.main

check-generated: generate ## Fail if generated files are out of date
	@git diff --exit-code --stat -- . || { echo "Generated files are stale: run 'make generate' and commit."; exit 1; }
	@test -z "$$(git ls-files --others --exclude-standard)" || { git ls-files --others --exclude-standard; echo "Untracked generated files: commit them."; exit 1; }

ci: ## Run one unit's CI: make ci UNIT=ts
	@test -n "$(UNIT)" || { echo "UNIT is required"; exit 2; }
	$(MAKE) -C $(UNIT_DIR) ci

differential: ## Fuzz UNIT's eval against the Lean oracle on every modelled domain, CNH included (run after make -C proofs oracle and the unit's conformance)
	python3 -E -s -m tools.conformance.fuzz $(UNIT_DIR) --oracle "proofs/.lake/build/bin/oracle eval" --domains cpf,cnpj,pis,cnh,voterId,renavam --n 10000

plan: ## Show which units a change touches (vs BASE)
	@python3 -I scripts/ci_plan.py $(BASE)

pre-push: ## Before a push: the repo checks, then fmt and lint of each unit whose files changed; stops at the first failure
	nix develop .#repo -c $(MAKE) repo-check
	@python3 -I scripts/ci_plan.py --touched $(BASE) | while read -r u; do \
	  for d in $$(python3 -I scripts/ci_plan.py --dir $$u) $$(python3 -I scripts/ci_plan.py --dir $$u)-apis; do \
	    for t in fmt lint; do \
	      if [ -f $$d/Makefile ] && grep -q "^$$t:" $$d/Makefile; then echo "== $$d $$t"; nix develop .#$$u -c $(MAKE) -C $$d $$t; fi; \
	    done; \
	  done; \
	done

full: ## The full set CI runs, by hand: the repo checks, then every unit the change touches, each in its Nix shell
	nix develop .#repo -c $(MAKE) repo-check
	@python3 -I scripts/ci_plan.py $(BASE) | python3 -I -c 'import json,sys; [print(u["unit"]) for u in json.load(sys.stdin)["units"]]' | \
	while read -r u; do echo "== $$u"; nix develop .#$$u -c $(MAKE) ci UNIT=$$u; done

setup-hooks: ## Use .githooks (gitleaks on staged files, commit message lint)
	git config core.hooksPath .githooks

doctor: ## Show tool versions in the default shell
	@nix develop -c bash -c 'for t in node cargo lean python3 java php dotnet go ruby dart elixir; do printf "%-8s " $$t; $$t --version 2>&1 | head -1; done'

.PHONY: help spec contracts differential scripts-test py-lint arch commit-lint secrets workflows deps-audit repo-check generate check-generated ci plan pre-push full setup-hooks doctor
