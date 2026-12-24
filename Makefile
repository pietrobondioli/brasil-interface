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
ONLY ?=
DOMAIN ?=

# Step 1 (AGENTS.md): each language's own test runner, given ONLY as its arguments (a file or a name filter), without
# the coverage gate: that needs every test, so `make ci` and CI keep it. Runs in the unit's directory.
# The host's DOTNET_ROOT can point at another SDK (packages/csharp/Makefile unexports it too).
TEST_ONE.ts = ./node_modules/.bin/vitest run --coverage.enabled=false $(ONLY)
TEST_ONE.rust = cargo test --workspace $(ONLY)
TEST_ONE.python = uv run --locked pytest -q $(ONLY)
TEST_ONE.java = mvn -q -B test -Dtest='$(ONLY)'
TEST_ONE.csharp = env -u DOTNET_ROOT dotnet test tests/BrasilInterface.Tests -c Release --disable-build-servers --filter '$(ONLY)'
TEST_ONE.php = ./vendor/bin/phpunit --no-coverage $(ONLY)
TEST_ONE.ruby = bundle exec ruby -Itest -Ilib -rsimplecov -e 'SimpleCov.external_at_exit = true; ARGV.each { require File.expand_path(_1) }' $(ONLY)
TEST_ONE.dart = dart test $(ONLY)
TEST_ONE.elixir = mix test $(ONLY)
TEST_ONE.go = go test -count=1 -v $(ONLY)
TEST_ONE.lean = lake build $(ONLY)
# What a run prints once a test ran, so a filter that matches nothing fails with one message, and "0 passed" does not
# count. Go prints a "=== RUN" line per test only with -v. Java and dart fail on their own when nothing matches
# (surefire's "No tests were executed", dart's exit 79), and lean builds a target, so they have no entry.
RAN.python = [1-9][0-9]* passed
RAN.ts = Tests +[1-9][0-9]* passed
RAN.rust = test result: ok\. [1-9]
RAN.csharp = Passed: +[1-9]
RAN.ruby = ^[1-9][0-9]* runs,
RAN.go = ^=== RUN
RAN.php = ^OK \([1-9][0-9]* tests?,|^Tests: [1-9]
RAN.elixir = ^[1-9][0-9]* tests?,

# Step 2: the package (core or apis) that ships DOMAIN, and the build of UNIT's eval program for it.
PKG_DIR = $(UNIT_DIR)$(if $(filter apis,$(shell python3 -I -c 'import json, sys; print(json.load(open(sys.argv[1]))["package"])' spec/cases/$(DOMAIN).json 2>/dev/null)),$(if $(filter go,$(UNIT)),-apis,/apis))
EVAL_BUILD.ts = cd $(UNIT_DIR) && npm run build
EVAL_BUILD.rust = cd $(UNIT_DIR) && cargo build --package brasil_interface_conformance --bin eval
EVAL_BUILD.dart = $(MAKE) -C $(UNIT_DIR) build
EVAL_BUILD.lean = $(MAKE) -C proofs oracle
EVAL_BUILD.java = cd $(PKG_DIR) && mvn -q -B test-compile
EVAL_BUILD.csharp = cd $(PKG_DIR) && env -u DOTNET_ROOT dotnet build eval/*/*.csproj -c Release --disable-build-servers
EVAL_BUILD.elixir = cd $(PKG_DIR) && mix compile

help: ## List targets
	@grep -hE '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-18s %s\n", $$1, $$2}'

spec: ## Spec checks (catalog, docs, descriptor format, JSON schemas)
	python3 -I spec/tools/catalog.py --check
	python3 -I spec/tools/descriptor.py
	python3 -I spec/tools/schemas.py
	python3 -I spec/tools/cbo_data.py --check
	python3 -I spec/tools/cest_data.py --check
	python3 -I spec/tools/classtrib_data.py --check
	python3 -I spec/tools/cnae_data.py --check
	python3 -I spec/tools/legalnature_data.py --check
	python3 -I spec/tools/ncm_data.py --check
	python3 -I spec/tools/nbs_data.py --check
	python3 -I spec/tools/service_item_data.py --check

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

ty: ## Quick type check with ty while editing, not the gate (pyright is): make ty UNIT=python
	@test -n "$(UNIT)" || { echo "UNIT is required"; exit 2; }
	$(MAKE) -C $(UNIT_DIR) ty

test-one: ## Step 1: UNIT's own tests that ONLY selects, no coverage gate: make test-one UNIT=rust ONLY=cpf
	@test -n "$(UNIT)" && test -n "$(ONLY)" || { echo "UNIT and ONLY are required"; exit 2; }
	@out=$$(mktemp); trap 'rm -f "$$out"' EXIT; rc=0; \
	(cd $(UNIT_DIR) && $(TEST_ONE.$(UNIT))) 2>&1 | tee "$$out" || rc=$$?; \
	$(if $(RAN.$(UNIT)),grep -qE '$(RAN.$(UNIT))' "$$out" || { echo "test-one: ONLY='$(ONLY)' ran no test in $(UNIT)"; exit 1; };) \
	exit $$rc

cases: ## Step 2: DOMAIN's shared cases through UNIT's eval program, no fuzz: make cases UNIT=ts DOMAIN=cpf
	@test -n "$(UNIT)" && test -n "$(DOMAIN)" || { echo "UNIT and DOMAIN are required"; exit 2; }
	@test -f spec/cases/$(DOMAIN).json || { echo "cases: no shared cases for DOMAIN='$(DOMAIN)' (no spec/cases/$(DOMAIN).json)"; exit 1; }
	$(or $(EVAL_BUILD.$(UNIT)),true)
	python3 -E -s -m tools.conformance.run $(PKG_DIR) --domains $(DOMAIN)

differential: ## Fuzz UNIT's eval against the Lean oracle on every modelled domain, CNH included (run after make -C proofs oracle and the unit's conformance)
	python3 -E -s -m tools.conformance.fuzz $(UNIT_DIR) --oracle "proofs/.lake/build/bin/oracle eval" --domains cpf,cnpj,pis,cnh,voterId,renavam --n 10000

plan: ## Show which units a change touches (vs BASE)
	@python3 -I scripts/ci_plan.py $(BASE)

# pre-push uses the last push of this branch; only a BASE from the command line or environment overrides it.
# Each unit's nix reads stdin, so it gets </dev/null: else it eats the rest of the unit list from the pipe.
pre-push: ## Before a push: the repo checks, then fmt and lint of each unit changed since the last push of this branch; stops at the first failure
	nix develop .#repo -c $(MAKE) repo-check
	@python3 -I scripts/ci_plan.py --touched $(if $(filter file,$(origin BASE)),,$(BASE)) | while read -r u; do \
	  for d in $$(python3 -I scripts/ci_plan.py --dir $$u) $$(python3 -I scripts/ci_plan.py --dir $$u)-apis; do \
	    for t in fmt lint; do \
	      if [ -f $$d/Makefile ] && grep -q "^$$t:" $$d/Makefile; then echo "== $$d $$t"; nix develop .#$$u -c $(MAKE) -C $$d $$t </dev/null; fi; \
	    done; \
	  done; \
	done

full: ## The full set CI runs, by hand: the repo checks, then every unit the change touches, each in its Nix shell
	nix develop .#repo -c $(MAKE) repo-check
	@python3 -I scripts/ci_plan.py $(BASE) | python3 -I -c 'import json,sys; [print(u["unit"]) for u in json.load(sys.stdin)["units"]]' | \
	while read -r u; do echo "== $$u"; nix develop .#$$u -c $(MAKE) ci UNIT=$$u </dev/null; done

setup-hooks: ## Use .githooks (gitleaks on staged files, commit message lint)
	git config core.hooksPath .githooks

doctor: ## Show tool versions in the default shell
	@nix develop -c bash -c 'for t in node cargo lean python3 java php dotnet go ruby dart elixir; do printf "%-8s " $$t; $$t --version 2>&1 | head -1; done'

.PHONY: help spec contracts differential scripts-test py-lint arch commit-lint secrets workflows deps-audit repo-check generate check-generated ci ty test-one cases plan pre-push full setup-hooks doctor
